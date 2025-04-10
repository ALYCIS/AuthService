import logging

from fastapi import APIRouter
from auth.api.v1.schemas.common import ErrorResponse
from auth.core.settings.whatsapp import whatsapp_settings
from auth.services.whatsapp_auth_service import WhatsAppAuthService
from auth.api.v1.endpoints.oauth_base import OAuthBaseRouter

logger = logging.getLogger(__name__)

router = APIRouter(
    tags=["whatsapp-auth"],
    responses={
        404: {"description": "Not found", "model": ErrorResponse},
        401: {"description": "Non authentifié", "model": ErrorResponse},
        403: {"description": "Permissions insuffisantes", "model": ErrorResponse},
        500: {"description": "Erreur serveur", "model": ErrorResponse}
    }
)

whatsapp_auth_service = WhatsAppAuthService()

# Créer le routeur OAuth pour WhatsApp
oauth_router = OAuthBaseRouter(
    router=router,
    oauth_service=whatsapp_auth_service,
    settings=whatsapp_settings,
    provider_name="WhatsApp"
)
