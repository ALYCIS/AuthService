from datetime import datetime, timedelta
from typing import Optional
from uuid import uuid4
from passlib.context import CryptContext
from jose import JWTError, jwt
from sqlalchemy.exc import NoResultFound
from datetime import timezone

from auth.core.config import settings
from auth.core.exceptions import BadRequestError, ForbiddenError, UnauthorizedError
from auth.services.database_services import DbService

class AuthService:
    def __init__(self):
        self.db_service = DbService()
        self.__secret_key = settings.SECRET_KEY
        self.__algorithm = settings.ALGORITHM
        self.__access_token_expire_minutes = settings.ACCESS_TOKEN_EXPIRE_MINUTES
        self.__refresh_token_expire_days = settings.REFRESH_TOKEN_EXPIRE_DAYS
        self.pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

    async def verify_invitation_code(self, code: str) -> Optional[dict]:
        """Vérifie si un code d'invitation est valide"""
        if not code:
            return None

        try:
            invitation = await self.db_service.get_invitation_code(code)
        except NoResultFound:
            return None
        now = datetime.utcnow()
        expires_at = invitation.expires_at.replace(tzinfo=None) if invitation.expires_at else None
        used_at = invitation.used_at.replace(tzinfo=None) if invitation.used_at else None
        
        if expires_at < now or used_at:
            return None
            
        return {
            "code": invitation.code,
            "expires_at": invitation.expires_at,
            "is_superuser": invitation.is_superuser
        }

    async def create_invitation_code(self, created_by: str, expires_in_days: int = 7, is_superuser: bool = False) -> dict:
        """Crée un nouveau code d'invitation"""
        code = str(uuid4())
        expires_at = datetime.now(timezone.utc) + timedelta(days=expires_in_days)
        
        invitation = await self.db_service.create_invitation_code(
            code=code,
            expires_at=expires_at,
            created_by=created_by,
            is_superuser=is_superuser
        )
        return {
            "code": invitation.code,
            "expires_at": invitation.expires_at,
            "is_superuser": invitation.is_superuser
        }

    async def register_user(self, user_data) -> dict:
        """Enregistre un nouvel utilisateur"""
        if not user_data.invitation_code:
            raise BadRequestError("Invitation code is required")
        # Vérifier si l'utilisateur existe déjà
        try:
            existing_user = await self.db_service.get_unique_user(username=user_data.username,
                                                                  email=user_data.email,
                                                                  handle=user_data.handle)
            if existing_user:
                raise BadRequestError("Username already registered")
        except NoResultFound:
            pass

        is_superuser = False
        if user_data.invitation_code:
            invitation = await self.verify_invitation_code(user_data.invitation_code)
            if not invitation or (user_data.is_superuser and not invitation["is_superuser"]):
                raise BadRequestError("Invalid or expired invitation code")
            is_superuser = user_data.is_superuser
            
            await self.db_service.update_invitation_code(
                code=user_data.invitation_code,
                used_at=datetime.now(timezone.utc)
            )

        hashed_password = self.get_password_hash(user_data.password)
        user = await self.db_service.create_user(
            username=user_data.username,
            email=user_data.email,
            handle=user_data.handle,
            hashed_password=hashed_password,
            is_superuser=is_superuser
        )
        
        return {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "handle": user.handle,
            "is_active": user.is_active,
            "is_superuser": is_superuser
        }

    async def create_access_token(self, data: dict, expires_at: datetime) -> str:
        """Crée un nouveau token JWT"""
        to_encode = data.copy()
        # S'assurer que expires_at est en UTC
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        to_encode.update({
            "exp": int(expires_at.timestamp()),
            "type": "access"
        })
        return jwt.encode(to_encode, self.__secret_key, algorithm=self.__algorithm)

    async def create_refresh_token(self, data: dict) -> str:
        """Crée un nouveau refresh token à usage unique"""
        to_encode = data.copy()
        expire = datetime.now(timezone.utc) + timedelta(days=self.__refresh_token_expire_days)
        to_encode.update({
            "exp": int(expire.timestamp()),
            "type": "refresh"
        })
        
        # Créer un JTI unique pour le refresh token
        jti = str(uuid4())
        to_encode.update({
            "jti": jti
        })
        
        # Stocker le JTI dans la base de données
        await self.db_service.create_revoked_token(
            jti=jti,
            expires_at=expire,
            revoked_by="",  # Non révoqué initialement
            device_info=None
        )
        
        return jwt.encode(to_encode, self.__secret_key, algorithm=self.__algorithm)

    async def verify_token(self, token: str, invitation_code: Optional[str] = None) -> Optional[dict]:
        """Vérifie la validité d'un token"""
        try:
            payload = jwt.decode(token, self.__secret_key, algorithms=self.__algorithm)
            
            # Vérifier l'expiration
            exp = payload.get("exp")
            if exp is None or datetime.fromtimestamp(exp, tz=timezone.utc) < datetime.now(timezone.utc):
                return None

            # Vérifier si l'utilisateur est actif
            try:
                user = await self.db_service.get_user_by_username(payload.get("sub"))
            except NoResultFound:
                return None

            if not await self.verify_invitation_code(invitation_code) and not user.is_active:
                raise ForbiddenError("User is not active, may be active first or use another user")

            # Pour les refresh tokens, vérifier qu'ils n'ont pas déjà été utilisés
            if payload.get("type") == "refresh":
                jti = payload.get("jti")
                if not jti:
                    return None
                    
                try:
                    token_info = await self.db_service.get_revoked_token(jti)
                    if token_info.revoked_by:  # Si le token a déjà été utilisé
                        return None
                except Exception:
                    return None
                    
            return payload
        except JWTError as error:
            print(error)
            return None

    async def refresh_access_token(self, payload: dict, device_info: Optional[dict] = None, expires_at: Optional[datetime] = None) -> dict:
        """Rafraîchit un token d'accès en utilisant un refresh token"""
        try:
            # Vérifier que c'est bien un refresh token
            if payload.get("type") != "refresh":
                raise JWTError("Not a refresh token")
            
            # Vérifier que le token n'est pas expiré
            exp = payload.get("exp")
            if exp is None or datetime.fromtimestamp(exp, tz=timezone.utc) < datetime.now(timezone.utc):
                raise JWTError("Token has expired")
            
            # Vérifier que le refresh token n'a pas été révoqué
            jti = payload.get("jti")
            if not jti:
                raise JWTError("Invalid token: no JTI")
                
            revoked_token = await self.db_service.get_revoked_token(jti)
            if not revoked_token:
                raise JWTError("Token not found in database")
            if revoked_token.revoked_by:
                raise JWTError("Token has been revoked")
            
            # Récupérer les données de l'utilisateur
            user_data = {
                "sub": payload.get("sub"),
                "is_superuser": payload.get("is_superuser", False)
            }
            
            if device_info:
                user_data["device_info"] = device_info
            
            # Créer un nouveau access token et un nouveau refresh token avec un nouveau JTI
            if expires_at is None:
                expires_at = datetime.now(timezone.utc) + timedelta(minutes=self.__access_token_expire_minutes)
                
            new_access_token = await self.create_access_token(user_data, expires_at)
            new_refresh_token = await self.create_refresh_token(user_data)  # Ceci créera automatiquement un nouveau JTI
            
            return {
                "access_token": new_access_token,
                "refresh_token": new_refresh_token,
                "token_type": "bearer"
            }
        except JWTError as e:
            raise UnauthorizedError(
                message=f"Could not validate credentials: {str(e)}"
            )

    async def authenticate_user(self, username_or_handle: str, password: str):
        """Authentifie un utilisateur"""
        try:
            user = await self.db_service.get_user_by_username(username_or_handle)
        except NoResultFound:
            try:
                user = await self.db_service.get_user_by_handle(username_or_handle)
            except NoResultFound:
                user = None
        if not user:
            user = await self.db_service.get_user_by_handle(username_or_handle)

        if not user or not self.verify_password(password, user.hashed_password):
            return None
        return user

    async def revoke_token(self,  jti: Optional[str]):
        """
            Révoque un token
        """
        if jti:
            await self.db_service.delete_revoked_token(jti)

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Vérifie un mot de passe"""
        return self.pwd_context.verify(plain_password, hashed_password)

    def get_password_hash(self, password: str) -> str:
        """Hash un mot de passe"""
        return self.pwd_context.hash(password)
