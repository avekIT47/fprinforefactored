from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDMixin


class Region(Base, UUIDMixin, TimestampMixin):
    """Субъект Российской Федерации (нормализованный справочник)."""

    __tablename__ = "regions"

    code: Mapped[str] = mapped_column(String(16), unique=True, nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    type: Mapped[str] = mapped_column(String(32), nullable=False)  # city/oblast/republic/krai/...
    federal_district: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    map_path_id: Mapped[str | None] = mapped_column(String(16), nullable=True)
    has_data: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    data_status: Mapped[str] = mapped_column(String(20), default="missing", nullable=False)

    branch = relationship(
        "FederationBranch", back_populates="region", uselist=False, lazy="selectin"
    )
