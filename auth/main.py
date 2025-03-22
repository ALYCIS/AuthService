from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from auth.api.v1.api import api_router
from auth.core.config import settings
from auth.core.middleware import setup_middlewares
import os


def create_application() -> FastAPI:
    """
    Crée et configure l'application FastAPI.

    Returns:
        FastAPI: L'application FastAPI configurée
    """
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        openapi_url=f"{settings.API_V1_STR}/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
        swagger_ui_oauth2_redirect_url="/docs/oauth2-redirect",
        swagger_ui_init_oauth={
            "usePkceWithAuthorizationCodeGrant": True,
            "clientId": "squad_sync_client",
        }
    )

    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.BACKEND_CORS_ORIGINS,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Configuration des middlewares via la config
    setup_middlewares(app, settings)

    # Monter les routes
    app.include_router(api_router, prefix=settings.API_V1_STR)
    
    # Ajouter un endpoint de santé
    @app.get("/health")
    async def health_check():
        return JSONResponse(content={"status": "ok", "service": "auth-service"})

    # Monter les fichiers statiques si on est en prod
    if not settings.DEBUG:
        static_dir = os.path.join(os.path.dirname(__file__), "static")
        if os.path.exists(static_dir):
            # Monter les autres fichiers statiques
            app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")

    return app


app = create_application()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=5000, )
