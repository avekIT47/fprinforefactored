"""Начальная схема: расширения + все таблицы.

Расширения pg_trgm и unaccent нужны поиску; создаются здесь же,
чтобы `alembic upgrade head` был самодостаточным.

Revision ID: 0001_initial
Revises:
Create Date: 2026-06-13
"""

from alembic import op
from app import models  # noqa: F401 — регистрирует таблицы в metadata
from app.db.base import Base

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute("CREATE EXTENSION IF NOT EXISTS unaccent")
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
