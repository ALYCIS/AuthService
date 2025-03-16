from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from auth.models.abstract_model import AbstractModel
from auth.database.models.user import UserDB


@dataclass
class User(AbstractModel):
    id: int
    username: str
    handle: str  # Identifiant unique style @handle
    email: str
    hashed_password: str
    is_active: bool
    is_superuser: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    @classmethod
    def from_db(cls, user: UserDB):
        return User(
            id=user.id,
            username=user.username,
            handle=user.handle,
            email=user.email,
            hashed_password=user.hashed_password,
            is_active=user.is_active,
            is_superuser=user.is_superuser,
            created_at=user.created_at,
            updated_at=user.updated_at
        )
