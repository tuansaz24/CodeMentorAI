"""Giới hạn CPU, RAM, thời gian và số tiến trình của container chấm bài (UC Bảng 2.6)."""
from fastapi import APIRouter, Depends, HTTPException

from app.deps import require_roles
from app.schemas_judge import SandboxConfigIn, SandboxConfigOut
from app.services.sandbox_config import SandboxConfigStore, SandboxSettings, get_sandbox_config
from sandbox import ContainerLimits

router = APIRouter(prefix="/api/admin/sandbox-config", tags=["Admin"], dependencies=[Depends(require_roles("admin"))])


def _out(current: SandboxSettings) -> SandboxConfigOut:
    return SandboxConfigOut(
        cpu_limit=current.limits.cpus,
        memory_limit_mb=current.limits.memory_mb,
        timeout_ms=current.limits.timeout_ms,
        pids_limit=current.limits.pids_limit,
        updated_at=current.updated_at,
    )


@router.get("", response_model=SandboxConfigOut)
def read_sandbox_config(store: SandboxConfigStore = Depends(get_sandbox_config)) -> SandboxConfigOut:
    """[Admin] Đọc giới hạn CPU, RAM, timeout, pids-limit của Docker Sandbox."""
    return _out(store.load())


@router.put("", response_model=SandboxConfigOut)
def update_sandbox_config(
    payload: SandboxConfigIn, store: SandboxConfigStore = Depends(get_sandbox_config)
) -> SandboxConfigOut:
    """[Admin] Đổi giới hạn, có hiệu lực từ bài chấm kế tiếp. Vượt ngưỡng an toàn thì giữ nguyên cấu hình cũ."""
    limits = ContainerLimits(
        cpus=payload.cpu_limit,
        memory_mb=payload.memory_limit_mb,
        timeout_ms=payload.timeout_ms,
        pids_limit=payload.pids_limit,
    )
    if problem := store.beyond_hardware(limits):
        raise HTTPException(status_code=422, detail=f"Chưa lưu cấu hình. {problem}")
    return _out(store.save(limits))
