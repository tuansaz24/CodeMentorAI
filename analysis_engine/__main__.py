"""So nhanh hai tệp mã nguồn: python -m analysis_engine bai_a.py bai_b.py"""

import sys
from pathlib import Path

from .plagiarism import ASTPlagiarismService

LANGUAGE_OF = {".c": "c", ".h": "c", ".cc": "cpp", ".cpp": "cpp", ".java": "java", ".py": "python"}


def main(paths: list[str]) -> None:
    files = [Path(path) for path in paths]
    if len(files) != 2 or any(file.suffix not in LANGUAGE_OF for file in files):
        sys.exit("Cách dùng: python -m analysis_engine <tệp A> <tệp B>  (.c .cpp .java .py)")
    service = ASTPlagiarismService()
    fingerprints = [service.fingerprint(file.read_text(encoding="utf-8"), LANGUAGE_OF[file.suffix]) for file in files]
    for file, fingerprint in zip(files, fingerprints):
        print(f"{file.name}: {len(fingerprint.tokens)} token, {len(fingerprint.positions)} dấu vân tay")
        print(f"  {' '.join(fingerprint.tokens)}")
    a, b = fingerprints
    print(f"Độ tương đồng Jaccard: {a.jaccard_with(b):.2f}")
    print("Dòng trùng (A, B):", ", ".join(f"{x}-{y}" for x, y in a.matched_lines(b)) or "không có")


if __name__ == "__main__":
    main(sys.argv[1:])
