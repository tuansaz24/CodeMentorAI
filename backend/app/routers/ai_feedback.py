"""Nhận xét của trợ giảng AI cho một bài nộp (UC Bảng 2.5)."""
import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from analysis_engine.llm import LLMUnavailable
from app.database import get_db
from app.deps import get_current_user, get_readable_submission
from app.models import User
from app.schemas import AIFeedbackContract
from app.services.llm_mentor import LLMMentorService, OutOfTurns
from app.services.llm_store import LLMStore, get_store

router = APIRouter(tags=["LLM Socratic Mentor"])
log = logging.getLogger(__name__)

BUSY = "Trợ lý AI đang bận nên chưa viết được nhận xét. Kết quả chấm không bị ảnh hưởng, bạn thử lại sau ít phút."
NO_KEY = (
    "Trợ lý AI chưa có khóa Gemini nên chưa viết được nhận xét. Kết quả chấm không bị ảnh hưởng. "
    "Quản trị viên nhập khóa ở trang Cấu hình hệ thống."
)


@router.get("/api/submissions/{id}/ai-feedback", response_model=AIFeedbackContract)
def get_ai_feedback(
    id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    store: LLMStore = Depends(get_store),
) -> AIFeedbackContract:
    """[SV (chủ) / GV phụ trách / Admin] Nhận xét Big-O, lỗ hổng tư duy và câu hỏi gợi mở, không kèm lời giải."""
    submission = get_readable_submission(db, user, id)
    if submission.status == "PENDING":
        raise HTTPException(status.HTTP_409_CONFLICT, "Bài đang chờ chấm nên chưa có nhận xét.")
    try:
        return LLMMentorService(db, store).review_submission(submission)
    except OutOfTurns as error:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Hôm nay trợ lý AI đã dùng hết lượt. Kết quả chấm không bị ảnh hưởng, bạn xem lại nhận xét vào ngày mai.",
        ) from error
    except LLMUnavailable as error:
        log.error("Bài nộp %s: %s", id, error)
        has_model = store.config().main_model() is not None
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, BUSY if has_model else NO_KEY) from error
