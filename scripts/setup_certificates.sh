#!/bin/bash
# Script pour faciliter la génération des certificats

# Couleurs pour les messages
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Rendre le script Python exécutable
chmod +x generate_certificates.py

echo -e "${YELLOW}Configuration des certificats pour l'écosystème AuthService${NC}"

# Demander le type de déploiement
echo -e "${YELLOW}Quel type de déploiement souhaitez-vous configurer?${NC}"
echo "1) Développement (certificats auto-signés)"
echo "2) Production (certificats pour un déploiement réel)"
read -p "Votre choix (1/2): " deployment_type

# Demander les noms de domaine
if [ "$deployment_type" = "2" ]; then
    read -p "Nom de domaine pour Vault (défaut: vault.appsolutions224.com): " vault_domain
    vault_domain=${vault_domain:-vault.appsolutions224.com}
    
    read -p "Nom de domaine pour Redis (défaut: redis.appsolutions224.com): " redis_domain
    redis_domain=${redis_domain:-redis.appsolutions224.com}
    
    read -p "Nom de domaine pour le service d'authentification (défaut: auth.appsolutions224.com): " auth_domain
    auth_domain=${auth_domain:-auth.appsolutions224.com}
else
    vault_domain="vault.local"
    redis_domain="redis.local"
    auth_domain="auth.local"
fi

# Demander la taille des clés
read -p "Taille des clés en bits (défaut: 4096): " key_size
key_size=${key_size:-4096}

# Demander le répertoire de destination
read -p "Répertoire de destination (défaut: ../certificates): " destination
destination=${destination:-../certificates}

# Créer les certificats
echo -e "${YELLOW}Génération des certificats...${NC}"

# Construire la commande
cmd="./generate_certificates.py --all --verbose"
cmd+=" --destination $destination"
cmd+=" --key-size $key_size"
cmd+=" --vault-domain $vault_domain"
cmd+=" --redis-domain $redis_domain"
cmd+=" --auth-domain $auth_domain"

# Ajouter l'option pour créer des secrets Docker en production
if [ "$deployment_type" = "2" ]; then
    # Vérifier si Docker Swarm est initialisé
    if docker node ls &>/dev/null; then
        cmd+=" --docker-secrets"
    else
        echo -e "${YELLOW}Docker Swarm n'est pas initialisé. Les secrets Docker ne seront pas créés.${NC}"
        echo -e "${YELLOW}Vous pouvez initialiser Docker Swarm avec la commande:${NC}"
        echo -e "  docker swarm init"
    fi
fi

# Exécuter la commande
echo -e "${YELLOW}Exécution de la commande:${NC} $cmd"
$cmd

# Vérifier si la commande a réussi
if [ $? -eq 0 ]; then
    echo -e "${GREEN}Génération des certificats terminée avec succès!${NC}"
    
    # Afficher les instructions pour configurer Vault
    echo -e "${YELLOW}Instructions pour configurer Vault:${NC}"
    echo -e "1) Copiez les certificats dans le répertoire de configuration de Vault:"
    echo -e "   cp $destination/vault/tls.* /chemin/vers/vault-config/tls/"
    
    echo -e "\n2) Mettez à jour le fichier de configuration de Vault (vault.hcl):"
    echo -e "   listener \"tcp\" {"
    echo -e "     address         = \"0.0.0.0:7200\""
    echo -e "     cluster_address = \"0.0.0.0:7201\""
    echo -e "     tls_disable     = 0"
    echo -e "     tls_cert_file   = \"/vault/config/tls/tls.crt\""
    echo -e "     tls_key_file    = \"/vault/config/tls/tls.key\""
    echo -e "   }"
    
    # Afficher les instructions pour configurer Redis
    echo -e "\n${YELLOW}Instructions pour configurer Redis:${NC}"
    echo -e "1) Copiez les certificats dans le répertoire de configuration de Redis:"
    echo -e "   cp $destination/redis/redis-server.* /chemin/vers/redis/tls/"
    echo -e "   cp $destination/redis/redis-ca.crt /chemin/vers/redis/tls/"
    
    echo -e "\n2) Mettez à jour la configuration de Redis pour utiliser TLS:"
    echo -e "   tls-port 6380"
    echo -e "   tls-cert-file /path/to/redis/tls/redis-server.crt"
    echo -e "   tls-key-file /path/to/redis/tls/redis-server.key"
    echo -e "   tls-ca-cert-file /path/to/redis/tls/redis-ca.crt"
    echo -e "   tls-auth-clients yes"
    
    # Afficher les instructions pour configurer le service d'authentification
    echo -e "\n${YELLOW}Instructions pour configurer le service d'authentification:${NC}"
    echo -e "1) Les clés JWT ont été générées dans $destination/jwt/"
    echo -e "   et des liens symboliques ont été créés dans le répertoire secrets/"
    
    echo -e "\n2) Pour utiliser les certificats dans votre application, mettez à jour les variables d'environnement:"
    echo -e "   VAULT_CACERT=/chemin/vers/$destination/vault/vault-ca.crt"
    echo -e "   REDIS_TLS_CERT=/chemin/vers/$destination/redis/redis-client.crt"
    echo -e "   REDIS_TLS_KEY=/chemin/vers/$destination/redis/redis-client.key"
    echo -e "   REDIS_TLS_CACERT=/chemin/vers/$destination/redis/redis-ca.crt"
    
    if [ "$deployment_type" = "2" ]; then
        echo -e "\n${YELLOW}Pour les déploiements Docker Swarm:${NC}"
        echo -e "Les secrets Docker suivants ont été créés (si Docker Swarm est initialisé):"
        echo -e "  - vault_ca, vault_cert, vault_key"
        echo -e "  - redis_ca, redis_cert, redis_key"
        echo -e "  - auth_ca, auth_cert, auth_key"
        echo -e "  - auth_jwt_private_key, auth_jwt_public_key"
        
        echo -e "\nVous pouvez les utiliser dans vos services Docker comme ceci:"
        echo -e "services:"
        echo -e "  auth-service:"
        echo -e "    secrets:"
        echo -e "      - source: auth_jwt_private_key"
        echo -e "        target: /run/secrets/private_key.pem"
        echo -e "      - source: vault_ca"
        echo -e "        target: /run/secrets/vault_ca.crt"
    fi
else
    echo -e "${RED}Erreur lors de la génération des certificats.${NC}"
fi
