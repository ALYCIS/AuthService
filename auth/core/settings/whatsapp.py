from pydantic_settings import BaseSettings
from typing import Optional, List

from auth import settings


class WhatsAppSettings(BaseSettings):
    """
    Paramètres de configuration pour l'API WhatsApp Business
    """
    whatsapp_access_token: Optional[str] = None
    whatsapp_phone_number_id: Optional[str] = None
    whatsapp_business_account_id: Optional[str] = None
    whatsapp_api_version: str = "v17.0"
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
