from enum import Enum
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

from auth.api.v1.schemas.messaging import ExcelAttachment, BaseMessageResponse
from auth.services.messaging_factory import ProviderType


class EmailProviderType(str, Enum):
    """
    Types de fournisseurs d'email disponibles
    """
    GMAIL = ProviderType.GMAIL.value  # Email via OAuth 2.0 (API Gmail)
    SMTP = ProviderType.SMTP.value    # Email direct via SMTP


class SendEmailRequest(BaseModel):
    """
    Schéma pour la requête d'envoi d'email
    """
    to: str = Field(..., description="Adresse(s) email du/des destinataire(s), séparées par des virgules")
    subject: str = Field(..., description="Sujet de l'email")
    message: str = Field(..., description="Contenu texte de l'email")
    cc: Optional[List[str]] = Field(None, description="Liste des destinataires en copie")
    bcc: Optional[List[str]] = Field(None, description="Liste des destinataires en copie cachée")
    html_content: Optional[str] = Field(None, description="Contenu HTML de l'email (optionnel)")
    excel_attachment: Optional[ExcelAttachment] = Field(None, description="Pièce jointe Excel (uniquement .xlsx ou .xls)")
    provider_type: EmailProviderType = Field(default=EmailProviderType.SMTP, description="Type de fournisseur à utiliser pour l'envoi d'email (gmail ou smtp)")


class SendEmailResponse(BaseMessageResponse):
    """
    Schéma pour la réponse d'envoi d'email via Gmail
    """
