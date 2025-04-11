from pydantic_settings import BaseSettings
from typing import Optional, List

from auth import settings


class WhatsAppSettings(BaseSettings):
    """
    Paramètres de configuration pour l'API WhatsApp Business
    """
    # Paramètres d'authentification OAuth
    app_id: Optional[str] = None
    app_secret: Optional[str] = None
    redirect_uri: Optional[str] = None
    client_redirect_urls: list = settings.WHATSAPP_REDIRECT_URLS
    
    # URLs d'authentification et d'API
    auth_uri: str = "https://www.facebook.com/v19.0/dialog/oauth"
    token_uri: str = "https://graph.facebook.com/v19.0/oauth/access_token"
    userinfo_uri: str = "https://graph.facebook.com/v19.0/me"
    
    # Scopes disponibles
    basic_scope: str = "whatsapp_business_messaging,whatsapp_business_management"
    extended_scope: str = "whatsapp_business_messaging,whatsapp_business_management,business_management"
    
    # Paramètres d'API WhatsApp
    access_token: Optional[str] = None
    phone_number_id: Optional[str] = None
    business_account_id: Optional[str] = None
    api_version: str = "v22.0"  # Valeur par défaut mise à jour à v22.0
    api_base_url: str = "https://graph.facebook.com"
    
    # Types de messages supportés
    message_types: List[str] = ["text", "document", "template"]
    
    # Paramètres pour les pièces jointes
    max_document_size_mb: int = 16  # Taille maximale des documents en MB
    allowed_document_types: List[str] = [
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",  # .xlsx
        "application/vnd.ms-excel"  # .xls
    ]
    
    class Config:
        env_prefix = "WHATSAPP_"
        env_file = ".env.example" if settings.DEBUG else ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


whatsapp_settings = WhatsAppSettings()
