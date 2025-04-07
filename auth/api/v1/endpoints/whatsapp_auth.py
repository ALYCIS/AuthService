import logging
from urllib.parse import urlsplit

from fastapi import APIRouter, Request, HTTPException, Depends
from fastapi.responses import RedirectResponse
from pydantic import HttpUrl

from auth.api.v1.schemas.oauth import (
    OAuthRequest, 
    OAuthResponse, 
    OAuthCallbackRequest, 
    OAuthTokenResponse
)
from auth.api.v1.schemas.common import ErrorResponse, AuthErrorResponse, ResponseExamples
from auth.core.security import security
from auth.core.settings.whatsapp import whatsapp_settings
from auth.services.whatsapp_auth_service import WhatsAppAuthService
from auth.core.exceptions import UnauthorizedError, BadRequestError
from auth.core.decorators import handle_exceptions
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

# L'endpoint token est maintenant géré par OAuthBaseRouter

# Ancien endpoint token, maintenant supprimé
# @router.post("/token", response_model=OAuthTokenResponse,
# responses={
#             200: {
#                 "description": "Échange du code réussi, token d'accès et informations utilisateur retournés",
#                 "content": {
#                     "application/json": {
#                         "example": ResponseExamples.oauth_token_response_example
#                     }
#                 }
#             },
#             400: {"description": "Paramètres de requête invalides", "model": ErrorResponse},
#             401: {"description": "Échec d'authentification", "model": AuthErrorResponse},
#             403: {"description": "Permissions insuffisantes", "model": ErrorResponse}
#         })
# @handle_exceptions
# async def whatsapp_token(request: OAuthCallbackRequest):
#     """
#     Échange un code d'autorisation contre un token d'accès
#     
#     Cette route est appelée par le client après avoir reçu le code d'autorisation.
#     Elle échange ce code contre un token d'accès et renvoie les informations utilisateur.
#     
#     - **code**: Code d'autorisation reçu de Facebook
#     - **state**: État préservé depuis la requête initiale
#     
#     Exemple de requête:
#     ```json
#     {
#         "code": "4/0AeaYSHB8D7n9Ck",
#         "state": "https://example.com/callback|user_id=123"
#     }
#     ```
#     
#     La réponse inclut:
#     - Un token JWT pour l'authentification aux API
#     - Le type de token (bearer)
#     - La durée de validité en secondes
#     - Un refresh token (si disponible)
#     - Les informations de l'utilisateur authentifié
#     """
#     # Échanger le code contre un token
#     token_response = await whatsapp_auth_service.exchange_code_for_token(
#         code=request.code,
#         redirect_uri=whatsapp_settings.whatsapp_redirect_uri
#     )
#     
#     # Récupérer les informations utilisateur
#     whatsapp_user = await whatsapp_auth_service.get_user_info(
#         access_token=token_response["access_token"]
#     )
#     
#     # Extraire l'URL client de l'état
#     state_parts = request.state.split("|", 1)
#     client_url = state_parts[0]
#     
#     # Authentifier ou créer l'utilisateur et stocker le token dans Redis
#     redis_token_id, redis_user_id, access_token = await whatsapp_auth_service.authenticate_or_create_user(
#         whatsapp_user,
#         client_url,
#         token_response
#     )
#     
#     # Préparer la réponse
#     return OAuthTokenResponse(
#         access_token=access_token,
#         token_type="bearer",
#         expires_in=token_response.get("expires_in", 3600),
#         refresh_token=token_response.get("refresh_token"),
#         user=whatsapp_user
#     )
