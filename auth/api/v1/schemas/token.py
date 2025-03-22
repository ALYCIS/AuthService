"""
Token schemas.
"""
from typing import Dict, Any

from pydantic import BaseModel


class Token(BaseModel):
    """
    Token schema.
    """
    access_token: str
    token_type: str



class TokenResponse(BaseModel):
    """Modèle de réponse pour les tokens"""
    user_id: str
    token_data: Dict[str, Any]


class TokenPayload(BaseModel):
    """
    Token payload schema.
    """
    sub: str | None = None
    exp: int | None = None
