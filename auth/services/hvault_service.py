#!/usr/bin/env python3
"""Service d'interaction avec HashiCorp Vault"""

import os
from typing import Dict, Any, Optional, Union, List
from auth.core.logging import get_logger

from vault_client import VaultClient

logger = get_logger(__name__)

class HVaultService:
    """Service d'accès à HashiCorp Vault"""
    
    def __init__(self):
        """Initialise le service Vault"""
        self.env = os.environ.get('ENV', 'dev')
        mount_point = f"{self.env}-secrets" if self.env != 'prod' else "secrets"
        
        # Chemin vers le certificat CA pour vérifier le serveur Vault
        ca_cert = os.environ.get('VAULT_CACERT')
        
        # Chemin vers le fichier contenant le token Vault
        token_file = os.environ.get('VAULT_TOKEN_FILE', '/run/secrets/vault_token')
        
        # Token direct (priorité plus basse que le fichier)
        token = os.environ.get('VAULT_TOKEN')
        
        # Lire le token depuis le fichier s'il existe
        if os.path.exists(token_file):
            try:
                with open(token_file, 'r') as f:
                    token = f.read().strip()
                    logger.info(f"Token Vault lu depuis {token_file}")
            except Exception as e:
                logger.error(f"Erreur lecture token depuis {token_file}: {e}")
        
        try:
            self.client = VaultClient(
                url=os.environ.get('VAULT_ADDR'),
                token=token,
                mount_point=mount_point,
                component_name="auth-api",
                verify=ca_cert
            )
            logger.info(f"Service Vault initialisé (env: {self.env}, TLS: {'activé' if ca_cert else 'désactivé'})")
        except Exception as e:
            logger.error(f"Erreur init Vault: {e}")
            self.client = None
    
    def get_secret(self, path: str, key: Optional[str] = None) -> Union[Dict[str, Any], Any, None]:
        """Récupère un secret depuis Vault"""
        try:
            if not self.client:
                return None
            return self.client.get_secret(path, key)
        except Exception as e:
            logger.error(f"Erreur récupération '{path}': {e}")
            return None
    
    def store_secret(self, path: str, data: Dict[str, Any]) -> bool:
        """Stocke un secret dans Vault"""
        try:
            if not self.client:
                return False
            return self.client.put_secret(path, data)
        except Exception as e:
            logger.error(f"Erreur stockage '{path}': {e}")
            return False
    
    def list_secrets(self, path: str = "") -> List[str]:
        """Liste les secrets dans un chemin donné"""
        try:
            if not self.client:
                return []
            return self.client.list_secrets(path)
        except Exception as e:
            logger.error(f"Erreur liste '{path}': {e}")
            return []
    
    def delete_secret(self, path: str) -> bool:
        """Supprime un secret de Vault"""
        try:
            if not self.client:
                return False
            return self.client.delete_secret(path)
        except Exception as e:
            logger.error(f"Erreur suppression '{path}': {e}")
            return False
