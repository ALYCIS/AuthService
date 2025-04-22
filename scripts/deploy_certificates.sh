#!/bin/bash
# Script pour déployer les certificats générés dans l'infrastructure

# Couleurs pour les messages
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Répertoire de destination pour les certificats
CERT_DIR="./certificates"
VAULT_TLS_DIR="../traefik/vault/vault-config/tls"
VAULT_SECRETS_DIR="./vault_secrets"

# Liste des clients Redis
# Format: "nom_client:description"
# Pour ajouter un nouveau client, ajoutez simplement une nouvelle entrée à cette liste
REDIS_CLIENTS=(
    "auth-redis-client:Auth Redis Client"
    "cra-redis-client:CRA Redis Client"
    "fc25-redis-client:FC25 Redis Client"
    # Ajoutez d'autres clients ici au besoin
)

# Vérifier si le script de génération de certificats existe
if [ ! -f "./generate_certificates.py" ]; then
    echo -e "${RED}Erreur: Le script generate_certificates.py n'existe pas dans le répertoire courant.${NC}"
    echo -e "${YELLOW}Veuillez exécuter ce script depuis le répertoire scripts/.${NC}"
    exit 1
fi

# Créer les répertoires
echo -e "${YELLOW}Création des répertoires...${NC}"
mkdir -p $CERT_DIR
mkdir -p $CERT_DIR/vault
mkdir -p $CERT_DIR/redis
mkdir -p $VAULT_TLS_DIR
mkdir -p $VAULT_SECRETS_DIR/redis

# Rendre le script de génération de certificats exécutable
chmod +x ./generate_certificates.py

# Générer la CA et les certificats pour Vault
echo -e "${YELLOW}Génération de la CA et des certificats pour Vault...${NC}"
./generate_certificates.py --type ca --name vault-ca --service-name "Vault CA" --destination $CERT_DIR/vault
./generate_certificates.py --type server --name vault-server --ca-key $CERT_DIR/vault/vault-ca.key --ca-crt $CERT_DIR/vault/vault-ca.crt --service-name "Vault Server" --domains vault.appsolutions224.com vault localhost --ips 127.0.0.1 --destination $CERT_DIR/vault
./generate_certificates.py --type client --name vault-client --ca-key $CERT_DIR/vault/vault-ca.key --ca-crt $CERT_DIR/vault/vault-ca.crt --service-name "Vault Client" --destination $CERT_DIR/vault

# Copier les certificats pour Vault
echo -e "${YELLOW}Copie des certificats pour Vault...${NC}"
cp $CERT_DIR/vault/vault-server.crt $VAULT_TLS_DIR/tls.crt
cp $CERT_DIR/vault/vault-server.key $VAULT_TLS_DIR/tls.key
cp $CERT_DIR/vault/vault-ca.crt $VAULT_TLS_DIR/ca.crt

# Générer la CA et les certificats pour Redis
echo -e "${YELLOW}Génération de la CA et des certificats pour Redis...${NC}"
./generate_certificates.py --type ca --name redis-ca --service-name "Redis CA" --destination $CERT_DIR/redis
./generate_certificates.py --type server --name redis-server --ca-key $CERT_DIR/redis/redis-ca.key --ca-crt $CERT_DIR/redis/redis-ca.crt --service-name "Redis Server" --domains redis.appsolutions224.com redis localhost --ips 127.0.0.1 --destination $CERT_DIR/redis

