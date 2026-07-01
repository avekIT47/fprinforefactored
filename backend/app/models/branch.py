import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDMixin


class FederationBranch(Base, UUIDMixin, TimestampMixin):
    """Региональное отделение / аккредитованная региональная федерация."""

    __tablename__ = "federation_branches"

    region_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("regions.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    official_name: Mapped[str] = mapped_column(String(300), nullable=False)
    short_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    logo_file_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("files.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(20), default="unknown", nullable=False)
    data_status: Mapped[str] = mapped_column(String(20), default="missing", nullable=False)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    region = relationship("Region", back_populates="branch", lazy="joined")
    logo_file = relationship("StoredFile", lazy="joined", foreign_keys=[logo_file_id])
    contacts: Mapped[list["BranchContact"]] = relationship(
        back_populates="branch", lazy="selectin", cascade="all, delete-orphan"
    )
    links: Mapped[list["BranchLink"]] = relationship(
        back_populates="branch", lazy="selectin", cascade="all, delete-orphan"
    )
    people: Mapped[list["BranchPerson"]] = relationship(
        back_populates="branch", lazy="selectin", cascade="all, delete-orphan"
    )
    logos: Mapped[list["BranchLogo"]] = relationship(
        back_populates="branch", lazy="selectin", cascade="all, delete-orphan"
    )


class BranchContact(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "branch_contacts"

    branch_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("federation_branches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    kind: Mapped[str] = mapped_column(String(20), nullable=False)  # email/phone/address/other
    value: Mapped[str] = mapped_column(String(500), nullable=False)
    label: Mapped[str | None] = mapped_column(String(160), nullable=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source: Mapped[str] = mapped_column(String(20), default="manual", nullable=False)  # manual/import

    branch = relationship("FederationBranch", back_populates="contacts")


class BranchLink(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "branch_links"

    branch_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("federation_branches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    kind: Mapped[str] = mapped_column(String(20), nullable=False)  # website/vk/telegram/...
    url: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_stale: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source: Mapped[str] = mapped_column(String(20), default="manual", nullable=False)

    branch = relationship("FederationBranch", back_populates="links")


class BranchPerson(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "branch_people"

    branch_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("federation_branches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    role: Mapped[str] = mapped_column(String(160), default="Руководитель", nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source: Mapped[str] = mapped_column(String(20), default="manual", nullable=False)

    branch = relationship("FederationBranch", back_populates="people")


class BranchLogo(Base, UUIDMixin, TimestampMixin):
    """История логотипов отделения; актуальный дублируется в branch.logo_file_id."""

    __tablename__ = "branch_logos"

    branch_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("federation_branches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    file_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("files.id", ondelete="CASCADE"), nullable=False
    )
    is_current: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    branch = relationship("FederationBranch", back_populates="logos")
    file = relationship("StoredFile", lazy="joined")
