"""Đối chiếu mã nguồn bằng AST trên kho 3 tầng (UC Bảng 2.4, Hình 2.11)."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from analysis_engine.languages import GRAMMARS, parse
from analysis_engine.plagiarism import ASTPlagiarismService, Entry
from app.database import get_db
from app.deps import get_managed_problem, require_roles
from app.models import Submission, User
from app.schemas import PlagiarismPairOut
from app.schemas_ai import PlagiarismScanOut, ScanEntryOut, SeedCodeIn, SeedCodeOut, SkippedEntryOut
from app.services.corpus import DatabaseCorpus

router = APIRouter(tags=["AST Plagiarism"])
manager = require_roles("lecturer", "admin")

LANGUAGE_NAMES = {"c": "C", "cpp": "C++", "java": "Java", "python": "Python"}


def _check_language(code: str, language: str) -> None:
    """Chọn nhầm ngôn ngữ thì mã mẫu không bao giờ khớp với bài nào mà không ai biết, nên báo ngay lúc nạp."""
    if not parse(code, language).has_error:
        return
    for other in GRAMMARS:
        if not parse(code, other).has_error:
            raise HTTPException(
                status_code=422,
                detail=f"Đây là mã {LANGUAGE_NAMES[other]}, không phải {LANGUAGE_NAMES[language]}. Hãy chọn lại ngôn ngữ.",
            )


@router.post("/api/problems/{id}/seed-code", response_model=SeedCodeOut, tags=["Classes & Problems"])
def upload_seed_code(
    id: UUID, payload: SeedCodeIn, user: User = Depends(manager), db: Session = Depends(get_db)
) -> SeedCodeOut:
    """[GV phụ trách / Admin] Nạp mã nguồn tham chiếu và lưu AST fingerprint tầng seed."""
    problem = get_managed_problem(db, user, id)
    _check_language(payload.source_code, payload.language)
    # Mã mẫu cũng là một dòng submissions, đứng tên người nạp, vì ast_fingerprints bắt buộc có submission_id.
    seed = Submission(problem_id=problem.id, user_id=user.id, status="AC", **payload.model_dump())
    db.add(seed)
    db.flush()
    entry = Entry(seed.id, user.id, label="", language=seed.language, tier="seed", source_code=seed.source_code)
    ASTPlagiarismService(DatabaseCorpus(db)).load_fingerprint(problem.id, entry)
    db.commit()
    return SeedCodeOut(submission_id=seed.id)


@router.post("/api/problems/{id}/plagiarism/scan", response_model=PlagiarismScanOut)
def scan_plagiarism(id: UUID, user: User = Depends(manager), db: Session = Depends(get_db)) -> PlagiarismScanOut:
    """[GV phụ trách / Admin] Quét AST 3 tầng, trả ma trận điểm Jaccard và các dòng giống nhau của từng cặp."""
    problem = get_managed_problem(db, user, id)
    scan = ASTPlagiarismService(DatabaseCorpus(db)).scan_3_tiers(problem.id)
    result = PlagiarismScanOut(
        problem_id=problem.id,
        threshold=problem.plagiarism_threshold,
        entries=[
            ScanEntryOut(
                submission_id=entry.id,
                label=entry.label,
                language=entry.language,
                tier=entry.tier,
                source_code=entry.source_code,
            )
            for entry in scan.entries
        ],
        pairs=[
            PlagiarismPairOut(
                submission_a=pair.a.id,
                submission_b=pair.b.id,
                similarity=pair.similarity,
                tier=pair.b.tier,
                matched_lines=pair.matched_lines,
            )
            for pair in scan.pairs
        ],
        # Giảng viên không làm gì được với bài quá ngắn của lớp khác nên không liệt kê.
        skipped=[
            SkippedEntryOut(submission_id=entry.id, label=entry.label, reason=reason)
            for entry, reason in scan.skipped
            if entry.tier != "historical"
        ],
    )
    db.commit()  # giữ các dấu vân tay vừa tính cho lần quét sau
    return result
