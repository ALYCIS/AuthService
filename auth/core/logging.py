import logging
import sys
from typing import Any, Dict

import structlog
from pythonjsonlogger import jsonlogger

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
        # Configuration pour les logs JSON
        formatter = jsonlogger.JsonFormatter(
            "%(timestamp)s %(level)s %(name)s %(message)s"
        )
        handler = logging.StreamHandler()
        handler.setFormatter(formatter)
        
        # Remplacer le handler par défaut
        root_logger = logging.getLogger()
        root_logger.handlers = [handler]
        
        # Ajouter le processeur JSON pour structlog
        processors.append(structlog.processors.JSONRenderer())
    else:
        # Format console pour le développement
        processors.append(
            structlog.dev.ConsoleRenderer(colors=True, sort_keys=True)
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
