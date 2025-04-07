from pydantic_settings import BaseSettings
from typing import Optional, List

from auth import settings


class WhatsAppSettings(BaseSettings):
    """
    Paramètres de configuration pour l'API WhatsApp Business
    """
    # Paramètres d'authentification OAuth
    whatsapp_app_id: Optional[str] = None
    whatsapp_app_secret: Optional[str] = None
    whatsapp_redirect_uri: Optional[str] = None
    client_redirect_urls: list = settings.WHATSAPP_REDIRECT_URLS
    
    # URLs d'authentification et d'API
    whatsapp_auth_uri: str = "https://www.facebook.com/v19.0/dialog/oauth"
    whatsapp_token_uri: str = "https://graph.facebook.com/v19.0/oauth/access_token"
    whatsapp_userinfo_uri: str = "https://graph.facebook.com/v19.0/me"
    
    # Scopes disponibles
    whatsapp_basic_scope: str = "whatsapp_business_messaging,whatsapp_business_management"
    whatsapp_extended_scope: str = "whatsapp_business_messaging,whatsapp_business_management,business_management"
    
    # Paramètres d'API WhatsApp
    whatsapp_access_token: Optional[str] = None
    whatsapp_phone_number_id: Optional[str] = None
    whatsapp_business_account_id: Optional[str] = None
    whatsapp_api_version: str = "v19.0"
    whatsapp_api_base_url: str = "https://graph.facebook.com"
    
    # Types de messages supportés
    whatsapp_message_types: List[str] = ["text", "document", "template"]
    
    # Paramètres pour les pièces jointes
    whatsapp_max_document_size_mb: int = 16  # Taille maximale des documents en MB
    whatsapp_allowed_document_types: List[str] = [
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",  # .xlsx
        "application/vnd.ms-excel"  # .xls
    ]
    
    class Config:
        env_prefix = "WHATSAPP_"
        env_file = ".env.example" if settings.DEBUG else ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


whatsapp_settings = WhatsAppSettings()
