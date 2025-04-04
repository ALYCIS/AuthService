import logging
import os.path
from typing import Dict, Optional, Any, Union

import httpx

from auth.core.exceptions import BadRequestError, UnauthorizedError
from auth.services.messaging_service import MessagingService
from auth.core.settings.whatsapp import whatsapp_settings

logger = logging.getLogger(__name__)


class WhatsAppService(MessagingService):

    async def send_message(
        self,
        access_token: Union[str, Dict],
        recipient: str,
        subject: Optional[str] = None,
        message_text: str = "",
        excel_attachment: Optional[Dict[str, str]] = None,
        **kwargs
    ) -> Dict[str, Any]:

        try:
            # Si access_token est un dictionnaire, utiliser le token WhatsApp de l'environnement
            # car nous n'utilisons pas directement le token OAuth de l'utilisateur pour WhatsApp
            if isinstance(access_token, dict):
                access_token = whatsapp_settings.whatsapp_access_token
                if not access_token:
                    raise UnauthorizedError("Token WhatsApp Business non configuré")

            phone_number_id = whatsapp_settings.whatsapp_phone_number_id
            if not phone_number_id:
                raise BadRequestError("ID de numéro de téléphone WhatsApp non configuré")
                
            url = f"{whatsapp_settings.whatsapp_api_base_url}/{whatsapp_settings.whatsapp_api_version}/{phone_number_id}/messages"
            
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json"
            }
            
            # Préparer le corps du message
            payload = {
                "messaging_product": "whatsapp",
                "recipient_type": "individual",
                "to": recipient,
                "type": "text",
                "text": {
                    "body": message_text
                }
            }
            
            # Valider et préparer la pièce jointe Excel
            excel_attachment = self.validate_excel_attachment(excel_attachment)
            
            # Si une pièce jointe Excel est fournie, l'envoyer comme document
            if excel_attachment:
                filename = excel_attachment.get("filename")
                content = excel_attachment.get("content")
                
                # Déterminer le type MIME approprié selon l'extension
                if filename.lower().endswith('.xlsx'):
                    content_type = whatsapp_settings.whatsapp_allowed_document_types[0]  # xlsx
                else:  # .xls
                    content_type = whatsapp_settings.whatsapp_allowed_document_types[1]  # xls
                
                # Modifier le payload pour inclure le document
                # Pour les documents, nous devons d'abord télécharger le fichier sur les serveurs de Meta
                # puis utiliser l'ID du document dans le message
                
                # Cette partie nécessiterait une implémentation plus complexe pour gérer le téléchargement
                # du fichier sur les serveurs de Meta, puis l'envoi du message avec le document
                
                # Pour l'instant, nous envoyons un message texte indiquant qu'un document est disponible
                payload["text"]["body"] += "\n\nUn document Excel est disponible mais ne peut pas être envoyé directement via WhatsApp."
                
                logger.warning("L'envoi de pièces jointes Excel via WhatsApp n'est pas encore implémenté")
            
            # Envoyer la requête à l'API WhatsApp
            logger.info(f"Tentative d'envoi de message WhatsApp à {recipient}")
            
            async with httpx.AsyncClient() as client:
                response = await client.post(url, json=payload, headers=headers)
                
                if response.status_code != 200:
                    error_data = response.json()
                    error_message = error_data.get("error", {}).get("message", "Erreur inconnue")
                    logger.error(f"Erreur lors de l'envoi du message WhatsApp: {error_message}")
                    raise BadRequestError(f"Erreur lors de l'envoi du message WhatsApp: {error_message}")
                
                result = response.json()
                logger.info(f"Message WhatsApp envoyé avec succès, ID: {result.get('messages', [{}])[0].get('id')}")
                return result
                
        except httpx.RequestError as e:
            error_message = str(e)
            logger.error(f"Erreur de requête lors de l'envoi du message WhatsApp: {error_message}")
            raise BadRequestError(f"Erreur de connexion lors de l'envoi du message WhatsApp: {error_message}")
            
        except Exception as e:
            error_message = str(e)
            logger.error(f"Erreur détaillée lors de l'envoi du message WhatsApp: {error_message}")
            
            if "access token" in error_message.lower():
                raise UnauthorizedError("Le token n'est pas valide ou a expiré")
            else:
                raise BadRequestError(f"Erreur lors de l'envoi du message WhatsApp: {error_message}")
    
    async def send_message_with_cached_token(
        self,
        token_id: str,
        recipient: str,
        subject: Optional[str] = None,
        message_text: str = "",
        excel_attachment: Optional[Dict[str, str]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Envoie un message WhatsApp en utilisant un token stocké dans Redis
        
        Args:
            token_id: ID du token dans Redis
            recipient: Numéro de téléphone du destinataire (format international sans +)
            subject: Non utilisé pour WhatsApp, mais présent pour compatibilité avec l'interface
            message_text: Contenu du message
            excel_attachment: Dictionnaire contenant les informations sur la pièce jointe Excel
            
        Returns:
            Résultat de l'envoi du message
        """
        # Récupérer le token depuis Redis en utilisant la méthode de la classe parente
        token_data = await super().send_message_with_cached_token(
            token_id=token_id,
            recipient=recipient,
            subject=subject,
            message_text=message_text,
            excel_attachment=excel_attachment,
            **kwargs
        )
        
        # Pour WhatsApp, nous avons besoin du token d'accès WhatsApp Business
        whatsapp_token = whatsapp_settings.whatsapp_access_token
        if not whatsapp_token:
            raise UnauthorizedError("Token WhatsApp Business non configuré")
        
        return await self.send_message(
            access_token=whatsapp_token,
            recipient=recipient,
            subject=subject,
            message_text=message_text,
            excel_attachment=excel_attachment,
            **kwargs
        )
