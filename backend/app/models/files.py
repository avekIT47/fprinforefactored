from sqlalchemy import BigInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.config import settings
from app.db.base import Base, TimestampMixin, UUIDMixin


class StoredFile(Base, UUIDMixin, TimestampMixin):
    """Метаданные файла в S3-хранилище (MinIO)."""

    __tablename__ = "files"

    bucket: Mapped[str] = mapped_column(String(100), nullable=False)
    key: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    filename: Mapped[str] = mapped_column(String(300), nullable=False)
    content_type: Mapped[str] = mapped_column(String(150), nullable=False)
    size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    kind: Mapped[str] = mapped_column(String(30), default="other", nullable=False)  # logo/protocol/...
    thumb_key: Mapped[str | None] = mapped_column(String(500), nullable=True)

    @property
    def public_url(self) -> str:
        return f"{settings.public_storage_url}/{self.key}"

    @property
    def thumb_public_url(self) -> str | None:
        return f"{settings.public_storage_url}/{self.thumb_key}" if self.thumb_key else None