# Générer les certificats pour les clients Redis
echo -e "${YELLOW}Génération des certificats pour les clients Redis...${NC}"
for client in "${REDIS_CLIENTS[@]}"; do
    # Extraire le nom et la description du client
    client_name=$(echo $client | cut -d: -f1)
    client_desc=$(echo $client | cut -d: -f2)
    
    echo -e "${YELLOW}Génération du certificat pour $client_desc ($client_name)...${NC}"
    ./generate_certificates.py --type client --name $client_name --ca-key $CERT_DIR/redis/redis-ca.key --ca-crt $CERT_DIR/redis/redis-ca.crt --service-name "$client_desc" --destination $CERT_DIR/redis
    
    # Préparer les certificats pour Vault
    mkdir -p $VAULT_SECRETS_DIR/redis/$client_name
    cp $CERT_DIR/redis/$client_name.crt $VAULT_SECRETS_DIR/redis/$client_name/client.crt
    cp $CERT_DIR/redis/$client_name.key $VAULT_SECRETS_DIR/redis/$client_name/client.key
    cp $CERT_DIR/redis/redis-ca.crt $VAULT_SECRETS_DIR/redis/$client_name/ca.crt
done

# Vérifier si Docker Swarm est initialisé
if docker node ls &>/dev/null; then
    echo -e "${YELLOW}Docker Swarm est initialisé. Création des secrets Docker pour Vault...${NC}"
    
    # Créer des secrets pour Vault
    cat $CERT_DIR/vault/vault-ca.crt | docker secret create vault_ca -
    cat $CERT_DIR/vault/vault-server.crt | docker secret create vault_server_cert -
    cat $CERT_DIR/vault/vault-server.key | docker secret create vault_server_key -
    
    # Créer des secrets pour le client Vault
    cat $CERT_DIR/vault/vault-client.crt | docker secret create vault_client_cert -
    cat $CERT_DIR/vault/vault-client.key | docker secret create vault_client_key -
    
    echo -e "${GREEN}Secrets Docker pour Vault créés avec succès!${NC}"
    echo -e "${YELLOW}Vous pouvez utiliser ces secrets dans votre service Vault comme ceci:${NC}"
    echo -e "services:"
    echo -e "  vault:"
    echo -e "    secrets:"
    echo -e "      - source: vault_ca"
    echo -e "        target: /vault/config/tls/ca.crt"
    echo -e "      - source: vault_server_cert"
    echo -e "        target: /vault/config/tls/tls.crt"
    echo -e "      - source: vault_server_key"
    echo -e "        target: /vault/config/tls/tls.key"
    echo -e ""
    echo -e "${YELLOW}Pour les services qui doivent se connecter à Vault:${NC}"
    echo -e "  app-service:"
    echo -e "    secrets:"
    echo -e "      - source: vault_ca"
    echo -e "        target: /app/certs/vault-ca.crt"
    echo -e "      - source: vault_client_cert"
    echo -e "        target: /app/certs/vault-client.crt"
    echo -e "      - source: vault_client_key"
    echo -e "        target: /app/certs/vault-client.key"
else
    echo -e "${YELLOW}Docker Swarm n'est pas initialisé. Les secrets Docker ne seront pas créés.${NC}"
    echo -e "${YELLOW}Vous pouvez initialiser Docker Swarm avec la commande:${NC}"
    echo -e "  docker swarm init"
fi

echo -e "${GREEN}Certificats générés et déployés avec succès!${NC}"
echo -e "${YELLOW}Résumé:${NC}"
echo -e "1. Certificats Vault:"
echo -e "   - CA: $CERT_DIR/vault/vault-ca.crt"
echo -e "   - Serveur: $CERT_DIR/vault/vault-server.crt, $CERT_DIR/vault/vault-server.key"
echo -e "   - Client: $CERT_DIR/vault/vault-client.crt, $CERT_DIR/vault/vault-client.key"
echo -e "   - Montés dans: $VAULT_TLS_DIR/"
echo -e ""
echo -e "2. Certificats Redis:"
echo -e "   - CA: $CERT_DIR/redis/redis-ca.crt"
echo -e "   - Serveur: $CERT_DIR/redis/redis-server.crt, $CERT_DIR/redis/redis-server.key"
echo -e "   - Clients:"

