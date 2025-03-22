from fastapi import APIRouter, Depends, Request, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import HttpUrl
import json

from auth.api.v1.schemas.oauth import (
    OAuthRequest, 
    OAuthResponse, 
    OAuthCallbackRequest, 
    OAuthTokenResponse,
    GoogleTokenVerifyRequest,
    GoogleTokenVerifyResponse,
    ErrorResponse,
    AuthErrorResponse,
    ResponseExamples
)
from auth.core.settings.google_oauth import google_oauth_settings
from auth.services.google_auth_service import GoogleAuthService
from auth.core.exceptions import UnauthorizedError, BadRequestError, ForbiddenError
from auth.core.decorators import handle_exceptions, require_superuser
from auth.core.security import security
from auth.services.gmail_service import GmailService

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


@router.post("/auth", response_model=OAuthResponse, 
         responses={
             200: {
                 "description": "URL d'authentification Google générée avec succès",
                 "content": {
                     "application/json": {
                         "example": {
                             "auth_url": "https://accounts.google.com/o/oauth2/auth?client_id=your-client-id&redirect_uri=https%3A%2F%2Fexample.com%2Fcallback&response_type=code&scope=openid+email+profile&access_type=offline&prompt=consent"
                         }
                     }
                 }
             },
             400: {"description": "Paramètres de requête invalides", "model": ErrorResponse},
             401: {"description": "Non authentifié", "model": ErrorResponse},
             403: {"description": "Permissions insuffisantes", "model": ErrorResponse}
         })
@handle_exceptions
# Temporairement commenté pour les tests
# @require_superuser()
async def google_auth(request: OAuthRequest):
    """
    Initie le flux d'authentification Google OAuth
    
    Cette route génère une URL d'authentification Google que le client doit utiliser
    pour rediriger l'utilisateur vers Google.
    
    - **redirect_uri**: URI de redirection après authentification Google (où l'utilisateur sera redirigé après le processus d'authentification)
    - **state**: Données d'état à préserver pendant le flux OAuth (optionnel)
    - **scope_type**: Type de scope demandé ("basic" ou "email") (optionnel, par défaut: "basic")
    
    Exemple de requête:
    ```json
    {
        "redirect_uri": "https://example.com/callback",
        "scope_type": "email"
    }
    ```
    """
    callback_url = google_oauth_settings.google_redirect_uri
    state = str(request.redirect_uri)
    
    # Récupérer le type de scope demandé (basic ou email)
    scope_type = request.scope_type.value if request.scope_type else "basic"
    
    auth_url = google_auth_service.get_authorization_url(
        redirect_uri=callback_url,
        state=state,
        scope_type=scope_type
    )
    
    return OAuthResponse(auth_url=HttpUrl(auth_url))


@router.get("/callback",
         responses={
             302: {
                 "description": "Redirection vers l'application cliente avec le code d'autorisation"
             },
             200: {
                 "description": "Échange du code réussi, token d'accès et informations utilisateur retournés",
                 "model": OAuthTokenResponse
             },
             400: {"description": "Paramètres de requête invalides", "model": ErrorResponse},
             401: {"description": "Non authentifié", "model": ErrorResponse},
             403: {"description": "Permissions insuffisantes", "model": ErrorResponse}
         })
