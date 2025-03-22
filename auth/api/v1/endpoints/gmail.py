import logging
from fastapi import APIRouter, Depends, Request, Path
from fastapi.security import HTTPBearer

from auth.api.v1.schemas.gmail import SendEmailRequest, SendEmailResponse
from auth.api.v1.schemas.common import ErrorResponse
from auth.core.exceptions import BadRequestError, UnauthorizedError, NotFoundError
from auth.core.decorators import handle_exceptions, require_superuser
from auth.core.security import security
from auth.services.gmail_service import GmailService
from auth.services.auth_service import AuthService
from auth.services.user_service import UserService


router = APIRouter(tags=["gmail"])
http_security = HTTPBearer()
auth_service = AuthService()
user_service = UserService()
logger = logging.getLogger(__name__)


@router.post("/send", response_model=SendEmailResponse,
         responses={
             200: {
                 "description": "Email envoyé avec succès",
                 "content": {
                     "application/json": {
                         "example": {
                             "success": True,
                             "message_id": "1234567890abcdef",
                             "details": {
                                 "id": "1234567890abcdef",
                                 "threadId": "1234567890abcdef",
                                 "labelIds": ["SENT"]
                             }
                         }
                     }
                 }
             },
             400: {"description": "Paramètres de requête invalides", "model": ErrorResponse},
             401: {"description": "Non authentifié ou token sans permissions Gmail", "model": ErrorResponse},
             403: {"description": "Permissions insuffisantes", "model": ErrorResponse}
         })
@handle_exceptions
async def send_email(
    request: Request,
    email_request: SendEmailRequest,
    token: str = Depends(security)
):
    """
    Envoie un email via l'API Gmail
    
    Cette route permet d'envoyer un email en utilisant l'API Gmail.
    Le token d'accès doit avoir les permissions nécessaires (scope gmail.send).
    
    - **to**: Adresse(s) email du/des destinataire(s), séparées par des virgules
    - **subject**: Sujet de l'email
    - **message**: Contenu texte de l'email
    - **cc**: Liste des destinataires en copie (optionnel)
    - **bcc**: Liste des destinataires en copie cachée (optionnel)
    - **html_content**: Contenu HTML de l'email (optionnel)
    - **excel_attachment**: Pièce jointe Excel (uniquement .xlsx ou .xls, optionnel)
    
    Exemple de requête:
    ```json
    {
        "to": "destinataire@example.com",
        "subject": "Test d'envoi d'email",
        "message": "Ceci est un test d'envoi d'email via l'API Gmail",
        "html_content": "<h1>Test</h1><p>Ceci est un test d'envoi d'email via l'API Gmail</p>",
        "excel_attachment": {
            "filename": "rapport.xlsx",
            "content": "UEsDBBQAAAgIAMRn+VQ..." // Contenu encodé en base64
        }
    }
    ```
    """
    try:
        # Convertir la pièce jointe Excel du format Pydantic au format dict
        excel_attachment = None
        if email_request.excel_attachment:
            excel_attachment = {
                "filename": email_request.excel_attachment.filename,
                "content": email_request.excel_attachment.content
            }
        
        result = await GmailService.send_email(
            access_token=request.state.token_data,
            sender="me",  # 'me' est une valeur spéciale reconnue par l'API Gmail pour désigner l'utilisateur propriétaire du token
            to=email_request.to,
            subject=email_request.subject,
            message_text=email_request.message,
            cc=email_request.cc,
            bcc=email_request.bcc,
            html_content=email_request.html_content,
            excel_attachment=excel_attachment
        )
        
        return SendEmailResponse(
            success=True,
            message_id=result.get("id"),
            details=result
        )
    except Exception as e:
        if "insufficient permission" in str(e).lower():
            raise UnauthorizedError("Le token Google n'a pas les permissions nécessaires pour envoyer des emails. Assurez-vous d'utiliser le scope 'email' lors de l'authentification.")
        elif "Invalid filename" in str(e) or "Le fichier doit être au format Excel" in str(e):
            raise BadRequestError("Le fichier joint doit être au format Excel (.xlsx ou .xls)")
        else:
            raise BadRequestError(f"Erreur lors de l'envoi de l'email: {str(e)}")


