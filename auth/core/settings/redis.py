from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings

from auth import settings


class RedisSettings(BaseSettings):
    """
    Configuration pour Redis
    """
    host: str = Field(default="localhost")
    port: int = Field(default=6379)
    password: SecretStr = Field(default="")
    db: int = Field(default=0)
    token_expiry: int = Field(default=3600)  # Expiration des tokens en secondes (1 heure par défaut)

    class Config:
        env_prefix = "REDIS_"
        env_file = ".env.example" if settings.DEBUG else ".env"
        case_sensitive = False
        extra = "ignore"


redis_settings = RedisSettings()
