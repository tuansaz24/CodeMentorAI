"""Nối bộ so cấu trúc AST của nhánh dev/tam vào luồng chấm bài (bước 7, mục 1.4.2 của báo cáo)."""
from uuid import UUID

from sqlalchemy.orm import Session

from analysis_engine.plagiarism import ASTPlagiarismService
from app.models import Submission
from app.schemas import PlagiarismResult
from app.services.corpus import DatabaseCorpus


def save_fingerprint(db: Session, submission_id: UUID) -> None:
    """Tính sẵn dấu vân tay ngay sau khi chấm, để lúc giảng viên quét cả lớp chỉ còn việc so."""
    submission = db.get(Submission, submission_id)
    if submission is None or submission.status in ("PENDING", "CE"):
        return
    corpus = DatabaseCorpus(db)
    ASTPlagiarismService(corpus).load_fingerprint(submission.problem_id, corpus.entry_of(submission))
    db.commit()


def closest_match(db: Session, submission: Submission) -> PlagiarismResult | None:
    """Bài giống bài này nhất. So ngay lúc xem chứ không lưu sẵn, vì bài chép có thể được nộp sau bài gốc."""
    if submission.status in ("PENDING", "CE"):
        return None
    corpus = DatabaseCorpus(db)
    pair = ASTPlagiarismService(corpus).closest(submission.problem_id, corpus.entry_of(submission))
    db.commit()  # giữ các dấu vân tay vừa tính thêm
    if pair is None:
        return None
    return PlagiarismResult(max_similarity=pair.similarity, matched_submission_id=pair.b.id, tier=pair.b.tier)