@router.post("/send-with-cached-token/{user_id}", response_model=SendEmailResponse,
         responses={
             200: {
                 "description": "Email envoyé avec succès",
                 "content": {
                     "application/json": {
                         "example": {
                             "success": True,
                             "message_id": "1234567890abcdef",
                             "details": {
                                 "id": "1234567890abcdef",
                                 "threadId": "1234567890abcdef",
                                 "labelIds": ["SENT"]
                             }
                         }
                     }
                 }
             },
             400: {"description": "Paramètres de requête invalides", "model": ErrorResponse},
             401: {"description": "Non authentifié", "model": ErrorResponse},
             403: {"description": "Permissions insuffisantes", "model": ErrorResponse},
             404: {"description": "Token non trouvé pour l'utilisateur", "model": ErrorResponse}
         })
@handle_exceptions
async def send_email_with_cached_token(
    request: Request,
    email_request: SendEmailRequest,
    user_id: str = Path(..., description="ID de l'utilisateur dont on veut utiliser le token"),
    token: str = Depends(security)
):
    """
    Envoie un email via l'API Gmail en utilisant le token stocké dans Redis
    
    Cette route permet d'envoyer un email en utilisant le token Google stocké dans Redis
    pour un utilisateur spécifique. L'utilisateur doit être authentifié et avoir les permissions
    nécessaires pour utiliser le token de l'utilisateur spécifié.
    
    - **user_id**: ID de l'utilisateur dont on veut utiliser le token
    - **to**: Adresse(s) email du/des destinataire(s), séparées par des virgules
    - **subject**: Sujet de l'email
    - **message**: Contenu texte de l'email
    - **cc**: Liste des destinataires en copie (optionnel)
    - **bcc**: Liste des destinataires en copie cachée (optionnel)
    - **html_content**: Contenu HTML de l'email (optionnel)
    - **excel_attachment**: Pièce jointe Excel (uniquement .xlsx ou .xls, optionnel)
    
    Nécessite une authentification avec un token JWT valide.
    L'utilisateur ne peut utiliser que son propre token, sauf s'il est superutilisateur.
    """
    # Vérifier que l'utilisateur a le droit d'utiliser ce token
    current_user = request.state.token_data["sub"]
    if str(current_user) != user_id:
        # Si ce n'est pas son propre token, vérifier s'il est superutilisateur
        # Cette vérification sera faite par le décorateur require_superuser
        return await send_email_with_cached_token_as_admin(request=request, email_request=email_request, user_id=user_id, token=token)
    
    try:
        # Convertir la pièce jointe Excel du format Pydantic au format dict
        excel_attachment = None
        if email_request.excel_attachment:
            excel_attachment = {
                "filename": email_request.excel_attachment.filename,
                "content": email_request.excel_attachment.content
            }
        
        # Vérifier que le fichier est bien au format Excel (.xlsx ou .xls)
        if excel_attachment and not (excel_attachment["filename"].lower().endswith(".xlsx") or 
                                   excel_attachment["filename"].lower().endswith(".xls")):
            raise BadRequestError("Le fichier joint doit être au format Excel (.xlsx ou .xls)")
        
        # Envoyer l'email en utilisant le token stocké dans Redis
        result = await GmailService.send_email_with_cached_token(
            user_id=user_id,
            sender="me",  # 'me' est une valeur spéciale reconnue par l'API Gmail pour désigner l'utilisateur propriétaire du token
            to=email_request.to,
            subject=email_request.subject,
            message_text=email_request.message,
            cc=email_request.cc,
            bcc=email_request.bcc,
            html_content=email_request.html_content,
            excel_attachment=excel_attachment
        )
        
        logger.info(f"Email envoyé avec succès via le token stocké pour l'utilisateur {user_id}")
        
        return SendEmailResponse(
            success=True,
            message_id=result.get("id"),
            details=result
        )
    except NotFoundError as e:
        # Gérer spécifiquement l'erreur de token non trouvé
        logger.error(f"Token non trouvé pour l'utilisateur {user_id}: {str(e)}")
        raise
    except Exception as e:
        error_message = str(e)
        logger.error(f"Erreur lors de l'envoi de l'email avec token stocké: {error_message}")
        
        if "insufficient permission" in error_message.lower():
            raise UnauthorizedError("Le token Google n'a pas les permissions nécessaires pour envoyer des emails. Assurez-vous d'utiliser le scope 'gmail.send' lors de l'authentification.")
        elif "Invalid filename" in error_message or "Le fichier doit être au format Excel" in error_message:
            raise BadRequestError("Le fichier joint doit être au format Excel (.xlsx ou .xls)")
        else:
            raise BadRequestError(f"Erreur lors de l'envoi de l'email: {error_message}")


