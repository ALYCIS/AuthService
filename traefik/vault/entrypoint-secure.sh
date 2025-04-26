#!/bin/sh
set -e

# Vérification de sécurité - refus d'exécution en root
if [ "$(id -u)" = "0" ]; then
    echo "ERREUR : Ce conteneur doit tourner en non-root (UID 1001)" >&2
    exit 1
fi

# Vérification des permissions des fichiers TLS (maintenant via secrets)
if [ -f "/run/secrets/vault_server_crt" ] && [ -f "/run/secrets/vault_server_key" ] && [ -f "/run/secrets/vault_ca_crt" ]; then
    echo "Certificats TLS trouvés dans /run/secrets"
else
    echo "AVERTISSEMENT : Certificats TLS non trouvés dans /run/secrets" >&2
    # Continuer malgré l'avertissement pour le débogage
fi

# Vérifier que les répertoires nécessaires existent
mkdir -p /tmp/vault_tmp/config /tmp/vault_tmp/logs 2>/dev/null || true
touch /tmp/vault_tmp/config/local.json 2>/dev/null || true

# Définir explicitement la variable d'environnement pour éviter les tentatives de chown
export VAULT_SKIP_CHOWN=true

# Exécution de la commande vault avec des options supplémentaires pour éviter les problèmes de permissions
exec /usr/local/bin/docker-entrypoint.sh "$@"
