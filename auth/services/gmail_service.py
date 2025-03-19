import base64
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from typing import Dict, List, Optional, Any

from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials

from auth.core.exceptions import BadRequestError, UnauthorizedError


class GmailService:
    """
    Service pour gérer l'envoi d'emails via l'API Gmail
    """
    
    @staticmethod
    def create_gmail_service(access_token: str):
        """
        Crée un service Gmail à partir d'un token d'accès
        
        Args:
            access_token: Token d'accès Google avec les permissions Gmail
            
        Returns:
            Service Gmail
            
        Raises:
            UnauthorizedError: Si le token n'a pas les permissions nécessaires
        """
        try:
            creds = Credentials(token=access_token)
            service = build('gmail', 'v1', credentials=creds)
            return service
        except Exception as e:
            raise UnauthorizedError(f"Impossible de créer le service Gmail: {str(e)}")
    
    @staticmethod
    def create_message(sender: str, to: str, subject: str, message_text: str, 
                      cc: Optional[List[str]] = None, bcc: Optional[List[str]] = None, 
                      html_content: Optional[str] = None,
                      excel_attachment: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        """
        Crée un message email au format attendu par l'API Gmail
        
        Args:
            sender: Adresse email de l'expéditeur
            to: Adresse(s) email du/des destinataire(s)
            subject: Sujet de l'email
            message_text: Contenu texte de l'email
            cc: Liste des destinataires en copie
            bcc: Liste des destinataires en copie cachée
            html_content: Contenu HTML de l'email (optionnel)
            
        Returns:
            Message au format attendu par l'API Gmail
        """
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
            
        # Encoder le message en base64 pour l'API Gmail
        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
        return {'raw': raw_message}
    
    @staticmethod
    async def send_email(access_token: str, sender: str, to: str, subject: str, message_text: str,
                        cc: Optional[List[str]] = None, bcc: Optional[List[str]] = None,
                        html_content: Optional[str] = None,
                        excel_attachment: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        """
        Envoie un email via l'API Gmail
        
        Args:
            access_token: Token d'accès Google avec les permissions Gmail
            sender: Adresse email de l'expéditeur
            to: Adresse(s) email du/des destinataire(s)
            subject: Sujet de l'email
            message_text: Contenu texte de l'email
            cc: Liste des destinataires en copie
            bcc: Liste des destinataires en copie cachée
            html_content: Contenu HTML de l'email (optionnel)
            
        Returns:
            Réponse de l'API Gmail
            
        Raises:
            UnauthorizedError: Si le token n'a pas les permissions nécessaires
            BadRequestError: Si l'envoi de l'email échoue
        """
        try:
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
            result = service.users().messages().send(userId='me', body=message).execute()
            return result
        except Exception as e:
            if "insufficient permission" in str(e).lower():
                raise UnauthorizedError("Le token n'a pas les permissions nécessaires pour envoyer des emails")
            else:
                raise BadRequestError(f"Erreur lors de l'envoi de l'email: {str(e)}")
