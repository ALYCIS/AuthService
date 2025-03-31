from fastapi import APIRouter, Depends, status, Request
from fastapi.security import HTTPBasicCredentials
from auth.api.v1.schemas.auth import Token, User, UserCreate
from auth.api.v1.schemas.invitation_code import InvitationCodeCreate, InvitationCodeResponse
from auth.core.exceptions import BadRequestError, UnauthorizedError
from auth.services.auth_service import AuthService
from auth.core.security import security, security_basic_auth
from auth.core.decorators import require_superuser, handle_exceptions

router = APIRouter()

@router.post("/token", response_model=Token)
@handle_exceptions
async def login_for_access_token(
    request: Request,
    credentials: HTTPBasicCredentials = Depends(security_basic_auth),
    auth_service: AuthService = Depends(),
):
    """
    Obtient un token d'accès en fournissant username/password via Basic Auth.
    Le token sera utilisé pour authentifier les requêtes suivantes.
    """
    user = await auth_service.authenticate_user(credentials.username, credentials.password)
    if not user:
        raise BadRequestError(
            message="Incorrect username or password"
        )

    # Créer l'access token et le refresh token
    data = {
        "sub": user.username,
        "is_superuser": user.is_superuser
    }
    access_token, payload = await auth_service.create_jwt_token(payload=data, audience=request.state.audience)
    r_token, payload = await auth_service.create_refresh_token(data=data, audience=request.state.audience)
    return {
        "access_token": access_token,
        "refresh_token": r_token,
        "token_type": "bearer",
        "expires_at": payload["exp"]
    }


@router.post("/refresh", response_model=Token)
@handle_exceptions
@require_superuser()
async def refresh_token(
    request: Request,
    token: str = Depends(security),
    auth_service: AuthService = Depends()
):
    """
    Rafraîchit un token d'accès.
    """
    return await auth_service.refresh_access_token(
        request.state.token_data,
        audience=request.state.audience
    )

@router.post("/register", response_model=User)
@handle_exceptions
async def register(
    user_data: UserCreate,
    auth_service: AuthService = Depends()
):
    """
    Enregistre un nouvel utilisateur.
    """
    return await auth_service.register_user(user_data)

@router.post("/invitation-codes", response_model=InvitationCodeResponse)
@handle_exceptions
@require_superuser()
async def create_invitation_code(
    request: Request,
    data: InvitationCodeCreate,
    token: str = Depends(security),
    auth_service: AuthService = Depends()
):
    """
    Crée un nouveau code d'invitation.
    Réservé aux super utilisateurs.
    """
    # Créer le code d'invitation
    invitation = await auth_service.create_invitation_code(
        created_by=request.state.token_data["sub"],
        expires_in_days=data.expires_in_days,
        is_superuser=data.is_superuser
    )
    
    return invitation

@router.post("/verify", status_code=status.HTTP_200_OK)
@handle_exceptions
async def verify_token(
    request: Request,
    token: str = Depends(security),
):
    """
    Vérifie la validité d'un token Bearer.
    """
    payload = request.state.token_data
    if not payload:
        raise UnauthorizedError(
            message="Token invalide ou expiré"
        )
    return {"status": "valid", "token": token.credentials, "payload": payload}

@router.post("/logout")
@handle_exceptions
async def logout(
    request: Request,
    token: str = Depends(security),
    auth_service: AuthService = Depends()
):
    """
    Révoque le token actuel
    """
    payload = request.state.token_data
    await auth_service.revoke_token(payload.get("jti"))
    return {"message": "Successfully logged out"}
