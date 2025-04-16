import base64
import logging
import os.path
from typing import Dict, Optional, Any, Union, Protocol

from auth.core.exceptions import BadRequestError, ForbiddenError
from auth.services.redis_service import redis_service

logger = logging.getLogger(__name__)


class MessageProvider(Protocol):
    """
    Protocole définissant l'interface pour les fournisseurs de messagerie
    """
    async def send_message(
        self,
        access_token: Union[str, Dict],
        recipient: str,
        subject: Optional[str],
        message_text: str,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Envoie un message via le fournisseur spécifique
        
        Args:
            access_token: Token d'accès pour l'API
            recipient: Destinataire du message (email, numéro de téléphone, etc.)
            subject: Sujet du message (peut être None pour certains services)
            message_text: Contenu du message
            **kwargs: Arguments supplémentaires spécifiques au service
            
        Returns:
            Résultat de l'envoi du message
        """
        ...


class MessagingService:
    """
    Service principal pour l'envoi de messages (email, WhatsApp, etc.)
    
    Cette classe utilise l'injection de dépendances pour les différents fournisseurs de messagerie.
    """
    
    def __init__(self, providers: Dict[str, MessageProvider] = None):
        """
        Initialise le service de messagerie avec les fournisseurs disponibles
        
        Args:
            providers: Dictionnaire des fournisseurs de messagerie disponibles
                      avec leur nom comme clé (ex: "gmail", "whatsapp")
        """
        self.providers = providers or {}
    
    def register_provider(self, name: str, provider: MessageProvider) -> None:
        """
        Enregistre un nouveau fournisseur de messagerie
        
        Args:
            name: Nom du fournisseur (ex: "gmail", "whatsapp")
            provider: Instance du fournisseur de messagerie
        """
        self.providers[name] = provider
    
    async def send_message(
        self,
        provider_name: str,
        access_token: Optional[Union[str, Dict]],
        recipient: str,
        subject: Optional[str] = None,
        message_text: str = "",
        **kwargs
    ) -> Dict[str, Any]:
        """
        Envoie un message via le fournisseur spécifié
        
        Args:
            provider_name: Nom du fournisseur à utiliser (ex: "gmail", "whatsapp")
            access_token: Token d'accès pour l'API
            recipient: Destinataire du message (email, numéro de téléphone, etc.)
            subject: Sujet du message (peut être None pour certains services)
            message_text: Contenu du message
            **kwargs: Arguments supplémentaires spécifiques au service
            
        Returns:
            Résultat de l'envoi du message
        """
        provider = self.providers.get(provider_name)
        if not provider:
            raise BadRequestError(f"Fournisseur de messagerie non trouvé: {provider_name}")
        
        # Valider et préparer la pièce jointe Excel si présente
        excel_attachment = kwargs.get("excel_attachment")
        if excel_attachment:
            kwargs["excel_attachment"] = self.validate_excel_attachment(excel_attachment)
        
        return await provider.send_message(
            access_token=access_token,
            recipient=recipient,
            subject=subject,
            message_text=message_text,
            **kwargs
        )
    
    async def send_message_with_cached_token(
        self,
        provider_name: str,
        token_id: str,
        recipient: str,
        subject: Optional[str] = None,
        message_text: str = "",
        **kwargs
    ) -> Dict[str, Any]:
        """
        Envoie un message en utilisant un token stocké dans Redis
        
        Args:
            provider_name: Nom du fournisseur à utiliser (ex: "gmail", "whatsapp")
            token_id: ID du token dans Redis
            recipient: Destinataire du message (email, numéro de téléphone, etc.)
            subject: Sujet du message (peut être None pour certains services)
            message_text: Contenu du message
            **kwargs: Arguments supplémentaires spécifiques au service
            
        Returns:
            Résultat de l'envoi du message
        """
        # Vérifier que Redis est connecté
        if not redis_service.is_connected():
            raise BadRequestError("Service de cache non disponible")
        
        # Récupérer le token depuis Redis
        token_data = redis_service.get(token_id)
        if not token_data:
            raise ForbiddenError(f"Aucun token trouvé pour le token: {token_id}")
        
        # Appeler la méthode d'envoi spécifique au fournisseur
        return await self.send_message(
            provider_name=provider_name,
            access_token=token_data,
            recipient=recipient,
            subject=subject,
            message_text=message_text,
            **kwargs
        )
    
    @staticmethod
    def validate_excel_attachment(excel_attachment: Optional[Dict[str, str]]) -> Optional[Dict[str, str]]:
        """
        Valide et prépare une pièce jointe Excel
        
        Args:
            excel_attachment: Dictionnaire contenant les informations sur la pièce jointe Excel
            
        Returns:
            Dictionnaire validé et préparé pour l'envoi
        """
        if not excel_attachment:
            return None
            
        filename = excel_attachment.get("filename")
        content = excel_attachment.get("content")
        
        # Vérifier que le fichier est au format Excel
        if not filename.lower().endswith(('.xlsx', '.xls')):
            raise BadRequestError("Le fichier doit être au format Excel (.xlsx ou .xls)")
        
        # Si le fichier existe sur le système, lire son contenu
        if os.path.exists(filename):
            logger.info(f"Pièce jointe Excel trouvée: {filename}")
            with open(filename, 'rb') as file:
                content = base64.b64encode(file.read()).decode('utf-8')
            excel_attachment['filename'] = os.path.basename(filename)
        excel_attachment['content'] = content
        return excel_attachment
