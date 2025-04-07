from pydantic import BaseModel
from typing import Optional


class WhatsAppUser(BaseModel):
    """
    Modèle pour les informations d'utilisateur WhatsApp Business
    """
    id: str  # ID unique WhatsApp/Facebook
    name: Optional[str] = None
    phone_number: Optional[str] = None
    business_name: Optional[str] = None
    profile_picture_url: Optional[str] = None
