"""Đổi ngưỡng cảnh báo đạo văn mặc định từ 0,8 xuống 0,5 theo kết quả đo trong docs/EVALUATION.md.

Bài tập đã có giữ nguyên ngưỡng mà giảng viên đã đặt.

Revision ID: 0003_plagiarism_threshold
Revises: 0002_submission_results
Create Date: 2026-12-29
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0003_plagiarism_threshold"
down_revision: Union[str, None] = "0002_submission_results"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    _set_default("0.5")


def downgrade() -> None:
    _set_default("0.8")


def _set_default(value: str) -> None:
    # PostgreSQL chạy đúng một câu ALTER. SQLite, chỉ dùng khi kiểm thử, không có câu đó nên phải chép lại bảng.
    with op.batch_alter_table("problems") as table:
        table.alter_column("plagiarism_threshold", server_default=value)
