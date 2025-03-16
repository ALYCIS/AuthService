import time
from typing import Optional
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
    # Temps de début
    start_time = time.time()
    
    # Information de base de la requête
    request_id = request.headers.get("X-Request-ID", "N/A")
    
    # Logger le début de la requête
    logger.info(
        "request_started",
        request_id=request_id,
        method=request.method,
        url=str(request.url),
        client_ip=request.client.host,
        user_agent=request.headers.get("User-Agent", "N/A")
    )
    
    # Traiter la requête
    response: Optional[Response] = None
    try:
        response = await call_next(request)
        return response
    finally:
        # Calculer la durée
        duration = time.time() - start_time
        
        # Logger la fin de la requête
        log_kwargs = {
            "request_id": request_id,
            "method": request.method,
            "url": str(request.url),
            "duration": duration,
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
