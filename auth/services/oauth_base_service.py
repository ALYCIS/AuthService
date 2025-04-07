import logging
import secrets
from typing import Dict, Any, Optional, Tuple

import httpx
from fastapi import HTTPException

from auth.services.user_service import UserService
from auth.services.auth_service import AuthService
from auth.services.redis_service import redis_service
from auth.core.exceptions import UnauthorizedError, BadRequestError
from auth.settings import USER_TOKEN_PREFIX, USER_DATA_PREFIX

logger = logging.getLogger(__name__)


class OAuthBaseService:
    """
    Classe de base pour les services d'authentification OAuth
    """
    def __init__(self):
        self.user_service = UserService()
        self.auth_service = AuthService()
        
    def get_authorization_url(self, redirect_uri: str, state: Optional[str] = None, scope_type: str = "basic") -> str:
        """
        Génère l'URL d'autorisation OAuth
        
        Args:
            redirect_uri: URI de redirection après authentification
            state: État à préserver pendant le flux OAuth
            scope_type: Type de scope demandé
            
        Returns:
            URL d'autorisation
        """
        raise NotImplementedError("Cette méthode doit être implémentée par les classes dérivées")
        
    async def exchange_code_for_token(self, code: str, redirect_uri: str) -> Dict[str, Any]:
        """
        Échange un code d'autorisation contre un token d'accès
        
        Args:
            code: Code d'autorisation
            redirect_uri: URI de redirection utilisée lors de la demande
            
        Returns:
            Réponse du token
        """
        raise NotImplementedError("Cette méthode doit être implémentée par les classes dérivées")
        
    async def get_user_info(self, access_token: str) -> Any:
        """
        Récupère les informations de l'utilisateur à partir du token d'accès
        
        Args:
            access_token: Token d'accès
            
        Returns:
            Informations de l'utilisateur
        """
        raise NotImplementedError("Cette méthode doit être implémentée par les classes dérivées")
        
    async def authenticate_or_create_user(self, user_info: Any, audience: str,
                                         token_response: Optional[Dict[str, Any]] = None) -> Tuple[str, str, str]:
        """
        Authentifie ou crée un utilisateur à partir des informations OAuth
        
        Args:
            user_info: Informations de l'utilisateur
            audience: Audience pour le token JWT
            token_response: Réponse du token OAuth
            
        Returns:
            Tuple contenant l'ID du token Redis, l'ID de l'utilisateur Redis et le token d'accès
        """
        try:
            # Récupérer ou créer l'utilisateur avec uniquement les informations essentielles
            user = await self._get_or_create_user(user_info)
            
            # Créer le token JWT pour l'API
            user_id = str(user.id)
            redis_id_token = f'{USER_TOKEN_PREFIX}{user_id}'
            redis_id_user = f'{USER_DATA_PREFIX}{user_id}'

            access_token, _ = await self.auth_service.create_access_token(
                data={"sub": user.username, "user_id": redis_id_user, "token_id": redis_id_token},
                audience=audience
            )
            
            # Préparer les données du token pour Redis (sans stocker de données sensibles)
            token_data = self._prepare_token_data(token_response)
            user_data = user.to_redis()
            
            # Stocker le token dans Redis
            token_success = redis_service.set(redis_id_token, token_data)
            user_data_success = redis_service.set(redis_id_user, user_data)
            
            success = token_success and user_data_success
            assert success, f"Échec du stockage du token dans Redis pour l'utilisateur {user_id}"
            
            if not success:
                raise HTTPException(
                    status_code=500,
                    detail=f"Échec du stockage du token dans Redis pour l'utilisateur {user_id}"
                )
                
            logger.info(f"Token stocké avec succès dans Redis pour l'utilisateur {user_id}")
            
            return redis_id_token, redis_id_user, access_token
            
        except Exception as e:
            logger.error(f"Erreur lors de l'authentification: {str(e)}")
            raise BadRequestError(f"Erreur lors de l'authentification: {str(e)}")
    
    async def _get_or_create_user(self, user_info: Any) -> Any:
        """
        Récupère ou crée un utilisateur à partir des informations OAuth
        
        Args:
            user_info: Informations de l'utilisateur
            
        Returns:
            Utilisateur
        """
        raise NotImplementedError("Cette méthode doit être implémentée par les classes dérivées")
    
    def _prepare_token_data(self, token_response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Prépare les données du token pour Redis
        
        Args:
            token_response: Réponse du token OAuth
            
        Returns:
            Données du token formatées
        """
        raise NotImplementedError("Cette méthode doit être implémentée par les classes dérivées")
