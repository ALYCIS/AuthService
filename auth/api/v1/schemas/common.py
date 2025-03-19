from pydantic import BaseModel, Field
from typing import Optional


class ErrorDetail(BaseModel):
    """
    Détails d'une erreur
    """
    message: str = Field(..., description="Message d'erreur")
    code: int = Field(..., description="Code d'erreur HTTP")
    details: Optional[str] = Field(None, description="Détails supplémentaires sur l'erreur")


class ErrorResponse(BaseModel):
    """
    Schéma pour les réponses d'erreur
    """
    error: ErrorDetail

    class Config:
        schema_extra = {
            "example": {
                "error": {
                    "message": "URI de redirection manquante",
                    "code": 400,
                    "details": "Le paramètre redirect_uri est requis pour l'authentification"
                }
            }
        }


class AuthErrorResponse(BaseModel):
    """
    Schéma pour les réponses d'erreur d'authentification
    """
    detail: str = Field(..., description="Détail de l'erreur d'authentification")

    class Config:
        schema_extra = {
            "example": {
                "detail": "Erreur lors de l'échange du code: invalid_grant"
            }
        }


# Exemples pour la documentation Swagger
class ResponseExamples:
    """
    Exemples de réponses pour la documentation Swagger
    """
    oauth_token_response_example = {
        "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c",
        "token_type": "bearer",
        "expires_in": 3600,
        "refresh_token": "1//04uYkP9q4Z9o5CgYIARAAGAQSNwF-L9IrNB7GmS1R9VmJ4gPgDGjf8xFYIPNVBNnmhUXBw9pcYbPHlZgpNaJjSGZm4NQ4DF9n8cQ",
        "user_info": {
            "id": 1,
            "username": "john.doe",
            "email": "john.doe@example.com",
            "is_active": True,
            "is_superuser": False,
            "google_id": "109876543210987654321"
        }
    }
    google_token_verify_valid_example = {
        "valid": True,
        "user_info": {
            "sub": "109876543210987654321",
            "email": "john.doe@example.com",
            "email_verified": True,
            "name": "John Doe",
            "picture": "https://lh3.googleusercontent.com/a/profile-picture",
            "given_name": "John",
            "family_name": "Doe",
            "locale": "fr",
            "iat": 1516239022,
            "exp": 1516242622
        }
    }
    google_token_verify_invalid_example = {
        "valid": False,
        "error": "Token expiré ou invalide"
    }
