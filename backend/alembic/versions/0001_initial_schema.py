"""Initial schema with 7 core tables synced to Word Report Ch.2 (UUID / ENUM / JSONB).

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

json_type = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")

user_role_enum = sa.Enum("admin", "lecturer", "student", name="user_role")
submission_status_enum = sa.Enum(
    "PENDING", "AC", "WA", "TLE", "MLE", "CE", "RE", name="submission_status"
)
ast_tier_enum = sa.Enum("same_class", "historical", "seed", name="ast_tier")


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=150), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", user_role_enum, nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "classes",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("lecturer_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("semester", sa.String(length=50), nullable=False),
        sa.ForeignKeyConstraint(["lecturer_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_classes_lecturer_id", "classes", ["lecturer_id"], unique=False)

    op.create_table(
        "problems",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("class_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("time_limit_ms", sa.Integer(), nullable=False, server_default="1000"),
        sa.Column("memory_limit_kb", sa.Integer(), nullable=False, server_default="65536"),
        sa.Column("plagiarism_threshold", sa.Float(), nullable=False, server_default="0.8"),
        sa.CheckConstraint("time_limit_ms > 0", name="ck_problems_time_limit_positive"),
        sa.CheckConstraint("memory_limit_kb > 0", name="ck_problems_memory_limit_positive"),
        sa.CheckConstraint(
            "plagiarism_threshold >= 0.0 AND plagiarism_threshold <= 1.0",
            name="ck_problems_plagiarism_threshold_range",
        ),
        sa.ForeignKeyConstraint(["class_id"], ["classes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_problems_class_id", "problems", ["class_id"], unique=False)

    op.create_table(
        "test_cases",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("problem_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("input_data", sa.Text(), nullable=False),
        sa.Column("expected_output", sa.Text(), nullable=False),
        sa.Column("is_hidden", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.ForeignKeyConstraint(["problem_id"], ["problems.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_test_cases_problem_id", "test_cases", ["problem_id"], unique=False)

    op.create_table(
        "submissions",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("problem_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("language", sa.String(length=20), nullable=False),
        sa.Column("source_code", sa.Text(), nullable=False),
        sa.Column("status", submission_status_enum, nullable=False, server_default="PENDING"),
        sa.Column("runtime_ms", sa.Integer(), nullable=True),
        sa.Column("memory_kb", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "language IN ('c', 'cpp', 'java', 'python')",
            name="ck_submissions_language",
        ),
        sa.ForeignKeyConstraint(["problem_id"], ["problems.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_submissions_problem_id", "submissions", ["problem_id"], unique=False)
    op.create_index("ix_submissions_user_id", "submissions", ["user_id"], unique=False)

    op.create_table(
        "ast_fingerprints",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("submission_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("problem_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("tier", ast_tier_enum, nullable=False),
        sa.Column("hash_values_json", json_type, nullable=False),
        sa.ForeignKeyConstraint(["problem_id"], ["problems.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["submission_id"], ["submissions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ast_fingerprints_problem_id", "ast_fingerprints", ["problem_id"], unique=False)
    op.create_index(
        "ix_ast_fingerprints_submission_id", "ast_fingerprints", ["submission_id"], unique=False
    )

    op.create_table(
        "ai_feedback",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("submission_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("time_complexity", sa.String(length=50), nullable=False),
        sa.Column("space_complexity", sa.String(length=50), nullable=False),
        sa.Column("logic_flaws", json_type, nullable=False),
        sa.Column("optimization_hint", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["submission_id"], ["submissions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("submission_id", name="uq_ai_feedback_submission_id"),
    )


def downgrade() -> None:
    op.drop_table("ai_feedback")
    op.drop_index("ix_ast_fingerprints_submission_id", table_name="ast_fingerprints")
    op.drop_index("ix_ast_fingerprints_problem_id", table_name="ast_fingerprints")
    op.drop_table("ast_fingerprints")
    op.drop_index("ix_submissions_user_id", table_name="submissions")
    op.drop_index("ix_submissions_problem_id", table_name="submissions")
    op.drop_table("submissions")
    op.drop_index("ix_test_cases_problem_id", table_name="test_cases")
    op.drop_table("test_cases")
    op.drop_index("ix_problems_class_id", table_name="problems")
    op.drop_table("problems")
    op.drop_index("ix_classes_lecturer_id", table_name="classes")
    op.drop_table("classes")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        ast_tier_enum.drop(bind, checkfirst=True)
        submission_status_enum.drop(bind, checkfirst=True)
        user_role_enum.drop(bind, checkfirst=True)
