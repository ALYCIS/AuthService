import logging
from fastapi import APIRouter, Depends, Request, Path
from fastapi.security import HTTPBearer

from auth.api.v1.schemas.gmail import SendEmailRequest, SendEmailResponse
from auth.api.v1.schemas.common import ErrorResponse
from auth.core.decorators import handle_exceptions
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
    # Convertir la pièce jointe Excel du format Pydantic au format dict
    excel_attachment = None
    if email_request.excel_attachment:
        excel_attachment = {
            "filename": email_request.excel_attachment.filename,
            "content": email_request.excel_attachment.content
        }
    result = await GmailService.send_email_with_cached_token(
        token_id=request.state.token_data["token_id"],
        sender="me",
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
