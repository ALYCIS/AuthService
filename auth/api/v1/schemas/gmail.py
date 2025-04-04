from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

from auth.api.v1.schemas.messaging import ExcelAttachment, BaseMessageResponse


class SendEmailRequest(BaseModel):
    """
    Schéma pour la requête d'envoi d'email via Gmail
    """
    to: str = Field(..., description="Adresse(s) email du/des destinataire(s), séparées par des virgules")
    subject: str = Field(..., description="Sujet de l'email")
    message: str = Field(..., description="Contenu texte de l'email")
    cc: Optional[List[str]] = Field(None, description="Liste des destinataires en copie")
    bcc: Optional[List[str]] = Field(None, description="Liste des destinataires en copie cachée")
    html_content: Optional[str] = Field(None, description="Contenu HTML de l'email (optionnel)")
    excel_attachment: Optional[ExcelAttachment] = Field(None, description="Pièce jointe Excel (uniquement .xlsx ou .xls)")


class SendEmailResponse(BaseMessageResponse):
    """
    Schéma pour la réponse d'envoi d'email via Gmail
    """
