#!/bin/sh
set -e

# Vérification de sécurité - refus d'exécution en root
if [ "$(id -u)" = "0" ]; then
    echo "ERREUR : Ce conteneur doit tourner en non-root (UID 1000)" >&2
    exit 1
fi

# Vérification des certificats TLS (obligatoires)
if [ ! -r "/usr/local/etc/redis/tls/redis.crt" ] || [ ! -r "/usr/local/etc/redis/tls/redis.key" ] || [ ! -r "/usr/local/etc/redis/tls/ca.crt" ]; then
    echo "ERREUR : Certificats TLS manquants ou inaccessibles. L'authentification par certificat est obligatoire." >&2
    exit 1
fi

# Vérification des permissions des certificats
if [ -r "/usr/local/bin/redis-cli.disabled" ]; then
    echo "AVERTISSEMENT : redis-cli est désactivé pour des raisons de sécurité" >&2
else
    echo "ERREUR : La désactivation de redis-cli a échoué" >&2
    exit 1
fi

# Vérification de la configuration
if grep -q "port 0" /usr/local/etc/redis/redis.conf && grep -q "tls-port 6379" /usr/local/etc/redis/redis.conf; then
    echo "INFO : Configuration TLS correctement appliquée" >&2
else
    echo "ERREUR : Configuration TLS incorrecte. Le port non-TLS doit être désactivé (port 0)" >&2
    exit 1
fi

# Exécution de la commande redis-server
exec "$@"