# Afficher les informations pour chaque client Redis
for client in "${REDIS_CLIENTS[@]}"; do
    client_name=$(echo $client | cut -d: -f1)
    client_desc=$(echo $client | cut -d: -f2)
    echo -e "     - $client_desc: $CERT_DIR/redis/$client_name.crt, $CERT_DIR/redis/$client_name.key"
done

echo -e ""
echo -e "${YELLOW}Les certificats pour Vault ont été préparés pour être montés comme secrets Docker.${NC}"
echo -e "${YELLOW}Les certificats des clients Redis ont été préparés pour être stockés dans Vault:${NC}"
echo -e "  $VAULT_SECRETS_DIR/redis/<client_name>/"

echo -e ""
echo -e "${YELLOW}Pour stocker les certificats Redis dans Vault, vous pouvez utiliser les commandes suivantes:${NC}"
echo -e "(Une fois Vault initialisé et déverrouillé)"

for client in "${REDIS_CLIENTS[@]}"; do
    client_name=$(echo $client | cut -d: -f1)
    client_desc=$(echo $client | cut -d: -f2)
    service_name=$(echo $client_name | cut -d'-' -f1)
    
    echo -e ""
    echo -e "# Pour $client_desc:"
    echo -e "vault kv put secret/redis/$service_name/certs \\"
    echo -e "  client_cert=@$VAULT_SECRETS_DIR/redis/$client_name/client.crt \\"
    echo -e "  client_key=@$VAULT_SECRETS_DIR/redis/$client_name/client.key \\"
    echo -e "  ca_cert=@$VAULT_SECRETS_DIR/redis/$client_name/ca.crt"
done

echo -e ""
echo -e "${YELLOW}Pour utiliser les certificats dans vos applications:${NC}"
echo -e ""
echo -e "1. Pour se connecter à Vault (tous les services):"
echo -e "   VAULT_CACERT=/app/certs/vault-ca.crt"
echo -e "   VAULT_CLIENT_CERT=/app/certs/vault-client.crt"
echo -e "   VAULT_CLIENT_KEY=/app/certs/vault-client.key"
echo -e ""
echo -e "2. Pour récupérer les certificats Redis depuis Vault:"

for client in "${REDIS_CLIENTS[@]}"; do
    client_name=$(echo $client | cut -d: -f1)
    client_desc=$(echo $client | cut -d: -f2)
    service_name=$(echo $client_name | cut -d'-' -f1)
    
    echo -e ""
    echo -e "   # Dans $service_name-service:"
    echo -e "   # Exemple de code Python:"
    echo -e "   client = VaultClient(url=\"https://vault.appsolutions224.com:8700\", verify=\"/app/certs/vault-ca.crt\")"
    echo -e "   certs = client.get_secret(\"redis/$service_name/certs\")"
    echo -e "   # Puis utilisez certs['client_cert'], certs['client_key'], certs['ca_cert']"
done

echo -e ""
echo -e "${YELLOW}Pour le développement local, vous pouvez utiliser les certificats directement:${NC}"

echo -e ""
echo -e "1. Pour se connecter à Vault:"
echo -e "   VAULT_CACERT=$CERT_DIR/vault/vault-ca.crt"
echo -e "   VAULT_CLIENT_CERT=$CERT_DIR/vault/vault-client.crt"
echo -e "   VAULT_CLIENT_KEY=$CERT_DIR/vault/vault-client.key"
echo -e ""
echo -e "2. Pour se connecter à Redis:"

for client in "${REDIS_CLIENTS[@]}"; do
    client_name=$(echo $client | cut -d: -f1)
    client_desc=$(echo $client | cut -d: -f2)
    
    echo -e ""
    echo -e "   Pour $client_desc:"
    echo -e "   REDIS_TLS_CERT=$CERT_DIR/redis/$client_name.crt"
    echo -e "   REDIS_TLS_KEY=$CERT_DIR/redis/$client_name.key"
    echo -e "   REDIS_TLS_CACERT=$CERT_DIR/redis/redis-ca.crt"
done
