from pydantic import BaseModel, Field, HttpUrl
from typing import Optional, Dict, Any, List, Union
from enum import Enum

from auth.api.v1.schemas.common import ErrorResponse, AuthErrorResponse, ResponseExamples


class ScopeType(str, Enum):
    """Enum pour les types de scopes disponibles"""
    BASIC = "basic"  # Scope de base (authentification + infos utilisateur)
    EMAIL = "email"  # Scope étendu (authentification + infos utilisateur + envoi d'emails)


class OAuthRequest(BaseModel):
    """
    Schéma pour la demande d'authentification OAuth
    """
    redirect_uri: HttpUrl = Field(None, description="URI de redirection après authentification")
    state: Optional[str] = Field(None, description="État à préserver pendant le flux OAuth")
    client_id: Optional[str] = Field(None, description="ID client de l'application appelante")
    scope_type: Optional[ScopeType] = Field(ScopeType.BASIC, description="Type de scope demandé (basic ou email)")


class OAuthResponse(BaseModel):
    """
    Schéma pour la réponse d'authentification OAuth
    """
    auth_url: HttpUrl = Field(..., description="URL d'authentification Google")


class OAuthCallbackRequest(BaseModel):
    """
    Schéma pour la requête de callback OAuth
    """
    code: str = Field(..., description="Code d'autorisation OAuth")
    state: Optional[str] = Field(None, description="État préservé pendant le flux OAuth")
    error: Optional[str] = Field(None, description="Erreur éventuelle")


class OAuthTokenResponse(BaseModel):
    """
    Schéma pour la réponse de token OAuth
    """
    access_token: str = Field(..., description="Token d'accès JWT")
    token_type: str = Field("bearer", description="Type de token")
    expires_in: int = Field(..., description="Durée de validité du token en secondes")
    refresh_token: Optional[str] = Field(None, description="Token de rafraîchissement")
    user_info: Dict[str, Any] = Field(..., description="Informations sur l'utilisateur")


class GoogleTokenVerifyRequest(BaseModel):
    """
    Schéma pour la requête de vérification de token Google
    """
    id_token: str = Field(..., description="Token d'identification Google à vérifier")


class GoogleTokenVerifyResponse(BaseModel):
    """
    Schéma pour la réponse de vérification de token Google
    """
    valid: bool = Field(..., description="Indique si le token est valide")
    user_info: Optional[Dict[str, Any]] = Field(None, description="Informations utilisateur extraites du token")
    error: Optional[str] = Field(None, description="Message d'erreur en cas de token invalide")



