from pydantic import BaseModel, EmailStr
from typing import Optional


class GoogleUser(BaseModel):
    """
    Modèle pour les informations d'utilisateur Google
    """
    sub: str  # ID unique Google
    email: EmailStr
    name: Optional[str] = None
    given_name: Optional[str] = None
    family_name: Optional[str] = None
    picture: Optional[str] = None
    locale: Optional[str] = None
    verified_email: Optional[bool] = None
