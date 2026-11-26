import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    LargeBinary,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Owner(Base):
    __tablename__ = "owner"
    __table_args__ = (
        # Together these two allow at most one row.
        CheckConstraint("only_one", name="ck_owner_only_one"),
        UniqueConstraint("only_one", name="uq_owner_only_one"),
        UniqueConstraint("google_sub", name="uq_owner_google_sub"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    only_one: Mapped[bool] = mapped_column(server_default=text("true"))
    google_sub: Mapped[str] = mapped_column(Text)


class AuthSession(Base):
    __tablename__ = "auth_session"
    __table_args__ = (
        CheckConstraint("expires_at > created_at", name="ck_auth_session_expiry"),
        UniqueConstraint("token_hash", name="uq_auth_session_token_hash"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    owner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("owner.id", ondelete="CASCADE", name="fk_auth_session_owner")
    )
    token_hash: Mapped[bytes] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
