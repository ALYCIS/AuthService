storage "file" {
  path = "/vault/file"
}

listener "tcp" {
  address         = "0.0.0.0:7200"
  cluster_address = "0.0.0.0:7201"
  
  # Configuration TLS
  tls_disable = 0
  tls_cert_file = "/vault/config/tls/tls.crt"
  tls_key_file = "/vault/config/tls/tls.key"
}

# Active l'interface utilisateur web
ui = true

# Configuration pour l'audit des accès
audit {
  type = "file"
  path = "/vault/logs/audit.log"
}

# Désactive le verrouillage mémoire en conteneur
disable_mlock = true

# Configuration des API
api_addr = "https://vault.appsolutions224.com:8700"
cluster_addr = "https://vault.appsolutions224.com:8701"

# Paramètres de sécurité avancés
default_lease_ttl = "168h"  # 7 jours
max_lease_ttl = "720h"      # 30 jours