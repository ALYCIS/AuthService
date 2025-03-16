from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime
from auth.database.models.base import Base

class RevokedToken(Base):
    __tablename__ = "revoked_tokens"

    jti = Column(String(36), primary_key=True)  # JWT ID unique
    revoked_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    expires_at = Column(DateTime, nullable=False)
    revoked_by = Column(String, nullable=False)  # Username of the user who revoked the token
    device_info = Column(String, nullable=True)  # Information about the device that was using the token
