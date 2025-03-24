import logging
import secrets

import httpx
from typing import Dict, Any, Optional, Tuple
from urllib.parse import urlencode

from fastapi import HTTPException
from google.oauth2 import id_token
from google.auth.transport import requests

from auth.core.settings.google_oauth import google_oauth_settings
from auth.models.google_user import GoogleUser
from auth.services.user_service import UserService
from auth.services.auth_service import AuthService
from auth.services.redis_service import redis_service
from auth.core.exceptions import UnauthorizedError
from auth.settings import USER_TOKEN_PREFIX, USER_DATA_PREFIX

logger = logging.getLogger(__name__)


class GoogleAuthService:
    """
    Service pour gérer l'authentification avec Google OAuth
    """
    def __init__(self):
        self.user_service = UserService()
        self.auth_service = AuthService()

    @staticmethod
    def get_authorization_url(redirect_uri: str, state: Optional[str] = None, scope_type: str = "basic") -> str:
        """
        Génère l'URL d'autorisation Google OAuth
        
        Args:
            redirect_uri: URI de redirection après authentification
            state: État à préserver pendant le flux OAuth
            scope_type: Type de scope demandé ("basic" ou "email")
            
        Returns:
            URL d'autorisation Google
            
        Raises:
            UnauthorizedError: Si les identifiants Google ne sont pas configurés
        """
        # Vérifier si les identifiants Google sont configurés
        if not google_oauth_settings.google_client_id:
            raise UnauthorizedError("Client ID Google non configuré. Veuillez définir AUTH_GOOGLE_CLIENT_ID dans le fichier .env")
        
        # Déterminer le scope à utiliser en fonction du type demandé
        if scope_type == "email":
            # Scope étendu: authentification + infos utilisateur + envoi d'emails
            scope = f"{google_oauth_settings.google_basic_scope} {google_oauth_settings.google_email_scope}"
        else:
            # Scope de base: authentification + infos utilisateur
            scope = google_oauth_settings.google_basic_scope
            
        params = {
            'client_id': google_oauth_settings.google_client_id,
            'redirect_uri': redirect_uri,
            'response_type': 'code',
            'scope': scope,
            'access_type': 'offline',  # Pour obtenir un refresh token
            'prompt': 'consent',  # Force l'affichage du consentement
        }
        
        if state:
            params['state'] = state
            
        auth_url = f"{google_oauth_settings.google_auth_uri}?{urlencode(params)}"
        return auth_url

    @staticmethod
    async def exchange_code_for_token(code: str, redirect_uri: str) -> Dict[str, Any]:
        """
        Échange un code d'autorisation contre un token d'accès
        
        Args:
            code: Code d'autorisation
            redirect_uri: URI de redirection utilisée lors de la demande
            
        Returns:
            Réponse du token Google
            
        Raises:
            UnauthorizedError: Si les identifiants Google ne sont pas configurés
        """
        # Vérifier si les identifiants Google sont configurés
        if not google_oauth_settings.google_client_id or not google_oauth_settings.google_client_secret:
            raise UnauthorizedError("Identifiants Google non configurés. Veuillez définir AUTH_GOOGLE_CLIENT_ID et AUTH_GOOGLE_CLIENT_SECRET dans le fichier .env")
            
        token_data = {
            'client_id': google_oauth_settings.google_client_id,
            'client_secret': google_oauth_settings.google_client_secret,
            'code': code,
            'redirect_uri': redirect_uri,
            'grant_type': 'authorization_code'
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                google_oauth_settings.google_token_uri,
                data=token_data,
                headers={'Content-Type': 'application/x-www-form-urlencoded'}
            )
            
            if response.status_code != 200:
                raise UnauthorizedError(f"Erreur lors de l'échange du code: {response.text}")
                
            return response.json()

    @staticmethod
    async def get_user_info(access_token: str) -> GoogleUser:
        """
        Récupère les informations de l'utilisateur à partir du token d'accès
        
        Args:
            access_token: Token d'accès Google
            
        Returns:
            Informations de l'utilisateur Google
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                google_oauth_settings.google_userinfo_uri,
                headers={'Authorization': f'Bearer {access_token}'}
            )
            
            if response.status_code != 200:
                raise UnauthorizedError(f"Erreur lors de la récupération des informations utilisateur: {response.text}")
                
            user_info = response.json()
            return GoogleUser(**user_info)

    @staticmethod
    def verify_id_token(token: str) -> Dict[str, Any]:
        """
        Vérifie un ID token Google
        
        Args:
            token: ID token à vérifier
            
        Returns:
            Informations de l'utilisateur extraites du token
        """

        idinfo = id_token.verify_oauth2_token(
            token,
            requests.Request(),
            google_oauth_settings.google_client_id
        )

        # Vérifier que le token est destiné à notre application
        if idinfo['aud'] != google_oauth_settings.google_client_id:
            raise UnauthorizedError(f"Token invalide")

        return idinfo

    async def authenticate_or_create_user(self, google_user: GoogleUser,
                                          token_response: Optional[Dict[str, Any]] = None) -> tuple:
        """
        Authentifie un utilisateur Google ou crée un nouvel utilisateur
        
        Args:
            google_user: Informations de l'utilisateur Google
            token_response: Réponse du token Google (optionnel)
            
        Returns:
            Tuple contenant le token JWT et les informations utilisateur
        """
        try:
            # Essayer de récupérer l'utilisateur par email
            user = await self.user_service.db_service.get_user_by_email(google_user.email)
            print(f"-------------- (auth or create user) --------------Utilisateur trouvé: {user}")
        except Exception:
            # L'utilisateur n'existe pas, le créer
            username = google_user.email.split('@')[0]
            handle = f'@{username}' if username else username

            password = secrets.token_urlsafe(16)
            hashed_password = self.auth_service.get_password_hash(password)
            
            # Créer l'utilisateur
            user = await self.user_service.db_service.create_user(
                username=username,
                first_name=google_user.given_name,
                last_name=google_user.family_name,
                email=google_user.email,
                handle=handle,
                hashed_password=hashed_password,
                is_superuser=False,
                is_active=True
            )
            
            update_data = {}
            if google_user.name:
                update_data['full_name'] = google_user.name
                
            if update_data:
                user = await self.user_service.db_service.update_user(user.id, **update_data)
        
        # Créer le token JWT pour l'API
        access_token = await self.auth_service.create_access_token(
            data={"sub": user.username}
        )
        
        # Si nous avons reçu une réponse de token Google, la stocker dans Redis
        user_id = str(user.id)
        redis_id_token = f'{USER_TOKEN_PREFIX}{user_id}'
        redis_id_user = f'{USER_DATA_PREFIX}{user_id}'

        #if token_response and redis_service.is_connected():
        # Préparer les données du token pour le stockage
        token_data = {
            "access_token": token_response.get("access_token"),
            "refresh_token": token_response.get("refresh_token"),
            "token_uri": google_oauth_settings.google_token_uri,
            "client_id": google_oauth_settings.google_client_id,
            "client_secret": google_oauth_settings.google_client_secret,
            "scopes": token_response.get("scope", "").split(" "),
            "expiry": token_response.get("expires_in"),
            "id_token": token_response.get("id_token")
        }
        user_data = user.to_redis()
        # Stocker le token dans Redis
        token_success = redis_service.set(redis_id_token, token_data)
        print("------------------ (auth or create user) --------------token_success: ", token_success)
        user_data_success = redis_service.set(redis_id_user, user_data)
        print("------------------ (auth or create user) --------------user_data_success: ", user_data_success)
        success = token_success and user_data_success
        assert success, f"Échec du stockage du token Google dans Redis pour l'utilisateur {user_id}"
        if not success:
            raise HTTPException(
                status_code=500,
                detail=f"Échec du stockage du token Google dans Redis pour l'utilisateur {user_id}"
            )
        logger.info(f"Token Google stocké avec succès dans Redis pour l'utilisateur {user_id}")
        print(f"Token Google stocké avec succès dans Redis pour l'utilisateur {user_id}")
        return redis_id_token, redis_id_user, access_token
