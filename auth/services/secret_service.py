#!/usr/bin/env python3
import os
from typing import Dict, Any, Optional, Union
from auth.core.logging import get_logger
from auth.services.hvault_service import HVaultService
from auth.tools.singleton import Singleton
from auth.core.settings.redis import redis_settings

logger = get_logger(__name__)

SECRET_PATHS = {
    "jwt": "jwt",
    "oauth": {
        "google": {
            "client_id": "oauth/google/client_id",
            "client_secret": "oauth/google/client_secret",
        },
        "whatsapp": {
            "phone_number_id": "oauth/whatsapp/phone_number_id",
            "access_token": "oauth/whatsapp/access_token",
            "business_account_id": "oauth/whatsapp/business_account_id"
        },
    },
    "redis": {
        "basic_auth": {
            "user": "redis/basic_auth/user",
            "password": "redis/basic_auth/password"
        },
        "certs": {
            "server": {
                "tls.crt": "redis/certs/server/tls.crt",
                "tls.key": "redis/certs/server/tls.key"
            },
            "ca": {
                "tls.crt": "redis/certs/ca/tls.crt",
            },
            "client": {
                "tls.crt": "redis/certs/client/tls.crt",
                "tls.key": "redis/certs/client/tls.key"
            }
        }
    },
    "smtp": {
        "user": "smtp/user",
        "password": "smtp/password"
    },
}

# Chemins de destination pour les certificats
CERT_PATHS = {
    "ca": redis_settings.ssl_ca_certs,
    "client_cert": redis_settings.ssl_certfile,
    "client_key": redis_settings.ssl_keyfile,
}


class SecretService(metaclass=Singleton):
    def __init__(self):
        self.__hvault_client = None
        self.__jwt_secrets = None
        self.__oauth_credentials = {}
        self.__redis_credentials = None
        self.__smtp_credentials = None
        self.__whatsapp_credentials = None
        
        # Initialiser toutes les informations d'identification
        self.__init_all_credentials()

    def __init_all_credentials(self):
        """Initialise toutes les informations d'identification au démarrage"""
        logger.info("Initialisation des informations d'identification depuis Vault")
        
        # JWT
        self.__jwt_secrets = self.get_secret(SECRET_PATHS["jwt"])
        
        # OAuth (Google)
        self.__oauth_credentials["google"] = self.get_oauth_credentials("google")
        
        # WhatsApp
        self.__whatsapp_credentials = self.get_whatsapp_credentials()
        
        # Redis
        self.__redis_credentials = self.get_redis_credentials()
        
        # SMTP
        self.__smtp_credentials = self.get_smtp_credentials()
        
        logger.info("Initialisation des informations d'identification terminée")

    @property
    def vault(self) -> HVaultService:
        if self.__hvault_client is None:
            self.__hvault_client = HVaultService()
        return self.__hvault_client

    def get_secret(self, path: str, key: Optional[str] = None) -> Union[Dict[str, Any], Any, None]:
        try:
            return self.vault.get_secret(path, key)
        except Exception as e:
            logger.error(f"Erreur secret '{path}': {e}")
            return None
    
    def write_cert_to_file(self, cert_content: str, file_path: str) -> bool:
        try:
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            with open(file_path, 'w') as f:
                f.write(cert_content)
            os.chmod(file_path, 0o400)
            logger.info(f"Certificat écrit: {file_path}")
            return True
        except Exception as e:
            logger.error(f"Erreur écriture certificat {file_path}: {e}")
            return False
    
    def setup_redis_certs(self) -> bool:
        try:
            if not self.__redis_credentials or not self.__redis_credentials.get("certs"):
                logger.error("Certificats Redis non trouvés dans Vault")
                return False
            
            # Écrire les certificats
            ca_cert = self.__redis_credentials["certs"]["ca"].get("tls.crt")
            client_cert = self.__redis_credentials["certs"]["client"].get("tls.crt")
            client_key = self.__redis_credentials["certs"]["client"].get("tls.key")
            
            success = True
            if ca_cert:
                success &= self.write_cert_to_file(ca_cert, CERT_PATHS["ca"])
            else:
                logger.error("Certificat CA Redis manquant")
                success = False
                
            if client_cert:
                success &= self.write_cert_to_file(client_cert, CERT_PATHS["client_cert"])
            else:
                logger.error("Certificat client Redis manquant")
                success = False
                
            if client_key:
                success &= self.write_cert_to_file(client_key, CERT_PATHS["client_key"])
            else:
                logger.error("Clé client Redis manquante")
                success = False
                
            return success
        except Exception as e:
            logger.error(f"Erreur configuration certificats Redis: {e}")
            return False
    
    def get_oauth_credentials(self, provider: str) -> Optional[Dict[str, str]]:
        # Retourner les informations d'identification en cache si disponibles
        if provider in self.__oauth_credentials and self.__oauth_credentials[provider]:
            return self.__oauth_credentials[provider]
            
        if provider not in SECRET_PATHS["oauth"]:
            return None
            
        credentials = {}
        for key, path in SECRET_PATHS["oauth"][provider].items():
            value = self.get_secret(path)
            if value:
                credentials[key] = value
        
        # Mettre en cache les informations d'identification
        self.__oauth_credentials[provider] = credentials if credentials else None
        return self.__oauth_credentials[provider]
    
    def get_jwt_secrets(self) -> Optional[Dict[str, Any]]:
        return self.__jwt_secrets
    
    def get_smtp_credentials(self) -> Optional[Dict[str, Any]]:
        return self.__smtp_credentials
    
    def get_redis_credentials(self) -> Optional[Dict[str, Any]]:
        # Retourner les informations d'identification en cache si disponibles
        if self.__redis_credentials:
            return self.__redis_credentials
            
        credentials = {
            "basic_auth": {},
            "certs": {
                "server": {},
                "ca": {},
                "client": {}
            }
        }
        
        # Récupérer les informations d'authentification de base
        for key, path in SECRET_PATHS["redis"]["basic_auth"].items():
            value = self.get_secret(path)
            if value:
                credentials["basic_auth"][key] = value
        
        # Récupérer les certificats
        for cert_type in ["server", "ca", "client"]:
            for key, path in SECRET_PATHS["redis"]["certs"][cert_type].items():
                value = self.get_secret(path)
                if value:
                    credentials["certs"][cert_type][key] = value
        
        # Mettre en cache les informations d'identification
        self.__redis_credentials = credentials
        return credentials
    
    def get_whatsapp_credentials(self) -> Optional[Dict[str, Any]]:
        return self.__whatsapp_credentials


def get_secret_service() -> SecretService:
    return SecretService()
