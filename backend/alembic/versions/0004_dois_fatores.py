"""verificacao em duas etapas da administracao"""

import sqlalchemy as sa

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("usuarios", sa.Column("totp_segredo", sa.String(length=32), nullable=True))
    op.add_column("usuarios", sa.Column("totp_ultimo", sa.BigInteger(), nullable=True))
    op.add_column(
        "usuarios", sa.Column("totp_ativado_em", sa.DateTime(timezone=True), nullable=True)
    )
    op.create_table(
        "codigos_recuperacao",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.Column("codigo_hash", sa.String(length=64), nullable=False),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuarios.id"],
            name=op.f("fk_codigos_recuperacao_usuario_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_codigos_recuperacao")),
    )
    op.create_index(
        op.f("ix_codigos_recuperacao_usuario_id"), "codigos_recuperacao", ["usuario_id"]
    )


def downgrade() -> None:
    op.drop_table("codigos_recuperacao")
    for coluna in ("totp_ativado_em", "totp_ultimo", "totp_segredo"):
        op.drop_column("usuarios", coluna)
