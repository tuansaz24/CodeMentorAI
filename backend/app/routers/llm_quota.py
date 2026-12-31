"""Cấu hình mô hình, khóa API và hạn mức của trợ giảng AI (UC Bảng 2.6)."""
from dataclasses import replace

from fastapi import APIRouter, Depends, HTTPException

from analysis_engine.llm import LLMUnavailable
from app.deps import require_roles
from app.schemas_ai import LLMQuotaIn, LLMQuotaOut
from app.services.llm_store import LLMConfig, LLMStore, get_store

router = APIRouter(prefix="/api/admin/llm-quota", tags=["Admin"], dependencies=[Depends(require_roles("admin"))])


def _out(config: LLMConfig, store: LLMStore) -> LLMQuotaOut:
    return LLMQuotaOut(
        provider=config.provider,
        model=config.model,
        daily_limit=config.daily_limit,
        api_key_masked=f"****{config.api_key[-4:]}" if config.api_key else "",
        used_today=store.used_today(),
        updated_at=config.updated_at,
    )


@router.get("", response_model=LLMQuotaOut)
def get_llm_quota(store: LLMStore = Depends(get_store)) -> LLMQuotaOut:
    """[Admin] Đọc cấu hình trợ giảng AI. Khóa API chỉ hiện bốn ký tự cuối."""
    return _out(store.config(), store)


@router.put("", response_model=LLMQuotaOut)
def update_llm_quota(payload: LLMQuotaIn, store: LLMStore = Depends(get_store)) -> LLMQuotaOut:
    """[Admin] Đổi mô hình, khóa API hoặc hạn mức. Khóa hay tên mô hình không dùng được thì giữ nguyên cấu hình cũ."""
    current = store.config()
    changed = replace(
        current,
        provider=payload.provider,
        model=payload.model,
        daily_limit=payload.daily_limit,
        api_key=payload.api_key or current.api_key,
    )
    model = changed.main_model()
    # Dán lại đúng khóa đang dùng cũng thử, để quản trị viên biết vì sao AI không chạy với khóa trong .env.
    if model and (payload.api_key or model != current.main_model()):
        try:
            model.check()
        except LLMUnavailable as error:
            raise HTTPException(status_code=422, detail=f"Chưa lưu cấu hình. {error}") from error
    return _out(store.save_config(changed), store)
