# Makefile pour le déploiement et la gestion du service d'authentification

# Variables
IMAGE_NAME := alycisse/auth-service
TAG := latest
STACK_NAME := auth-stack
SERVICE_NAME := auth-service
SERVICE_NAME_REDIS := redis-service
TRAEFIK_STACK := traefik
JWT_SECRET_STACK := auth_jwt_private_key
CERT_DIR := ./certificates

# Variables pour les secrets Vault
VAULT_CA_SECRET := vault_ca_crt
VAULT_SERVER_CRT_SECRET := vault_server_crt
VAULT_SERVER_KEY_SECRET := vault_server_key
VAULT_INTERNAL_CRT_SECRET := vault_internal_crt
VAULT_INTERNAL_KEY_SECRET := vault_internal_key

# Couleurs pour les messages
GREEN := \033[0;32m
YELLOW := \033[1;33m
RED := \033[0;31m
NC := \033[0m # No Color

.PHONY: help build push deploy clean clean-volume logs-auth logs-redis run-local stop-local test-local certs certs-clean certs-info certs-vault certs-redis build-secure-images build-vault-secure build-redis-secure deploy-vault-secure deploy-redis-secure copy-certs-secure deploy-secure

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
	@echo "  make certs     - Génère tous les certificats (Vault et Redis)"
	@echo "  make certs-vault - Génère uniquement les certificats Vault"
	@echo "  make certs-redis - Génère uniquement les certificats Redis"
	@echo "  make certs-clean - Supprime tous les certificats générés"
	@echo "  make certs-info - Affiche les informations sur les certificats"
	@echo "  make build-secure-images - Construit les images sécurisées de Vault et Redis"
	@echo "  make deploy-vault-secure - Déploie Vault sécurisé"
	@echo "  make deploy-redis-secure - Déploie Redis sécurisé"
	@echo "  make copy-certs-secure - Copie les certificats pour les conteneurs sécurisés"
	@echo "  make deploy-secure - Déploie le stack sécurisé"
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

# Configuration des réseaux
setup-networks:
	@echo "$(YELLOW)Configuration des réseaux...$(NC)"
	@echo "$(YELLOW)Vérification de l'initialisation de Docker Swarm...$(NC)"
	@docker node ls > /dev/null 2>&1 || (echo "$(YELLOW)Docker Swarm n'est pas initialisé. Initialisation...$(NC)" && docker swarm init)

	@echo "$(YELLOW)Vérification du réseau traefik-public...$(NC)"
	@docker network ls | grep traefik-public > /dev/null || (echo "$(YELLOW)Création du réseau traefik-public...$(NC)" && docker network create --driver=overlay --attachable traefik-public)

	@echo "$(YELLOW)Vérification du réseau redis-network...$(NC)"
	@docker network ls | grep redis-network > /dev/null || (echo "$(YELLOW)Création du réseau redis-network...$(NC)" && docker network create --driver=overlay --attachable --internal --opt encrypted=true --subnet=10.10.20.0/24 redis-network)

	@echo "$(YELLOW)Vérification du réseau vault-internal...$(NC)"
	@docker network ls | grep vault-internal > /dev/null || (echo "$(YELLOW)Création du réseau vault-internal...$(NC)" && docker network create --driver=overlay --attachable --internal --opt encrypted=true --subnet=10.10.30.0/24 vault-internal)

	@echo "$(GREEN)Réseaux configurés avec succès!$(NC)"

# Génération des certificats mTLS pour les communications internes
setup-mtls-certs:
	@echo "$(YELLOW)Génération des certificats mTLS pour les communications internes...$(NC)"
	@python3 scripts/setup_mtls.py
	@echo "$(GREEN)Certificats mTLS générés avec succès!$(NC)"

# Vérification du volume partagé
setup-volumes:
	@echo "$(YELLOW)Vérification du volume partagé shared-excel-files...$(NC)"
	@docker volume ls | grep shared-excel-files > /dev/null || (echo "$(YELLOW)Création du volume partagé shared-excel-files...$(NC)" && docker volume create shared-excel-files)
	@echo "$(GREEN)Volumes configurés avec succès!$(NC)"

# Déploiement de Traefik
deploy-traefik: setup-networks
	@echo "$(YELLOW)Déploiement de Traefik...$(NC)"
	@docker stack deploy -c traefik/traefik-network.yml $(TRAEFIK_STACK)
	@echo "$(GREEN)Traefik déployé avec succès!$(NC)"
	@docker stack services $(TRAEFIK_STACK)

# Déploiement de Redis
deploy-redis: setup-networks copy-certs-redis
	@echo "$(YELLOW)Déploiement de Redis...$(NC)"
	@cd traefik/redis && docker stack deploy -c deploy.yml redis
	@echo "$(GREEN)Redis déployé avec succès!$(NC)"
	@docker stack services redis

# Initialisation des volumes avec les bonnes permissions
init-vault-volumes:
	@echo "$(YELLOW)Initialisation des volumes Vault avec les bonnes permissions...$(NC)"
	@docker volume rm vault-config vault-file 2>/dev/null || true
	@docker volume create vault-config
	@docker volume create vault-file
	@docker run --rm -v vault-config:/vault/config alpine sh -c "mkdir -p /vault/config/tls && chmod -R 777 /vault/config"
	@docker run --rm -v vault-file:/vault/file alpine sh -c "chmod -R 777 /vault/file"
	@echo "$(GREEN)Volumes Vault initialisés avec succès!$(NC)"

# Création des secrets Docker pour Vault
create-vault-secrets: certs-vault
	@echo "$(YELLOW)Création des secrets Docker pour Vault...$(NC)"
	@docker secret rm $(VAULT_CA_SECRET) 2>/dev/null || true
	@docker secret rm $(VAULT_SERVER_CRT_SECRET) 2>/dev/null || true
	@docker secret rm $(VAULT_SERVER_KEY_SECRET) 2>/dev/null || true
	@docker secret rm $(VAULT_INTERNAL_CRT_SECRET) 2>/dev/null || true
	@docker secret rm $(VAULT_INTERNAL_KEY_SECRET) 2>/dev/null || true
	@cat $(CERT_DIR)/vault/vault-ca.crt | docker secret create $(VAULT_CA_SECRET) -
	@cat $(CERT_DIR)/vault/vault-server.crt | docker secret create $(VAULT_SERVER_CRT_SECRET) -
	@cat $(CERT_DIR)/vault/vault-server.key | docker secret create $(VAULT_SERVER_KEY_SECRET) -
	@cat $(CERT_DIR)/vault/vault-internal.crt | docker secret create $(VAULT_INTERNAL_CRT_SECRET) -
	@cat $(CERT_DIR)/vault/vault-internal.key | docker secret create $(VAULT_INTERNAL_KEY_SECRET) -
	@echo "$(GREEN)Secrets Docker pour Vault créés avec succès!$(NC)"

# Déploiement de Vault (manuel)
deploy-vault: setup-networks certs-vault create-vault-secrets build-vault
	@echo "$(YELLOW)Déploiement de Vault...$(NC)"
	@cd traefik/vault && docker stack deploy -c deploy.yml vault
	@echo "$(GREEN)Vault déployé avec succès!$(NC)"
	@docker stack services vault

# Déploiement du service d'authentification
deploy-auth: setup-networks setup-volumes
	@echo "$(YELLOW)Déploiement du service d'authentification...$(NC)"
	@docker stack deploy -c traefik/docker-compose.yml $(STACK_NAME)
	@echo "$(GREEN)Service d'authentification déployé avec succès!$(NC)"
	@docker stack services $(STACK_NAME)

# Déploiement standard (auth + redis + traefik)
deploy: clean-volume clean build setup-networks setup-volumes deploy-traefik deploy-redis deploy-auth
	@echo "$(GREEN)Déploiement complet terminé avec succès!$(NC)"
	@echo "$(YELLOW)État du déploiement:$(NC)"
	@docker stack services $(TRAEFIK_STACK)
	@docker stack services redis
	@docker stack services $(STACK_NAME)
	@echo "Application déployée avec succès sur https://auth.appsolutions224.com/docs#/"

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

# Générer tous les certificats
certs:
	@echo "$(YELLOW)Génération de tous les certificats (Vault et Redis)...$(NC)"
	@mkdir -p $(CERT_DIR)
	@chmod +x ./scripts/deploy_certificates.sh
	@cd scripts && ./deploy_certificates.sh
	@echo "$(GREEN)Tous les certificats ont été générés avec succès!$(NC)"
	@echo "$(YELLOW)Pour plus d'informations, exécutez: make certs-info$(NC)"

# Générer uniquement les certificats Vault
certs-vault:
	@echo "$(YELLOW)Génération des certificats Vault...$(NC)"
	@mkdir -p $(CERT_DIR)/vault
	@chmod +x ./scripts/generate_certificates.py
	@cd scripts && ./generate_certificates.py --type ca --name vault-ca --service-name "Vault CA" --destination ../$(CERT_DIR)/vault
	# Certificat serveur pour le réseau public (port 7200)
	@cd scripts && ./generate_certificates.py --type server --name vault-server --ca-key ../$(CERT_DIR)/vault/vault-ca.key --ca-crt ../$(CERT_DIR)/vault/vault-ca.crt --service-name "Vault Server" --domains vault.appsolutions224.com vault localhost --ips 127.0.0.1 --destination ../$(CERT_DIR)/vault
	# Certificat serveur pour le réseau interne (port 7201)
	@cd scripts && ./generate_certificates.py --type server --name vault-internal --ca-key ../$(CERT_DIR)/vault/vault-ca.key --ca-crt ../$(CERT_DIR)/vault/vault-ca.crt --service-name "Vault Internal" --domains vault.internal vault localhost --ips 127.0.0.1 10.10.20.1 10.10.20.2 10.10.20.3 --destination ../$(CERT_DIR)/vault
	# Certificat client pour l'authentification sur le réseau interne
	@cd scripts && ./generate_certificates.py --type client --name vault-client --ca-key ../$(CERT_DIR)/vault/vault-ca.key --ca-crt ../$(CERT_DIR)/vault/vault-ca.crt --service-name "Vault Client" --destination ../$(CERT_DIR)/vault
	@mkdir -p ./traefik/vault/vault-config/tls
	@cp $(CERT_DIR)/vault/vault-server.crt ./traefik/vault/vault-config/tls/tls.crt
	@cp $(CERT_DIR)/vault/vault-server.key ./traefik/vault/vault-config/tls/tls.key
	@cp $(CERT_DIR)/vault/vault-ca.crt ./traefik/vault/vault-config/tls/ca.crt
	@echo "$(GREEN)Certificats Vault générés avec succès!$(NC)"

# Générer uniquement les certificats Redis
certs-redis:
	@echo "$(YELLOW)Génération des certificats Redis...$(NC)"
	@mkdir -p $(CERT_DIR)/redis
	@chmod +x ./scripts/generate_certificates.py
	@cd scripts && ./generate_certificates.py --type ca --name redis-ca --service-name "Redis CA" --destination ../$(CERT_DIR)/redis
	# Certificat serveur pour le réseau interne sécurisé
	@cd scripts && ./generate_certificates.py --type server --name redis-server --ca-key ../$(CERT_DIR)/redis/redis-ca.key --ca-crt ../$(CERT_DIR)/redis/redis-ca.crt --service-name "Redis Server" --domains redis-service.internal redis-service redis localhost --ips 127.0.0.1 10.10.30.0/24 --destination ../$(CERT_DIR)/redis
	# Certificats clients pour les différents services
	@cd scripts && ./generate_certificates.py --type client --name auth-redis-client --ca-key ../$(CERT_DIR)/redis/redis-ca.key --ca-crt ../$(CERT_DIR)/redis/redis-ca.crt --service-name "Auth Redis Client" --destination ../$(CERT_DIR)/redis
	@cd scripts && ./generate_certificates.py --type client --name cra-redis-client --ca-key ../$(CERT_DIR)/redis/redis-ca.key --ca-crt ../$(CERT_DIR)/redis/redis-ca.crt --service-name "CRA Redis Client" --destination ../$(CERT_DIR)/redis
	@cd scripts && ./generate_certificates.py --type client --name fc25-redis-client --ca-key ../$(CERT_DIR)/redis/redis-ca.key --ca-crt ../$(CERT_DIR)/redis/redis-ca.crt --service-name "FC25 Redis Client" --destination ../$(CERT_DIR)/redis
	# Copie des certificats dans le répertoire de configuration Redis
	@mkdir -p ./traefik/redis/redis-config/tls
	@cp $(CERT_DIR)/redis/redis-server.crt ./traefik/redis/redis-config/tls/redis.crt
	@cp $(CERT_DIR)/redis/redis-server.key ./traefik/redis/redis-config/tls/redis.key
	@cp $(CERT_DIR)/redis/redis-ca.crt ./traefik/redis/redis-config/tls/ca.crt
	@echo "$(GREEN)Certificats Redis générés avec succès!$(NC)"

# Nettoyer les certificats
certs-clean:
	@echo "$(YELLOW)Suppression des certificats...$(NC)"
	@rm -rf $(CERT_DIR)
	@rm -rf ./scripts/certificates
	@rm -rf ./scripts/vault_secrets
	@rm -rf ./traefik/vault/vault-config/tls/*.crt ./traefik/vault/vault-config/tls/*.key
	@echo "$(GREEN)Certificats supprimés avec succès!$(NC)"

# Afficher les informations sur les certificats
certs-info:
	@echo "$(YELLOW)Informations sur les certificats:$(NC)"
	@echo ""
	@if [ -d "$(CERT_DIR)/vault" ]; then \
		echo "$(GREEN)Certificats Vault:$(NC)"; \
		echo "  CA: $(CERT_DIR)/vault/vault-ca.crt"; \
		echo "  Serveur: $(CERT_DIR)/vault/vault-server.crt"; \
		echo "  Client: $(CERT_DIR)/vault/vault-client.crt"; \
		echo "  Montés dans: ./traefik/vault/vault-config/tls/"; \
		echo ""; \
	else \
		echo "$(RED)Aucun certificat Vault trouvé. Exécutez 'make certs-vault' pour les générer.$(NC)"; \
		echo ""; \
	fi
	@if [ -d "$(CERT_DIR)/redis" ]; then \
		echo "$(GREEN)Certificats Redis:$(NC)"; \
		echo "  CA: $(CERT_DIR)/redis/redis-ca.crt"; \
		echo "  Serveur: $(CERT_DIR)/redis/redis-server.crt"; \
		echo "  Clients:"; \
		ls -1 $(CERT_DIR)/redis/*-redis-client.crt 2>/dev/null | sed 's/.*\/\(.*\)\.crt/    - \1/g' || echo "    Aucun certificat client trouvé"; \
		echo ""; \
	else \
		echo "$(RED)Aucun certificat Redis trouvé. Exécutez 'make certs-redis' pour les générer.$(NC)"; \
		echo ""; \
	fi
	@echo "$(YELLOW)Pour créer des secrets Docker pour Vault:$(NC)"
	@echo "  docker secret create vault_ca $(CERT_DIR)/vault/vault-ca.crt"
	@echo "  docker secret create vault_server_cert $(CERT_DIR)/vault/vault-server.crt"
	@echo "  docker secret create vault_server_key $(CERT_DIR)/vault/vault-server.key"
	@echo "  docker secret create vault_client_cert $(CERT_DIR)/vault/vault-client.crt"
	@echo "  docker secret create vault_client_key $(CERT_DIR)/vault/vault-client.key"

# Cibles pour les images sécurisées
build-secure-images: build-vault-secure build-redis-secure

# Construction de l'image Docker pour Vault
build-vault:
	@echo "$(YELLOW)Construction de l'image Docker vault-secure:latest...$(NC)"
	@cd traefik/vault && docker build -t vault-secure:latest -f Dockerfile.vault .
	@echo "$(GREEN)Image Docker vault-secure:latest construite avec succès!$(NC)"

build-vault-secure:
	@echo "$(YELLOW)Construction de l'image Docker vault-secure:latest...$(NC)"
	@cd traefik/vault && docker build -t vault-secure:latest -f Dockerfile.vault .
	@echo "$(GREEN)Image Docker vault-secure:latest construite avec succès!$(NC)"

build-redis-secure:
	@echo "$(YELLOW)Construction de l'image Docker redis-secure:latest...$(NC)"
	@cd traefik/redis && docker build -t redis-secure:latest -f Dockerfile.redis .
	@echo "$(GREEN)Image Docker redis-secure:latest construite avec succès!$(NC)"

# Déploiement sécurisé complet (pour référence, mais non utilisé)
deploy-all-secure: clean-volume clean build-secure-images copy-certs-secure setup-networks setup-mtls-certs setup-volumes deploy-traefik deploy-redis deploy-vault deploy-auth
	@echo "$(GREEN)Déploiement sécurisé complet terminé avec succès!$(NC)"
	@echo "$(YELLOW)État du déploiement:$(NC)"
	@docker stack services $(TRAEFIK_STACK)
	@docker stack services redis
	@docker stack services vault
	@docker stack services $(STACK_NAME)
	@echo "Application déployée avec succès sur https://auth.appsolutions224.com/docs#/"

# Copie des certificats Vault
copy-certs-vault: certs-vault
	@echo "$(YELLOW)Copie des certificats pour Vault...$(NC)"
	@docker run --rm -v vault-config:/vault/config -v $(PWD)/certificates/vault:/source alpine \
		sh -c "mkdir -p /vault/config/tls && cp /source/vault-ca.crt /vault/config/tls/ca.pem && \
		cp /source/vault-server.crt /vault/config/tls/tls.crt && \
		cp /source/vault-server.key /vault/config/tls/tls.key && \
		chmod 644 /vault/config/tls/ca.pem /vault/config/tls/tls.crt && chmod 600 /vault/config/tls/tls.key && \
		chmod -R 777 /vault/config/tls"
	@echo "$(GREEN)Certificats Vault copiés avec succès!$(NC)"

# Copie des certificats Redis
copy-certs-redis: certs-redis
	@echo "$(YELLOW)Copie des certificats pour Redis...$(NC)"
	@docker run --rm -v redis-config:/target -v $(PWD)/certificates/redis:/source alpine \
		sh -c "mkdir -p /target/tls && cp /source/redis-ca.crt /target/tls/ca.crt && \
		cp /source/redis-server.crt /target/tls/redis.crt && \
		cp /source/redis-server.key /target/tls/redis.key && \
		chmod 644 /target/tls/ca.crt /target/tls/redis.crt && chmod 600 /target/tls/redis.key"
	@echo "$(GREEN)Certificats Redis copiés avec succès!$(NC)"

# Copie de tous les certificats sécurisés
copy-certs-secure: copy-certs-vault copy-certs-redis
	@echo "$(GREEN)Tous les certificats copiés avec succès!$(NC)"

# Par défaut, afficher l'aide
default: help
