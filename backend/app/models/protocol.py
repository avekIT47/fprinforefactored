import uuid

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDMixin


class Protocol(Base, UUIDMixin, TimestampMixin):
    """Гибридное хранение: метаданные в БД, файл в S3 (file_id) и/или external_url."""

    __tablename__ = "protocols"

    region_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("regions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    competition_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("competitions.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(400), nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    discipline: Mapped[str | None] = mapped_column(String(120), nullable=True)
    competition_type: Mapped[str | None] = mapped_column(String(120), nullable=True)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    file_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("files.id", ondelete="SET NULL"), nullable=True
    )
    external_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    parsed_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    text_index_status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    data_status: Mapped[str] = mapped_column(String(20), default="confirmed", nullable=False)

    region = relationship("Region", lazy="joined")
    competition = relationship("Competition", lazy="joined")
    file = relationship("StoredFile", lazy="joined")
