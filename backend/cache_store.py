"""
AgriAI - Cache SQLite thread-safe
==================================
Remplace le cache JSON /tmp/*.json pour une gestion plus robuste des données.

Avantages vs fichier JSON :
  - Lectures/écritures thread-safe (SQLite WAL mode)
  - TTL configurable par entrée
  - Versionnage et source tracking
  - Résistant aux corruptions (transactions ACID)
  - Facile à migrer vers Postgres/PostGIS ultérieurement
  - Plusieurs processus peuvent accéder au même fichier simultanément

Usage :
    store = CacheStore("/tmp/agri_cache.db")
    store.set("weather", data, source="open-meteo", ttl=1800)
    data  = store.get("weather", ttl=1800)    # None si expiré ou absent
    fresh = store.is_fresh("weather", ttl=1800)
"""

import json
import logging
import os
import sqlite3
import threading
import time
from typing import Any, List, Optional

logger = logging.getLogger("cache_store")


class CacheStore:
    """
    Cache clé-valeur SQLite thread-safe avec TTL, source tracking et versionnage.

    Instance unique par chemin de base de données (singleton par path).
    Thread-safe via WAL mode SQLite + lock applicatif sur les écritures.
    """

    _instances: dict = {}
    _class_lock = threading.Lock()

    def __new__(cls, db_path: str):
        """Singleton par db_path pour éviter les conflits d'initialisation."""
        with cls._class_lock:
            if db_path not in cls._instances:
                inst = super().__new__(cls)
                inst._initialized = False
                cls._instances[db_path] = inst
            return cls._instances[db_path]

    def __init__(self, db_path: str):
        if self._initialized:
            return
        self.db_path     = db_path
        self._write_lock = threading.Lock()
        self._init_db()
        self._initialized = True

    # ── Connexion ─────────────────────────────────────────────────────────────

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False, timeout=10)
        conn.row_factory = sqlite3.Row
        # WAL mode pour meilleures performances concurrentes
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        return conn

    def _init_db(self):
        """Crée les tables si elles n'existent pas encore."""
        try:
            db_dir = os.path.dirname(self.db_path)
            if db_dir:
                os.makedirs(db_dir, exist_ok=True)
            with self._connect() as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS cache_entries (
                        key         TEXT PRIMARY KEY,
                        value_json  TEXT    NOT NULL,
                        source      TEXT    DEFAULT '',
                        version     TEXT    DEFAULT '',
                        created_at  REAL    NOT NULL,
                        updated_at  REAL    NOT NULL
                    )
                """)
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS cache_meta (
                        name   TEXT PRIMARY KEY,
                        value  TEXT
                    )
                """)
                conn.execute(
                    "INSERT OR IGNORE INTO cache_meta (name, value) VALUES ('schema_version', '1')"
                )
                conn.commit()
            logger.debug("CacheStore initialisé : %s", self.db_path)
        except Exception as e:
            logger.error("CacheStore init error (%s): %s", self.db_path, e)

    # ── Lecture ───────────────────────────────────────────────────────────────

    def get_raw(self, key: str) -> Optional[dict]:
        """
        Retourne l'entrée complète (valeur + métadonnées) ou None si absente.
        Ne tient pas compte du TTL — utiliser get() pour un accès avec TTL.
        """
        try:
            with self._connect() as conn:
                row = conn.execute(
                    "SELECT * FROM cache_entries WHERE key = ?", (key,)
                ).fetchone()
                if row:
                    return {
                        "key":        row["key"],
                        "value":      json.loads(row["value_json"]),
                        "source":     row["source"],
                        "version":    row["version"],
                        "created_at": row["created_at"],
                        "updated_at": row["updated_at"],
                        "age_s":      round(time.time() - row["updated_at"]),
                    }
        except Exception as e:
            logger.warning("CacheStore.get_raw('%s'): %s", key, e)
        return None

    def get(self, key: str, ttl: float) -> Optional[Any]:
        """
        Retourne la valeur si présente et fraîche (dans le TTL), sinon None.

        Args:
            key  : clé de l'entrée
            ttl  : durée de vie en secondes
        """
        entry = self.get_raw(key)
        if entry is None:
            return None
        age = time.time() - entry["updated_at"]
        if age > ttl:
            logger.debug("Cache expired: key='%s' age=%.0fs ttl=%.0fs", key, age, ttl)
            return None
        logger.debug("Cache hit: key='%s' age=%.0fs", key, age)
        return entry["value"]

    def is_fresh(self, key: str, ttl: float) -> bool:
        """Vérifie si la donnée est encore dans le TTL sans retourner la valeur."""
        entry = self.get_raw(key)
        if entry is None:
            return False
        return (time.time() - entry["updated_at"]) < ttl

    # ── Écriture ──────────────────────────────────────────────────────────────

    def set(
        self,
        key: str,
        value: Any,
        ttl: float = 0,
        source: str = "",
        version: str = "",
    ):
        """
        Stocke ou met à jour une valeur avec métadonnées.

        Args:
            key      : clé unique
            value    : valeur sérialisable en JSON
            ttl      : durée de vie en secondes (informatif, pas appliqué ici)
            source   : identifiant de la source (ex: "open-meteo", "modis")
            version  : version du pipeline qui a produit la donnée
        """
        now = time.time()
        try:
            with self._write_lock, self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO cache_entries
                        (key, value_json, source, version, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(key) DO UPDATE SET
                        value_json = excluded.value_json,
                        source     = excluded.source,
                        version    = excluded.version,
                        updated_at = excluded.updated_at
                    """,
                    (key, json.dumps(value, default=str), source, version, now, now),
                )
                conn.commit()
            logger.debug("Cache set: key='%s' source='%s'", key, source)
        except Exception as e:
            logger.warning("CacheStore.set('%s'): %s", key, e)

    def delete(self, key: str):
        """Supprime une entrée."""
        try:
            with self._write_lock, self._connect() as conn:
                conn.execute("DELETE FROM cache_entries WHERE key = ?", (key,))
                conn.commit()
        except Exception as e:
            logger.warning("CacheStore.delete('%s'): %s", key, e)

    def clear(self):
        """Vide entièrement le cache."""
        try:
            with self._write_lock, self._connect() as conn:
                conn.execute("DELETE FROM cache_entries")
                conn.commit()
            logger.info("CacheStore cleared: %s", self.db_path)
        except Exception as e:
            logger.warning("CacheStore.clear: %s", e)

    # ── Introspection ─────────────────────────────────────────────────────────

    def keys(self) -> List[str]:
        """Liste toutes les clés présentes dans le cache."""
        try:
            with self._connect() as conn:
                rows = conn.execute("SELECT key FROM cache_entries").fetchall()
                return [r["key"] for r in rows]
        except Exception:
            return []

    def info(self) -> dict:
        """Informations d'état du cache (pour monitoring)."""
        try:
            with self._connect() as conn:
                count = conn.execute(
                    "SELECT COUNT(*) FROM cache_entries"
                ).fetchone()[0]
                rows = conn.execute(
                    "SELECT key, source, version, updated_at "
                    "FROM cache_entries ORDER BY updated_at DESC"
                ).fetchall()
                now = time.time()
                entries = [
                    {
                        "key":     r["key"],
                        "source":  r["source"],
                        "version": r["version"],
                        "age_s":   round(now - r["updated_at"]),
                    }
                    for r in rows
                ]
            return {
                "entry_count": count,
                "entries":     entries,
                "db_path":     self.db_path,
            }
        except Exception as e:
            return {"error": str(e), "db_path": self.db_path}
