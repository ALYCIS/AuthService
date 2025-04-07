from pydantic import BaseModel, Field, field_validator
from typing import Optional

from auth.api.v1.schemas.messaging import ExcelAttachment, BaseMessageResponse
from auth.tools.utils import format_phone_number_for_whatsapp


class SendWhatsAppRequest(BaseModel):
    """
    Schéma pour la requête d'envoi de message via WhatsApp
    """
    phone_number: str = Field(
        ...,
        description="Numéro de téléphone du destinataire (formats acceptés: 0XXXXXXXXX, +33XXXXXXXXX, 033XXXXXXXXX ou numéro international pour comptes professionnels)",
            json_schema_extra={"example": "0612345678"}
        )
    message: str = Field(..., description="Contenu du message WhatsApp", json_schema_extra={"example": "Bonjour, voici un message de test."})
    excel_attachment: Optional[ExcelAttachment] = Field(None, description="Pièce jointe Excel (uniquement .xlsx ou .xls)")
    
    @field_validator('phone_number')
    def validate_phone_number(cls, v):
        # Utiliser la fonction utilitaire pour formater le numéro
        return format_phone_number_for_whatsapp(v)


class SendWhatsAppResponse(BaseMessageResponse):
    """
    Schéma pour la réponse d'envoi de message via WhatsApp
    """
