import os
from typing import List, ClassVar, Dict, Any

from pydantic_settings import BaseSettings
from functools import lru_cache

from auth import settings as base_settings

class BackendSettings(BaseSettings):
    # Définir DEBUG en premier
    DEBUG: bool = base_settings.DEBUG # Mode développement activé par défaut

    # API Settings
    PROJECT_NAME: str = "auth API"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    DESCRIPTION: str = "auth API - Une API pour la gestion des authentifications"
    DOMAINE: str = "appsolutions224.com"
    TRUSTED_SERVICES: List[str] = ["https://auth.appsolutions224.com", "https://cra.appsolutions224.com",
                                   "https://fc25.appsolutions224.com"] if not DEBUG else ["http://localhost:8000", "http://127.0.0.1:8000"]
    SERVER_HOST: str = "auth.appsolutions224.com"
    
    # Security
    API_KEY: str = os.getenv("API_KEY", os.urandom(32).hex())
    ALGORITHM: str = "PS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 24 * 60 # 24 heures
    REFRESH_TOKEN_EXPIRE_DAYS: int = 60
    
    # JWT Configuration
    JWT_ISSUER: str = "https://auth.appsolutions224.com"
    JWT_ALGORITHM: str = "PS256"
    JWT_SERVER_AUDIENCE: str = "https://auth.appsolutions224.com"
    JWT_AUDIENCES: List[str] = ["https://auth.appsolutions224.com","https://cra.appsolutions224.com",
                                "https://fc25.appsolutions224.com"] if not DEBUG else ["http://localhost:8000", "http://127.0.0.1:8000"]
    JWT_DEFAULT_AUDIENCE: str = "cra_app"
    
    # CORS
    BACKEND_CORS_ORIGINS: List[str] = os.getenv("BACKEND_CORS_ORIGINS", "*").split(",")
    
    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))
    
    # Request Size Limits
    MAX_BODY_SIZE: int = 1024 * 1024  # 1 MB
    MAX_FILE_SIZE: int = 5 * 1024 * 1024  # 5 MB
    
    # Liste des endpoints qui ne nécessitent pas d'authentification
    PUBLIC_ENDPOINTS: ClassVar[List[str]] = [
        "/api/v1/health",  # Health check
        "/api/v1/auth/google/callback",  # Callback Google
        "/api/v1/auth/whatsapp/callback",  # Callback Google
        "/docs",           # Documentation Swagger
        "/redoc",          # Documentation ReDoc
        "/openapi.json",    # Schéma OpenAPI
        "/api/v1/docs",    # Documentation Swagger (avec préfixe)
        "/api/v1/redoc",   # Documentation ReDoc (avec préfixe)
        "/api/v1/openapi.json", # Schéma OpenAPI (avec préfixe)
        "/flutter_service_worker.js", # Service worker Flutter
        "/assets/",        # Assets statiques Flutter
        "/icons/",         # Icônes Flutter
        "/favicon.ico",    # Favicon
        "/manifest.json",  # Manifest PWA
        "/.well-known/",   # Well-known files
        "/static/",        # Autres fichiers statiques
        "/health",        # Autres fichiers statiques
    ]

    PUBLIC_INTERNAL_ENDPOINTS: ClassVar[List[str]] = [
        "/api/v1/health",  # Health check
        # auth
        "/api/v1/auth/token",   # Login pour obtenir un token
        "/api/v1/auth/register", # Inscription
        # whatsapp
        "/api/v1/auth/whatsapp/auth",  # Authentification WhatsApp
        "/api/v1/auth/whatsapp/token",  # Token WhatsApp
        "/api/v1/auth/whatsapp/verify",  # Vérification token WhatsApp
        "/api/v1/auth/whatsapp/direct-send-template",  # Envoi template WhatsApp direct
        # google
        "/api/v1/auth/google/auth",  # Authentification Google
        "/api/v1/auth/google/token",  # Token Google
        "/api/v1/auth/google/verify",  # Vérification token Google
        "/api/v1/auth/google/verify",  # Vérification token Google

    ]

    # Configuration des middlewares
    MIDDLEWARE_CONFIG: ClassVar[List[Dict[str, Any]]] = [
        {
            "name": "request_logging",
            "class": "request_logging_middleware",
            "enabled": True,
            "description": "Logger d'abord pour voir toutes les requêtes"
        },
        {
            "name": "request_size",
            "class": "request_size_middleware",
            "enabled": True,
            "description": "Vérifier la taille avant tout traitement"
        },
        {
            "name": "rate_limit",
            "class": "rate_limit_middleware",
            "enabled": True,
            "description": "Limiter le taux de requêtes"
        },
        {
            "name": "security",
            "class": "SecurityMiddleware",
            "enabled": True,
            "description": "Appliquer les en-têtes de sécurité"
        },
        {
            "name": "verify_token",
            "class": "verify_token",
            "enabled": True,
            "description": "Vérifier l'authentification"
        },
        {
            "name": "catch_exceptions",
            "class": "catch_exceptions_middleware",
            "enabled": True,
            "description": "Attraper les exceptions en dernier"
        }
    ]

    def configure_middleware(self) -> List[Dict[str, Any]]:
        # En mode DEBUG, on peut désactiver certains middlewares
        middleware_config = self.MIDDLEWARE_CONFIG.copy()
        if self.DEBUG:
            # Trouver et désactiver le rate limit en dev
            for middleware in middleware_config:
                if middleware["name"] == "rate_limit":
                    middleware["enabled"] = False
                    break
        return middleware_config

    class Config:
        case_sensitive = True
        env_file = ".env.example" if os.path.exists(".env.example") else ".env"
        env_prefix = "APP_SOLUTIONS_"
        validate_default = True
        extra = "ignore"

@lru_cache()
def get_settings() -> BackendSettings:
    return BackendSettings()

settings = get_settings()
