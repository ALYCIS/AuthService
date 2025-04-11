from enum import Enum
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any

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


class DirectTemplateResponse(BaseModel):
    """
    Schéma pour la réponse d'envoi de message template direct
    Ne contient aucune information provenant de WhatsApp
    """
    success: bool = Field(
        default=True,
        description="Indique si la requête a été traitée avec succès"
    )


class WhatsAppMessageType(str, Enum):
    """
    Types de messages WhatsApp supportés
    """
    TEXT = "text"
    TEMPLATE = "template"
    DOCUMENT = "document"


class DirectWhatsAppRequest(BaseModel):
    """
    Schéma pour la requête d'envoi de message WhatsApp direct sans authentification
    """
    phone_number: str = Field(
        ...,
        description="Numéro de téléphone du destinataire (formats acceptés: 0XXXXXXXXX, +33XXXXXXXXX, 033XXXXXXXXX ou numéro international)",
        json_schema_extra={"example": "0612345678"}
    )
    message_type: WhatsAppMessageType = Field(
        default=WhatsAppMessageType.TEMPLATE,
        description="Type de message WhatsApp",
        json_schema_extra={"example": "template"}
    )
    message_text: str = Field(
        default="",
        description="Contenu du message texte WhatsApp",
        json_schema_extra={"example": "Bonjour, voici un message de test."}
    )
    excel_attachment: Optional[ExcelAttachment] = Field(
        None,
        description="Pièce jointe Excel (uniquement .xlsx ou .xls, requis pour le type 'document')"
    )
    template_name: Optional[str] = Field(
        None,
        description="Nom du template WhatsApp (requis pour le type 'template')",
        json_schema_extra={"example": "notification_alert"}
    )
    template_language: str = Field(
        default="fr",
        description="Code de langue du template WhatsApp",
        json_schema_extra={"example": "fr"}
    )
    template_components: Optional[List[Dict[str, Any]]] = Field(
        None,
        description="Composants du template WhatsApp (paramètres variables)"
    )
    subject: Optional[str] = Field(
        None,
        description="Sujet du message (utilisé pour les documents)",
        json_schema_extra={"example": "Rapport mensuel"}
    )
    
    @field_validator('phone_number')
    def validate_phone_number(cls, v):
        # Utiliser la fonction utilitaire pour formater le numéro
        return format_phone_number_for_whatsapp(v)
