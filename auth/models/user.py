from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from auth.models.abstract_model import AbstractModel
from auth.database.models.user import UserDB


@dataclass
class User(AbstractModel):
    id : int
    username: str
    handle: str  # Identifiant unique style @handle
    email: str
    hashed_password: str
    is_active: bool
    is_superuser: bool
    created_at: datetime
    updated_at: Optional[datetime] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    
    # Informations essentielles
    phone_number: Optional[str] = None
    is_verified: Optional[bool] = None

    @classmethod
    def from_db(cls, user: UserDB):
        return User(
            id=user.id,
            username=user.username,
            handle=user.handle,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            hashed_password=user.hashed_password,
            is_active=user.is_active,
            is_superuser=user.is_superuser,
            created_at=user.created_at,
            updated_at=user.updated_at,
            phone_number=user.phone_number,
            is_verified=user.is_verified
        )

    def to_view(self):
        return {
            "username": self.username,
            "handle": self.handle,
            "email": self.email,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "phone_number": self.phone_number,
            "is_active": self.is_active,
            "is_superuser": self.is_superuser,
            "is_verified": self.is_verified,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }

    def to_redis(self):
        data = {
            "id": self.id,
            "username": self.username,
            "handle": self.handle,
            "email": self.email,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "phone_number": self.phone_number,
            "is_active": self.is_active,
            "is_superuser": self.is_superuser,
            "is_verified": self.is_verified
        }
        
        return data

