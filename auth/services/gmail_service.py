import base64
import json
import logging
import os.path
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from typing import Dict, List, Optional, Any, Union

from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials

from auth.core.exceptions import BadRequestError, UnauthorizedError, NotFoundError, ForbiddenError
from auth.services.redis_service import redis_service

logger = logging.getLogger(__name__)


class GmailService:
    """
    Service pour gérer l'envoi d'emails via l'API Gmail
    
    Ce service permet d'envoyer des emails via l'API Gmail en utilisant soit un token d'accès
    fourni directement, soit un token stocké dans Redis pour un utilisateur donné.
    """
    
    @staticmethod
    def create_gmail_service(access_token: Union[str, Dict]):
        try:
            # Vérifier si access_token est une chaîne JSON
            if isinstance(access_token, str) and access_token.strip().startswith('{'):
                try:
                    # Tenter de parser le JSON
                    credentials_dict = json.loads(access_token)
                    # Créer les credentials à partir du dictionnaire
                    creds = Credentials(
                        token=credentials_dict.get('token'),
                        refresh_token=credentials_dict.get('refresh_token'),
                        token_uri=credentials_dict.get('token_uri'),
                        client_id=credentials_dict.get('client_id'),
                        client_secret=credentials_dict.get('client_secret'),
                        scopes=credentials_dict.get('scopes')
                    )
                except json.JSONDecodeError:
                    # Si ce n'est pas un JSON valide, traiter comme un simple token
                    creds = Credentials(token=access_token)
            elif isinstance(access_token, dict):
                # Si c'est déjà un dictionnaire4
                creds = Credentials(
                    token=access_token.get('token'),
                    refresh_token=access_token.get('refresh_token'),
                    token_uri=access_token.get('token_uri'),
                    client_id=access_token.get('client_id'),
                    client_secret=access_token.get('client_secret'),
                    scopes=access_token.get('scopes')
                )
            else:
                # Sinon, traiter comme un simple token
                creds = Credentials(token=access_token)
                
            service = build('gmail', 'v1', credentials=creds, cache_discovery=False)
            return service
        except Exception as e:
            raise UnauthorizedError(f"Impossible de créer le service Gmail: {str(e)}")
    
    @staticmethod
    def create_message(sender: str, to: str, subject: str, message_text: str, 
                      cc: Optional[List[str]] = None, bcc: Optional[List[str]] = None, 
                      html_content: Optional[str] = None,
                      excel_attachment: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        message = MIMEMultipart('alternative')
        message['From'] = sender
        message['To'] = to
        message['Subject'] = subject
        
        if cc:
            message['Cc'] = ', '.join(cc)
        if bcc:
            message['Bcc'] = ', '.join(bcc)
            
        # Ajouter la partie texte
        part1 = MIMEText(message_text, 'plain')
        message.attach(part1)
        
        # Ajouter la partie HTML si fournie
        if html_content:
            part2 = MIMEText(html_content, 'html')
            message.attach(part2)
        
        # Ajouter la pièce jointe Excel si fournie
        if excel_attachment:
            filename = excel_attachment.get('filename')
            content = excel_attachment.get('content')
            
            # Décoder le contenu de la pièce jointe
            file_data = base64.b64decode(content)
            
            # Déterminer le type MIME approprié selon l'extension
            if filename.lower().endswith('.xlsx'):
                content_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            else:  # .xls
                content_type = 'application/vnd.ms-excel'
            
            # Créer la pièce jointe
            attachment_part = MIMEApplication(file_data)
            attachment_part.add_header('Content-Disposition', 'attachment', filename=filename)
            attachment_part.add_header('Content-Type', content_type)
            message.attach(attachment_part)
            
        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
        return {'raw': raw_message}
    
    @staticmethod
    async def send_email(access_token: Union[str, Dict], sender: str, to: str, subject: str, message_text: str,
                        cc: Optional[List[str]] = None, bcc: Optional[List[str]] = None,
                        html_content: Optional[str] = None,
                        excel_attachment: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        try:
            # Afficher des informations de débogage sur le token
            if isinstance(access_token, str) and access_token.strip().startswith('{'):
                try:
                    token_info = json.loads(access_token)
                    logger.debug(f"Token info: Contient refresh_token: {bool(token_info.get('refresh_token'))}, "  
                          f"Contient client_id: {bool(token_info.get('client_id'))}, "  
                          f"Contient client_secret: {bool(token_info.get('client_secret'))}, "  
                          f"Contient token_uri: {bool(token_info.get('token_uri'))}, "  
                          f"Scopes: {token_info.get('scopes')}")
                except:
                    logger.error("Impossible de parser les informations du token")
            if os.path.exists(excel_attachment.get('filename')):
                logger.info(f"Pièce jointe Excel trouvée: {excel_attachment.get('filename')}")
                with open(excel_attachment.get('filename'), 'rb') as file:
                    excel_attachment['content'] = base64.b64encode(file.read()).decode('utf-8')
                excel_attachment['filename'] = os.path.basename(excel_attachment.get('filename'))
            service = GmailService.create_gmail_service(access_token)
            message = GmailService.create_message(
                sender=sender,
                to=to,
                subject=subject,
                message_text=message_text,
                cc=cc,
                bcc=bcc,
                html_content=html_content,
                excel_attachment=excel_attachment
            )
            
            # Envoyer le message
            logger.info(f"Tentative d'envoi d'email à {to} avec le sujet '{subject}'")
            result = service.users().messages().send(userId='me', body=message).execute()
            logger.info(f"Email envoyé avec succès, ID: {result.get('id')}")
            return result
        except Exception as e:
            error_message = str(e)
            logger.error(f"Erreur détaillée lors de l'envoi de l'email: {error_message}")
            
            if "insufficient permission" in error_message.lower():
                raise UnauthorizedError("Le token n'a pas les permissions nécessaires pour envoyer des emails")
            elif "invalid credentials" in error_message.lower() or "credentials" in error_message.lower():
                raise UnauthorizedError(f"Problème d'authentification: {error_message}")
            else:
                raise BadRequestError(f"Erreur lors de l'envoi de l'email: {error_message}")
                
    @staticmethod
    async def send_email_with_cached_token(token_id: str, sender: str, to: str, subject: str, message_text: str,
                                  cc: Optional[List[str]] = None, bcc: Optional[List[str]] = None,
                                  html_content: Optional[str] = None,
                                  excel_attachment: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        # Vérifier que Redis est connecté
        if not redis_service.is_connected():
            raise BadRequestError("Service de cache non disponible")
        
        # Récupérer le token depuis Redis
        token_data = redis_service.get(token_id)
        if not token_data:
            raise ForbiddenError(f"Aucun token trouvé pour le token:  {token_id}")
        
        # Vérifier que le token contient les scopes nécessaires pour envoyer des emails
        scopes = token_data.get('scopes', [])
        if not any('gmail.send' in scope for scope in scopes):
            logger.warning(f"Le token de l'utilisateur {token_id} ne contient pas les permissions pour envoyer des emails")

        return await GmailService.send_email(
            access_token=token_data,
            sender=sender,
            to=to,
            subject=subject,
            message_text=message_text,
            cc=cc,
            bcc=bcc,
            html_content=html_content,
            excel_attachment=excel_attachment
        )
