"""Schema bổ sung cho đối chiếu mã nguồn và trợ giảng AI (nhánh dev/tam).

Kế thừa các schema đã chốt trong app/schemas.py rồi thêm trường, nên phần đọc theo hợp đồng gốc vẫn chạy đúng.
"""
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, Field, StringConstraints

from app.schemas import LanguageType, LLMQuotaConfig, PlagiarismScanResponse, PlagiarismTier, SeedCodeCreate

# PostgreSQL không lưu được ký tự NUL trong cột văn bản.
SourceCode = Annotated[str, StringConstraints(min_length=1, max_length=65536, pattern=r"^[^\x00]*[^\s\x00][^\x00]*$")]
ModelName = Annotated[str, StringConstraints(strip_whitespace=True, max_length=100, pattern=r"^[A-Za-z0-9][\w.:/-]*$")]
ApiKey = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200, pattern=r"^[!-~]*$")]


# --- Đối chiếu mã nguồn ---
class SeedCodeIn(SeedCodeCreate):
    source_code: SourceCode


class SeedCodeOut(BaseModel):
    submission_id: UUID


class ScanEntryOut(BaseModel):
    submission_id: UUID
    label: str
    language: LanguageType
    tier: PlagiarismTier
    source_code: str


class SkippedEntryOut(BaseModel):
    submission_id: UUID
    label: str
    reason: str


class PlagiarismScanOut(PlagiarismScanResponse):
    entries: list[ScanEntryOut]
    skipped: list[SkippedEntryOut]


# --- Trợ giảng AI ---
class LLMQuotaIn(LLMQuotaConfig):
    provider: Literal["gemini", "ollama"]
    model: ModelName
    daily_limit: int = Field(gt=0, le=1_000_000)
    api_key: ApiKey | None = Field(default=None, description="Khóa mới. Bỏ trống để giữ khóa đang dùng.")


class LLMQuotaOut(LLMQuotaConfig):
    used_today: int
    updated_at: datetime | None = Field(description="Trống nghĩa là đang dùng cấu hình trong tệp .env.")
