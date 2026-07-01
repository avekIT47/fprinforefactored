"""Добавляет users.token_version — версия для отзыва JWT.

При инкременте все ранее выпущенные access/refresh токены пользователя
перестают действовать (logout, блокировка, смена ролей/пароля).

0001_initial создаёт таблицы через Base.metadata.create_all, поэтому на свежей
БД колонка уже есть — добавляем её только если отсутствует (апгрейд старых БД).

Revision ID: 0002_token_version
Revises: 0001_initial
Create Date: 2026-06-17
"""

import sqlalchemy as sa

from alembic import op

revision = "0002_token_version"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def _columns(table: str) -> set[str]:
    inspector = sa.inspect(op.get_bind())
    return {c["name"] for c in inspector.get_columns(table)}


def upgrade() -> None:
    if "token_version" not in _columns("users"):
        op.add_column(
            "users",
            sa.Column("token_version", sa.Integer(), nullable=False, server_default="0"),
        )


def downgrade() -> None:
    if "token_version" in _columns("users"):
        op.drop_column("users", "token_version")
