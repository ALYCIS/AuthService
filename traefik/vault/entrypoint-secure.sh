#!/bin/sh
set -e

# Vérification de sécurité - refus d'exécution en root
if [ "$(id -u)" = "0" ]; then
    echo "ERREUR : Ce conteneur doit tourner en non-root (UID 1001)" >&2
    exit 1
fi

# Vérification des permissions des fichiers TLS
if [ -d "/vault/config/tls" ]; then
    if [ ! -r "/vault/config/tls/tls.crt" ] || [ ! -r "/vault/config/tls/tls.key" ]; then
        echo "AVERTISSEMENT : Permissions insuffisantes sur les certificats TLS" >&2
        # Continuer malgré l'avertissement
    fi
fi

# Exécution de la commande vault
exec /usr/local/bin/docker-entrypoint.sh "$@"
