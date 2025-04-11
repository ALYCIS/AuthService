# Makefile pour le déploiement et la gestion du service d'authentification

# Variables
IMAGE_NAME := alycisse/auth-service
TAG := latest
STACK_NAME := auth-stack
SERVICE_NAME := auth-service
SERVICE_NAME_REDIS := redis-service
TRAEFIK_STACK := traefik
JWT_SECRET_STACK := auth_jwt_private_key

# Couleurs pour les messages
GREEN := \033[0;32m
YELLOW := \033[1;33m
RED := \033[0;31m
NC := \033[0m # No Color

.PHONY: help build push deploy clean clean-volume logs-auth logs-redis run-local stop-local test-local

# Aide
help:
	@echo "$(YELLOW)Makefile pour le déploiement et la gestion du service d'authentification$(NC)"
	@echo ""
	@echo "$(GREEN)Commandes disponibles:$(NC)"
	@echo "  make build     - Construit l'image Docker"
	@echo "  make push      - Pousse l'image vers Docker Hub"
	@echo "  make deploy    - Déploie le stack sur Docker Swarm"
	@echo "  make clean     - Supprime le stack et nettoie les ressources"
	@echo "  make clean-volume - Nettoie uniquement le volume shared-excel-files"
	@echo "  make logs-auth  - Affiche les logs du service d'authentification"
	@echo "  make logs-redis - Affiche les logs du service Redis"
	@echo "  make run-local - Exécute le conteneur en local pour les tests"
	@echo "  make stop-local - Arrête le conteneur local"
	@echo "  make test-local - Exécute les tests sur le conteneur local"
	@echo "  make help      - Affiche cette aide"
	@echo ""

# Construction de l'image Docker
build:
	@echo "$(YELLOW)Construction de l'image Docker $(IMAGE_NAME):$(TAG)...$(NC)"
	docker secret create $(JWT_SECRET_STACK) ./secrets/private_key.pem
	@DOCKER_BUILDKIT=1 docker build --secret id=$(JWT_SECRET_STACK),src=./secrets/private_key.pem -t $(IMAGE_NAME):$(TAG) .
	@echo "$(GREEN)Image Docker construite avec succès!$(NC)"

# Pousser l'image vers Docker Hub
push: build
	@echo "$(YELLOW)Connexion à Docker Hub...$(NC)"
	@docker login
	@echo "$(YELLOW)Envoi de l'image vers Docker Hub...$(NC)"
	@docker push $(IMAGE_NAME):$(TAG)
	@echo "$(GREEN)Image envoyée avec succès vers Docker Hub!$(NC)"

# Nettoyer uniquement le volume shared-excel-files
clean-volume:
	@echo "$(YELLOW)Nettoyage du volume shared-excel-files...$(NC)"
	@docker run --rm -v shared-excel-files:/data alpine:latest sh -c "rm -rf /data/*" || true
	@echo "$(GREEN)Volume shared-excel-files nettoyé avec succès!$(NC)"

# Déployer le stack
deploy: clean-volume clean build
	@echo "$(YELLOW)Vérification de l'initialisation de Docker Swarm...$(NC)"
	@docker node ls > /dev/null 2>&1 || (echo "$(YELLOW)Docker Swarm n'est pas initialisé. Initialisation...$(NC)" && docker swarm init)
	@echo "$(YELLOW)Vérification du réseau traefik-public...$(NC)"
	@docker network ls | grep traefik-public > /dev/null || (echo "$(YELLOW)Création du réseau traefik-public...$(NC)" )
	@docker stack deploy -c traefik/traefik-network.yml $(TRAEFIK_STACK)
	@echo "$(YELLOW)Vérification du volume partagé shared-excel-files...$(NC)"
	@docker volume ls | grep shared-excel-files > /dev/null || (echo "$(YELLOW)Création du volume partagé shared-excel-files...$(NC)" && docker volume create shared-excel-files)
	@echo "$(YELLOW)Déploiement du stack $(STACK_NAME)...$(NC)"
	@docker stack deploy -c traefik/docker-compose.yml $(STACK_NAME)
	@echo "$(GREEN)Stack déployé avec succès!$(NC)"
	@echo "$(YELLOW)État du déploiement:$(NC)"
	@docker stack services $(STACK_NAME)
	@echo "Application CRA déployée avec succès sur https://auth.appsolutions224.com/docs#/"

# Nettoyer les ressources
clean:
	@echo "$(YELLOW)Suppression du stack $(STACK_NAME)...$(NC)"
	@docker stack rm $(STACK_NAME) || true
	@echo "$(YELLOW)Suppression du stack $(TRAEFIK_STACK)...$(NC)"
	@docker stack rm $(TRAEFIK_STACK) || true
	@echo "$(YELLOW)Suppression du secret $(JWT_SECRET_STACK)...$(NC)"
	@docker secret rm $(JWT_SECRET_STACK) || true
	@echo "$(YELLOW)Attente de la suppression complète des services...$(NC)"
	@sleep 10
	@echo "$(YELLOW)Nettoyage du volume shared-excel-files...$(NC)"
	@docker run --rm -v shared-excel-files:/data alpine:latest sh -c "rm -rf /data/*" || true
	@echo "$(YELLOW)Suppression des volumes non utilisés...$(NC)"
	@docker volume prune -f
	@echo "$(YELLOW)Suppression des images non utilisées...$(NC)"
	@docker image prune -f
	@docker image rm -f $(IMAGE_NAME):$(TAG)
	@echo "$(GREEN)Nettoyage terminé avec succès!$(NC)"

# Afficher les logs
logs-auth:
	@echo "$(YELLOW)Affichage des logs du service $(SERVICE_NAME)...$(NC)"
	@docker service logs $(STACK_NAME)_$(SERVICE_NAME) -f

logs-redis:
	@echo "$(YELLOW)Affichage des logs du service $(SERVICE_NAME)...$(NC)"
	@docker service logs $(STACK_NAME)_$(SERVICE_NAME_REDIS) -f

# Exécuter le conteneur en local pour les tests
run-local: build
	@echo "$(YELLOW)Création du volume shared-excel-files s'il n'existe pas...$(NC)"
	@docker volume ls | grep shared-excel-files > /dev/null || docker volume create shared-excel-files
	@echo "$(YELLOW)Exécution du conteneur en local...$(NC)"
	@docker run -d --name auth-service-local \
		-p 8002:8000 \
		-v shared-excel-files:/data/excel_files \
		-v auth-logs:/var/log/auth \
		-e DEBUG=0 \
		-e LOG_DIRECTORY=/var/log/auth \
		-e LOG_LEVEL=INFO \
		-e WORKERS=1 \
		-e PORT=8000 \
		-e EXCEL_FILES_DIR=/data/excel_files \
		$(IMAGE_NAME):$(TAG)
	@echo "$(GREEN)Conteneur démarré avec succès sur http://localhost:8002$(NC)"
	@echo "$(YELLOW)Pour voir les logs: docker logs -f auth-service-local$(NC)"

# Arrêter le conteneur local
stop-local:
	@echo "$(YELLOW)Arrêt du conteneur local...$(NC)"
	@docker stop auth-service-local || true
	@docker rm auth-service-local || true
	@echo "$(GREEN)Conteneur arrêté et supprimé avec succès!$(NC)"

# Tester le conteneur local
test-local:
	@echo "$(YELLOW)Test du conteneur en local...$(NC)"
	@docker ps | grep auth-service-local > /dev/null || make run-local
	@echo "$(YELLOW)Attente du démarrage du service (5 secondes)...$(NC)"
	@sleep 5
	@echo "$(YELLOW)Test de l'API...$(NC)"
	@curl -s http://localhost:8002/docs > /dev/null && echo "$(GREEN)API Swagger accessible!$(NC)" || echo "$(RED)Erreur: API Swagger non accessible$(NC)"
	@curl -s http://localhost:8002/health > /dev/null && echo "$(GREEN)API Health check OK!$(NC)" || echo "$(RED)Erreur: Health check non accessible$(NC)"
	@echo "$(YELLOW)Pour arrêter le conteneur: make stop-local$(NC)"

# Par défaut, afficher l'aide
default: help
