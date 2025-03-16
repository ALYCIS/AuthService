"""
API dependencies.
"""

from fastapi.security import OAuth2PasswordBearer

from auth.core.config import settings
from auth.services.user_service import UserService
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/auth/token"
)


def get_user_service() -> UserService:
    """
    Get user service dependency.
    """
    return UserService()