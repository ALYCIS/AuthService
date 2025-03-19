from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from auth.api.v1.schemas.gmail import SendEmailRequest, SendEmailResponse
from auth.api.v1.schemas.common import ErrorResponse
from auth.core.exceptions import BadRequestError, UnauthorizedError
from auth.core.decorators import handle_exceptions
from auth.services.gmail_service import GmailService
from auth.services.auth_service import AuthService
from auth.services.user_service import UserService

router = APIRouter(tags=["gmail"])
security = HTTPBearer()
auth_service = AuthService()
user_service = UserService()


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
    credentials: HTTPAuthorizationCredentials = Depends(security)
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
    # # Récupérer les informations du token déjà vérifiées par le middleware
    # payload = request.state.token_data
    #
    # # Récupérer l'utilisateur
    # user_id = payload.get("sub")
    # user = await user_service.get_user_by_id(user_id)
    #
    # if not user:
    #     raise UnauthorizedError("Utilisateur non trouvé")
    #
    # # Récupérer le token Google de l'utilisateur
    # google_token = user.get("google_token")
    #
    # if not google_token:
    #     raise UnauthorizedError("Aucun token Google associé à cet utilisateur")
    #
    # Envoyer l'email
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
