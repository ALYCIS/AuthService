import logging
from fastapi import APIRouter, Depends, Request, HTTPException

from auth.api.v1.schemas.gmail import SendEmailRequest, SendEmailResponse, EmailProviderType
from auth.api.v1.schemas.common import ErrorResponse
from auth.core.decorators import handle_exceptions
from auth.core.security import security
from auth.services.messaging_factory import get_messaging_service, GMAIL_PROVIDER, SMTP_PROVIDER
from auth.core.settings.smtp import smtp_settings


router = APIRouter(tags=["gmail"])
logger = logging.getLogger(__name__)
messaging_service = get_messaging_service()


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
             401: {"description": "Non authentifié ou token sans permissions", "model": ErrorResponse},
             403: {"description": "Permissions insuffisantes", "model": ErrorResponse},
             503: {"description": "Service non disponible", "model": ErrorResponse}
         })
@handle_exceptions
async def send_email(
    request: Request,
    email_request: SendEmailRequest,
    token: str = Depends(security)
):
    # Préparer la pièce jointe Excel si présente
    excel_attachment = None
    if email_request.excel_attachment:
        excel_attachment = {
            "filename": email_request.excel_attachment.filename,
            "content": email_request.excel_attachment.content
        }
    
    # Déterminer le fournisseur à utiliser
    provider_type = email_request.provider_type
    
    # Cas SMTP
    if provider_type == EmailProviderType.SMTP:
        # Vérifier que le service SMTP est activé
        if not smtp_settings.enabled:
            raise HTTPException(
                status_code=503, 
                detail="Le service SMTP n'est pas activé. Vérifiez la configuration."
            )
        
        # Utiliser le fournisseur SMTP
        logger.info(f"Envoi d'email via SMTP à {email_request.to}")
        result = await messaging_service.send_message(
            provider_name=SMTP_PROVIDER,
            # Pas besoin de token pour SMTP, utilise la config par défaut
            access_token=None,
            recipient=email_request.to,
            subject=email_request.subject,
            message_text=email_request.message,
            cc=email_request.cc,
            bcc=email_request.bcc,
            html_content=email_request.html_content,
            excel_attachment=excel_attachment
        )
    
    # Cas Gmail (OAuth)
    else:
        # Utiliser le fournisseur Gmail avec le token OAuth
        logger.info(f"Envoi d'email via Gmail OAuth à {email_request.to}")
        result = await messaging_service.send_message_with_cached_token(
            provider_name=GMAIL_PROVIDER,
            token_id=request.state.token_data["token_id"],
            recipient=email_request.to,
            subject=email_request.subject,
            message_text=email_request.message,
            cc=email_request.cc,
            bcc=email_request.bcc,
            html_content=email_request.html_content,
            excel_attachment=excel_attachment
        )
    
    # Formater la réponse
    return SendEmailResponse(
        success=True,
        message_id=result.get("id") or result.get("message_id"),
        details=result
    )
