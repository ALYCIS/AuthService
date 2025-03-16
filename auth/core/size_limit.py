from typing import Optional
from fastapi import Request, HTTPException, status
from auth.core.logging import get_logger

logger = get_logger(__name__)

class RequestSizeLimiter:
    """Limiteur de taille pour les requêtes."""
    
    def __init__(
        self,
        max_body_size: int = 1024 * 1024,  # 1 MB par défaut
        max_file_size: int = 5 * 1024 * 1024,  # 5 MB par défaut
    ):
        """
        Args:
            max_body_size: Taille maximale du body en bytes
            max_file_size: Taille maximale d'un fichier en bytes
        """
        self.max_body_size = max_body_size
        self.max_file_size = max_file_size
    
    async def check_body_size(self, request: Request) -> Optional[int]:
        """
        Vérifie la taille du body de la requête.
        
        Args:
            request: La requête FastAPI
            
        Returns:
            int: Taille du body si disponible
            
        Raises:
            HTTPException: Si la taille dépasse la limite
        """
        if request.headers.get("content-length"):
            content_length = int(request.headers["content-length"])
            if content_length > self.max_body_size:
                logger.warning(
                    "request_body_too_large",
                    size=content_length,
                    limit=self.max_body_size,
                    path=request.url.path,
                    client_ip=request.client.host
                )
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail={
                        "message": "Le corps de la requête est trop grand",
                        "max_size": f"{self.max_body_size / 1024 / 1024:.1f}MB",
                        "received_size": f"{content_length / 1024 / 1024:.1f}MB"
                    }
                )
            return content_length
        return None

    async def check_file_size(self, request: Request):
        """
        Vérifie la taille des fichiers uploadés.
        
        Args:
            request: La requête FastAPI
            
        Raises:
            HTTPException: Si un fichier dépasse la limite
        """
        if request.headers.get("content-type", "").startswith("multipart/form-data"):
            form = await request.form()
            for field in form:
                if hasattr(form[field], "file"):
                    # C'est un fichier
                    file = form[field]
                    content = await file.read()
                    if len(content) > self.max_file_size:
                        logger.warning(
                            "uploaded_file_too_large",
                            filename=file.filename,
                            size=len(content),
                            limit=self.max_file_size,
                            path=request.url.path,
                            client_ip=request.client.host
                        )
                        raise HTTPException(
                            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                            detail={
                                "message": "Le fichier uploadé est trop grand",
                                "filename": file.filename,
                                "max_size": f"{self.max_file_size / 1024 / 1024:.1f}MB",
                                "received_size": f"{len(content) / 1024 / 1024:.1f}MB"
                            }
                        )
                    # Remettre le pointeur au début pour les handlers suivants
                    await file.seek(0)

# Instance globale du limiteur
_size_limiter = RequestSizeLimiter()

async def request_size_middleware(request: Request, call_next):
    """
    Middleware pour limiter la taille des requêtes.
    
    Args:
        request: La requête FastAPI
        call_next: La fonction pour appeler le prochain middleware
        
    Returns:
        La réponse HTTP
        
    Raises:
        HTTPException: Si la requête est trop grande
    """
    # Vérifier la taille du body
    await _size_limiter.check_body_size(request)
    
    # Vérifier la taille des fichiers si c'est un upload
    await _size_limiter.check_file_size(request)
    
    return await call_next(request)
