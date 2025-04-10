import logging
from urllib.parse import urlsplit
from typing import Optional, Dict, Any, Type

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import HttpUrl

from auth.core.security import security
from auth.api.v1.schemas.oauth import (
    OAuthRequest, 
    OAuthResponse, 
    OAuthCallbackRequest, 
    OAuthTokenResponse
)
from auth.api.v1.schemas.common import ErrorResponse, AuthErrorResponse, ResponseExamples
from auth.services.oauth_base_service import OAuthBaseService
from auth.core.exceptions import BadRequestError
from auth.core.decorators import handle_exceptions

logger = logging.getLogger(__name__)


class OAuthBaseRouter:
    """
    Classe de base pour les endpoints d'authentification OAuth
    """
    def __init__(
        self, 
        router: APIRouter, 
        oauth_service: OAuthBaseService,
        settings: Any,
        provider_name: str,
        auth_endpoint: str = "/auth",
        callback_endpoint: str = "/callback",
        token_endpoint: str = "/token"
    ):
        """
        Initialise le routeur OAuth de base
        
        Args:
            router: Routeur FastAPI
            oauth_service: Service d'authentification OAuth
            settings: Configuration du fournisseur OAuth
            provider_name: Nom du fournisseur OAuth (ex: "Google", "WhatsApp")
            auth_endpoint: Endpoint pour l'authentification
            callback_endpoint: Endpoint pour le callback
            token_endpoint: Endpoint pour l'échange de token
        """
        self.router = router
        self.oauth_service = oauth_service
        self.settings = settings
        self.provider_name = provider_name
        
        # Enregistrer les endpoints
        self._register_auth_endpoint(auth_endpoint)
        self._register_callback_endpoint(callback_endpoint)
        self._register_token_endpoint(token_endpoint)
    
    def _register_auth_endpoint(self, endpoint: str):
        """
        Enregistre l'endpoint d'authentification
        
        Args:
            endpoint: Chemin de l'endpoint
        """
        @self.router.post(endpoint, response_model=OAuthResponse,
                         responses={
                             200: {
                                 "description": f"URL d'authentification {self.provider_name} générée avec succès",
                                 "content": {
                                     "application/json": {
                                         "example": {
                                             "auth_url": f"https://example.com/oauth?client_id=your-client-id&redirect_uri=https%3A%2F%2Fexample.com%2Fcallback&response_type=code"
                                         }
                                     }
                                 }
                             },
                             400: {"description": "Paramètres de requête invalides", "model": ErrorResponse},
                             401: {"description": "Non authentifié", "model": ErrorResponse},
                             403: {"description": "Permissions insuffisantes", "model": ErrorResponse}
                         })
        @handle_exceptions
        async def auth(auth_request: OAuthRequest):
            """
            Initie le flux d'authentification {self.provider_name} OAuth
            
            Cette route génère une URL d'authentification {self.provider_name} que le client doit utiliser
            pour rediriger l'utilisateur.
            
            Paramètres de requête:
            - **redirect_uri**: URI de redirection après authentification
            - **state**: Données d'état à préserver pendant le flux OAuth (optionnel)
            - **scope_type**: Type de scope demandé (optionnel, par défaut: "basic")
            """
            callback_url = getattr(self.settings, f"{self.provider_name.lower()}_redirect_uri")
            
            auth_url = self.oauth_service.get_authorization_url(
                redirect_uri=callback_url,
                state=auth_request.state.rstrip("/"),
                scope_type=auth_request.scope_type
            )
            
            return OAuthResponse(auth_url=HttpUrl(auth_url))
    
    def _register_callback_endpoint(self, endpoint: str):
        """
        Enregistre l'endpoint de callback
        
        Args:
            endpoint: Chemin de l'endpoint
        """
        @self.router.get(endpoint,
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
        async def callback(request: Request):
            """
            Endpoint de callback pour l'authentification {self.provider_name} OAuth
            
            Cette route est appelée après l'authentification de l'utilisateur.
            Elle échange automatiquement le code d'autorisation contre un token d'accès
            et redirige l'utilisateur vers l'application cliente avec les informations nécessaires.
            
            Paramètres de requête:
            - **code**: Code d'autorisation fourni
            - **state**: État préservé depuis la requête initiale (contient l'URI de redirection)
            - **error**: Message d'erreur en cas d'échec d'authentification
            """
            code = request.query_params.get("code")
            state = request.query_params.get("state")
            error = request.query_params.get("error")
            
            if error:
                raise BadRequestError(f"Erreur d'authentification {self.provider_name}: {error}")
                
            if not code:
                raise BadRequestError("Code d'autorisation manquant")
                
            redirect_uri = state
            client_redirect_urls = getattr(self.settings, "client_redirect_urls", [])
            if not redirect_uri or redirect_uri not in client_redirect_urls:
                raise BadRequestError("URI de redirection manquante dans l'état")
                
            callback_url = getattr(self.settings, f"{self.provider_name.lower()}_redirect_uri")
            token_response = await self.oauth_service.exchange_code_for_token(
                code=code,
                redirect_uri=callback_url
            )
            
            user_info = await self.oauth_service.get_user_info(
                access_token=token_response["access_token"]
            )
            
            parsed_url = urlsplit(redirect_uri)
            cli_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
            
            _, _, access_token = await self.oauth_service.authenticate_or_create_user(
                user_info=user_info,
                audience=cli_url,
                token_response=token_response
            )
            
            return RedirectResponse(
                f"{redirect_uri}?token={access_token}"
            )
    
    def _register_token_endpoint(self, endpoint: str):
        """
        Enregistre l'endpoint d'échange de token
        
        Args:
            endpoint: Chemin de l'endpoint
        """
        @self.router.post(endpoint, response_model=OAuthTokenResponse,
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
        async def token(request: OAuthCallbackRequest, token: str = Depends(security)):
            """
            Échange un code d'autorisation contre un token d'accès
            
            Cette route est appelée par le client après avoir reçu le code d'autorisation.
            Elle échange ce code contre un token d'accès et renvoie les informations utilisateur.
            
            - **code**: Code d'autorisation reçu
            - **state**: État préservé depuis la requête initiale
            """
            callback_url = getattr(self.settings, f"{self.provider_name.lower()}_redirect_uri")
            # Échanger le code contre un token
            token_response = await self.oauth_service.exchange_code_for_token(
                code=request.code,
                redirect_uri=callback_url
            )
            
            # Récupérer les informations utilisateur
            user_info = await self.oauth_service.get_user_info(
                access_token=token_response["access_token"]
            )
            
            # Extraire l'URL client de l'état
            client_url = request.state.split("|")[0] if "|" in request.state else request.state
            
            # Authentifier ou créer l'utilisateur
            _, _, access_token = await self.oauth_service.authenticate_or_create_user(
                user_info=user_info,
                audience=client_url,
                token_response=token_response
            )
            
            return OAuthTokenResponse(
                access_token=access_token,
                token_type="bearer",
                expires_in=3600,  # 1 heure par défaut
                user_info=user_info.dict()
            )
    

