import logging
import sys
import traceback
from typing import Optional, Any, Dict, Type

import structlog
from pythonjsonlogger import json

def setup_logging(log_level: str = "INFO", json_logs: bool = True) -> None:
    """
    Configure le logging pour l'application.
    
    Args:
        log_level: Niveau de log (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        json_logs: Si True, utilise le format JSON pour les logs
    """
    # Configuration de base du logging
    logging.basicConfig(
        level=log_level,
        stream=sys.stdout,
        format="%(message)s",
    )

    # Processeurs pour structlog
    processors = [
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
    ]

    if json_logs:
        # Configuration pour les logs JSON avec support amélioré pour les tracebacks
        formatter = json.JsonFormatter(
            "%(timestamp)s %(level)s %(name)s %(message)s %(exc_info)s",
            json_ensure_ascii=False,  # Pour les caractères non-ASCII
            json_indent=None  # Pas d'indentation pour réduire la taille
        )
        handler = logging.StreamHandler()
        handler.setFormatter(formatter)
        
        # Remplacer le handler par défaut
        root_logger = logging.getLogger()
        root_logger.handlers = [handler]
        
        # Ajouter le processeur JSON pour structlog
        processors.append(structlog.processors.JSONRenderer())
    else:
        # Format console pour le développement avec tracebacks colorés
        processors.append(
            structlog.dev.ConsoleRenderer(colors=True, sort_keys=True, exception_formatter=structlog.dev.plain_traceback)
        )

    structlog.configure(
        processors=processors,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

def get_logger(name: str) -> structlog.BoundLogger:
    """
    Crée un logger avec le nom spécifié.
    
    Args:
        name: Nom du logger
        
    Returns:
        Logger configuré
    """
    return structlog.get_logger(name)


def log_exception(
    logger: structlog.BoundLogger,
    exception: Exception,
    message: str = "Une exception s'est produite",
    level: str = "error",
    context: Optional[Dict[str, Any]] = None,
    reraise: bool = True,
) -> None:
    """
    Journalise une exception avec son traceback complet et éventuellement la relève.
    
    Args:
        logger: Le logger à utiliser
        exception: L'exception à journaliser
        message: Le message à journaliser
        level: Le niveau de log (error, warning, info, debug)
        context: Contexte supplémentaire à inclure dans le log
        reraise: Si True, relève l'exception après l'avoir journalisée
        
    Example:
        ```python
        try:
            # Code qui peut lever une exception
            result = some_risky_operation()
        except Exception as e:
            log_exception(logger, e, "Erreur lors de l'opération", context={"operation": "some_risky_operation"})
            # L'exception sera automatiquement relevée
        ```
    """
    context = context or {}
    
    # Extraire le traceback complet
    tb_str = ''.join(traceback.format_exception(type(exception), exception, exception.__traceback__))
    
    # Ajouter le traceback et l'exception au contexte
    context.update({
        "exception_type": exception.__class__.__name__,
        "exception_message": str(exception),
        "traceback": tb_str
    })
    
    # Journaliser avec le niveau approprié
    log_method = getattr(logger, level)
    log_method(message, exc_info=True, **context)
    
    # Relever l'exception si demandé
    if reraise:
        raise exception
