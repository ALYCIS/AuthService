#!/bin/bash

# Script pour construire et déployer l'image Docker du service d'authentification
# Note: Il est recommandé d'utiliser le Makefile à la place de ce script
# Exemple: make build && make deploy

# Variables
IMAGE_NAME="alycisse/auth-service"
TAG="latest"
STACK_NAME="auth-stack"
TRAEFIK_STACK="traefik"

# Couleurs pour les messages
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${YELLOW}Début du processus de construction et déploiement...${NC}"

# Se positionner dans le répertoire racine du projet
cd ..

# Construire l'image Docker
echo -e "${YELLOW}Construction de l'image Docker ${IMAGE_NAME}:${TAG}...${NC}"
docker build -t ${IMAGE_NAME}:${TAG} -f traefik/Dockerfile .

# Vérifier si la construction a réussi
if [ $? -eq 0 ]; then
    echo -e "${GREEN}Image Docker construite avec succès!${NC}"
else
    echo -e "${RED}Erreur lors de la construction de l'image Docker.${NC}"
    exit 1
fi

# Pousser l'image vers Docker Hub (si nécessaire)
read -p "Voulez-vous pousser l'image vers Docker Hub? (o/n): " push_image
if [ "$push_image" = "o" ] || [ "$push_image" = "O" ]; then
    echo -e "${YELLOW}Connexion à Docker Hub...${NC}"
    docker login
    
    echo -e "${YELLOW}Envoi de l'image vers Docker Hub...${NC}"
    docker push ${IMAGE_NAME}:${TAG}
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}Image envoyée avec succès vers Docker Hub!${NC}"
    else
        echo -e "${RED}Erreur lors de l'envoi de l'image vers Docker Hub.${NC}"
        exit 1
    fi
fi

# Déployer le stack
read -p "Voulez-vous déployer le stack sur Docker Swarm? (o/n): " deploy_stack
if [ "$deploy_stack" = "o" ] || [ "$deploy_stack" = "O" ]; then
    echo -e "${YELLOW}Vérification de l'initialisation de Docker Swarm...${NC}"
    docker node ls > /dev/null 2>&1
    
    if [ $? -ne 0 ]; then
        echo -e "${YELLOW}Docker Swarm n'est pas initialisé. Initialisation...${NC}"
        docker swarm init
    fi
    
    echo -e "${YELLOW}Vérification du réseau traefik-public...${NC}"
    docker network ls | grep traefik-public > /dev/null
    
    if [ $? -ne 0 ]; then
        echo -e "${YELLOW}Création du réseau traefik-public...${NC}"
        docker stack deploy -c traefik/traefik-network.yml $(TRAEFIK_STACK)
    fi
    
    echo -e "${YELLOW}Déploiement du stack ${STACK_NAME}...${NC}"
    docker stack deploy -c traefik/docker-compose.yml ${STACK_NAME}
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}Stack déployé avec succès!${NC}"
        echo -e "${YELLOW}Vérification de l'état du déploiement:${NC}"
        docker stack services ${STACK_NAME}
    else
        echo -e "${RED}Erreur lors du déploiement du stack.${NC}"
        exit 1
    fi
fi

echo -e "${GREEN}Processus terminé avec succès!${NC}"
