from datetime import datetime

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from src.database import Base


class SyncState(Base):
    """Checkpoint and webhook state for one Google Calendar."""

    __tablename__ = "sync_state"

    calendar_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    sync_token: Mapped[str | None] = mapped_column(String(2000))
    channel_id: Mapped[str | None] = mapped_column(String(255), unique=True)
    resource_id: Mapped[str | None] = mapped_column(String(255))
    channel_expiration: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sync_status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending")
    last_error: Mapped[str | None] = mapped_column(String(2000), nullable=True)