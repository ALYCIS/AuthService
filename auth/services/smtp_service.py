"""
Fournisseur pour l'envoi d'emails via SMTP
"""
import base64
import logging
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from typing import Dict, List, Optional, Any, Union

from auth.core.exceptions import BadRequestError, UnauthorizedError
from auth.core.settings.smtp import smtp_settings

logger = logging.getLogger(__name__)


class SMTPProvider:
    """
    Fournisseur pour l'envoi d'emails via SMTP
    
    Ce service permet d'envoyer des emails via SMTP en utilisant les informations
    d'authentification configurées dans les paramètres de l'application.
    
    Il est conçu pour être compatible avec l'interface MessageProvider et peut être
    utilisé comme alternative à GmailProvider lorsque l'OAuth n'est pas disponible.
    """
    
    @staticmethod
    def get_smtp_config(access_token: Optional[Union[str, Dict]] = None) -> Dict[str, Any]:
        """
        Récupère la configuration SMTP à utiliser
        
        Args:
            access_token: Optionnel, peut contenir des informations d'authentification SMTP
                         spécifiques à utiliser au lieu de la configuration par défaut
        
        Returns:
            Dictionnaire contenant la configuration SMTP à utiliser
        """
        # Si un token est fourni et contient des informations SMTP, les utiliser
        if isinstance(access_token, dict) and access_token.get('smtp_config'):
            return access_token.get('smtp_config')
        
        # Sinon, utiliser la configuration par défaut
        if not smtp_settings.enabled:
            raise BadRequestError("Le service SMTP n'est pas activé. Vérifiez la configuration.")
            
        return {
            'host': smtp_settings.host,
            'port': smtp_settings.port,
            'username': smtp_settings.username,
            'password': smtp_settings.password,
            'use_tls': smtp_settings.use_tls,
            'use_ssl': smtp_settings.use_ssl,
            'default_sender': smtp_settings.default_sender
        }
    
    @staticmethod
    def create_message(sender: str, to: str, subject: str, message_text: str, 
                      cc: Optional[List[str]] = None, bcc: Optional[List[str]] = None, 
                      html_content: Optional[str] = None,
                      excel_attachment: Optional[Dict[str, str]] = None) -> MIMEMultipart:
        """
        Crée un message email au format MIME
        
        Args:
            sender: Adresse email de l'expéditeur
            to: Adresse email du destinataire
            subject: Sujet de l'email
            message_text: Contenu texte de l'email
            cc: Liste des destinataires en copie
            bcc: Liste des destinataires en copie cachée
            html_content: Contenu HTML de l'email (optionnel)
            excel_attachment: Informations sur la pièce jointe Excel (optionnel)
            
        Returns:
            Message au format MIME prêt à être envoyé
        """
        message = MIMEMultipart('alternative')
        message['From'] = sender
        message['To'] = to
        message['Subject'] = subject
        
        if cc:
            message['Cc'] = ', '.join(cc) if isinstance(cc, list) else cc
        if bcc:
            message['Bcc'] = ', '.join(bcc) if isinstance(bcc, list) else bcc
            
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
            
            if content:
                # Décoder le contenu de la pièce jointe
                try:
                    file_data = base64.b64decode(content)
                except Exception as e:
                    logger.error(f"Erreur lors du décodage de la pièce jointe: {str(e)}")
                    raise BadRequestError(f"Format de pièce jointe invalide: {str(e)}")
                
                # Déterminer le type MIME approprié selon l'extension
                if filename.lower().endswith('.xlsx'):
                    content_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                elif filename.lower().endswith('.xls'):
                    content_type = 'application/vnd.ms-excel'
                else:
                    content_type = 'application/octet-stream'
                
                # Créer la pièce jointe
                attachment_part = MIMEApplication(file_data)
                attachment_part.add_header('Content-Disposition', 'attachment', filename=filename)
                attachment_part.add_header('Content-Type', content_type)
                message.attach(attachment_part)
                
                logger.info(f"Pièce jointe '{filename}' ajoutée au message")
            elif os.path.exists(filename):
                # Si le contenu n'est pas fourni mais que le fichier existe, le lire
                with open(filename, 'rb') as file:
                    file_data = file.read()
                
                # Déterminer le type MIME approprié selon l'extension
                if filename.lower().endswith('.xlsx'):
                    content_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                elif filename.lower().endswith('.xls'):
                    content_type = 'application/vnd.ms-excel'
                else:
                    content_type = 'application/octet-stream'
                
                # Créer la pièce jointe
                attachment_part = MIMEApplication(file_data)
                attachment_part.add_header('Content-Disposition', 'attachment', filename=os.path.basename(filename))
                attachment_part.add_header('Content-Type', content_type)
                message.attach(attachment_part)
                
                logger.info(f"Pièce jointe '{filename}' ajoutée au message")
        
        return message
    
    async def send_message(self, access_token: Union[str, Dict], recipient: str, subject: Optional[str], message_text: str,
                       cc: Optional[List[str]] = None, bcc: Optional[List[str]] = None,
                       html_content: Optional[str] = None,
                       excel_attachment: Optional[Dict[str, str]] = None,
                       sender: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        """
        Envoie un email via SMTP
        
        Args:
            access_token: Peut contenir des informations d'authentification SMTP spécifiques
            recipient: Adresse email du destinataire
            subject: Sujet de l'email
            message_text: Contenu texte de l'email
            cc: Liste des destinataires en copie
            bcc: Liste des destinataires en copie cachée
            html_content: Contenu HTML de l'email (optionnel)
            excel_attachment: Informations sur la pièce jointe Excel (optionnel)
            sender: Adresse email de l'expéditeur (optionnel, utilise la valeur par défaut si non fourni)
            **kwargs: Arguments supplémentaires
            
        Returns:
            Dictionnaire contenant les informations sur l'envoi
        """
        try:
            # Récupérer la configuration SMTP
            smtp_config = self.get_smtp_config(access_token)
            
            # Vérifier que les informations d'authentification sont disponibles
            if not smtp_config.get('username') or not smtp_config.get('password'):
                raise BadRequestError("Informations d'authentification SMTP manquantes")
            
            # Utiliser l'expéditeur fourni ou celui par défaut
            sender_email = sender or smtp_config.get('default_sender') or smtp_config.get('username')
            
            # Créer le message
            message = self.create_message(
                sender=sender_email,
                to=recipient,
                subject=subject or "Message sans sujet",
                message_text=message_text,
                cc=cc,
                bcc=bcc,
                html_content=html_content,
                excel_attachment=excel_attachment
            )
            
            # Préparer la liste des destinataires
            recipients = [recipient]
            if cc:
                recipients.extend(cc if isinstance(cc, list) else [cc])
            if bcc:
                recipients.extend(bcc if isinstance(bcc, list) else [bcc])
            
            # Connexion au serveur SMTP
            try:
                if smtp_config.get('use_ssl', False):
                    server = smtplib.SMTP_SSL(
                        host=smtp_config.get('host'),
                        port=smtp_config.get('port', 465)
                    )
                else:
                    server = smtplib.SMTP(
                        host=smtp_config.get('host'),
                        port=smtp_config.get('port', 587)
                    )
                    
                    # Utiliser TLS si configuré
                    if smtp_config.get('use_tls', True):
                        server.starttls()
                
                # Authentification
                server.login(
                    user=smtp_config.get('username'),
                    password=smtp_config.get('password')
                )
                
                # Envoi du message
                logger.info(f"Tentative d'envoi d'email à {recipient} avec le sujet '{subject}'")
                server.sendmail(
                    from_addr=sender_email,
                    to_addrs=recipients,
                    msg=message.as_string()
                )
                
                # Fermeture de la connexion
                server.quit()
                
                logger.info(f"Email envoyé avec succès à {recipient}")
                return {
                    'success': True,
                    'message_id': f"smtp-{hash(recipient)}-{hash(subject)}",
                    'recipient': recipient
                }
                
            except smtplib.SMTPAuthenticationError as e:
                logger.error(f"Erreur d'authentification SMTP: {str(e)}")
                raise UnauthorizedError(f"Échec de l'authentification SMTP: {str(e)}")
                
            except smtplib.SMTPException as e:
                logger.error(f"Erreur SMTP: {str(e)}")
                raise BadRequestError(f"Erreur lors de l'envoi de l'email via SMTP: {str(e)}")
                
        except Exception as e:
            error_message = str(e)
            logger.error(f"Erreur détaillée lors de l'envoi de l'email via SMTP: {error_message}")
            
            if isinstance(e, (BadRequestError, UnauthorizedError)):
                raise
            else:
                raise BadRequestError(f"Erreur lors de l'envoi de l'email via SMTP: {error_message}")
