from typing import TypeVar, Generic, List, Optional
from fastapi import Request
from pydantic import BaseModel, ConfigDict
from math import ceil

T = TypeVar('T')

class Page(BaseModel, Generic[T]):
    """Réponse paginée standard."""
    
    items: List[T]
    total: int
    page: int
    limit: int
    pages: int
    links: Optional[dict] = None
    
    model_config = ConfigDict(arbitrary_types_allowed=True)

def paginate(
    items: List[T],
    page: int,
    limit: int,
    request: Request
) -> Page[T]:
    total = len(items)
    pages = ceil(total / limit)
    
    # Générer l'URL de base pour les liens
    base_url = str(request.url)
    if "?" in base_url:
        base_url = base_url.split("?")[0]
    
    # Créer les liens HATEOAS
    links = {
        "first": f"{base_url}?page=0&limit={limit}"
    }
    
    if pages > 1:
        links["last"] = f"{base_url}?page={pages - 1}&limit={limit}"
    
    if page < pages - 1:
        links["next"] = f"{base_url}?page={page + 1}&limit={limit}"
    
    if page > 0:
        links["prev"] = f"{base_url}?page={page - 1}&limit={limit}"
    
    # Ajouter les headers de pagination à la requête
    headers = {
        "X-Total-Count": str(total),
        "X-Page": str(page),
        "X-Pages": str(pages),
        "X-Limit": str(limit),
        "Link": []
    }
    
    for rel, url in links.items():
        headers["Link"].append(f'<{url}>; rel="{rel}"')
    
    headers["Link"] = ", ".join(headers["Link"])
    request.state.pagination_headers = headers
    
    return Page(
        items=items,
        total=total,
        page=page,
        limit=limit,
        pages=pages,
        links=links
    )

def paginated_response(func):
    """
    Décorateur pour paginer automatiquement les réponses des endpoints.
    
    Usage:
        @router.get("")
        @paginated_response
        async def list_items(
            request: Request,
            page: int = Query(0),
            limit: int = Query(5)
        ) -> Page[ItemResponse]:
            items = service.list_items()
            return items
    """
    async def wrapper(*args, **kwargs):
        # Extraire les paramètres de pagination et la requête
        request = None
        page = 0
        limit = 5
        
        # Chercher dans les args
        for arg in args:
            if isinstance(arg, Request):
                request = arg
        
        # Chercher dans les kwargs
        if "request" in kwargs:
            request = kwargs["request"]
        if "page" in kwargs:
            page = kwargs["page"]
        if "limit" in kwargs:
            limit = kwargs["limit"]
        
        if not request:
            raise ValueError("Le décorateur paginated_response nécessite Request")
        
        # Exécuter la fonction originale
        items = await func(*args, **kwargs)
        
        # Paginer les résultats
        page_response = paginate(items, page, limit, request)
        
        return page_response
    
    return wrapper
