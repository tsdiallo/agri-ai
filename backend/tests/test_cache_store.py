"""
Tests du CacheStore SQLite (cache_store.py).

Couvre :
- Opérations CRUD (set, get, delete, clear)
- TTL et expiration
- Source tracking et versionnage
- Thread-safety (accès concurrent simulé)
- Robustesse (clé absente, valeurs limites)
- Informations d'état (info, keys)
"""

import os
import sys
import time
import threading

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


# ── CRUD basique ──────────────────────────────────────────────────────────────

class TestCacheStoreCRUD:
    def test_set_et_get_valeur_simple(self, tmp_cache_db):
        tmp_cache_db.set("key1", {"data": 42}, ttl=60)
        result = tmp_cache_db.get("key1", ttl=60)
        assert result == {"data": 42}

    def test_get_cle_absente_retourne_none(self, tmp_cache_db):
        result = tmp_cache_db.get("inexistant", ttl=60)
        assert result is None

    def test_set_ecrase_valeur_existante(self, tmp_cache_db):
        tmp_cache_db.set("k", {"v": 1}, ttl=60)
        tmp_cache_db.set("k", {"v": 2}, ttl=60)
        assert tmp_cache_db.get("k", ttl=60) == {"v": 2}

    def test_delete_supprime_entree(self, tmp_cache_db):
        tmp_cache_db.set("todelete", "valeur", ttl=60)
        assert tmp_cache_db.get("todelete", ttl=60) is not None
        tmp_cache_db.delete("todelete")
        assert tmp_cache_db.get("todelete", ttl=60) is None

    def test_delete_cle_inexistante_ne_plante_pas(self, tmp_cache_db):
        tmp_cache_db.delete("cle_qui_nexiste_pas")  # ne doit pas lever d'exception

    def test_clear_vide_tout(self, tmp_cache_db):
        tmp_cache_db.set("a", 1, ttl=60)
        tmp_cache_db.set("b", 2, ttl=60)
        tmp_cache_db.clear()
        assert tmp_cache_db.get("a", ttl=60) is None
        assert tmp_cache_db.get("b", ttl=60) is None

    def test_stocke_types_varies(self, tmp_cache_db):
        """Listes, dicts imbriqués, None, floats."""
        tmp_cache_db.set("list",   [1, 2, 3], ttl=60)
        tmp_cache_db.set("nested", {"a": {"b": True}}, ttl=60)
        tmp_cache_db.set("float",  3.14159, ttl=60)
        assert tmp_cache_db.get("list",   ttl=60) == [1, 2, 3]
        assert tmp_cache_db.get("nested", ttl=60) == {"a": {"b": True}}
        assert tmp_cache_db.get("float",  ttl=60) == pytest.approx(3.14159)


# ── TTL et fraîcheur ──────────────────────────────────────────────────────────

class TestCacheStoreTTL:
    def test_get_retourne_none_apres_expiration(self, tmp_cache_db):
        tmp_cache_db.set("short", "valeur", ttl=0.1)
        time.sleep(0.2)
        assert tmp_cache_db.get("short", ttl=0.1) is None

    def test_get_retourne_valeur_dans_ttl(self, tmp_cache_db):
        tmp_cache_db.set("fresh", "ok", ttl=10)
        assert tmp_cache_db.get("fresh", ttl=10) == "ok"

    def test_is_fresh_dans_ttl(self, tmp_cache_db):
        tmp_cache_db.set("fraich", "x", ttl=60)
        assert tmp_cache_db.is_fresh("fraich", ttl=60) is True

    def test_is_fresh_apres_expiration(self, tmp_cache_db):
        tmp_cache_db.set("stale", "x", ttl=0.1)
        time.sleep(0.2)
        assert tmp_cache_db.is_fresh("stale", ttl=0.1) is False

    def test_is_fresh_cle_absente(self, tmp_cache_db):
        assert tmp_cache_db.is_fresh("missing", ttl=60) is False

    def test_update_renouvelle_le_ttl(self, tmp_cache_db):
        """Mettre à jour une valeur devrait remettre le TTL à zéro."""
        tmp_cache_db.set("renew", "v1", ttl=0.3)
        time.sleep(0.15)
        tmp_cache_db.set("renew", "v2", ttl=0.3)  # Mise à jour → updated_at reset
        time.sleep(0.2)
        # La mise à jour récente doit rendre la valeur encore fraîche
        result = tmp_cache_db.get("renew", ttl=0.3)
        assert result == "v2"


# ── Source tracking et versionnage ────────────────────────────────────────────

