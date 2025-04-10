from typing import List, Optional
from sqlalchemy.exc import NoResultFound

from auth.api.v1.schemas import UserUpdate, UserResponse, UserInDB
from auth.core.exceptions import BadRequestError
from auth.core.logging import get_logger, log_exception
from auth.services.auth_service import AuthService
from auth.services.database_services import DbService


class UserService:
    def __init__(self):
        self.auth_service = AuthService()
        self.db_service = DbService()
        self.logger = get_logger(__name__)
        
    async def get_user_from_token(self, token: str) -> UserInDB:
        """
        Décode un token JWT et récupère l'utilisateur correspondant.
        
        Cette méthode centralise toute la logique complexe de décodage du token
        et de récupération de l'utilisateur, ce qui simplifie les dépendances API.
        
        Args:
            token: Le token JWT à décoder
            
        Returns:
            UserInDB: L'utilisateur correspondant au token
            
        Raises:
            ValueError: Si le token est invalide ou si l'utilisateur n'existe pas
        """
        try:
            # Décoder le token pour obtenir le nom d'utilisateur (sub)
            token_data = self.auth_service.decode_token(token)
            
            if not token_data.sub:
                # Journaliser l'erreur avec contexte
                error = ValueError("Invalid token: missing subject")
                log_exception(
                    logger=self.logger,
                    exception=error,
                    message="Token invalide: sujet manquant",
                    context={"token_data": token_data.model_dump() if token_data else None},
                    reraise=True  # Relever l'exception après l'avoir journalisée
                )
                
            # Récupérer l'utilisateur à partir du nom d'utilisateur
            try:
                return await self.get_current_user(username=token_data.sub)
            except Exception as e:
                # Journaliser l'erreur avec contexte et traceback complet
                error = ValueError(f"User not found: {str(e)}")
                log_exception(
                    logger=self.logger,
                    exception=error,  # Utiliser notre nouvelle exception avec message plus clair
                    message=f"Utilisateur non trouvé: {token_data.sub}",
                    context={
                        "username": token_data.sub,
                        "token_data": token_data.model_dump(),
                        "original_error": str(e),
                        "original_error_type": type(e).__name__,
                    },
                    reraise=True  # Relever l'exception après l'avoir journalisée
                )
        except Exception as e:
            # Capturer toutes les autres exceptions non prévues
            log_exception(
                logger=self.logger,
                exception=e,
                message="Erreur inattendue lors de la récupération de l'utilisateur à partir du token",
                context={"token_fragment": token[:10] + "..." if token else None},
                reraise=True  # Relever l'exception après l'avoir journalisée
            )

    async def get_current_user(self, username: str) -> UserResponse:
        """Get current user from token"""
        return UserResponse.model_validate(
            await self.db_service.get_user_by_username(username)
        )

    async def update_current_user(self, username: str, user_data: UserUpdate) -> UserResponse:
        """Update current user information"""
        user = await self.db_service.get_user_by_username(username)
        
        # Vérifier les permissions pour la mise à jour du statut
        if not user.is_superuser and user_data.is_active:
            raise BadRequestError("Only superusers can update user status")
            
        # Mettre à jour l'utilisateur
        return UserResponse.model_validate(
            await self.db_service.update_user(user_id=user.id, **user_data.model_dump(exclude_none=True))
        )

    async def get_user_by_identifier(self, username_or_handle: str) -> UserResponse:
        """Get user by username or handle"""
        try:
            return UserResponse.model_validate(
                await self.db_service.get_user_by_username(username_or_handle)
            )
        except NoResultFound:
            return UserResponse.model_validate(
                await self.db_service.get_user_by_handle(username_or_handle)
            )

    async def list_users(
        self,
        username: Optional[str] = None,
        handle: Optional[str] = None,
        email: Optional[str] = None,
        is_active: Optional[bool] = None,
        is_superuser: Optional[bool] = None,
        limit: int = 10,
        page: int = 0
    ) -> List[UserResponse]:
        """List users with pagination and filters"""

        filters = {}
        if username:
            filters["username"] = username
        if handle:
            filters["handle"] = handle
        if email:
            filters["email"] = email
        if is_active is not None:
            filters["is_active"] = is_active
        if is_superuser is not None:
            filters["is_superuser"] = is_superuser

        users = await self.db_service.list_users(limit=limit, page=page, **filters)
        return [UserResponse.model_validate(user) for user in users]

    async def delete_user(self, user_id: int):
        await self.db_service.delete_user(user_id)
        return {"status": "success", "message": f"User {user_id} deleted"}
