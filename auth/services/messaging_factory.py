"""
Module de configuration et d'initialisation du service de messagerie
"""
import logging
import enum

from auth.tools.singleton import Singleton
from auth.services.messaging_service import MessagingService
from auth.services.gmail_service import GmailProvider
from auth.services.smtp_service import SMTPProvider
from auth.services.whatsapp_service import WhatsAppProvider

logger = logging.getLogger(__name__)


class ProviderType(str, enum.Enum):
    """
    Énumération des types de fournisseurs de messagerie disponibles
    """
    GMAIL = "gmail"      # Email via OAuth 2.0 (API Gmail)
    SMTP = "smtp"        # Email direct via SMTP
    WHATSAPP = "whatsapp"


class MessagingFactory(metaclass=Singleton):
    """
    Factory pour la création et la gestion du service de messagerie
    Utilise le pattern Singleton pour garantir une seule instance
    """
    
    def __init__(self):
        self.__messaging_service = None
    
    @property
    def messaging_service(self) -> MessagingService:
        """
        Récupère l'instance du service de messagerie, l'initialise si nécessaire
        
        Returns:
            Instance du service de messagerie
        """
        if self.__messaging_service is None:
            self.__init_messaging_service()
        return self.__messaging_service
    
    def __init_messaging_service(self) -> None:
        """
        Initialise le service de messagerie avec tous les fournisseurs disponibles
        Utilise register_provider pour ajouter chaque fournisseur individuellement
        """
        # Créer l'instance du service de messagerie (vide)
        self.__messaging_service = MessagingService()
        
        # Créer et enregistrer les instances des fournisseurs
        gmail_provider = GmailProvider()
        smtp_provider = SMTPProvider()
        whatsapp_provider = WhatsAppProvider()
        
        # Enregistrer chaque fournisseur individuellement
        self.__messaging_service.register_provider(ProviderType.GMAIL.value, gmail_provider)
        self.__messaging_service.register_provider(ProviderType.SMTP.value, smtp_provider)
        self.__messaging_service.register_provider(ProviderType.WHATSAPP.value, whatsapp_provider)
        
        logger.info("Service de messagerie initialisé avec les fournisseurs: %s", 
                   [ProviderType.GMAIL.value, ProviderType.SMTP.value, ProviderType.WHATSAPP.value])


# Fonction d'aide pour obtenir le service de messagerie
def get_messaging_service() -> MessagingService:
    """
    Récupère l'instance du service de messagerie via la factory singleton
    
    Returns:
        Instance du service de messagerie
    """
    return MessagingFactory().messaging_service


# Constantes pour les types de fournisseurs (pour compatibilité avec le code existant)
GMAIL_PROVIDER: str = ProviderType.GMAIL.value
SMTP_PROVIDER: str = ProviderType.SMTP.value
WHATSAPP_PROVIDER: str = ProviderType.WHATSAPP.value
