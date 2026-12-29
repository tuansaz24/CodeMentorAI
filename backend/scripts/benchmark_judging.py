"""Đo thời gian chờ kết quả chấm (p50, p95) trên hệ thống đang chạy thật: API, Redis, worker, Docker, PostgreSQL.

Bật API và worker trước, rồi đứng ở thư mục backend/:

    python scripts/benchmark_judging.py                24 bài mẫu nộp cùng một lúc
    python scripts/benchmark_judging.py --every 3      cứ 3 giây nộp một bài
    python scripts/benchmark_judging.py --rounds 3     nộp cả bộ ba lượt

Thời gian tính từ lúc gửi bài tới lúc API trả ra kết quả. Trạng thái cũng được so với kết quả mong đợi, nên đây còn
là phép thử xem lúc đông bài hệ thống có chấm sai không. Các bài nộp thử nằm lại trong lịch sử của tài khoản
sinh viên mẫu, nên chỉ chạy với CSDL dùng để thử.
"""
import argparse
import math
import random
import sys
import time
from collections import defaultdict, deque
from pathlib import Path

import httpx

SAMPLES = Path(__file__).resolve().parents[2] / "sandbox" / "samples"
LANGUAGES = {".c": "C", ".cpp": "C++", ".java": "Java", ".py": "Python"}
API_NAMES = {"C": "c", "C++": "cpp", "Java": "java", "Python": "python"}
POLL_S = 0.1
GIVE_UP_S = 300


def percentile(waits: list[float], percent: int) -> float:
    """Phân vị theo hạng gần nhất: có ít nhất `percent`% số bài chờ không lâu hơn con số này."""
    return sorted(waits)[math.ceil(len(waits) * percent / 100) - 1]


def judge_all(api: httpx.Client, programs: list[tuple[str, str, str]], every: float) -> tuple[dict, list[str], float]:
    problem = next(p["id"] for p in api.get("/api/problems").json() if "A + B" in p["title"])
    waiting, waits, wrong = {}, defaultdict(list), []
    upcoming = deque(programs)
    started = time.perf_counter()
    while upcoming or waiting:
        if time.perf_counter() - started > GIVE_UP_S:
            sys.exit(f"Sau {GIVE_UP_S} giây vẫn còn {len(waiting)} bài chưa chấm. Worker đã chạy chưa?")
        while upcoming and time.perf_counter() >= started + every * (len(programs) - len(upcoming)):
            language, expected, code = upcoming.popleft()
            sent = time.perf_counter()
            body = {"problem_id": problem, "language": API_NAMES[language], "source_code": code}
            accepted = api.post("/api/submissions", json=body).raise_for_status().json()
            waiting[accepted["submission_id"]] = (language, expected, sent)
        for item in api.get("/api/submissions", params={"limit": 200}).raise_for_status().json()["items"]:
            if item["status"] != "PENDING" and item["id"] in waiting:
                language, expected, sent = waiting.pop(item["id"])
                waits[language].append(time.perf_counter() - sent)
                if item["status"] != expected:
                    wrong.append(f"{language} {expected} lại ra {item['status']}")
        time.sleep(POLL_S)
    return waits, wrong, time.perf_counter() - started


def main() -> int:
    parser = argparse.ArgumentParser(description="Đo p50, p95 của thời gian chờ kết quả chấm.")
    parser.add_argument("--api", default="http://localhost:8000")
    parser.add_argument("--every", type=float, default=0, metavar="GIÂY", help="khoảng cách giữa hai lần nộp")
    parser.add_argument("--rounds", type=int, default=1, help="số lượt nộp cả bộ bài mẫu")
    options = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    samples = [
        (LANGUAGES[path.suffix], path.stem.upper(), path.read_text(encoding="utf-8")) for path in sorted(SAMPLES.iterdir())
    ] * options.rounds
    random.Random(0).shuffle(samples)  # trộn ngôn ngữ cho giống thật, nhưng lần nào cũng cùng một thứ tự
    with httpx.Client(base_url=options.api, timeout=30) as api:
        account = {"email": "sv1@codementor.local", "password": "Student@123"}
        token = api.post("/api/auth/login", json=account).raise_for_status().json()["access_token"]
        api.headers["Authorization"] = f"Bearer {token}"
        waits, wrong, total = judge_all(api, samples, options.every)

    print(f"{len(samples)} bài, chấm xong hết sau {total:.1f} giây, {len(wrong)} bài sai trạng thái mong đợi.\n")
    print(f"{'':10}{'số bài':>8}{'p50':>9}{'p95':>9}{'lâu nhất':>11}")
    for name in [*LANGUAGES.values(), "Tất cả"]:
        group = waits[name] if name in waits else [wait for some in waits.values() for wait in some]
        print(f"{name:10}{len(group):8}{percentile(group, 50):8.1f}s{percentile(group, 95):8.1f}s{max(group):10.1f}s")
    print(*wrong, sep="\n")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
