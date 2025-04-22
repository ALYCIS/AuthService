import json
import logging
from typing import Any, Dict, Optional, Union

import redis
from auth.core.settings.redis import redis_settings
from auth.tools.singleton import Singleton

logger = logging.getLogger(__name__)


class RedisService(metaclass=Singleton):
    def __init__(self):
        self._client = None

    @property
    def client(self):
        if not self._client:
            try:
                connection_params = {
                    "host": redis_settings.host,
                    "port": redis_settings.port,
                    "db": redis_settings.db,
                    "decode_responses": True,
                    "socket_connect_timeout": 2,
                    "socket_timeout": 2,
                    "retry_on_timeout": True
                }
                
                if redis_settings.use_tls:
                    connection_params.update({
                        "ssl": True,
                        "ssl_cert_reqs": redis_settings.ssl_cert_reqs,
                        "ssl_ca_certs": redis_settings.ssl_ca_certs,
                        "ssl_certfile": redis_settings.ssl_certfile,
                        "ssl_keyfile": redis_settings.ssl_keyfile
                    })
                elif redis_settings.password:
                    connection_params["password"] = redis_settings.password
                
                self._client = redis.Redis(**connection_params)
                self._client.ping()
                logger.info(f"Redis connecté: {redis_settings.host}:{redis_settings.port}" + 
                           (" (TLS)" if redis_settings.use_tls else ""))
            except Exception as e:
                logger.error(f"Erreur Redis: {str(e)}")
                self._client = None
                raise
        return self._client

    def validate_request_id(self, service_name: str, request_id: str) -> bool:
        key = f"req:{service_name}:{request_id.split(':')[-1]}"
        try:
            return bool(self.client and self.client.exists(key))
        except:
            return False

    def register_request_id(self, service_name: str, request_id: str, ttl: int = 3600) -> bool:
        key = f"req:{service_name}:{request_id.split(':')[-1]}"
        try:
            return bool(self.client and self.client.set(key, "1", ex=ttl))
        except:
            return False

    def get_token(self, token_id: str) -> Optional[Dict]:
        try:
            if not self.client:
                return None
            token_data = self.client.get(f"token:{token_id}")
            return json.loads(token_data) if token_data else None
        except:
            return None

    def set_token(self, token_id: str, token_data: Dict, ttl: int = None) -> bool:
        try:
            if not self.client:
                return False
            expiry = ttl or redis_settings.token_expiry
            return bool(self.client.set(
                f"token:{token_id}", 
                json.dumps(token_data), 
                ex=expiry
            ))
        except:
            return False

    def invalidate_token(self, token_id: str) -> bool:
        try:
            if not self.client:
                return False
            return bool(self.client.delete(f"token:{token_id}"))
        except:
            return False

    def get_value(self, key: str) -> Optional[str]:
        try:
            return self.client.get(key) if self.client else None
        except:
            return None

    def set_value(self, key: str, value: str, ttl: int = None) -> bool:
        try:
            if not self.client:
                return False
            return bool(self.client.set(key, value, ex=ttl))
        except:
            return False

    def delete_value(self, key: str) -> bool:
        try:
            if not self.client:
                return False
            return bool(self.client.delete(key))
        except:
            return False

    def get_hash(self, key: str, field: str = None) -> Union[Dict, str, None]:
        try:
            if not self.client:
                return None
            if field:
                return self.client.hget(key, field)
            return self.client.hgetall(key)
        except:
            return None

    def set_hash(self, key: str, mapping: Dict, ttl: int = None) -> bool:
        try:
            if not self.client:
                return False
            result = self.client.hset(key, mapping=mapping)
            if ttl:
                self.client.expire(key, ttl)
            return bool(result)
        except:
            return False


# Instance singleton du service Redis
redis_service = RedisService()
