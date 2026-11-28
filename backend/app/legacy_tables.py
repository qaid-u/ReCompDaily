"""Unused tables left over from sign-in, which was removed on 2026-11-26.

Migrations 0002-0004 created them. No app code reads or writes them. They are declared
here so the models still match the migrations, until a migration that drops them is
approved (or sign-in returns).
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    LargeBinary,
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
        CheckConstraint("failed_count >= 0", name="ck_owner_failed_count"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    only_one: Mapped[bool] = mapped_column(server_default=text("true"))
    last_totp_step: Mapped[int | None] = mapped_column(BigInteger)
    failed_count: Mapped[int] = mapped_column(server_default=text("0"))
    failed_window_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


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