@router.post("/admin/send-with-cached-token/{user_id}", response_model=SendEmailResponse, include_in_schema=False)
@handle_exceptions
@require_superuser()
async def send_email_with_cached_token_as_admin(
    request: Request,
    email_request: SendEmailRequest,
    user_id: str = Path(..., description="ID de l'utilisateur dont on veut utiliser le token"),
    token: str = Depends(security)
):
    """
    Endpoint administrateur pour envoyer un email en utilisant le token stocké d'un utilisateur
    
    Nécessite des droits superutilisateur.
    """
    try:
        # Convertir la pièce jointe Excel du format Pydantic au format dict
        excel_attachment = None
        if email_request.excel_attachment:
            excel_attachment = {
                "filename": email_request.excel_attachment.filename,
                "content": email_request.excel_attachment.content
            }
        
        # Vérifier que le fichier est bien au format Excel (.xlsx ou .xls)
        if excel_attachment and not (excel_attachment["filename"].lower().endswith(".xlsx") or 
                                   excel_attachment["filename"].lower().endswith(".xls")):
            raise BadRequestError("Le fichier joint doit être au format Excel (.xlsx ou .xls)")
        
        # Envoyer l'email en utilisant le token stocké dans Redis
        result = await GmailService.send_email_with_cached_token(
            user_id=user_id,
            sender="me",  # 'me' est une valeur spéciale reconnue par l'API Gmail pour désigner l'utilisateur propriétaire du token
            to=email_request.to,
            subject=email_request.subject,
            message_text=email_request.message,
            cc=email_request.cc,
            bcc=email_request.bcc,
            html_content=email_request.html_content,
            excel_attachment=excel_attachment
        )
        
        logger.info(f"Email envoyé avec succès via le token stocké pour l'utilisateur {user_id} (par un admin)")
        
        return SendEmailResponse(
            success=True,
            message_id=result.get("id"),
            details=result
        )
    except NotFoundError as e:
        # Gérer spécifiquement l'erreur de token non trouvé
        logger.error(f"Token non trouvé pour l'utilisateur {user_id}: {str(e)}")
        raise
    except Exception as e:
        error_message = str(e)
        logger.error(f"Erreur lors de l'envoi de l'email avec token stocké (par un admin): {error_message}")
        
        if "insufficient permission" in error_message.lower():
            raise UnauthorizedError("Le token Google n'a pas les permissions nécessaires pour envoyer des emails. Assurez-vous d'utiliser le scope 'gmail.send' lors de l'authentification.")
        elif "Invalid filename" in error_message or "Le fichier doit être au format Excel" in error_message:
            raise BadRequestError("Le fichier joint doit être au format Excel (.xlsx ou .xls)")
        else:
            raise BadRequestError(f"Erreur lors de l'envoi de l'email: {error_message}")
