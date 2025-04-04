from pydantic import BaseModel, Field
from typing import Optional

from auth.api.v1.schemas.messaging import ExcelAttachment, BaseMessageResponse


class SendWhatsAppRequest(BaseModel):
    """
    Schéma pour la requête d'envoi de message via WhatsApp
    """
    phone_number: str = Field(..., description="Numéro de téléphone du destinataire (format international sans +)")
    message: str = Field(..., description="Contenu du message WhatsApp")
    excel_attachment: Optional[ExcelAttachment] = Field(None, description="Pièce jointe Excel (uniquement .xlsx ou .xls)")


class SendWhatsAppResponse(BaseMessageResponse):
    """
    Schéma pour la réponse d'envoi de message via WhatsApp
    """
