from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, text
from sqlalchemy.orm import Session, selectinload

from app.config import settings
from app.database import get_db
from app.models import Problem
from app.schemas import (
    AIFeedbackContract,
    HealthResponse,
    PlagiarismResult,
    ProblemSummaryOut,
    PublicTestCaseOut,
    SubmissionResultContract,
)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Khung API nền tảng Giai đoạn 1 (nhánh main) của đề tài CodeMentor AI. "
        "Các module Sandbox, Auth/CRUD và AST/LLM sẽ được mở rộng ở Giai đoạn 2."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse, tags=["System"])
def health_check(db: Session = Depends(get_db)) -> HealthResponse:
    db.execute(text("SELECT 1"))
    return HealthResponse(status="ok", database="connected", version=settings.APP_VERSION)


@app.get("/api/v1/problems", response_model=list[ProblemSummaryOut], tags=["Problems"])
def list_problems(db: Session = Depends(get_db)) -> list[ProblemSummaryOut]:
    problems = db.scalars(
        select(Problem).options(selectinload(Problem.test_cases)).order_by(Problem.id)
    ).all()
    results: list[ProblemSummaryOut] = []
    for p in problems:
        public_tests = [tc for tc in p.test_cases if not tc.is_hidden]
        hidden_count = len(p.test_cases) - len(public_tests)
        results.append(
            ProblemSummaryOut(
                id=p.id,
                class_id=p.class_id,
                title=p.title,
                description=p.description,
                time_limit_ms=p.time_limit_ms,
                memory_limit_kb=p.memory_limit_kb,
                plagiarism_threshold=p.plagiarism_threshold,
                public_test_count=len(public_tests),
                hidden_test_count=hidden_count,
                sample_tests=[
                    PublicTestCaseOut.model_validate(tc) for tc in public_tests
                ],
            )
        )
    return results


@app.get(
    "/api/v1/submissions/mock",
    response_model=SubmissionResultContract,
    tags=["API Contract"],
)
def get_mock_submission_contract() -> SubmissionResultContract:
    """Trả dữ liệu JSON mẫu đúng hợp đồng API để nhóm code song song ở Giai đoạn 2."""
    return SubmissionResultContract(
        submission_id=101,
        status="WA",
        runtime_ms=42,
        memory_kb=12400,
        plagiarism=PlagiarismResult(
            max_similarity=0.82,
            matched_submission_id=45,
            tier="historical",
        ),
        ai_feedback=AIFeedbackContract(
            time_complexity="O(n^2)",
            space_complexity="O(1)",
            logic_flaws="Chưa xét trường hợp biên n = 0.",
            optimization_hint="Thử dùng Hash Map để giảm độ phức tạp xuống O(n).",
        ),
    )
