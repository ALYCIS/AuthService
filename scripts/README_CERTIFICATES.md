# Gestion des Certificats pour AuthService

Ce répertoire contient des scripts pour générer et gérer les certificats TLS pour l'écosystème AuthService, incluant:
- HashiCorp Vault
- Redis
- Service d'authentification
- Clés JWT

## Scripts disponibles

### 1. `generate_certificates.py`

Script Python complet pour générer tous les certificats nécessaires.

```bash
# Rendre le script exécutable
chmod +x generate_certificates.py

# Générer tous les certificats
./generate_certificates.py --all

# Afficher l'aide
./generate_certificates.py --help
```

Options principales:
- `--all` : Générer tous les certificats
- `--vault` : Générer uniquement les certificats pour Vault
- `--redis` : Générer uniquement les certificats pour Redis
- `--auth` : Générer uniquement les certificats pour le service d'authentification
- `--jwt` : Générer uniquement les clés JWT
- `--docker-secrets` : Créer des secrets Docker pour les certificats
- `--destination` : Répertoire de destination pour les certificats
- `--key-size` : Taille des clés en bits (défaut: 4096)
- `--vault-domain` : Nom de domaine principal pour Vault
- `--redis-domain` : Nom de domaine principal pour Redis
- `--auth-domain` : Nom de domaine principal pour le service d'authentification

### 2. `setup_certificates.sh`

Script interactif pour faciliter la génération des certificats.

```bash
# Rendre le script exécutable
chmod +x setup_certificates.sh

# Exécuter le script
./setup_certificates.sh
```

Ce script vous guidera à travers les étapes suivantes:
1. Choix du type de déploiement (développement ou production)
2. Configuration des noms de domaine
3. Choix de la taille des clés
4. Génération des certificats
5. Instructions pour configurer les services

## Structure des certificats générés

```
certificates/
├── vault/
│   ├── vault-ca.key         # Clé privée de l'autorité de certification Vault
│   ├── vault-ca.crt         # Certificat de l'autorité de certification Vault
│   ├── vault-server.key     # Clé privée du serveur Vault
│   ├── vault-server.crt     # Certificat du serveur Vault
│   ├── vault-client.key     # Clé privée du client Vault
│   ├── vault-client.crt     # Certificat du client Vault
│   ├── tls.key              # Lien symbolique vers vault-server.key
│   └── tls.crt              # Lien symbolique vers vault-server.crt
├── redis/
│   ├── redis-ca.key         # Clé privée de l'autorité de certification Redis
│   ├── redis-ca.crt         # Certificat de l'autorité de certification Redis
│   ├── redis-server.key     # Clé privée du serveur Redis
│   ├── redis-server.crt     # Certificat du serveur Redis
│   ├── redis-client.key     # Clé privée du client Redis
│   ├── redis-client.crt     # Certificat du client Redis
│   └── redis.dh             # Paramètres Diffie-Hellman pour Redis
├── auth/
│   ├── auth-ca.key          # Clé privée de l'autorité de certification Auth
│   ├── auth-ca.crt          # Certificat de l'autorité de certification Auth
│   ├── auth-server.key      # Clé privée du serveur Auth
│   └── auth-server.crt      # Certificat du serveur Auth
└── jwt/
    ├── private_key.pem      # Clé privée RSA pour JWT
    └── public_key.pem       # Clé publique RSA pour JWT
```

## Utilisation des certificats

### HashiCorp Vault

Configurez Vault pour utiliser TLS:

```hcl
listener "tcp" {
  address         = "0.0.0.0:7200"
  cluster_address = "0.0.0.0:7201"
  tls_disable     = 0
  tls_cert_file   = "/vault/config/tls/tls.crt"
  tls_key_file    = "/vault/config/tls/tls.key"
}
```

### Redis

Configurez Redis pour utiliser TLS:

```
tls-port 6380
tls-cert-file /path/to/redis/tls/redis-server.crt
tls-key-file /path/to/redis/tls/redis-server.key
tls-ca-cert-file /path/to/redis/tls/redis-ca.crt
tls-auth-clients yes
```

### Service d'authentification

