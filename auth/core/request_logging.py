import time
import datetime
from typing import Optional, Dict, Any
from fastapi import Request, Response
from auth.core.logging import get_logger

logger = get_logger(__name__)

async def request_logging_middleware(request: Request, call_next):
    """
    Middleware pour logger les détails de chaque requête.
    
    Args:
        request: La requête FastAPI
        call_next: La fonction pour appeler le prochain middleware
        
    Returns:
        La réponse HTTP
    """
    # Temps de début avec précision
    start_time = time.time()
    start_datetime = datetime.datetime.now().isoformat()
    
    # Information de base de la requête
    request_id = request.headers.get("X-Request-ID", "N/A")
    
    # Collecter les informations de la requête
    request_info: Dict[str, Any] = {
        "request_id": request_id,
        "method": request.method,
        "url": str(request.url),
        "path": request.url.path,
        "client_ip": request.client.host,
        "user_agent": request.headers.get("User-Agent", "N/A"),
        "timestamp": start_datetime,  # Horodatage ISO 8601 précis
        "query_params": dict(request.query_params) if request.query_params else None,
    }
    
    # Ajouter les en-têtes pertinents (sans les informations sensibles)
    safe_headers = {k: v for k, v in request.headers.items() 
                   if k.lower() not in ("authorization", "cookie", "x-api-key")}
    request_info["headers"] = safe_headers
    
    # Logger le début de la requête
    logger.info("request_started", **request_info)
    
    # Traiter la requête
    response: Optional[Response] = None
    try:
        response = await call_next(request)
        return response
    finally:
        # Calculer la durée et obtenir l'horodatage de fin
        end_time = time.time()
        duration = end_time - start_time
        end_datetime = datetime.datetime.now().isoformat()
        
        # Formater la durée pour une meilleure lisibilité
        duration_ms = round(duration * 1000, 2)  # Convertir en millisecondes avec 2 décimales
        
        # Logger la fin de la requête
        log_kwargs = {
            "request_id": request_id,
            "method": request.method,
            "url": str(request.url),
            "path": request.url.path,
            "duration": duration,  # Durée en secondes (pour le tri/filtrage)
            "duration_ms": duration_ms,  # Durée en ms (pour la lisibilité)
            "duration_human": f"{duration_ms} ms",  # Format lisible
            "start_time": start_datetime,
            "end_time": end_datetime,
            "status_code": response.status_code if response else "N/A",
            "client_ip": request.client.host
        }
        
        # Ajouter la taille de la réponse si disponible
        if response and "content-length" in response.headers:
            log_kwargs["response_size"] = response.headers["content-length"]
            
        # Logger avec le niveau approprié selon le status code
        if response:
            if response.status_code >= 500:
                logger.error("request_finished", **log_kwargs)
            elif response.status_code >= 400:
                logger.warning("request_finished", **log_kwargs)
            else:
                logger.info("request_finished", **log_kwargs)