class TestCacheStoreMetadata:
    def test_source_stored_et_recuperable(self, tmp_cache_db):
        tmp_cache_db.set("wx", {"t": 28}, source="open-meteo", ttl=60)
        raw = tmp_cache_db.get_raw("wx")
        assert raw is not None
        assert raw["source"] == "open-meteo"

    def test_version_stored_et_recuperable(self, tmp_cache_db):
        tmp_cache_db.set("ndvi", {"v": 0.35}, version="2.2.0", ttl=60)
        raw = tmp_cache_db.get_raw("ndvi")
        assert raw["version"] == "2.2.0"

    def test_get_raw_retourne_age(self, tmp_cache_db):
        tmp_cache_db.set("age_test", 1, ttl=60)
        raw = tmp_cache_db.get_raw("age_test")
        assert "age_s" in raw
        assert raw["age_s"] >= 0

    def test_get_raw_cle_absente(self, tmp_cache_db):
        assert tmp_cache_db.get_raw("absent") is None

    def test_created_at_ne_change_pas_sur_update(self, tmp_cache_db):
        tmp_cache_db.set("ct", "v1", ttl=60)
        raw1 = tmp_cache_db.get_raw("ct")
        time.sleep(0.05)
        tmp_cache_db.set("ct", "v2", ttl=60)
        raw2 = tmp_cache_db.get_raw("ct")
        # created_at doit rester identique
        assert raw1["created_at"] == pytest.approx(raw2["created_at"], abs=0.01)
        # updated_at doit avoir changé
        assert raw2["updated_at"] >= raw1["updated_at"]


# ── Introspection ─────────────────────────────────────────────────────────────

class TestCacheStoreIntrospection:
    def test_keys_vide_par_defaut(self, tmp_cache_db):
        tmp_cache_db.clear()
        assert tmp_cache_db.keys() == []

    def test_keys_liste_toutes_les_entrees(self, tmp_cache_db):
        tmp_cache_db.clear()
        tmp_cache_db.set("k1", 1, ttl=60)
        tmp_cache_db.set("k2", 2, ttl=60)
        assert set(tmp_cache_db.keys()) == {"k1", "k2"}

    def test_info_retourne_count(self, tmp_cache_db):
        tmp_cache_db.clear()
        tmp_cache_db.set("x", 1, ttl=60)
        info = tmp_cache_db.info()
        assert info["entry_count"] >= 1
        assert "db_path" in info

    def test_info_entries_contiennent_bonne_structure(self, tmp_cache_db):
        tmp_cache_db.clear()
        tmp_cache_db.set("meta", {"d": 1}, source="test", ttl=60)
        info = tmp_cache_db.info()
        entry = next((e for e in info["entries"] if e["key"] == "meta"), None)
        assert entry is not None
        assert entry["source"] == "test"
        assert "age_s" in entry


# ── Thread-safety ─────────────────────────────────────────────────────────────

class TestCacheStoreThreadSafety:
    def test_ecritures_concurrentes(self, tmp_cache_db):
        """
        100 threads écrivent des valeurs différentes simultanément.
        Aucune exception ne doit se produire.
        """
        errors = []

        def writer(i):
            try:
                tmp_cache_db.set(f"thread_{i}", {"val": i}, ttl=60)
            except Exception as e:
                errors.append(str(e))

        threads = [threading.Thread(target=writer, args=(i,)) for i in range(100)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert errors == [], f"Erreurs concurrentes: {errors}"

    def test_lecture_ecriture_concurrentes(self, tmp_cache_db):
        """Lectures et écritures simultanées sans corruption."""
        tmp_cache_db.set("shared", {"count": 0}, ttl=60)
        errors = []

        def reader():
            try:
                tmp_cache_db.get("shared", ttl=60)
            except Exception as e:
                errors.append(f"read: {e}")

        def writer(i):
            try:
                tmp_cache_db.set("shared", {"count": i}, ttl=60)
            except Exception as e:
                errors.append(f"write: {e}")

        threads = (
            [threading.Thread(target=reader) for _ in range(50)] +
            [threading.Thread(target=writer, args=(i,)) for i in range(50)]
        )
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert errors == [], f"Erreurs thread-safety: {errors}"


# ── Utilisation réelle (comme satellite.py) ───────────────────────────────────

class TestCacheStoreUsageReelle:
    """Simule l'usage dans satellite.py (météo + NDVI)."""

    def test_workflow_meteo(self, tmp_cache_db):
        weather_data = {
            "dakar": {"temperature": 29.0, "humidity": 68.0},
            "thies": {"temperature": 27.5, "humidity": 72.0},
        }
        tmp_cache_db.set("weather", weather_data, source="open-meteo", version="2.2.0", ttl=1800)
        result = tmp_cache_db.get("weather", ttl=1800)
        assert result == weather_data

    def test_workflow_ndvi(self, tmp_cache_db):
        ndvi_data = {"dakar": 0.12, "ziguinchor": 0.65}
        tmp_cache_db.set("ndvi", ndvi_data, source="nasa-modis", version="2.2.0", ttl=86400)
        assert tmp_cache_db.get("ndvi", ttl=86400) == ndvi_data

    def test_cache_miss_retourne_none(self, tmp_cache_db):
        """Si le cache est vide, le pipeline doit aller chercher les données fraîches."""
        tmp_cache_db.clear()
        assert tmp_cache_db.get("weather", ttl=1800) is None
        assert tmp_cache_db.get("ndvi", ttl=86400) is None

    def test_force_reload_vide_le_cache(self, tmp_cache_db):
        tmp_cache_db.set("weather", {"t": 28}, ttl=60)
        tmp_cache_db.set("ndvi", {"v": 0.3}, ttl=60)
        tmp_cache_db.clear()  # simuler force=True dans start_loading
        assert tmp_cache_db.get("weather", ttl=60) is None
        assert tmp_cache_db.get("ndvi", ttl=60) is None
