from pydantic_settings import BaseSettings
from typing import Optional

from auth import settings


class SMTPSettings(BaseSettings):
    """
    Paramètres de configuration pour l'envoi d'emails via SMTP
    """
    # Activer/désactiver le service SMTP
    enabled: bool = False
    
    # Informations du serveur SMTP
    host: str = "smtp.gmail.com"
    port: int = 587
    username: Optional[str] = None
    password: Optional[str] = None
    
    # Configuration TLS/SSL
    use_tls: bool = True
    use_ssl: bool = False
    
    # Expéditeur par défaut
    default_sender: Optional[str] = None
    
    class Config:
        env_prefix = "SMTP_"
        env_file = ".env.example" if settings.DEBUG else ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


# Instance singleton des paramètres SMTP
smtp_settings = SMTPSettings()
