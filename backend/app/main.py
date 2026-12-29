"""FastAPI entry point — đồng bộ 100% hợp đồng 12 API trong Bảng 2.14 của Báo cáo KLTN.

Trạng thái:
- Hoạt động thực với PostgreSQL: GET /health và toàn bộ endpoint của nhánh dev/long (app/routers/).
- Trả JSON mẫu đồng bộ báo cáo: GET /api/submissions/mock (UUID + logic_flaws: list[str]).
- Khai báo đầy đủ 12 endpoint Bảng 2.14 (không tiền tố /v1/) với HTTPBearer (JWT)
  các endpoint chưa cài đặt trả 501 Not Implemented kèm tên nhánh phụ trách.
"""
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials
import redis as redis_lib
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.deps import bearer_scheme
from app.routers import admin_users, auth, classes, history, problems
from app.schemas import (
    AIFeedbackContract,
    HealthResponse,
    LLMQuotaConfig,
    PlagiarismResult,
    PlagiarismScanResponse,
    SandboxConfig,
    SeedCodeCreate,
    SubmissionAccepted,
    SubmissionCreate,
    SubmissionResultContract,
)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Khung API nền tảng CodeMentor AI đồng bộ với Báo cáo KLTN (Phần 1 & Chương 2, Bảng 2.14). "
        "Các endpoint Giai đoạn 2 trả 501 kèm tên nhánh phụ trách."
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
for _module in (auth, classes, problems, history, admin_users):
    app.include_router(_module.router)


def _not_implemented(branch: str, feature: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail=f"{feature} sẽ được triển khai ở Giai đoạn 2 trên nhánh {branch}.",
    )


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


# --- 12 API Contract Endpoints synced with Bảng 2.14 ---
@app.post("/api/problems/{id}/seed-code", tags=["Classes & Problems"])
def upload_seed_code(
    id: UUID,
    _payload: SeedCodeCreate,
    _credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict:
    """[GV / Admin] Nạp mã nguồn tham chiếu và lưu AST fingerprint tầng seed."""
    raise _not_implemented("dev/tam", f"POST /api/problems/{id}/seed-code")


@app.post(
    "/api/submissions",
    response_model=SubmissionAccepted,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["Submissions & Sandbox"],
)
def create_submission(
    _payload: SubmissionCreate,
    _credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> SubmissionAccepted:
    """[Sinh viên] Nộp code, lưu PENDING, đẩy job Redis (LPUSH), trả 202 Accepted."""
    raise _not_implemented("dev/tuan", "POST /api/submissions")


@app.get(
    "/api/submissions/{id}",
    response_model=SubmissionResultContract,
    tags=["Submissions & Sandbox"],
)
def get_submission(
    id: UUID,
    _credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> SubmissionResultContract:
    """[SV (chủ) / GV] Lấy trạng thái chấm, runtime_ms, memory_kb và kết quả test công khai."""
    raise _not_implemented("dev/tuan", f"GET /api/submissions/{id}")


@app.post(
    "/api/problems/{id}/plagiarism/scan",
    response_model=PlagiarismScanResponse,
    tags=["AST Plagiarism"],
)
def scan_plagiarism(
    id: UUID,
    _credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> PlagiarismScanResponse:
    """[Giảng viên] Quét AST 3 tầng và trả ma trận điểm Jaccard (Heatmap)."""
    raise _not_implemented("dev/tam", f"POST /api/problems/{id}/plagiarism/scan")


@app.get(
    "/api/submissions/{id}/ai-feedback",
    response_model=AIFeedbackContract,
    tags=["LLM Socratic Mentor"],
)
def get_ai_feedback(
    id: UUID,
    _credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> AIFeedbackContract:
    """[SV (chủ) / GV] Lấy nhận xét Big-O, lỗ hổng tư duy (list) và gợi ý Socratic (JSON)."""
    raise _not_implemented("dev/tam", f"GET /api/submissions/{id}/ai-feedback")


@app.get("/api/admin/sandbox-config", response_model=SandboxConfig, tags=["Admin"])
def get_sandbox_config(
    _credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> SandboxConfig:
    """[Admin] Đọc giới hạn CPU, RAM, timeout, pids-limit của Docker Sandbox."""
    raise _not_implemented("dev/tuan", "GET /api/admin/sandbox-config")


@app.put("/api/admin/sandbox-config", response_model=SandboxConfig, tags=["Admin"])
def update_sandbox_config(
    _payload: SandboxConfig,
    _credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> SandboxConfig:
    """[Admin] Cập nhật giới hạn CPU, RAM, timeout, pids-limit của Docker Sandbox."""
    raise _not_implemented("dev/tuan", "PUT /api/admin/sandbox-config")


@app.get("/api/admin/llm-quota", response_model=LLMQuotaConfig, tags=["Admin"])
def get_llm_quota(
    _credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> LLMQuotaConfig:
    """[Admin] Đọc cấu hình provider LLM, API key và hạn mức quota."""
    raise _not_implemented("dev/tam", "GET /api/admin/llm-quota")


@app.put("/api/admin/llm-quota", response_model=LLMQuotaConfig, tags=["Admin"])
def update_llm_quota(
    _payload: LLMQuotaConfig,
    _credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> LLMQuotaConfig:
    """[Admin] Cập nhật cấu hình API key và hạn mức quota gọi mô hình LLM."""
    raise _not_implemented("dev/tam", "PUT /api/admin/llm-quota")
