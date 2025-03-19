from fastapi import Request
from fastapi.responses import JSONResponse
from auth.core.config import settings
from auth.services.auth_service import AuthService

async def verify_token(request: Request, call_next):
    """
    Middleware pour vérifier le token Bearer sur toutes les routes sauf les endpoints publics.
    """
    path = request.url.path
    method = request.method
    
    # Autoriser toutes les requêtes OPTIONS (pour CORS)
    if request.headers.get("Authorization", request.headers.get("Bearer")):
        request.state.token_data = request.headers.get("Authorization", request.headers.get("Bearer"))

    if method == "OPTIONS":
        return await call_next(request)
    
    if any(path.startswith(public_path) for public_path in settings.PUBLIC_ENDPOINTS):
        return await call_next(request)

    try:
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return JSONResponse(
                status_code=401,
                content={"detail": "Bearer token manquant ou invalide"}
            )
        
        token = auth_header.split(" ")[1]
        
        invitation_code = request.query_params.get("invitation_code")
        
        auth_service = AuthService()
        payload = await auth_service.verify_token(token, invitation_code)
        
        if not payload:
            return JSONResponse(
                status_code=401,
                content={
                    "detail": {
                        "error": {
                            "error_id": None,
                            "message": "Token invalide ou expiré",
                            "code": 401,
                            "details": "Le token fourni n'est pas valide ou a expiré"
                        }
                    }
                }
            )
        
        # Ajouter les informations du token à la requête
        request.state.token_data = payload
        
        # Le token est valide, continuer
        return await call_next(request)
        
    except Exception as e:
        return JSONResponse(
            status_code=401,
            content={"detail": str(e)}
        )
