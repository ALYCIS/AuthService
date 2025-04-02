from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any


class ExcelAttachment(BaseModel):
    """
    Schéma pour une pièce jointe Excel
    """
    filename: str = Field(..., description="Nom du fichier Excel (doit se terminer par .xlsx ou .xls)")
    content: str = Field(None, description="Contenu du fichier encodé en base64")
    
    @validator('filename')
    def validate_excel_filename(cls, v):
        if not v.lower().endswith(('.xlsx', '.xls')):
            # Le fichier doit avoir une extension .xlsx ou .xls
            raise ValueError(f"Le fichier doit être au format Excel (.xlsx ou .xls): {v}")
        return v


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


class SendEmailResponse(BaseModel):
    """
    Schéma pour la réponse d'envoi d'email via Gmail
    """
    success: bool = Field(..., description="Indique si l'email a été envoyé avec succès")
    message_id: Optional[str] = Field(None, description="ID du message envoyé")
    details: Optional[Dict[str, Any]] = Field(None, description="Détails supplémentaires sur l'envoi")
