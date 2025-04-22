from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from auth.api.v1.api import api_router
from auth.core.config import settings
from auth.core.middleware import setup_middlewares
from auth.core.settings.redis import redis_settings
from auth.services.secret_service import get_secret_service
from auth.core.logging import get_logger
import os

logger = get_logger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Code exécuté au démarrage
    if redis_settings.use_tls:
        logger.info("Configuration certificats Redis depuis Vault")
        secret_service = get_secret_service()
        
        if secret_service.setup_redis_certs():
            logger.info("Certificats Redis configurés")
        else:
            logger.warning("Échec configuration certificats Redis")
    else:
        logger.info("TLS désactivé pour Redis")
    
    yield  # Cède le contrôle à l'application
    
    # Code exécuté à l'arrêt (nettoyage)
    logger.info("Arrêt de l'application")


def create_application() -> FastAPI:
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
        },
        debug=settings.DEBUG,
        lifespan=lifespan
    )

    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.BACKEND_CORS_ORIGINS,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Configuration des middlewares
    setup_middlewares(app, settings)

    # Routes API
    app.include_router(api_router, prefix=settings.API_V1_STR)

    # Fichiers statiques (prod uniquement)
    if not settings.DEBUG:
        static_dir = os.path.join(os.path.dirname(__file__), "static")
        if os.path.exists(static_dir):
            app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")
    
    return app


app = create_application()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)
