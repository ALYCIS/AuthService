import logging

from fastapi import APIRouter

from auth.api.v1.schemas.oauth import (
    GoogleTokenVerifyRequest,
    GoogleTokenVerifyResponse
)
from auth.api.v1.schemas.common import ErrorResponse, ResponseExamples
from auth.core.settings.google_oauth import google_oauth_settings
from auth.services.google_auth_service import GoogleAuthService
from auth.core.exceptions import UnauthorizedError
from auth.core.decorators import handle_exceptions
from auth.api.v1.endpoints.oauth_base import OAuthBaseRouter

logger = logging.getLogger(__name__)

router = APIRouter(
    tags=["google-auth"],
    responses={
        404: {"description": "Not found", "model": ErrorResponse},
        401: {"description": "Non authentifié", "model": ErrorResponse},
        403: {"description": "Permissions insuffisantes", "model": ErrorResponse},
        500: {"description": "Erreur serveur", "model": ErrorResponse}
    }
)

google_auth_service = GoogleAuthService()

# Créer le routeur OAuth pour Google
oauth_router = OAuthBaseRouter(
    router=router,
    oauth_service=google_auth_service,
    settings=google_oauth_settings,
    provider_name="Google"
)

@router.post("/token/verify", response_model=GoogleTokenVerifyResponse,
         responses={
             200: {
                 "description": "Résultat de la vérification du token",
                 "content": {
                     "application/json": {
                         "examples": {
                             "valid": {
                                 "summary": "Token valide",
                                 "value": ResponseExamples.google_token_verify_valid_example
                             },
                             "invalid": {
                                 "summary": "Token invalide",
                                 "value": ResponseExamples.google_token_verify_invalid_example
                             }
                         }
                     }
                 }
             },
             401: {"description": "Non authentifié", "model": ErrorResponse},
             403: {"description": "Permissions insuffisantes", "model": ErrorResponse}
         })
@handle_exceptions
async def verify_google_token(request: GoogleTokenVerifyRequest):
    """
    Vérifie un ID token Google
    
    Cette route permet de vérifier la validité d'un ID token Google
    et renvoie les informations utilisateur contenues dans le token.
    
    - **id_token**: Token d'identification Google à vérifier
    
    Exemple de requête:
    ```json
    {
        "id_token": "eyJhbGciOiJSUzI1NiIsImtpZCI6IjFiZDY4NWY1ZThmMzc..."
    }
    ```
    
    La réponse indique si le token est valide et, si c'est le cas,
    inclut les informations utilisateur extraites du token.
    """
    try:
        user_info = google_auth_service.verify_id_token(request.id_token)
        return GoogleTokenVerifyResponse(valid=True, user_info=user_info, error=None)
    except UnauthorizedError as e:
        return GoogleTokenVerifyResponse(valid=False, error=str(e), user_info=None)
