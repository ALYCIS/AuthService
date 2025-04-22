# Configuration Vault pour AuthService

Ce répertoire contient la configuration de HashiCorp Vault pour gérer de manière sécurisée tous les secrets du projet AuthService.

## Objectif

L'objectif est de centraliser tous les secrets (tokens, mots de passe, clés API, etc.) dans Vault pour éliminer le besoin de fichiers `.env` et améliorer la sécurité globale du projet.

## Initialisation de Vault

Après le démarrage du conteneur Vault, vous devrez initialiser Vault et créer les secrets nécessaires :

```bash
# Initialiser Vault (à faire une seule fois)
docker exec -it <vault_container_id> vault operator init

# Déverrouiller Vault (à faire après chaque redémarrage)
docker exec -it <vault_container_id> vault operator unseal <unseal_key_1>
docker exec -it <vault_container_id> vault operator unseal <unseal_key_2>
docker exec -it <vault_container_id> vault operator unseal <unseal_key_3>

# Se connecter à Vault avec le token root
docker exec -it <vault_container_id> vault login <root_token>
```

**IMPORTANT**: Conservez les clés d'unsealing et le token root dans un endroit sûr. La perte de ces informations peut entraîner la perte d'accès à tous vos secrets.

## Création des secrets

Exemples de commandes pour créer des secrets :

```bash
# Créer un secret pour Redis
docker exec -it <vault_container_id> vault kv put secret/redis password=<password>

# Créer un secret pour JWT
docker exec -it <vault_container_id> vault kv put secret/jwt private_key=@/path/to/private_key.pem

# Créer un secret pour WhatsApp
docker exec -it <vault_container_id> vault kv put secret/whatsapp token=<token>
```

## Création de politiques d'accès

Pour limiter l'accès aux secrets, créez des politiques :

```bash
# Exemple de politique pour le service auth
docker exec -it <vault_container_id> vault policy write auth-service - <<EOF
path "secret/data/redis" {
  capabilities = ["read"]
}
path "secret/data/jwt" {
  capabilities = ["read"]
}
path "secret/data/whatsapp" {
  capabilities = ["read"]
}
EOF

# Créer un token avec cette politique
docker exec -it <vault_container_id> vault token create -policy=auth-service
```

## Intégration avec les applications

Pour que vos applications puissent récupérer les secrets depuis Vault, elles doivent utiliser l'API Vault ou une bibliothèque client comme `hvac` pour Python.
