import logging

from fastapi import APIRouter, Depends, HTTPException, Path, Request

from auth.api.v1.schemas.token import TokenResponse
from auth.core.security import security
from auth.core.decorators import handle_exceptions, require_superuser
from auth.services.redis_service import redis_service

logger = logging.getLogger(__name__)

router = APIRouter(
    tags=["token-service"],
    responses={
        404: {"description": "Token non trouvé"},
        401: {"description": "Non authentifié"},
        403: {"description": "Permissions insuffisantes"},
        500: {"description": "Erreur serveur"}
    }
)


@router.get("/tokens/{user_id}", response_model=TokenResponse)
@handle_exceptions
async def get_user_token(
    request: Request,
    user_id: str = Path(..., description="ID de l'utilisateur"),
    token: str = Depends(security)
):
    """
    Récupère le token Google stocké pour un utilisateur
    
    Cette route permet de récupérer le token Google stocké dans Redis
    pour un utilisateur spécifique.
    
    - **user_id**: ID de l'utilisateur dont on veut récupérer le token
    
    Nécessite une authentification avec un token JWT valide.
    L'utilisateur ne peut récupérer que son propre token, sauf s'il est superutilisateur.
    """
    # Vérifier que l'utilisateur a le droit d'accéder à ce token
    current_user = request.state.token_data["sub"]
    if str(current_user) != user_id:
        return await get_user_token_as_admin(request=request, user_id=user_id, token=token)
    
    # Vérifier que Redis est connecté
    if not redis_service.is_connected():
        raise HTTPException(
            status_code=500,
            detail="Service de cache non disponible"
        )
    
    # Récupérer le token depuis Redis
    token_data = redis_service.get_token(user_id)
    if not token_data:
        raise HTTPException(
            status_code=404,
            detail=f"Aucun token trouvé pour l'utilisateur {user_id}"
        )
    
    return TokenResponse(user_id=user_id, token_data=token_data)


@router.delete("/tokens/{user_id}")
@handle_exceptions
async def delete_user_token(
    request: Request,
    user_id: str = Path(..., description="ID de l'utilisateur"),
    token: str = Depends(security)
):
    """
    Supprime le token Google stocké pour un utilisateur
    
    Cette route permet de supprimer le token Google stocké dans Redis
    pour un utilisateur spécifique.
    
    - **user_id**: ID de l'utilisateur dont on veut supprimer le token
    
    Nécessite une authentification avec un token JWT valide.
    L'utilisateur ne peut supprimer que son propre token, sauf s'il est superutilisateur.
    """
    # Vérifier que l'utilisateur a le droit de supprimer ce token
    current_user = request.state.token_data["sub"]
    if str(current_user) != user_id:
        return await delete_user_token_as_admin(request=request, user_id=user_id, token=token)
    
    # Vérifier que Redis est connecté
    if not redis_service.is_connected():
        raise HTTPException(
            status_code=500,
            detail="Service de cache non disponible"
        )
    
    # Supprimer le token de Redis
    success = redis_service.delete_token(user_id)
    if not success:
        raise HTTPException(
            status_code=404,
            detail=f"Aucun token trouvé pour l'utilisateur {user_id} ou erreur lors de la suppression"
        )
    
    return {"message": f"Token supprimé avec succès pour l'utilisateur {user_id}"}


@router.get("/admin/tokens/{user_id}", response_model=TokenResponse, include_in_schema=False)
@handle_exceptions
@require_superuser()
async def get_user_token_as_admin(
    request: Request,
    user_id: str = Path(..., description="ID de l'utilisateur"),
    token: str = Depends(security)
):
    """
    Endpoint administrateur pour récupérer le token d'un utilisateur
    
    Nécessite des droits superutilisateur.
    """
    # Vérifier que Redis est connecté
    if not redis_service.is_connected():
        raise HTTPException(
            status_code=500,
            detail="Service de cache non disponible"
        )
    
    # Récupérer le token depuis Redis
    token_data = redis_service.get_token(user_id)
    if not token_data:
        raise HTTPException(
            status_code=404,
            detail=f"Aucun token trouvé pour l'utilisateur {user_id}"
        )
    
    return TokenResponse(user_id=user_id, token_data=token_data)


@router.delete("/admin/tokens/{user_id}", include_in_schema=False)
@handle_exceptions
@require_superuser()
async def delete_user_token_as_admin(
    request: Request,
    user_id: str = Path(..., description="ID de l'utilisateur"),
    token: str = Depends(security)
):
    """
    Endpoint administrateur pour supprimer le token d'un utilisateur
    
    Nécessite des droits superutilisateur.
    """
    # Vérifier que Redis est connecté
    if not redis_service.is_connected():
        raise HTTPException(
            status_code=500,
            detail="Service de cache non disponible"
        )
    
    # Supprimer le token de Redis
    success = redis_service.delete_token(user_id)
    if not success:
        raise HTTPException(
            status_code=404,
            detail=f"Aucun token trouvé pour l'utilisateur {user_id} ou erreur lors de la suppression"
        )
    
    return {"message": f"Token supprimé avec succès pour l'utilisateur {user_id}"}
