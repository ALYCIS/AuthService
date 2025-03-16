from datetime import datetime
from typing import Optional

from auth.models.abstract_model import AbstractModel


class RevokedToken(AbstractModel):
    def __init__(self, jti: str, expires_at: datetime, revoked_by: str, device_info: Optional[str] = None):
        self.jti = jti
        self.expires_at = expires_at
        self.revoked_by = revoked_by
        self.device_info = device_info

    @classmethod
    def from_db(cls, db_token):
        if not db_token:
            return None
        return cls(
            jti=db_token.jti,
            expires_at=db_token.expires_at,
            revoked_by=db_token.revoked_by,
            device_info=db_token.device_info
        )
