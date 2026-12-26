from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

RoleType = Literal["admin", "lecturer", "student"]
SubmissionStatus = Literal["PENDING", "AC", "WA", "TLE", "MLE", "CE", "RE"]
PlagiarismTier = Literal["same_class", "historical", "seed"]


class HealthResponse(BaseModel):
    status: str
    database: str
    version: str


class PublicTestCaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    input_data: str
    expected_output: str


class ProblemSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    class_id: int
    title: str
    description: str
    time_limit_ms: int
    memory_limit_kb: int
    plagiarism_threshold: float
    public_test_count: int
    hidden_test_count: int
    sample_tests: list[PublicTestCaseOut] = Field(default_factory=list)


class PlagiarismResult(BaseModel):
    max_similarity: float = Field(ge=0.0, le=1.0)
    matched_submission_id: int | None = None
    tier: PlagiarismTier | None = None


class AIFeedbackContract(BaseModel):
    time_complexity: str
    space_complexity: str
    logic_flaws: str
    optimization_hint: str


class SubmissionResultContract(BaseModel):
    """Khớp hợp đồng JSON giao tiếp chung cho cả 3 thành viên (Giai đoạn 1 & 2)."""

    submission_id: int
    status: SubmissionStatus
    runtime_ms: int | None = None
    memory_kb: int | None = None
    plagiarism: PlagiarismResult | None = None
    ai_feedback: AIFeedbackContract | None = None
