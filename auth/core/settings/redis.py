from pydantic_settings import BaseSettings

from auth import settings


class RedisSettings(BaseSettings):
    """
    Configuration pour Redis
    """
    host: str = "redis-service"  # Nom du service dans Docker
    port: int = 6379
    password: str = ""  # Non utilisé avec TLS client cert
    db: int = 0
    token_expiry: int = 2 * 3600  # Expiration des tokens en secondes (1 heure par défaut)
    
    # Paramètres TLS
    use_tls: bool = True
    ssl_cert_reqs: str = "required"  # Vérification obligatoire du certificat serveur
    ssl_ca_certs: str = "/certs/redis/redis-ca.crt"
    ssl_certfile: str = "/certs/redis/auth-redis-client.crt"
    ssl_keyfile: str = "/certs/redis/auth-redis-client.key"

    class Config:
        env_prefix = "REDIS_"
        env_file = ".env.example" if settings.DEBUG else ".env"
        case_sensitive = False
        extra = "ignore"


redis_settings = RedisSettings()
