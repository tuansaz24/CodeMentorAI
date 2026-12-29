"""FastAPI entry point — đồng bộ 100% hợp đồng 12 API trong Bảng 2.14 của Báo cáo KLTN.

- Mọi endpoint nằm trong app/routers/, riêng GET /health và GET /api/submissions/mock nằm ở tệp này.
- GET /api/submissions/mock trả JSON mẫu đồng bộ báo cáo (UUID + logic_flaws: list[str]).
"""
from uuid import UUID

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
import redis as redis_lib
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.routers import (
    admin_users,
    ai_feedback,
    auth,
    classes,
    history,
    llm_quota,
    plagiarism,
    problems,
    sandbox_config,
    submissions,
)
from app.schemas import (
    AIFeedbackContract,
    HealthResponse,
    PlagiarismResult,
    SubmissionResultContract,
)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "API nền tảng CodeMentor AI, đồng bộ với Báo cáo KLTN (Phần 1 & Chương 2, Bảng 2.14)."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Nhánh dev/long: xác thực RBAC, lớp học, bài tập & test-case, lịch sử nộp bài, tài khoản
# Nhánh dev/tam: đối chiếu mã nguồn AST 3 tầng, trợ giảng AI, cấu hình LLM
# Nhánh dev/tuan: cấu hình máy chấm (nộp bài nằm ở cuối tệp)
for _module in (auth, classes, problems, history, admin_users, plagiarism, ai_feedback, llm_quota, sandbox_config):
    app.include_router(_module.router)


def _check_redis() -> str:
    try:
        client = redis_lib.from_url(settings.REDIS_URL, socket_connect_timeout=1, socket_timeout=1)
        try:
            return "connected" if client.ping() else "unavailable"
        finally:
            client.close()
    except Exception:
        return "unavailable"


# --- System & Phase 1 live endpoints ---
@app.get("/health", response_model=HealthResponse, tags=["System"])
def health_check(db: Session = Depends(get_db)) -> HealthResponse:
    db.execute(text("SELECT 1"))
    redis_status = _check_redis()
    return HealthResponse(
        status="ok",
        database="connected",
        redis=redis_status,
        version=settings.APP_VERSION,
    )


@app.get(
    "/api/submissions/mock",
    response_model=SubmissionResultContract,
    tags=["API Contract"],
)
def get_mock_submission_contract() -> SubmissionResultContract:
    """JSON mẫu đồng bộ Báo cáo (§1.6.4, Bảng 2.13 & Huong_dan_2-v3)."""
    return SubmissionResultContract(
        submission_id=UUID("11111111-1111-4111-8111-111111111101"),
        status="WA",
        runtime_ms=42,
        memory_kb=12400,
        plagiarism=PlagiarismResult(
            max_similarity=0.82,
            matched_submission_id=UUID("11111111-1111-4111-8111-111111111045"),
            tier="historical",
        ),
        ai_feedback=AIFeedbackContract(
            time_complexity="O(n^2)",
            space_complexity="O(1)",
            logic_flaws=[
                "Hai vòng lặp lồng nhau khiến chương trình dễ vượt quá giới hạn thời gian (TLE) khi N lớn.",
                "Chưa kiểm tra nguy cơ tràn kiểu số nguyên khi cộng dồn giá trị lớn.",
            ],
            optimization_hint=(
                "Nếu bạn ghi nhớ các phần tử đã duyệt qua bằng một cấu trúc tra cứu nhanh, "
                "liệu bạn có thể loại bỏ vòng lặp bên trong không?"
            ),
        ),
    )


# Nhánh dev/tuan: nộp bài và xem kết quả. Phải đứng sau /api/submissions/mock, nếu không "mock" bị hiểu là một {id}.
app.include_router(submissions.router)
