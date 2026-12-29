"""Kho đối chiếu 3 tầng lấy từ bảng submissions và ast_fingerprints (mục 1.5.6, Hình 2.11 của báo cáo)."""
import unicodedata
from collections import Counter
from collections.abc import Iterable, Sequence
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session, contains_eager

from analysis_engine.languages import blank_comments
from analysis_engine.plagiarism import Entry
from app.models import ASTFingerprint, ClassRoom, Problem, Submission, User


class DatabaseCorpus:
    def __init__(self, db: Session):
        self.db = db
        self._stored: dict[UUID, ASTFingerprint] = {}

    def entries(self, problem_id: UUID) -> list[Entry]:
        problem = self.db.get_one(Problem, problem_id)
        classmates = self._one_per_student([problem.id])
        others: Sequence[Submission] = []
        if classmates and (elsewhere := self._same_problem_elsewhere(problem)):
            others = self._one_per_student(elsewhere, until=max(work.created_at for work in classmates))
        seeds = self._seeds(problem.id)

        self._read_stored([work.id for work in (*classmates, *others, *seeds)])
        return [*self._classmates(classmates), *self._anonymous(others, problem.classroom), *self._references(seeds)]

    def entry_of(self, work: Submission) -> Entry:
        """Một bài nộp bất kỳ, kể cả bài không được chọn làm đại diện cho sinh viên đó khi quét."""
        self._read_stored([work.id])
        return self._entry(work, "same_class", label="")

    def _read_stored(self, ids: list[UUID]) -> None:
        rows = self.db.scalars(select(ASTFingerprint).where(ASTFingerprint.submission_id.in_(ids)))
        self._stored.update((row.submission_id, row) for row in rows)

    def save_fingerprint(self, problem_id: UUID, entry: Entry, data: dict[str, Any]) -> None:
        if row := self._stored.get(entry.id):
            row.hash_values_json = data
        else:
            self.db.add(
                ASTFingerprint(submission_id=entry.id, problem_id=problem_id, tier=entry.tier, hash_values_json=data)
            )

    def _one_per_student(self, problem_ids: list[UUID], until: datetime | None = None) -> Sequence[Submission]:
        """Mỗi sinh viên một bài: bài đúng gần nhất, chưa đúng thì bài gần nhất biên dịch được."""
        preference = case((Submission.status == "AC", 0), (Submission.status == "CE", 2), else_=1)
        order = func.row_number().over(
            partition_by=(Submission.problem_id, Submission.user_id),
            order_by=(preference, Submission.created_at.desc(), Submission.id),
        )
        ranked = (
            select(Submission.id, order.label("place"))
            .join(Submission.user)
            .where(Submission.problem_id.in_(problem_ids), User.role == "student")
        )
        if until is not None:
            ranked = ranked.where(Submission.created_at <= until)
        chosen = ranked.subquery()
        return self.db.scalars(
            select(Submission)
            .join(chosen, chosen.c.id == Submission.id)
            .join(Submission.user)
            .join(Submission.problem)
            .join(Problem.classroom)
            .options(
                contains_eager(Submission.user),
                contains_eager(Submission.problem).contains_eager(Problem.classroom),
            )
            .where(chosen.c.place == 1)
            .order_by(Submission.created_at, Submission.id)
        ).all()

    def _same_problem_elsewhere(self, problem: Problem) -> list[UUID]:
        """Cùng bài tập ở lớp khác. CSDL không có mã bài tập dùng chung giữa các lớp nên nhận ra nhờ trùng tên."""
        titles = self.db.execute(select(Problem.id, Problem.title).where(Problem.id != problem.id))
        return [other_id for other_id, title in titles if _title_key(title) == _title_key(problem.title)]

    def _seeds(self, problem_id: UUID) -> Sequence[Submission]:
        return self.db.scalars(
            select(Submission)
            .join(Submission.ast_fingerprints)
            .where(Submission.problem_id == problem_id, ASTFingerprint.tier == "seed")
            .order_by(Submission.created_at, Submission.id)
        ).all()

    def _classmates(self, works: Sequence[Submission]) -> Iterable[Entry]:
        names = Counter(work.user.full_name for work in works)
        for work in works:
            name, account = work.user.full_name, work.user.email.split("@")[0]
            yield self._entry(work, "same_class", name if names[name] == 1 else f"{name} ({account})")

    def _anonymous(self, works: Sequence[Submission], current: ClassRoom) -> Iterable[Entry]:
        """Bài của lớp khác phải ẩn danh: chỉ đánh số, và bỏ chú thích vì chú thích hay chứa họ tên, mã sinh viên."""
        counts = Counter[str]()
        for work in works:
            if work.status == "CE":
                continue
            origin = "Lớp khác" if work.problem.classroom.semester == current.semester else "Khóa trước"
            counts[origin] += 1
            source = blank_comments(work.source_code, work.language)
            yield self._entry(work, "historical", f"{origin} {counts[origin]}", source)

    def _references(self, works: Sequence[Submission]) -> Iterable[Entry]:
        for number, work in enumerate(works, 1):
            yield self._entry(work, "seed", f"Mã mẫu {number}")

    def _entry(self, work: Submission, tier: str, label: str, source_code: str | None = None) -> Entry:
        stored = self._stored.get(work.id)
        return Entry(
            id=work.id,
            author=work.user_id,
            label=label,
            language=work.language,
            tier=tier,
            source_code=work.source_code if source_code is None else source_code,
            compiles=work.status != "CE",
            stored_fingerprint=stored.hash_values_json if stored else None,
        )


def _title_key(title: str) -> str:
    return " ".join(unicodedata.normalize("NFC", title).casefold().split())
