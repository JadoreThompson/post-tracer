import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from core.db.model import Base
from core.db.util import datetime_tz, uuid_pk
from lib.util import get_datetime

from .enums import Platform, PostStatus


class Post(Base):
    __tablename__ = "posts"

    id: Mapped[uuid.UUID] = uuid_pk()
    campaign_id: Mapped[uuid.UUID] = mapped_column(
        sa.UUID(as_uuid=True),
        sa.ForeignKey("campaigns.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    platform: Mapped[Platform] = mapped_column(
        sa.Enum(
            Platform,
            name="post_platform",
            native_enum=False,
            values_callable=lambda enum_type: [member.value for member in enum_type],
        ),
        nullable=False,
    )
    url: Mapped[str] = mapped_column(sa.String(2048), nullable=False)
    status: Mapped[PostStatus] = mapped_column(
        sa.Enum(
            PostStatus,
            name="post_status",
            native_enum=False,
            values_callable=lambda enum_type: [member.value for member in enum_type],
        ),
        nullable=False,
        default=PostStatus.ACTIVE,
        server_default=PostStatus.ACTIVE.value,
    )
    uploaded_at: Mapped[datetime] = datetime_tz()
    created_at: Mapped[datetime] = datetime_tz()
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True),
        nullable=False,
        default=get_datetime,
        onupdate=get_datetime,
    )

    __table_args__ = (
        sa.CheckConstraint(
            "length(trim(url)) > 0",
            name="ck_posts_url_not_empty",
        ),
        sa.UniqueConstraint(
            "campaign_id",
            "url",
            name="uq_posts_campaign_url",
        ),
    )


class PostSnapshot(Base):
    """Append-only time-series snapshot of a post's metrics."""

    __tablename__ = "post_snapshots"

    id: Mapped[uuid.UUID] = uuid_pk()
    post_id: Mapped[uuid.UUID] = mapped_column(
        sa.UUID(as_uuid=True),
        sa.ForeignKey("posts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    captured_at: Mapped[datetime] = datetime_tz(index=True)
    views: Mapped[int] = mapped_column(sa.BigInteger, nullable=False, default=0)
    likes: Mapped[int] = mapped_column(sa.BigInteger, nullable=False, default=0)
    comments: Mapped[int] = mapped_column(sa.BigInteger, nullable=False, default=0)
    shares: Mapped[int] = mapped_column(sa.BigInteger, nullable=False, default=0)
    saves: Mapped[int] = mapped_column(sa.BigInteger, nullable=False, default=0)

    __table_args__ = (
        sa.Index(
            "ix_post_snapshots_post_id_captured_at",
            "post_id",
            "captured_at",
        ),
    )