Configurez le service d'authentification pour utiliser les certificats:

```python
# Pour se connecter à Vault avec TLS
vault_client = VaultClient(
    url="https://vault.appsolutions224.com:8700",
    token=os.environ.get('VAULT_TOKEN'),
    verify="/path/to/certificates/vault/vault-ca.crt"
)

# Pour se connecter à Redis avec TLS
redis_client = redis.Redis(
    host="redis.appsolutions224.com",
    port=6380,
    ssl=True,
    ssl_ca_certs="/path/to/certificates/redis/redis-ca.crt",
    ssl_certfile="/path/to/certificates/redis/redis-client.crt",
    ssl_keyfile="/path/to/certificates/redis/redis-client.key"
)
```

### Clés JWT

Utilisez les clés JWT pour signer et vérifier les tokens:

```python
# Charger la clé privée pour signer les tokens
with open("/path/to/certificates/jwt/private_key.pem", "rb") as f:
    private_key = f.read()

# Signer un token
token = jwt.encode({"sub": "1234", "exp": datetime.now() + timedelta(hours=1)}, private_key, algorithm="RS256")

# Charger la clé publique pour vérifier les tokens
with open("/path/to/certificates/jwt/public_key.pem", "rb") as f:
    public_key = f.read()

# Vérifier un token
payload = jwt.decode(token, public_key, algorithms=["RS256"])
```

## Docker Swarm

Si vous utilisez Docker Swarm, vous pouvez créer des secrets pour les certificats:

```bash
# Créer des secrets pour Vault
cat certificates/vault/vault-ca.crt | docker secret create vault_ca -
cat certificates/vault/vault-server.crt | docker secret create vault_cert -
cat certificates/vault/vault-server.key | docker secret create vault_key -

# Créer des secrets pour Redis
cat certificates/redis/redis-ca.crt | docker secret create redis_ca -
cat certificates/redis/redis-server.crt | docker secret create redis_cert -
cat certificates/redis/redis-server.key | docker secret create redis_key -

# Créer des secrets pour le service d'authentification
cat certificates/auth/auth-ca.crt | docker secret create auth_ca -
cat certificates/auth/auth-server.crt | docker secret create auth_cert -
cat certificates/auth/auth-server.key | docker secret create auth_key -

# Créer des secrets pour les clés JWT
cat certificates/jwt/private_key.pem | docker secret create auth_jwt_private_key -
cat certificates/jwt/public_key.pem | docker secret create auth_jwt_public_key -
```

Puis utilisez ces secrets dans votre fichier docker-compose.yml:

```yaml
services:
  auth-service:
    image: alycisse/auth-service:latest
    secrets:
      - source: auth_jwt_private_key
        target: /run/secrets/private_key.pem
      - source: vault_ca
        target: /run/secrets/vault_ca.crt
    environment:
      - VAULT_ADDR=https://vault.appsolutions224.com:8700
      - VAULT_TOKEN_FILE=/run/secrets/vault_token
      - VAULT_CACERT=/run/secrets/vault_ca.crt
```

## Sécurité

- **Clés privées**: Protégez toujours les clés privées et ne les partagez jamais.
- **Autorités de certification**: Conservez les clés privées des autorités de certification dans un endroit sûr.
- **Environnement de production**: Pour la production, utilisez des certificats émis par une autorité de certification reconnue.
- **Rotation des certificats**: Mettez en place un processus de rotation régulière des certificats.

## Résolution des problèmes

### Erreur de vérification du certificat

Si vous rencontrez des erreurs de vérification du certificat, assurez-vous que:
1. Le nom de domaine dans le certificat correspond au nom de domaine utilisé pour accéder au service.
2. Le certificat est signé par une autorité de certification reconnue ou que vous avez configuré le client pour faire confiance à votre autorité de certification.
3. Le certificat n'est pas expiré.

### Problèmes de permissions

Si vous rencontrez des problèmes de permissions, assurez-vous que:
1. Les fichiers de clés privées ont les permissions appropriées (600 ou 400).
2. L'utilisateur qui exécute le service a accès aux fichiers de certificats.
