"""Schema bổ sung cho nộp bài và chấm bài (nhánh dev/tuan).

Kế thừa các schema đã chốt trong app/schemas.py rồi thêm trường, nên phần đọc theo hợp đồng gốc vẫn chạy đúng.
"""
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.schemas import SubmissionCreate, SubmissionResultContract, SubmissionStatus

# PostgreSQL không lưu được ký tự NUL trong cột văn bản.
SourceCode = Annotated[str, StringConstraints(min_length=1, max_length=65536, pattern=r"^[^\x00]*[^\s\x00][^\x00]*$")]


class SubmissionCreateIn(SubmissionCreate):
    source_code: SourceCode


class TestResultOut(BaseModel):
    index: int = Field(description="Đánh số từ 1, cùng thứ tự với GET /api/problems/{id}/test-cases.")
    is_hidden: bool
    status: SubmissionStatus
    runtime_ms: int | None = Field(description="Thời gian CPU. Trống nghĩa là test chưa kịp chạy.")
    memory_kb: int | None
    input_data: str | None = Field(default=None, description="Luôn trống với test ẩn, hai trường dưới cũng vậy.")
    expected_output: str | None = None
    actual_output: str | None = None


class SubmissionResultOut(SubmissionResultContract):
    compile_output: str | None = Field(default=None, description="Chỉ có khi trạng thái là CE.")
    test_results: list[TestResultOut] | None = None
