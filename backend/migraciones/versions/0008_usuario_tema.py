"""usuario_tema: apariencia elegida por cada usuario (claro u oscuro)

Revision ID: 0008
Revises: 0007
Create Date: 2026-11-01
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: Union[str, None] = "0007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("usuario", sa.Column("tema", sa.String(10), nullable=False, server_default="claro"))


def downgrade() -> None:
    op.drop_column("usuario", "tema")
