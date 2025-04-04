import logging
from fastapi import APIRouter, Depends, Request

from auth.api.v1.schemas.gmail import SendEmailRequest, SendEmailResponse
from auth.api.v1.schemas.common import ErrorResponse
from auth.core.decorators import handle_exceptions
from auth.core.security import security
from auth.services.messaging_factory import get_messaging_service, GMAIL_PROVIDER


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
             401: {"description": "Non authentifié ou token sans permissions Gmail", "model": ErrorResponse},
             403: {"description": "Permissions insuffisantes", "model": ErrorResponse}
         })
@handle_exceptions
async def send_email(
    request: Request,
    email_request: SendEmailRequest,
    token: str = Depends(security)
):
    # Convertir la pièce jointe Excel du format Pydantic au format dict
    excel_attachment = None
    if email_request.excel_attachment:
        excel_attachment = {
            "filename": email_request.excel_attachment.filename,
            "content": email_request.excel_attachment.content
        }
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
    return SendEmailResponse(
        success=True,
        message_id=result.get("id"),
        details=result
    )
