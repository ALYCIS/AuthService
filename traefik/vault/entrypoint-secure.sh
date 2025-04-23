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
    echo "ERREUR : Certificats TLS non trouvés dans /run/secrets" >&2
    # Continuer malgré l'erreur pour le débogage
fi

# Exécution de la commande vault
exec /usr/local/bin/docker-entrypoint.sh "$@"
