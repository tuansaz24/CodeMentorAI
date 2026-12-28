"""Pydantic schemas đồng bộ với Báo cáo KLTN CodeMentor AI (§1.6.4, Bảng 2.7 – 2.14)."""
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

RoleType = Literal["admin", "lecturer", "student"]
LanguageType = Literal["c", "cpp", "java", "python"]
SubmissionStatus = Literal["PENDING", "AC", "WA", "TLE", "MLE", "CE", "RE"]
PlagiarismTier = Literal["same_class", "historical", "seed"]


# --- System ---
class HealthResponse(BaseModel):
    status: str
    database: str
    redis: str
    version: str


# --- Auth (Bảng 2.14) ---
class LoginRequest(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    email: str
    role: RoleType


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: RoleType
    user: UserOut


# --- Classes / Problems / Test-cases / Seed Code ---
class ClassCreate(BaseModel):
    name: str = Field(max_length=150)
    semester: str = Field(max_length=50)


class ClassOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    lecturer_id: UUID
    semester: str


class ProblemCreate(BaseModel):
    title: str = Field(max_length=200)
    description: str
    time_limit_ms: int = Field(default=1000, gt=0)
    memory_limit_kb: int = Field(default=65536, gt=0)
    plagiarism_threshold: float = Field(default=0.8, ge=0.0, le=1.0)


class TestCaseCreate(BaseModel):
    input_data: str
    expected_output: str
    is_hidden: bool = False


class PublicTestCaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    input_data: str
    expected_output: str


class ProblemSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    class_id: UUID
    title: str
    description: str
    time_limit_ms: int
    memory_limit_kb: int
    plagiarism_threshold: float
    public_test_count: int
    hidden_test_count: int
    sample_tests: list[PublicTestCaseOut] = Field(default_factory=list)


class SeedCodeCreate(BaseModel):
    language: LanguageType
    source_code: str


# --- Submissions / Plagiarism / AI Feedback (§1.6.4 & Bảng 2.13 – 2.14) ---
class SubmissionCreate(BaseModel):
    problem_id: UUID
    language: LanguageType
    source_code: str


class SubmissionAccepted(BaseModel):
    submission_id: UUID
    status: SubmissionStatus = "PENDING"


class PlagiarismResult(BaseModel):
    max_similarity: float = Field(ge=0.0, le=1.0)
    matched_submission_id: UUID | None = None
    tier: PlagiarismTier | None = None


class PlagiarismPairOut(BaseModel):
    submission_a: UUID
    submission_b: UUID
    similarity: float = Field(ge=0.0, le=1.0)
    tier: PlagiarismTier
    matched_lines: list[tuple[int, int]] = Field(default_factory=list)


class PlagiarismScanResponse(BaseModel):
    problem_id: UUID
    threshold: float = Field(ge=0.0, le=1.0)
    pairs: list[PlagiarismPairOut] = Field(default_factory=list)


class AIFeedbackContract(BaseModel):
    """Định dạng JSON bắt buộc của dịch vụ LLM (§1.6.4 & Bảng 2.13)."""

    time_complexity: str
    space_complexity: str
    logic_flaws: list[str]
    optimization_hint: str


class SubmissionResultContract(BaseModel):
    """Hợp đồng JSON giao tiếp chung cho cả 3 thành viên (đồng bộ Báo cáo Word)."""

    submission_id: UUID
    status: SubmissionStatus
    runtime_ms: int | None = None
    memory_kb: int | None = None
    plagiarism: PlagiarismResult | None = None
    ai_feedback: AIFeedbackContract | None = None


# --- Admin Config ---
class SandboxConfig(BaseModel):
    cpu_limit: float = Field(gt=0)
    memory_limit_mb: int = Field(gt=0)
    timeout_ms: int = Field(gt=0)
    pids_limit: int = Field(gt=0)


class LLMQuotaConfig(BaseModel):
    provider: Literal["gemini", "ollama"] = "gemini"
    model: str
    daily_limit: int = Field(gt=0)
    api_key_masked: str = ""
