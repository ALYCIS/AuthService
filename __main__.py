import os
import uvicorn
from auth.main import create_application
from auth.core.logging import setup_logging, get_logger
from auth.core.monitoring import init_monitoring

# Configuration du logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
JSON_LOGS = os.getenv("JSON_LOGS", "true").lower() == "true"
setup_logging(log_level=LOG_LEVEL, json_logs=JSON_LOGS)

logger = get_logger(__name__)


def main():
    """Point d'entrée principal de l'application."""
    try:
        # Création de l'application
        app = create_application()

        # Initialisation de la surveillance Prometheus
        init_monitoring(app)

        # Configuration uvicorn
        config = uvicorn.Config(
            app,
            host="0.0.0.0",
            port=int(os.getenv("PORT", "8002")),
            reload=os.getenv("DEBUG", "false").lower() == "true",
            workers=int(os.getenv("WORKERS", "1")),
            log_level=LOG_LEVEL.lower(),
            proxy_headers=True,
            forwarded_allow_ips="*",
            access_log=True,
        )

        # Démarrage du serveur
        server = uvicorn.Server(config)
        logger.info(
            "starting_server",
            host=config.host,
            port=config.port,
            workers=config.workers,
            reload=config.reload,
        )
        server.run()

    except Exception as e:
        logger.error(
            "server_startup_error",
            error=str(e),
            exc_info=True
        )
        raise


if __name__ == "__main__":
    main()
