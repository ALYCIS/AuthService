import json
import logging
from typing import Any, Dict, Optional, Union

import redis
from auth.core.settings.redis import redis_settings
from auth.tools.singleton import Singleton

logger = logging.getLogger(__name__)


class RedisService(metaclass=Singleton):
    """
    Service pour interagir avec Redis
    """
    def __init__(self):
        self._client = None

    @property
    def client(self):
        if not self._client:
            try:
                self._client = redis.Redis(
                    host=redis_settings.host,
                    port=redis_settings.port,
                    password=redis_settings.password,
                    db=redis_settings.db,
                    decode_responses=True,
                    socket_connect_timeout=2,  # Timeout court pour éviter de bloquer l'application
                    socket_timeout=2,
                    retry_on_timeout=False  # Ne pas réessayer pour éviter de bloquer
                )
                # Tester la connexion
                assert self.is_connected()
                logger.info(f"Connexion Redis établie avec succès: {redis_settings.host}:{redis_settings.port}")
                print(f"Connexion Redis établie avec succès: {redis_settings.host}:{redis_settings.port}")
            except (redis.ConnectionError, redis.TimeoutError) as e:
                logger.warning(f"Redis non disponible: {str(e)}. L'application continuera à fonctionner sans Redis.")
                print(f"Redis non disponible: {str(e)}. L'application continuera à fonctionner sans Redis.")
                self._client = None
                raise
            except Exception as e:
                logger.error(f"Erreur inattendue lors de la connexion à Redis: {str(e)}")
                print(f"Erreur inattendue lors de la connexion à Redis: {str(e)}")
                self._client = None
                raise
        return self._client

    def is_connected(self) -> bool:
        """
        Vérifie si la connexion à Redis est active
        """
        if not self._client:
            return False
        try:
            return self._client.ping()
        except Exception as e:
            logger.warning(f"Erreur lors de la vérification de la connexion Redis: {str(e)}")
            print(f"Erreur lors de la vérification de la connexion Redis: {str(e)}")
            raise
            return False

    def set(self, key: str, value: Any, expiry: Optional[int] = None) -> bool:
        """
        Stocke une valeur dans Redis
        
        Args:
            key: Clé de la valeur
            value: Valeur à stocker (sera convertie en JSON)
            expiry: Durée d'expiration en secondes (utilise la valeur par défaut si non spécifiée)
            
        Returns:
            bool: True si l'opération a réussi, False sinon
        """
        if not self._client:
            logger.debug("Client Redis non disponible, opération ignorée")
            return False

        try:
            # Convertir en JSON si ce n'est pas une chaîne
            if not isinstance(value, str):
                value = json.dumps(value)
                
            # Utiliser l'expiration par défaut si non spécifiée
            if expiry is None:
                expiry = redis_settings.token_expiry
                
            return self._client.set(key, value, ex=expiry)
        except Exception as e:
            logger.error(f"Erreur lors du stockage dans Redis: {str(e)}")
            return False

    def get(self, key: str, as_json: bool = True) -> Union[Dict, str, None]:
        """
        Récupère une valeur depuis Redis
        
        Args:
            key: Clé de la valeur à récupérer
            as_json: Si True, tente de convertir la valeur en JSON
            
        Returns:
            La valeur récupérée, ou None si la clé n'existe pas
        """
        if not self._client:
            logger.debug("Client Redis non disponible, opération ignorée")
            return None

        try:
            value = self._client.get(key)
            if value is None:
                return None
                
            if as_json:
                try:
                    return json.loads(value)
                except json.JSONDecodeError:
                    # Si ce n'est pas du JSON valide, retourner la chaîne brute
                    return value
            return value
        except Exception as e:
            logger.error(f"Erreur lors de la récupération depuis Redis: {str(e)}")
            return None

    def delete(self, key: str) -> bool:
        """
        Supprime une clé de Redis
        
        Args:
            key: Clé à supprimer
            
        Returns:
            bool: True si l'opération a réussi, False sinon
        """
        if not self._client:
            logger.debug("Client Redis non disponible, opération ignorée")
            return False

        try:
            return bool(self._client.delete(key))
        except Exception as e:
            logger.error(f"Erreur lors de la suppression depuis Redis: {str(e)}")
            return False

    def exists(self, key: str) -> bool:
        """
        Vérifie si une clé existe dans Redis
        
        Args:
            key: Clé à vérifier
            
        Returns:
            bool: True si la clé existe, False sinon
        """
        if not self._client:
            logger.debug("Client Redis non disponible, opération ignorée")
            return False

        try:
            return bool(self._client.exists(key))
        except Exception as e:
            logger.error(f"Erreur lors de la vérification d'existence dans Redis: {str(e)}")
            return False

    def set_token(self, user_id: str, token_data: Dict[str, Any], expiry: Optional[int] = None) -> bool:
        """
        Stocke les données de token pour un utilisateur
        
        Args:
            user_id: ID de l'utilisateur
            token_data: Données du token à stocker
            expiry: Durée d'expiration en secondes
            
        Returns:
            bool: True si l'opération a réussi, False sinon
        """
        key = f"user:{user_id}:token"
        return self.set(key, token_data, expiry)

    def get_token(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        Récupère les données de token pour un utilisateur
        
        Args:
            user_id: ID de l'utilisateur
            
        Returns:
            Dict: Données du token, ou None si non trouvé
        """
        key = f"user:{user_id}:token"
        return self.get(key)

    def delete_token(self, user_id: str) -> bool:
        """
        Supprime les données de token pour un utilisateur
        
        Args:
            user_id: ID de l'utilisateur
            
        Returns:
            bool: True si l'opération a réussi, False sinon
        """
        key = f"user:{user_id}:token"
        return self.delete(key)


# Instance singleton du service Redis
redis_service = RedisService()
