"""ajustes_tfg: historial de claves, rol fijado por el administrador y diccionario de datos

Revision ID: 0009
Revises: 0008
Create Date: 2026-11-05
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: Union[str, None] = "0008"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Seguridad, punto 3 del TFG: no repetir ninguna de las tres claves anteriores
    op.create_table(
        "clave_anterior",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("id_usuario", sa.Integer(), sa.ForeignKey("usuario.id"), nullable=False),
        sa.Column("hash_clave", sa.String(120), nullable=False),
        sa.Column("reemplazada_en", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_clave_anterior_id_usuario", "clave_anterior", ["id_usuario"])
    # Tabla 30: el administrador asigna roles; la sincronizacion con el DMS ya no los pisa
    op.add_column("usuario", sa.Column("rol_fijado", sa.Boolean(), nullable=False, server_default="false"))
    # Tablas 23 y 25 del diccionario de datos. Una patente identifica la unidad y no se recorta:
    # si alguna no entra se detiene con un mensaje claro. La version es descriptiva y si se recorta.
    largas = op.get_bind().execute(sa.text("SELECT patente FROM unidad_demo WHERE length(patente) > 9")).scalars().all()
    if largas:
        raise RuntimeError(f"Corrija estas patentes de mas de 9 caracteres antes de migrar: {', '.join(largas)}")
    op.execute("UPDATE unidad_demo SET version = LEFT(version, 60) WHERE length(version) > 60")
    op.alter_column("unidad_demo", "patente", type_=sa.String(9), existing_type=sa.String(10))
    op.alter_column("unidad_demo", "version", type_=sa.String(60), existing_type=sa.String(80))
    op.alter_column("unidad_demo", "circuito", type_=sa.String(10), existing_type=sa.String(20))
    op.add_column("asignacion", sa.Column("motivo", sa.String(200), nullable=True))
    op.execute(
        """
        UPDATE asignacion a SET motivo = LEFT(e.datos->>'motivo', 200)
        FROM evento_unidad e WHERE e.id_evento = a.id_evento_apertura AND e.datos->>'motivo' IS NOT NULL
        """
    )
    op.execute(
        """
        DO $body$
        BEGIN
            IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'demo_app') THEN
                EXECUTE 'GRANT SELECT, INSERT, DELETE ON clave_anterior TO demo_app';
                EXECUTE 'GRANT USAGE, SELECT ON SEQUENCE clave_anterior_id_seq TO demo_app';
            END IF;
        END
        $body$;
        """
    )


def downgrade() -> None:
    op.drop_column("asignacion", "motivo")
    op.alter_column("unidad_demo", "circuito", type_=sa.String(20), existing_type=sa.String(10))
    op.alter_column("unidad_demo", "version", type_=sa.String(80), existing_type=sa.String(60))
    op.alter_column("unidad_demo", "patente", type_=sa.String(10), existing_type=sa.String(9))
    op.drop_column("usuario", "rol_fijado")
    op.drop_table("clave_anterior")
