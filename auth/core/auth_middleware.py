from fastapi import Request
from fastapi.responses import JSONResponse

from auth.core.config import settings
from auth.services.auth_service import AuthService
from auth.settings import DEBUG


async def verify_token(request: Request, call_next):
    """
    Middleware pour vérifier le token Bearer sur toutes les routes sauf les endpoints publics.
    """
    auth_service = AuthService()

    # log request
    print("--------request received: -----", request.method, request.url.path)
    print("--------headers: -----:", request.headers)

    # vérifie la validité de la requête
    service_name = request.headers.get("X-Service-Name")
    path = request.url.path
    audience = service_name if service_name in settings.TRUSTED_SERVICES else settings.JWT_SERVER_AUDIENCE
    request.state.audience = audience
    auth_header = request.headers.get("Authorization")
    
    # Initialiser token_data à None par défaut
    request.state.token_data = None
    
    # Autoriser toutes les requêtes OPTIONS (pour CORS)
    if request.method == "OPTIONS":
        return await call_next(request)
    
    if not auth_header and any(path.startswith(public_path) for public_path in settings.PUBLIC_ENDPOINTS):
        print("--------request is public: -----", request.method, request.url.path)
        return await call_next(request)

    if not DEBUG:
        print("DEBUG: ", DEBUG)
        print("--------vérification de la validité de la requête-------------")
        print(request.headers)
        await auth_service.validate_service(service_name, request.headers.get("X-Request-ID"))

    if any(path.startswith(public_path) for public_path in settings.PUBLIC_INTERNAL_ENDPOINTS):
        print("--------request is public internal: -----", request.method, request.url.path)
        print(" ---------------- auth_header: ", auth_header)
        # if auth_header:
        #     return JSONResponse(
        #         status_code=401,
        #         content={"detail": "Unauthorized internal request"}
        #     )
        return await call_next(request)

    try:
        print("--------vérification de la validité du token-------------")
        if not auth_header or not auth_header.startswith("Bearer "):
            return JSONResponse(
                status_code=401,
                content={"detail": "Bearer token manquant ou invalide"}
            )
        
        token = auth_header.split(" ")[1]
        invitation_code = request.query_params.get("invitation_code")
        payload = await auth_service.verify_token(token, audience=audience, invitation_code=invitation_code)
        print("--------token valid -------------")
        print(payload)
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
