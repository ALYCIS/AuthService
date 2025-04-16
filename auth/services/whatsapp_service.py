import logging
from typing import Dict, Optional, Any, Union, List, Tuple

import httpx
import base64

from auth.core.exceptions import BadRequestError, UnauthorizedError
from auth.core.settings.whatsapp import whatsapp_settings
from auth.tools import utils

logger = logging.getLogger(__name__)


class WhatsAppProvider:

    async def _prepare_template_payload(self, template_name: str, template_language: str, 
                                       template_components: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """
        Prépare le payload pour un message basé sur un template WhatsApp.
        
        Args:
            template_name: Nom du template WhatsApp à utiliser
            template_language: Code de langue du template (ex: "fr", "en_US")
            template_components: Composants du template (paramètres variables)
            
        Returns:
            Dictionnaire contenant la configuration du template pour le payload
        """
        # Message basé sur un template
        template_data = {
            "name": template_name,
            "language": {
                "code": template_language
            }
        }
        
        # Ajouter les composants du template si fournis
        if template_components:
            template_data["components"] = template_components
        
        return {
            "type": "template",
            "template": template_data
        }
    
    async def _prepare_document_payload(self, access_token: str, message_text: str, excel_attachment: Dict[str, str],
                                      subject: Optional[str] = None) -> Tuple[Dict[str, Any], bool]:
        """
        Prépare le payload pour un message avec pièce jointe Excel.
        
        Args:
            access_token: Token d'accès WhatsApp Business
            message_text: Texte du message
            excel_attachment: Dictionnaire contenant les informations sur la pièce jointe Excel
            subject: Sujet du message (utilisé comme légende pour le document)
            
        Returns:
            Tuple contenant (payload, success_flag)
        """
        filename = excel_attachment.get("filename")
        content = excel_attachment.get("content")
        
        # Vérifier que le contenu et le nom de fichier sont présents
        if not filename or not content:
            logger.error("Pièce jointe Excel incomplète: nom de fichier ou contenu manquant")
            # Fallback au message texte
            return {
                "type": "text",
                "text": {
                    "body": message_text + "\n\nLa pièce jointe Excel est incomplète et n'a pas pu être envoyée."
                }
            }, False
        
        # Déterminer le type MIME approprié selon l'extension
        if filename.lower().endswith('.xlsx'):
            content_type = whatsapp_settings.allowed_document_types[0]  # xlsx
        else:  # .xls
            content_type = whatsapp_settings.allowed_document_types[1]  # xls
        
        try:
            # Décoder le contenu base64
            file_data = base64.b64decode(content)
            
            # Pour l'API WhatsApp, nous devons d'abord télécharger le document
            upload_url = utils.normalize_url(
                f"{whatsapp_settings.api_base_url}/{whatsapp_settings.api_version}/media")
            
            # Préparer les en-têtes pour l'upload du document
            upload_headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": content_type
            }
            
            # Télécharger le document sur les serveurs de Meta
            logger.info(f"Tentative de téléchargement du document Excel '{filename}' sur les serveurs WhatsApp")
            
            # Cette partie est asynchrone et nécessite d'être exécutée dans la méthode appelante
            return {
                "upload_url": upload_url,
                "upload_headers": upload_headers,
                "file_data": file_data,
                "filename": filename,
                "subject": subject or filename,
                "fallback_message": message_text + "\n\nLe document Excel n'a pas pu être envoyé."
            }, True
            
        except Exception as e:
            logger.error(f"Erreur lors du traitement du document Excel: {str(e)}")
            # Fallback au message texte
            return {
                "type": "text",
                "text": {
                    "body": message_text + "\n\nLe document Excel n'a pas pu être traité correctement."
                }
            }, False
    
    async def _prepare_text_payload(self, message_text: str) -> Dict[str, Any]:
        """
        Prépare le payload pour un message texte simple.
        
        Args:
            message_text: Texte du message
            
        Returns:
            Dictionnaire contenant la configuration du message texte pour le payload
        """
        return {
            "type": "text",
            "text": {
                "body": message_text
            }
        }



    async def _prepare_excel_with_redirect(
        self,
        recipient: str,
        excel_attachment: Dict[str, str],
        custom_message: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:

        # Vérifier que les informations du fichier Excel sont complètes
        if not excel_attachment or not excel_attachment.get("filename") or not excel_attachment.get("content"):
            raise ValueError("Informations de pièce jointe Excel incomplètes")
        
        # Générer un identifiant unique pour le fichier
        message = custom_message or "Voici votre fichier Excel :"
        filename = excel_attachment.get("filename")
        file_url = f"https://wa.me/{recipient}?text={urllib.parse.quote(f'{message} : https://monapp.com/fichiers/{filename}')}"        

        return {
            "file_url": file_url
        }
    
    async def send_message(
        self,
        access_token: Union[str, Dict],
        recipient: str,
        subject: Optional[str] = None,
        message_text: str = "",
        excel_attachment: Optional[Dict[str, str]] = None,
        template_name: Optional[str] = None,
        template_language: str = "fr",
        template_components: Optional[List[Dict[str, Any]]] = None,
        message_type: str = "text",
        **kwargs
    ) -> Dict[str, Any]:
        """
        Envoie un message via l'API WhatsApp Business.
        
        Args:
            access_token: Token d'accès WhatsApp Business ou dictionnaire de configuration
            recipient: Numéro de téléphone du destinataire au format international (ex: "33612345678")
            subject: Sujet du message (utilisé uniquement pour certains types de messages)
            message_text: Contenu du message texte
            excel_attachment: Dictionnaire contenant les informations sur la pièce jointe Excel
            template_name: Nom du template WhatsApp à utiliser
            template_language: Code de langue du template (ex: "fr", "en_US")
            template_components: Composants du template (paramètres variables)
            message_type: Type de message ("text", "template", "document")
            **kwargs: Arguments supplémentaires
            
        Returns:
            Réponse de l'API WhatsApp Business
        """
        try:
            # Normaliser le token d'accès
            if isinstance(access_token, dict):
                access_token = whatsapp_settings.access_token
                if not access_token:
                    raise UnauthorizedError("Token WhatsApp Business non configuré")

            # Vérifier l'ID du numéro de téléphone
            phone_number_id = whatsapp_settings.phone_number_id
            if not phone_number_id:
                raise BadRequestError("ID de numéro de téléphone WhatsApp non configuré")

            # Préparer l'URL et les en-têtes pour l'envoi du message
            url = utils.normalize_url(
                f"{whatsapp_settings.api_base_url}/{whatsapp_settings.api_version}/{phone_number_id}/messages")
            
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json"
            }
            
            # Préparer le payload de base
            payload = {
                "messaging_product": "whatsapp",
                "recipient_type": "individual",
                "to": recipient
            }
            
            # Configurer le type de message et son contenu
            if message_type == "template" and template_name:
                # Message template
                template_payload = await self._prepare_template_payload(
                    template_name, template_language, template_components
                )
                payload.update(template_payload)
                
            elif message_type == "document" and excel_attachment:
                # Message avec document Excel
                document_payload, is_prepared = await self._prepare_document_payload(
                    access_token, message_text, excel_attachment, subject
                )
                
                if is_prepared:
                    # Télécharger le document
                    upload_url = document_payload.get("upload_url")
                    upload_headers = document_payload.get("upload_headers")
                    file_data = document_payload.get("file_data")
                    filename = document_payload.get("filename")
                    doc_subject = document_payload.get("subject")
                    fallback_message = document_payload.get("fallback_message")
                    
                    try:
                        async with httpx.AsyncClient() as client:
                            upload_response = await client.post(
                                upload_url, 
                                content=file_data,
                                headers=upload_headers
                            )
                            
                            if upload_response.status_code == 200:
                                # Document téléchargé avec succès
                                media_id = upload_response.json().get("id")
                                logger.info(f"Document Excel téléchargé avec succès, ID média: {media_id}")
                                
                                payload["type"] = "document"
                                payload["document"] = {
                                    "id": media_id,
                                    "filename": filename,
                                    "caption": doc_subject
                                }
                            else:
                                # Fallback au message texte en cas d'échec
                                logger.error(f"Échec du téléchargement du document: {upload_response.text}")
                                payload["type"] = "text"
                                payload["text"] = {
                                    "body": fallback_message
                                }
                    except Exception as e:
                        logger.error(f"Erreur lors du téléchargement du document: {str(e)}")
                        payload["type"] = "text"
                        payload["text"] = {
                            "body": fallback_message
                        }
                else:
                    # Utiliser le payload de fallback
                    payload.update(document_payload)
            else:
                # Message texte standard
                payload["type"] = "text"
                payload["text"] = {
                    "body": message_text
                }
            
            # Envoyer le message
            logger.info(f"Tentative d'envoi de message WhatsApp à {recipient} (type: {message_type})")
            logger.debug(f"Payload: {payload}")
            
            async with httpx.AsyncClient() as client:
                response = await client.post(url, json=payload, headers=headers)
                
                if response.status_code != 200:
                    try:
                        error_data = response.json()
                        error_message = error_data.get("error", {}).get("message", "Erreur inconnue")
                    except Exception:
                        error_message = response.text or f"Erreur HTTP {response.status_code}"
                        
                    logger.error(f"Erreur lors de l'appel à l'API WhatsApp: {error_message}")
                    
                    if "access token" in error_message.lower() or response.status_code == 401:
                        raise UnauthorizedError("Le token n'est pas valide ou a expiré")
                    else:
                        raise BadRequestError(f"Erreur lors de l'appel à l'API WhatsApp: {error_message}")
                
                result = response.json()
                message_id = result.get('messages', [{}])[0].get('id', 'inconnu')
                logger.info(f"Message WhatsApp envoyé avec succès, ID: {message_id}")
                return result
                
        except httpx.RequestError as e:
            error_message = str(e)
            logger.error(f"Erreur de requête lors de l'envoi du message WhatsApp: {error_message}")
            raise BadRequestError(f"Erreur de connexion lors de l'envoi du message WhatsApp: {error_message}")
            
        except Exception as e:
            if isinstance(e, (BadRequestError, UnauthorizedError)):
                raise
            
            error_message = str(e)
            logger.error(f"Erreur lors de l'envoi du message WhatsApp: {error_message}")
            
            if "access token" in error_message.lower():
                raise UnauthorizedError("Le token n'est pas valide ou a expiré")
            else:
                raise BadRequestError(f"Erreur lors de l'envoi du message WhatsApp: {error_message}")

    

