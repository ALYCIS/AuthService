import logging
from fastapi import APIRouter, Depends, Request

from auth.api.v1.schemas.whatsapp import SendWhatsAppRequest, SendWhatsAppResponse
from auth.api.v1.schemas.common import ErrorResponse
from auth.core.decorators import handle_exceptions
from auth.core.security import security
from auth.services.messaging_factory import get_messaging_service, WHATSAPP_PROVIDER


router = APIRouter(tags=["whatsapp"])
logger = logging.getLogger(__name__)
messaging_service = get_messaging_service()


@router.post("/send", response_model=SendWhatsAppResponse,
         responses={
             200: {
                 "description": "Message WhatsApp envoyé avec succès",
                 "content": {
                     "application/json": {
                         "example": {
                             "success": True,
                             "message_id": "wamid.HBgLMTIzNDU2Nzg5MDEVAgARGBJDQTRCQTBCOUQyMUU0RTcyQQA=",
                             "details": {
                                 "messaging_product": "whatsapp",
                                 "contacts": [{"input": "123456789", "wa_id": "123456789"}],
                                 "messages": [{"id": "wamid.HBgLMTIzNDU2Nzg5MDEVAgARGBJDQTRCQTBCOUQyMUU0RTcyQQA="}]
                             }
                         }
                     }
                 }
             },
             400: {"description": "Paramètres de requête invalides", "model": ErrorResponse},
             401: {"description": "Non authentifié ou token sans permissions WhatsApp", "model": ErrorResponse},
             403: {"description": "Permissions insuffisantes", "model": ErrorResponse}
         })
@handle_exceptions
async def send_whatsapp(
    request: Request,
    whatsapp_request: SendWhatsAppRequest,
    token: str = Depends(security)
):
    # Convertir la pièce jointe Excel du format Pydantic au format dict
    excel_attachment = None
    if whatsapp_request.excel_attachment:
        excel_attachment = {
            "filename": whatsapp_request.excel_attachment.filename,
            "content": whatsapp_request.excel_attachment.content
        }
    
    result = await messaging_service.send_message_with_cached_token(
        provider_name=WHATSAPP_PROVIDER,
        token_id=request.state.token_data["token_id"],
        recipient=whatsapp_request.phone_number,
        message_text=whatsapp_request.message,
        excel_attachment=excel_attachment
    )
    
    # Extraire l'ID du message à partir de la réponse
    message_id = None
    if result.get("messages") and len(result.get("messages")) > 0:
        message_id = result.get("messages")[0].get("id")
    
    return SendWhatsAppResponse(
        success=True,
        message_id=message_id,
        details=result
    )
