from datetime import datetime
from typing import Optional

from auth.models.abstract_model import AbstractModel


class InvitationCode(AbstractModel):
    def __init__(self, code: str, expires_at: datetime, created_by: str, is_superuser: bool,
                 used_at: Optional[datetime] = None):
        self.code = code
        self.expires_at = expires_at
        self.created_by = created_by
        self.is_superuser = is_superuser
        self.used_at = used_at

    @classmethod
    def from_db(cls, db_invitation):
        if not db_invitation:
            return None
        return cls(
            code=db_invitation.code,
            expires_at=db_invitation.expires_at,
            created_by=db_invitation.created_by,
            is_superuser=db_invitation.is_superuser,
            used_at=db_invitation.used_at
        )
