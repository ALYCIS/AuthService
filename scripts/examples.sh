#!/bin/bash
# Exemples d'utilisation du générateur de certificats

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${YELLOW}Exemples d'utilisation du générateur de certificats${NC}"

chmod +x generate_certificates.py
mkdir -p examples

echo -e "\n${YELLOW}Exemple 1: Générer une CA pour Vault${NC}"
./generate_certificates.py --type ca \
  --name vault-ca \
  --service-name "Vault CA" \
  --destination ./examples \
  --domains vault.appsolutions224.com vault localhost \
  --ips 127.0.0.1 \
  --verbose

echo -e "\n${YELLOW}Exemple 2: Générer un certificat serveur pour Vault${NC}"
./generate_certificates.py --type server \
  --name vault-server \
  --ca-key ./examples/vault-ca.key \
  --ca-crt ./examples/vault-ca.crt \
  --service-name "Vault Server" \
  --destination ./examples \
  --domains vault.appsolutions224.com vault localhost \
  --ips 127.0.0.1 \
  --verbose

echo -e "\n${YELLOW}Exemple 3: Générer un certificat client pour Vault${NC}"
./generate_certificates.py --type client \
  --name vault-client \
  --ca-key ./examples/vault-ca.key \
  --ca-crt ./examples/vault-ca.crt \
  --service-name "Vault Client" \
  --destination ./examples \
  --domains client.vault.appsolutions224.com \
  --ips 127.0.0.1 \
  --verbose

echo -e "\n${YELLOW}Exemple 4: Générer une CA pour Redis${NC}"
./generate_certificates.py --type ca \
  --name redis-ca \
  --service-name "Redis CA" \
  --destination ./examples \
  --domains redis.appsolutions224.com redis localhost \
  --ips 127.0.0.1 \
  --verbose

echo -e "\n${YELLOW}Exemple 5: Générer un certificat serveur pour Redis${NC}"
./generate_certificates.py --type server \
  --name redis-server \
  --ca-key ./examples/redis-ca.key \
  --ca-crt ./examples/redis-ca.crt \
  --service-name "Redis Server" \
  --destination ./examples \
  --domains redis.appsolutions224.com redis localhost \
  --ips 127.0.0.1 \
  --verbose

echo -e "\n${YELLOW}Exemple 6: Générer un certificat client pour Redis${NC}"
./generate_certificates.py --type client \
  --name redis-client \
  --ca-key ./examples/redis-ca.key \
  --ca-crt ./examples/redis-ca.crt \
  --service-name "Redis Client" \
  --destination ./examples \
  --domains client.redis.appsolutions224.com \
  --ips 127.0.0.1 \
  --verbose

echo -e "\n${YELLOW}Exemple 7: Générer un certificat client supplémentaire pour Redis${NC}"
./generate_certificates.py --type client \
  --name redis-client-2 \
  --ca-key ./examples/redis-ca.key \
  --ca-crt ./examples/redis-ca.crt \
  --service-name "Redis Client 2" \
  --destination ./examples \
  --domains client2.redis.appsolutions224.com \
  --ips 127.0.0.1 \
  --verbose

echo -e "\n${YELLOW}Création de liens symboliques pour Vault${NC}"
ln -sf vault-server.crt ./examples/tls.crt
ln -sf vault-server.key ./examples/tls.key

echo -e "\n${YELLOW}Génération d'un fichier dhparam pour Redis${NC}"
openssl dhparam -out ./examples/redis.dh 2048

echo -e "\n${GREEN}Tous les exemples ont été exécutés avec succès!${NC}"
echo -e "${YELLOW}Les certificats générés se trouvent dans le répertoire ./examples${NC}"
