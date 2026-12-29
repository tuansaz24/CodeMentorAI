"""Lưu kết quả từng test và thông báo của trình biên dịch vào bảng submissions.

Revision ID: 0002_submission_results
Revises: 0001_initial_schema
Create Date: 2026-12-29
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0002_submission_results"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

json_type = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.add_column("submissions", sa.Column("test_results", json_type, nullable=True))
    op.add_column("submissions", sa.Column("compile_output", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("submissions", "compile_output")
    op.drop_column("submissions", "test_results")
