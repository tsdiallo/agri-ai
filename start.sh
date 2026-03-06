#!/bin/bash
# ══════════════════════════════════════════════════════
#  AgriAI - Script de démarrage complet
#  Usage: ./start.sh [option]
#  Options:
#    (vide)     → Lance backend + ollama via Docker
#    --mobile   → Lance backend + ollama + app Flutter
#    --stop     → Arrête tout
#    --logs     → Affiche les logs en temps réel
#    --reset    → Supprime les containers et repart de zéro
# ══════════════════════════════════════════════════════

set -e

# ─── Couleurs ───────────────────────────────────────
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
BOLD='\033[1m'
NC='\033[0m'

# ─── Bannière ───────────────────────────────────────
echo ""
echo -e "${GREEN}${BOLD}"
echo "  █████╗  ██████╗ ██████╗ ██╗      █████╗ ██╗"
echo " ██╔══██╗██╔════╝ ██╔══██╗██║     ██╔══██╗██║"
echo " ███████║██║  ███╗██████╔╝██║     ███████║██║"
echo " ██╔══██║██║   ██║██╔══██╗██║     ██╔══██║██║"
echo " ██║  ██║╚██████╔╝██║  ██║███████╗██║  ██║██║"
echo " ╚═╝  ╚═╝ ╚═════╝ ╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝╚═╝"
echo -e "${NC}"
echo -e "${BLUE}  Assistant Agricole pour l'Afrique de l'Ouest${NC}"
echo ""

# ─── Vérification des dépendances ───────────────────
check_dependencies() {
    echo -e "${YELLOW}Vérification des dépendances...${NC}"

    if ! command -v docker &> /dev/null; then
        echo -e "${RED}[ERREUR] Docker n'est pas installé.${NC}"
        echo "  → Installe Docker : https://docs.docker.com/get-docker/"
        exit 1
    fi

    if ! docker info &> /dev/null; then
        echo -e "${RED}[ERREUR] Docker n'est pas lancé.${NC}"
        echo "  → Lance Docker Desktop puis réessaie."
        exit 1
    fi

    if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null 2>&1; then
        echo -e "${RED}[ERREUR] docker-compose n'est pas installé.${NC}"
        exit 1
    fi

    echo -e "${GREEN}  Docker OK${NC}"
}

# ─── Commande docker-compose compatible v1 et v2 ────
dc() {
    if docker compose version &> /dev/null 2>&1; then
        docker compose "$@"
    else
        docker-compose "$@"
    fi
}

# ─── Démarrage des services Docker ──────────────────
start_docker_services() {
    echo ""
    echo -e "${YELLOW}Démarrage du backend et d'Ollama...${NC}"

    dc up -d --build

    echo ""
    echo -e "${YELLOW}En attente que le backend soit prêt...${NC}"

    # Attendre que l'API réponde (max 120 secondes)
    TIMEOUT=120
    ELAPSED=0
    while ! curl -sf http://localhost:8000/health > /dev/null 2>&1; do
        if [ $ELAPSED -ge $TIMEOUT ]; then
            echo -e "${RED}[ERREUR] Le backend n'a pas démarré après ${TIMEOUT}s.${NC}"
            echo "  → Vérifie les logs : ./start.sh --logs"
            exit 1
        fi
        printf "."
        sleep 3
        ELAPSED=$((ELAPSED + 3))
    done

    echo ""
    echo -e "${GREEN}  Backend prêt sur http://localhost:8000${NC}"
    echo -e "${GREEN}  Ollama prêt sur http://localhost:11434${NC}"
    echo -e "${GREEN}  Docs API : http://localhost:8000/docs${NC}"
    echo -e "${GREEN}  Frontend  : http://localhost:3000${NC}"
}

# ─── Lancement de l'app Flutter ─────────────────────
start_flutter() {
    if ! command -v flutter &> /dev/null; then
        echo ""
        echo -e "${YELLOW}[INFO] Flutter n'est pas installé, app mobile ignorée.${NC}"
        echo "  → Pour installer Flutter : https://flutter.dev/docs/get-started/install"
        return
    fi

    echo ""
    echo -e "${YELLOW}Démarrage de l'app Flutter...${NC}"

    cd mobile

    # Récupérer les dépendances si besoin
    if [ ! -d ".dart_tool" ]; then
        flutter pub get
    fi

    # Lancer Flutter (choisit automatiquement l'émulateur/device disponible)
    flutter run &
    FLUTTER_PID=$!
    cd ..

    echo -e "${GREEN}  App Flutter lancée (PID: $FLUTTER_PID)${NC}"
}

# ─── Affichage du récapitulatif ──────────────────────
print_summary() {
    echo ""
    echo -e "${BOLD}══════════════════════════════════════${NC}"
    echo -e "${GREEN}${BOLD}  AgriAI est lancé !${NC}"
    echo -e "${BOLD}══════════════════════════════════════${NC}"
    echo ""
    echo -e "  Frontend     →  ${BLUE}http://localhost:3000${NC}  ← ouvre ça dans ton navigateur"
    echo -e "  API Backend  →  ${BLUE}http://localhost:8000${NC}"
    echo -e "  Docs Swagger →  ${BLUE}http://localhost:8000/docs${NC}"
    echo -e "  Ollama LLM   →  ${BLUE}http://localhost:11434${NC}"
    echo ""
    echo -e "  Commandes utiles :"
    echo -e "  ${YELLOW}./start.sh --logs${NC}   → Voir les logs"
    echo -e "  ${YELLOW}./start.sh --stop${NC}   → Tout arrêter"
    echo -e "  ${YELLOW}./start.sh --reset${NC}  → Repartir de zéro"
    echo ""
}

# ─── OPTIONS ────────────────────────────────────────
case "${1}" in

    --stop)
        echo -e "${YELLOW}Arrêt de tous les services...${NC}"
        dc down
        echo -e "${GREEN}Services arrêtés.${NC}"
        ;;

    --logs)
        dc logs -f
        ;;

    --reset)
        echo -e "${RED}Suppression de tous les containers et volumes...${NC}"
        read -p "Es-tu sûr ? (y/N) " confirm
        if [[ "$confirm" == "y" || "$confirm" == "Y" ]]; then
            dc down -v --remove-orphans
            docker system prune -f
            echo -e "${GREEN}Reset effectué. Lance ./start.sh pour redémarrer.${NC}"
        else
            echo "Annulé."
        fi
        ;;

    --mobile)
        check_dependencies
        start_docker_services
        start_flutter
        print_summary
        echo -e "  App Mobile   →  ${BLUE}Lancée sur émulateur/device${NC}"
        echo ""
        ;;

    "")
        check_dependencies
        start_docker_services
        print_summary
        ;;

    *)
        echo -e "${RED}Option inconnue : $1${NC}"
        echo ""
        echo "Usage : ./start.sh [option]"
        echo "  (vide)     → Lance backend + ollama"
        echo "  --mobile   → Lance backend + ollama + Flutter"
        echo "  --stop     → Arrête tout"
        echo "  --logs     → Affiche les logs"
        echo "  --reset    → Repart de zéro"
        exit 1
        ;;
esac