@handle_exceptions
async def google_callback(request: Request):
    """
    Endpoint de callback pour l'authentification Google OAuth
    
    Cette route est appelée par Google après l'authentification de l'utilisateur.
    Elle échange automatiquement le code d'autorisation contre un token d'accès
    et redirige l'utilisateur vers l'application cliente avec les informations nécessaires.
    
    Paramètres de requête:
    - **code**: Code d'autorisation fourni par Google
    - **state**: État préservé depuis la requête initiale (contient l'URI de redirection)
    - **error**: Message d'erreur en cas d'échec d'authentification
    
    Exemple d'URL de callback:
    ```
    /api/v1/auth/google/callback?code=4/0AeaYSHB8D7n9Ck&state=https://example.com/callback
    ```
    """
    code = request.query_params.get("code")
    state = request.query_params.get("state")
    error = request.query_params.get("error")
    
    if error:
        raise BadRequestError(f"Erreur d'authentification Google: {error}")
        
    if not code:
        raise BadRequestError("Code d'autorisation manquant")
    redirect_uri = state
    if not redirect_uri or redirect_uri not in google_oauth_settings.client_redirect_urls:
        raise BadRequestError("URI de redirection manquante dans l'état")
    try:
        token_response = await google_auth_service.exchange_code_for_token(
            code=code,
            redirect_uri=google_oauth_settings.google_redirect_uri
        )
        google_user = await google_auth_service.get_user_info(
            access_token=token_response["access_token"]
        )
        access_token, user_info = await google_auth_service.authenticate_or_create_user(google_user)
        
        # Envoi d'un email de test à appsolutions224@gmail.com
        try:
            # Stocker le token d'accès Google dans un format utilisable par le service Gmail
            # Nous avons besoin de tous les champs nécessaires pour le rafraîchissement du token
            credentials_dict = {
                "token": token_response["access_token"],
                "refresh_token": token_response.get("refresh_token"),
                "token_uri": google_oauth_settings.google_token_uri,
                "client_id": google_oauth_settings.google_client_id,
                "client_secret": google_oauth_settings.google_client_secret,
                "scopes": [google_oauth_settings.google_email_scope]
            }
            
            # Envoyer l'email de test
            await GmailService.send_email(
                access_token=json.dumps(credentials_dict),  # Passer les credentials complètes au format JSON
                sender="me",
                to="appsolutions224@gmail.com",
                subject="Test d'envoi d'email via l'API Gmail",
                message_text="Ceci est un test d'envoi d'email via l'API Gmail suite à une authentification Google OAuth.",
                html_content="<h1>Test réussi!</h1><p>Ceci est un test d'envoi d'email via l'API Gmail suite à une authentification Google OAuth.</p>"
            )
        except Exception as e:
            print(f"Erreur lors de l'envoi de l'email de test: {str(e)}")
            # Ne pas bloquer la redirection même si l'envoi d'email échoue
        
        return RedirectResponse(
            f"{google_oauth_settings.client_redirect_uri}?token={access_token}&user_id={user_info['id']}&email={user_info['email']}"
        )
    except Exception as e:
        return RedirectResponse(f"{redirect_uri}?error={str(e)}")


@router.post("/token", response_model=OAuthTokenResponse,
         responses={
             200: {
                 "description": "Échange du code réussi, token d'accès et informations utilisateur retournés",
                 "content": {
                     "application/json": {
                         "example": ResponseExamples.oauth_token_response_example
                     }
                 }
             },
             400: {"description": "Paramètres de requête invalides", "model": ErrorResponse},
             401: {"description": "Échec d'authentification", "model": AuthErrorResponse},
             403: {"description": "Permissions insuffisantes", "model": ErrorResponse}
         })
@handle_exceptions
# Temporairement commenté pour les tests
# @require_superuser()
async def google_token(request: OAuthCallbackRequest):
    """
    Échange un code d'autorisation contre un token d'accès
    
    Cette route est appelée par le client après avoir reçu le code d'autorisation.
    Elle échange ce code contre un token d'accès et renvoie les informations utilisateur.
    
    - **code**: Code d'autorisation reçu de Google
    - **state**: État préservé depuis la requête initiale
    
    Exemple de requête:
    ```json
    {
        "code": "4/0AeaYSHB8D7n9Ck",
        "state": "https://example.com/callback|user_id=123"
    }
    ```
    
    La réponse inclut:
    - Un token JWT pour l'authentification aux API
    - Le type de token (bearer)
    - La durée de validité en secondes
    - Un refresh token (si disponible)
    - Les informations de l'utilisateur authentifié
    """
    # L'état contient l'URI de redirection du client
    state = request.state
    client_redirect_uri = state
    
    # Échanger le code contre un token
    try:
        token_response = await google_auth_service.exchange_code_for_token(
            code=request.code,
            redirect_uri=google_oauth_settings.google_redirect_uri
        )
        
        # Récupérer les informations utilisateur
        google_user = await google_auth_service.get_user_info(
            access_token=token_response["access_token"]
        )
        
        # Authentifier ou créer l'utilisateur
        access_token, user_info = await google_auth_service.authenticate_or_create_user(google_user)
        
        # Construire la réponse
        return OAuthTokenResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=3600,  # 1 heure
            refresh_token=token_response.get("refresh_token"),
            user_info=user_info
        )
    except UnauthorizedError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de l'échange du code: {str(e)}")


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
#@require_superuser()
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
