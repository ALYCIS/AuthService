from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, Any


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


class BaseMessageResponse(BaseModel):
    """
    Schéma de base pour les réponses d'envoi de messages
    """
    success: bool = Field(..., description="Indique si le message a été envoyé avec succès")
    message_id: Optional[str] = Field(None, description="ID du message envoyé")
    details: Optional[Dict[str, Any]] = Field(None, description="Détails supplémentaires sur l'envoi")
