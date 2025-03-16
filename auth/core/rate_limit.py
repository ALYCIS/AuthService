import time
from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Dict, Deque
from fastapi import Request, HTTPException, status
from auth.core.logging import get_logger

logger = get_logger(__name__)

@dataclass
class RateLimitConfig:
    """Configuration pour le rate limiting."""
    requests_per_minute: int = 60
    window_size: int = 60  # en secondes

class InMemoryRateLimiter:
    """Rate limiter en mémoire utilisant une fenêtre glissante."""
    
    def __init__(self, config: RateLimitConfig):
        self.config = config
        # Dictionnaire de files pour stocker les timestamps des requêtes
        self._requests: Dict[str, Deque[float]] = defaultdict(lambda: deque())
    
    def _clean_old_requests(self, key: str, now: float):
        """Nettoie les requêtes plus vieilles que window_size."""
        window_start = now - self.config.window_size
        
        # Garder seulement les requêtes dans la fenêtre de temps
        while self._requests[key] and self._requests[key][0] < window_start:
            self._requests[key].popleft()
            
        # Supprimer la clé si elle est vide
        if not self._requests[key]:
            del self._requests[key]
    
    def is_rate_limited(self, key: str) -> bool:
        """
        Vérifie si une clé a dépassé sa limite de taux.
        
        Args:
            key: Identifiant unique (ex: IP + endpoint)
            
        Returns:
            bool: True si la limite est dépassée
        """
        now = time.time()
        
        # Nettoyer les vieilles requêtes
        self._clean_old_requests(key, now)
        
        # Vérifier la limite
        if len(self._requests[key]) >= self.config.requests_per_minute:
            return True
            
        # Ajouter la nouvelle requête
        self._requests[key].append(now)
        return False

# Instance globale du rate limiter
_rate_limiter = InMemoryRateLimiter(RateLimitConfig())

async def rate_limit_middleware(request: Request, call_next):
    """
    Middleware pour le rate limiting.
    
    Args:
        request: La requête FastAPI
        call_next: La fonction pour appeler le prochain middleware
        
    Returns:
        La réponse HTTP
        
    Raises:
        HTTPException: Si la limite de taux est dépassée
    """
    # Créer une clé unique pour cette IP et cet endpoint
    key = f"rate_limit:{request.client.host}:{request.url.path}"
    
    # Vérifier la limite
    if _rate_limiter.is_rate_limited(key):
        logger.warning(
            "rate_limit_exceeded",
            ip=request.client.host,
            path=request.url.path
        )
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "message": "Trop de requêtes. Veuillez réessayer plus tard.",
                "retry_after": "60 seconds"
            }
        )
    
    return await call_next(request)
