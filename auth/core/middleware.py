"""
Module centralisant tous les middlewares de l'application.
Chaque middleware est défini dans son propre fichier pour maintenir une séparation des responsabilités,
mais est importé et exposé ici pour faciliter l'utilisation.
"""

from typing import Dict, Any
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from auth.core.logging import get_logger, log_exception
from auth.core.security import SecurityMiddleware
from auth.core.request_logging import request_logging_middleware
from auth.core.size_limit import request_size_middleware
from auth.core.auth_middleware import verify_token
from auth.core.rate_limit import rate_limit_middleware

logger = get_logger(__name__)

# Exception handling middleware
async def catch_exceptions_middleware(request: Request, call_next):
    """
    Middleware qui capture toutes les exceptions non gérées et les convertit en réponses HTTP appropriées.
    Journalise également les exceptions avec leur traceback complet.
    """
    try:
        return await call_next(request)
    except SQLAlchemyError as e:
        # Utiliser la nouvelle fonction log_exception pour capturer le traceback complet
        
        # Contexte de la requête pour aider au débogage
        context = {
            "path": request.url.path,
            "method": request.method,
            "client": request.client.host if request.client else "unknown",
            "headers": dict(request.headers),
        }
        
        # Journaliser l'exception avec son traceback complet
        log_exception(
            logger=logger,
            exception=e,
            message="Erreur de base de données",
            context=context,
            reraise=False  # Ne pas relever l'exception
        )
        
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "detail": "Une erreur de base de données est survenue",
                "type": "database_error"
            }
        )
    except Exception as e:
        # Utiliser la nouvelle fonction log_exception pour capturer le traceback complet
        
        # Contexte de la requête pour aider au débogage
        context = {
            "path": request.url.path,
            "method": request.method,
            "client": request.client.host if request.client else "unknown",
            "headers": dict(request.headers),
        }
        
        # Journaliser l'exception avec son traceback complet
        log_exception(
            logger=logger,
            exception=e,
            message="Erreur inattendue",
            context=context,
            reraise=False  # Ne pas relever l'exception
        )
        
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "detail": "Une erreur inattendue est survenue",
                "type": "internal_server_error"
            }
        )

# Mapping des noms aux middlewares réels
MIDDLEWARE_MAPPING: Dict[str, Any] = {
    "request_logging_middleware": request_logging_middleware,
    "request_size_middleware": request_size_middleware,
    "rate_limit_middleware": rate_limit_middleware,
    "SecurityMiddleware": SecurityMiddleware,
    "verify_token": verify_token,
    "catch_exceptions_middleware": catch_exceptions_middleware
}

def setup_middlewares(app: FastAPI, settings) -> None:
    """
    Configure tous les middlewares de l'application dans l'ordre spécifié.
    L'ordre est défini par l'ordre des middlewares dans la liste MIDDLEWARE_CONFIG.
    
    Args:
        app: L'application FastAPI
        settings: Les paramètres de configuration
    """
    # Appliquer les middlewares dans l'ordre spécifié
    for middleware_config in settings.MIDDLEWARE_CONFIG:
        if middleware_config["enabled"]:
            middleware_class = MIDDLEWARE_MAPPING[middleware_config["class"]]
            
            # Les classes de middleware doivent être ajoutées différemment des fonctions
            if isinstance(middleware_class, type):
                logger.info(f"Adding class middleware: {middleware_config['name']} - {middleware_config['description']}")
                app.add_middleware(middleware_class)
            else:
                logger.info(f"Adding function middleware: {middleware_config['name']} - {middleware_config['description']}")
                app.middleware("http")(middleware_class)

# Export tous les middlewares et utilitaires
__all__ = [
    "SecurityMiddleware",
    "request_logging_middleware",
    "request_size_middleware",
    "verify_token",
    "rate_limit_middleware",
    "catch_exceptions_middleware",
    "setup_middlewares"
]
