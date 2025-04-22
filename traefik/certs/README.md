# Certificats mTLS pour AuthService

Ce répertoire contient les certificats utilisés pour sécuriser les communications internes entre les services via mTLS (mutual TLS).

## Structure

- `ca/` - Autorité de certification (CA) utilisée pour signer tous les certificats
- `services/` - Certificats pour chaque service

## Utilisation

Pour chaque service, les fichiers suivants sont disponibles:

- `{service}.key` - Clé privée
- `{service}.crt` - Certificat public
- `{service}.pem` - Combinaison du certificat et de la clé (format PEM)
- `{service}-chain.pem` - Chaîne de certificats incluant le certificat du service et celui de la CA

## Renouvellement

Les certificats de service sont valides pour 1 an. La CA est valide pour 10 ans.
Utilisez le script `setup_mtls.py` pour régénérer les certificats.

## Sécurité

- Gardez les clés privées (`.key`) et la CA sécurisées
- En production, utilisez un système de gestion de secrets comme Vault pour stocker ces informations
- Mettez en place un système de rotation automatique des certificats
