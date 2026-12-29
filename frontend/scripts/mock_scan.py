"""Tính độ giống nhau cho dữ liệu mẫu bằng đúng bộ phân tích AST của nhóm.

    python scripts/mock_scan.py        (chạy trong frontend/, cần analysis_engine/requirements.txt)

Đọc các bài trong src/lib/mock/sources.ts, ghi kết quả vào src/lib/mock/scan.json.
"""

import json
import re
import sys
from pathlib import Path

FRONTEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FRONTEND.parent))

from analysis_engine.plagiarism import ASTPlagiarismService, Entry  # noqa: E402

MOCK = FRONTEND / "src" / "lib" / "mock"
WORK = re.compile(
    r'key: "(?P<key>[^"]+)",\s*(?:student|label): "(?P<label>[^"]+)",\s*language: "(?P<language>\w+)",\s*'
    r'(?:status: "(?P<status>\w+)"|tier: "(?P<tier>\w+)"),\s*source: `(?P<source>[^`]*)`'
)


class SourcesFile:
    def entries(self, _problem_id):
        for work in WORK.finditer((MOCK / "sources.ts").read_text(encoding="utf-8")):
            yield Entry(
                id=f"bai-{work['key']}",
                author=work["key"],
                label=work["label"],
                language=work["language"],
                tier=work["tier"] or "same_class",
                source_code=work["source"],
                compiles=work["status"] != "CE",
            )

    def save_fingerprint(self, *_):
        pass


scan = ASTPlagiarismService(SourcesFile()).scan_3_tiers("two-sum")
result = {
    "pairs": [
        {
            "submission_a": pair.a.id,
            "submission_b": pair.b.id,
            "similarity": round(pair.similarity, 4),
            "tier": pair.b.tier,
            "matched_lines": pair.matched_lines,
        }
        for pair in scan.pairs
    ],
    "skipped": [{"submission_id": entry.id, "label": entry.label, "reason": reason} for entry, reason in scan.skipped],
}
text = json.dumps(result, ensure_ascii=False, indent=2)
(MOCK / "scan.json").write_text(re.sub(r"\[\s+(\d+),\s+(\d+)\s+\]", r"[\1, \2]", text) + "\n", encoding="utf-8", newline="\n")
print(f"{len(scan.entries)} bài, {len(scan.pairs)} cặp, bỏ qua {len(scan.skipped)}")
