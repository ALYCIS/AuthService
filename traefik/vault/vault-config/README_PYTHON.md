# Client Python pour HashiCorp Vault

Ce client Python permet d'interagir avec HashiCorp Vault de manière structurée, en organisant les secrets par composants avec une hiérarchie claire.

## Installation des dépendances

```bash
pip install hvac
```

## Structure des secrets

Le client est conçu pour organiser les secrets de manière hiérarchique par composants :

```
secret/
├── redis/
│   ├── auth                  # Informations d'authentification Redis
│   └── certs/
│       └── server/
│           ├── tls.crt       # Certificat TLS Redis
│           └── tls.key       # Clé privée TLS Redis
├── auth-api/
│   ├── jwt                   # Clés JWT pour l'API d'authentification
│   └── oauth                 # Configuration OAuth
├── whatsapp/
│   └── token                 # Token d'API WhatsApp
└── ...
```

## Utilisation du client

### Initialisation de Vault (première utilisation uniquement)

```bash
# Initialiser Vault avec 3 clés (2 nécessaires pour déverrouiller)
./vault_client.py init --shares 3 --threshold 2

# Initialiser sans sauvegarder les clés localement
./vault_client.py init --no-store
```

### Déverrouillage de Vault

```bash
# Déverrouiller Vault avec les clés
./vault_client.py unseal "clé1" "clé2"
```

### Récupération de secrets

```bash
# Récupérer tous les secrets d'un chemin
./vault_client.py --token "votre_token" get redis/auth

# Récupérer une clé spécifique
./vault_client.py --token "votre_token" get redis/auth --key password
```

### Stockage de secrets

```bash
# Stocker un secret avec plusieurs champs
./vault_client.py --token "votre_token" put redis/auth --json '{"username": "redis", "password": "secure_password"}'

# Stocker une seule valeur
./vault_client.py --token "votre_token" put redis/auth --key password --value "nouveau_mot_de_passe"
```

### Liste des secrets

```bash
# Lister tous les secrets à la racine
./vault_client.py --token "votre_token" list

# Lister les secrets dans un chemin spécifique
./vault_client.py --token "votre_token" list redis
```

### Suppression de secrets

```bash
# Supprimer un secret
./vault_client.py --token "votre_token" delete redis/auth
```

## Utilisation dans vos applications

Vous pouvez importer la classe `VaultClient` dans vos applications Python :

```python
from vault_client import VaultClient

# Créer un client Vault
vault = VaultClient(url="http://vault:8200", token="votre_token")

# Récupérer un secret
redis_auth = vault.get_secret("redis/auth")
password = redis_auth["password"]

# Ou directement une valeur spécifique
password = vault.get_secret("redis/auth", key="password")
```

## Gestion par composant

Chaque composant de votre application peut gérer ses propres secrets :

1. **Redis** : Gérer les informations d'authentification et les certificats TLS
2. **Auth API** : Gérer les clés JWT et la configuration OAuth
3. **WhatsApp** : Gérer les tokens d'API

Cette approche décentralisée permet à chaque composant de gérer sa propre logique tout en maintenant une structure cohérente.

## Sécurité

- Ne stockez jamais les tokens Vault en dur dans votre code
- Utilisez des variables d'environnement ou des fichiers de configuration sécurisés
- Créez des tokens avec des politiques d'accès limitées pour chaque composant
- Activez l'audit pour tracer tous les accès aux secrets
