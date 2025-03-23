from pydantic_settings import BaseSettings
from typing import Optional

from auth import settings


class GoogleOAuthSettings(BaseSettings):
    """
    Paramètres de configuration pour l'authentification Google OAuth
    """
    google_client_id: Optional[str] = None
    google_client_secret: Optional[str] = None
    google_redirect_uri: Optional[str] = None
    client_redirect_uri: str = "http://localhost:8080/test_oauth_client.html"
    client_redirect_urls: list = [
        "http://localhost:8002/api/v1/auth/google/callback",
        "https://auth.appsolutions224.com/api/v1/auth/google/callback",
        "https://cra.appsolutions224.com/planning",
        "http://localhost:8080/test_oauth_client.html",
        "http://127.0.0.1:8080/test_oauth_client.html"
    ]
    google_auth_uri: str = "https://accounts.google.com/o/oauth2/auth"
    google_token_uri: str = "https://oauth2.googleapis.com/token"
    google_userinfo_uri: str = "https://www.googleapis.com/oauth2/v3/userinfo"
    
    # Scopes disponibles
    google_basic_scope: str = "openid email profile"  # Scope de base pour l'authentification
    google_email_scope: str = "https://www.googleapis.com/auth/gmail.send"  # Scope pour envoyer des emails
    
    # Scope par défaut (rétrocompatibilité)
    google_scope: str = "openid email profile"
    
    class Config:
        env_prefix = "AUTH_"
        env_file = ".env.example" if settings.DEBUG else ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


google_oauth_settings = GoogleOAuthSettings()
