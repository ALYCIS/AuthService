# Générateur de Certificats Flexible

Script Python pour générer des certificats SSL/TLS pour n'importe quel service.

## Prérequis

- Python 3.6+
- OpenSSL

## Installation

```bash
chmod +x generate_certificates.py
```

## Utilisation

### 1. Générer une autorité de certification (CA)

```bash
./generate_certificates.py --type ca \
  --name my-ca \
  --service-name "My CA" \
  --destination ./certs \
  --domains example.com \
  --ips 127.0.0.1
```

### 2. Générer un certificat serveur

```bash
./generate_certificates.py --type server \
  --name my-server \
  --ca-key ./certs/my-ca.key \
  --ca-crt ./certs/my-ca.crt \
  --service-name "My Server" \
  --destination ./certs \
  --domains example.com server.example.com \
  --ips 127.0.0.1 192.168.1.10
```

### 3. Générer un certificat client

```bash
./generate_certificates.py --type client \
  --name my-client \
  --ca-key ./certs/my-ca.key \
  --ca-crt ./certs/my-ca.crt \
  --service-name "My Client" \
  --destination ./certs \
  --domains client.example.com \
  --ips 127.0.0.1
```

## Options

- `--type`, `-t` : Type de certificat à générer (ca, server, client)
- `--name`, `-n` : Nom du certificat (utilisé pour le nom de fichier et le CN par défaut)
- `--service-name`, `-sn` : Nom du service (OU)
- `--destination`, `-d` : Répertoire de destination
- `--domains`, `-dns` : Liste des noms de domaine alternatifs
- `--ips`, `-ip` : Liste des adresses IP alternatives
- `--key-size`, `-k` : Taille de la clé en bits (défaut: 4096)
- `--days` : Durée de validité en jours
- `--ca-key` : Chemin vers la clé privée de la CA (requis pour server et client)
- `--ca-crt` : Chemin vers le certificat de la CA (requis pour server et client)
- `--verbose`, `-v` : Afficher les messages de débogage

## Exemples pour différents services

### Exemple pour HashiCorp Vault

```bash
# Générer une CA pour Vault
./generate_certificates.py --type ca \
  --name vault-ca \
  --service-name "Vault CA" \
  --destination ./certs

# Générer un certificat serveur pour Vault
./generate_certificates.py --type server \
  --name vault-server \
  --ca-key ./certs/vault-ca.key \
  --ca-crt ./certs/vault-ca.crt \
  --service-name "Vault Server" \
  --destination ./certs \
  --domains vault.example.com vault localhost
```

### Exemple pour Redis

```bash
# Générer une CA pour Redis
./generate_certificates.py --type ca \
  --name redis-ca \
  --service-name "Redis CA" \
  --destination ./certs

# Générer un certificat serveur pour Redis
./generate_certificates.py --type server \
  --name redis-server \
  --ca-key ./certs/redis-ca.key \
  --ca-crt ./certs/redis-ca.crt \
  --service-name "Redis Server" \
  --destination ./certs \
  --domains redis.example.com redis localhost
```

### Générer plusieurs certificats clients

```bash
# Générer un premier certificat client
./generate_certificates.py --type client \
  --name client1 \
  --ca-key ./certs/my-ca.key \
  --ca-crt ./certs/my-ca.crt \
  --service-name "Client 1" \
  --destination ./certs

# Générer un deuxième certificat client
./generate_certificates.py --type client \
  --name client2 \
  --ca-key ./certs/my-ca.key \
  --ca-crt ./certs/my-ca.crt \
  --service-name "Client 2" \
  --destination ./certs
```

## Script d'exemples

```bash
chmod +x examples.sh
./examples.sh
```

Ce script génère des certificats pour Vault et Redis, y compris plusieurs certificats clients.
