"""
This module handles API decorators.
"""
from functools import wraps
from sqlalchemy.exc import NoResultFound

from auth.core.exceptions import (
    ApiError, UnauthorizedError,
    ForbiddenError, NotFoundError
)
from auth.services.auth_service import AuthService


def handle_exceptions(func):
    """
    Décorateur pour gérer toutes les erreurs de l'API.
    À utiliser comme premier décorateur sur les endpoints.
    """
    @wraps(func)
    async def wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except NoResultFound as e:
            resource_name = kwargs.get('team_name', 'Resource')
            raise NotFoundError(f"{resource_name} not found")
        except ApiError:
            raise
        except Exception as e:
            raise ApiError(
                message="Une erreur interne s'est produite",
                details=str(e),
                status_code=500
            )
    return wrapper

def require_superuser():
    """
    Décorateur pour vérifier si l'utilisateur est un super utilisateur.
    À utiliser après verify_token.
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            request = kwargs['request']
            if not request.state.token_data.get("is_superuser"):
                raise ForbiddenError("Cette action nécessite des droits super utilisateur")
            return await func(*args, **kwargs)
        return wrapper
    return decorator
