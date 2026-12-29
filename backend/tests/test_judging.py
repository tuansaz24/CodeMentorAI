"""Nộp bài, hàng đợi và worker. Redis được giả lập, Docker Sandbox được đóng thế trừ test cuối cùng."""
import json
import threading
import time
from uuid import UUID, uuid4

import fakeredis
import pytest
from redis.exceptions import ConnectionError as RedisDown
from sqlalchemy import delete, select
from sqlalchemy.orm import sessionmaker

from app.models import Problem, Submission
from app.models import TestCase as ProblemTest
from app.services.judge_queue import QUEUE_KEY, SWEEP_KEY, JudgeQueue, get_judge_queue
from app.worker import JudgeWorker
from sandbox import (
    ALL_IMAGES,
    CaseResult,
    ContainerCrashed,
    DockerClient,
    JudgeResult,
    SandboxError,
    SandboxRunnerService,
)

CODE = "a, b = map(int, input().split())\nprint(a + b)\n"


class StandInSandbox:
    """Trả lần lượt các kết quả đã dặn trước. Gặp None hoặc hết lời dặn thì cho đúng mọi test."""

    def __init__(self) -> None:
        self.answers: list[JudgeResult | Exception | None] = []
        self.calls: list[tuple] = []

    def judge(self, code, language, cases, time_limit_ms, memory_limit_kb) -> JudgeResult:
        self.calls.append((code, language, tuple(cases), time_limit_ms, memory_limit_kb))
        answer = self.answers.pop(0) if self.answers else None
        if isinstance(answer, Exception):
            raise answer
        passed = tuple(CaseResult("AC", 12, 9000, case.expected_output) for case in cases)
        return answer or JudgeResult("AC", 12, 9000, cases=passed)


@pytest.fixture()
def queue() -> JudgeQueue:
    return JudgeQueue(fakeredis.FakeRedis(decode_responses=True))


@pytest.fixture()
def client(client, queue):
    client.app.dependency_overrides[get_judge_queue] = lambda: queue
    return client


@pytest.fixture()
def sandbox() -> StandInSandbox:
    return StandInSandbox()


@pytest.fixture()
def worker(engine, queue, sandbox) -> JudgeWorker:
    return JudgeWorker(queue, sessionmaker(bind=engine), sandbox)


@pytest.fixture()
def problem(db) -> Problem:
    return db.scalars(select(Problem).where(Problem.title.contains("A + B"))).one()


@pytest.fixture()
def submit(client, as_user, problem):
    def _submit(code: str = CODE, language: str = "python", who: str = "sv1") -> UUID:
        payload = {"problem_id": str(problem.id), "language": language, "source_code": code}
        response = client.post("/api/submissions", json=payload, headers=as_user(who))
        assert response.status_code == 202, response.text
        assert response.json()["status"] == "PENDING"
        return UUID(response.json()["submission_id"])

    return _submit


def result_of(client, headers, submission_id) -> dict:
    response = client.get(f"/api/submissions/{submission_id}", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def queued(queue: JudgeQueue) -> list[UUID]:
    """Các bài đang chờ, bài sắp được chấm đứng đầu."""
    return [UUID(id) for id in reversed(queue.redis.lrange(QUEUE_KEY, 0, -1))]


# --- Nộp bài ---
def test_submission_is_saved_and_queued(client, as_user, db, queue, submit) -> None:
    first, second = submit(), submit("int main(){}", "c")

    assert queued(queue) == [first, second]
    saved = db.get(Submission, second)
    assert (saved.status, saved.language, saved.source_code) == ("PENDING", "c", "int main(){}")
    assert result_of(client, as_user("sv1"), first) == {
        "submission_id": str(first),
        "status": "PENDING",
        "runtime_ms": None,
        "memory_kb": None,
        "plagiarism": None,
        "ai_feedback": None,
        "compile_output": None,
        "test_results": None,
    }


@pytest.mark.parametrize(("who", "expected"), [("lecturer", 403), ("admin", 403), (None, 401)])
def test_only_students_submit(client, as_user, problem, queue, who, expected) -> None:
    payload = {"problem_id": str(problem.id), "language": "python", "source_code": CODE}
    response = client.post("/api/submissions", json=payload, headers=as_user(who) if who else {})
    assert response.status_code == expected
    assert queued(queue) == []


def test_unknown_problem_or_problem_without_tests(client, as_user, db, problem, queue) -> None:
    headers = as_user("sv1")
    payload = {"problem_id": str(uuid4()), "language": "python", "source_code": CODE}
    assert client.post("/api/submissions", json=payload, headers=headers).status_code == 404

    db.execute(delete(ProblemTest).where(ProblemTest.problem_id == problem.id))
    db.commit()
    response = client.post("/api/submissions", json=payload | {"problem_id": str(problem.id)}, headers=headers)
    assert response.status_code == 409
    assert "chưa có test-case" in response.json()["detail"]
    assert queued(queue) == []
    assert db.scalars(select(Submission)).all() == []


@pytest.mark.parametrize(
    "code", ["", " \n\t", "x\x00y", "x" * 65_537, "\ud800"], ids=["empty", "blank", "nul", "too-long", "not-unicode"]
)
def test_unusable_source_code_is_refused(client, as_user, problem, code) -> None:
    payload = json.dumps({"problem_id": str(problem.id), "language": "python", "source_code": code})
    response = client.post("/api/submissions", content=payload, headers=as_user("sv1"))
    assert response.status_code == 422


def test_submission_survives_redis_outage(client, as_user, queue, worker, submit, monkeypatch) -> None:
    def refuse(_id):
        raise RedisDown("Connection refused")

    with monkeypatch.context() as patch:
        patch.setattr(queue, "push", refuse)
        submission_id = submit()
    assert queued(queue) == []

    worker.sweep()
    worker.process(queue.pop(1))
    assert result_of(client, as_user("sv1"), submission_id)["status"] == "AC"


# --- Kết quả ---
def test_result_lists_every_test_and_hides_hidden_data(client, as_user, db, problem, queue, worker, sandbox, submit) -> None:
    tests = client.get(f"/api/problems/{problem.id}/test-cases", headers=as_user("lecturer")).json()
    assert [test["is_hidden"] for test in tests] == [False, False, True, True]
    sandbox.answers = [
        JudgeResult(
            "WA",
            31,
            9100,
            cases=(
                CaseResult("AC", 12, 9000, tests[0]["expected_output"]),
                CaseResult("WA", 14, 9100, "khác"),
                CaseResult("RE", 31, 9050, "bí mật của test ẩn"),
                CaseResult("TLE", None, None, "bí mật của test ẩn"),
            ),
        )
    ]
    submission_id = submit()
    worker.process(queue.pop(1))

    code, language, cases, time_limit_ms, memory_limit_kb = sandbox.calls[0]
    assert (code, language) == (CODE, "python")
    assert [(case.input_data, case.expected_output) for case in cases] == [
        (test["input_data"], test["expected_output"]) for test in tests
    ]
    assert (time_limit_ms, memory_limit_kb) == (problem.time_limit_ms, problem.memory_limit_kb)

    result = result_of(client, as_user("sv1"), submission_id)
    assert (result["status"], result["runtime_ms"], result["memory_kb"]) == ("WA", 31, 9100)
    assert result["compile_output"] is None
    assert result["test_results"][1] == {
        "index": 2,
        "is_hidden": False,
        "status": "WA",
        "runtime_ms": 14,
        "memory_kb": 9100,
        "input_data": tests[1]["input_data"],
        "expected_output": tests[1]["expected_output"],
        "actual_output": "khác",
    }
    assert result["test_results"][2:] == [
        {
            "index": index,
            "is_hidden": True,
            "status": status,
            "runtime_ms": runtime,
            "memory_kb": memory,
            "input_data": None,
            "expected_output": None,
            "actual_output": None,
        }
        for index, status, runtime, memory in ((3, "RE", 31, 9050), (4, "TLE", None, None))
    ]
    # Dữ liệu test ẩn không chỉ bị giấu ở API mà còn không được lưu cùng bài nộp.
    assert "bí mật" not in str(db.get(Submission, submission_id).test_results)


def test_who_can_read_a_result(client, as_user, submit) -> None:
    submission_id = submit()
    url = f"/api/submissions/{submission_id}"
    assert client.get(url, headers=as_user("lecturer")).status_code == 200
    assert client.get(url, headers=as_user("admin")).status_code == 200
    assert client.get(url, headers=as_user("sv2")).status_code == 403
    assert client.get(url).status_code == 401
    assert client.get(f"/api/submissions/{uuid4()}", headers=as_user("sv1")).status_code == 404


def test_compile_error(client, as_user, queue, worker, sandbox, submit) -> None:
    sandbox.answers = [JudgeResult("CE", None, None, compile_output="main.c:1:1: error: x")]
    submission_id = submit("x", "c")
    worker.process(queue.pop(1))
    result = result_of(client, as_user("sv1"), submission_id)
    assert (result["status"], result["compile_output"]) == ("CE", "main.c:1:1: error: x")
    assert (result["runtime_ms"], result["test_results"]) == (None, None)


def test_long_test_data_is_shortened(client, as_user, db, problem, queue, worker, submit) -> None:
    public = (ProblemTest.problem_id == problem.id, ProblemTest.is_hidden.is_(False))
    test = db.scalars(select(ProblemTest).where(*public)).first()
    test.input_data = "7 " * 50_000
    db.commit()
    submission_id = submit()
    worker.process(queue.pop(1))
    rows = result_of(client, as_user("sv1"), submission_id)["test_results"]
    longest = max(rows[:2], key=lambda row: len(row["input_data"]))["input_data"]
    assert len(longest) < 4_100 and longest.endswith("tổng cộng 100000 ký tự.]")


# --- Worker gặp sự cố ---
def test_docker_outage_puts_submission_back_first(client, as_user, queue, worker, sandbox, submit) -> None:
    first, second = submit(), submit()
    sandbox.answers = [SandboxError("Docker chưa chạy")]
    with pytest.raises(SandboxError):
        worker.process(queue.pop(1))
    assert queued(queue) == [first, second]
    assert result_of(client, as_user("sv1"), first)["status"] == "PENDING"

    worker.process(queue.pop(1))
    assert result_of(client, as_user("sv1"), first)["status"] == "AC"


def test_submission_that_keeps_killing_its_container(client, as_user, queue, worker, sandbox, submit) -> None:
    bad, good = submit("bom"), submit()
    crash = ContainerCrashed("chết")
    sandbox.answers = [crash, None, crash, crash]

    worker.process(queue.pop(1))
    assert queued(queue) == [good, bad]  # nhường chỗ cho bài khác
    for _ in range(3):
        worker.process(queue.pop(1))

    result = result_of(client, as_user("sv1"), bad)
    assert (result["status"], result["runtime_ms"]) == ("RE", None)
    assert [row["status"] for row in result["test_results"]] == ["RE"] * 4
    assert "đã thử lại nhiều lần" in result["test_results"][0]["actual_output"]
    assert result_of(client, as_user("sv1"), good)["status"] == "AC"
    assert queued(queue) == []


def test_submission_is_judged_once(client, db, queue, worker, sandbox, submit) -> None:
    submission_id = submit()
    queue.push(submission_id)  # nằm hai lần trong hàng đợi
    assert queue.claim(submission_id)
    worker.process(queue.pop(1))  # worker khác đang giữ
    assert sandbox.calls == []

    queue.release(submission_id)
    worker.process(queue.pop(1))
    worker.process(submission_id)  # đã có kết quả
    assert len(sandbox.calls) == 1

    deleted = submit()
    db.execute(delete(Submission).where(Submission.id == deleted))
    db.commit()
    worker.process(deleted)
    assert len(sandbox.calls) == 1


def test_submission_deleted_while_being_judged(db, queue, worker, sandbox, submit, monkeypatch) -> None:
    submission_id = submit()
    judge = sandbox.judge

    def judge_and_delete(*arguments):
        db.execute(delete(Submission).where(Submission.id == submission_id))
        db.commit()
        return judge(*arguments)

    monkeypatch.setattr(sandbox, "judge", judge_and_delete)
    worker.process(queue.pop(1))
    assert db.scalars(select(Submission)).all() == []


def test_sweep_requeues_only_lost_submissions(db, problem, queue, worker, submit) -> None:
    lost, waiting, running, late = submit(), submit(), submit(), submit()
    judged = submit()
    worker.process(judged)
    queue.redis.delete(QUEUE_KEY)
    queue.push(waiting)
    queue.claim(running)

    worker.sweep()
    assert queued(queue) == [waiting, lost, late]
    queue.redis.delete(QUEUE_KEY)
    worker.sweep()
    assert queued(queue) == []  # chưa tới 20 giây kể từ lần trước

    queue.redis.delete(SWEEP_KEY)
    db.execute(delete(ProblemTest).where(ProblemTest.problem_id == problem.id))
    db.commit()
    worker.sweep()
    assert queued(queue) == []  # bài tập không còn test-case thì để đó


def test_worker_loop_survives_errors_and_stops(db, engine, queue, worker, sandbox, submit, monkeypatch) -> None:
    monkeypatch.setattr("app.worker.RETRY_AFTER_S", 0.01)
    monkeypatch.setattr("app.worker.POP_WAIT_S", 1)
    submissions = [submit() for _ in range(4)]
    sandbox.answers = [SandboxError("Docker chưa chạy"), ContainerCrashed("chết")]
    # SQLite trong bộ nhớ chỉ có một kết nối nên không cho nhiều luồng dùng cùng lúc.
    threads = [threading.Thread(target=worker._loop) for _ in range(1 if engine.dialect.name == "sqlite" else 3)]
    for thread in threads:
        thread.start()
    deadline = time.monotonic() + 20
    while queue.redis.llen(QUEUE_KEY) or len(sandbox.calls) < len(submissions) + 2:
        assert time.monotonic() < deadline, "worker không chấm hết bài"
        time.sleep(0.05)
    worker.stopping.set()
    for thread in threads:
        thread.join(10)
        assert not thread.is_alive()
    db.expire_all()
    assert {db.get(Submission, id).status for id in submissions} == {"AC"}
    assert len(sandbox.calls) == len(submissions) + 2


# --- Cả luồng với Docker thật ---
def test_real_docker_end_to_end(client, as_user, engine, queue, submit) -> None:
    docker = DockerClient()
    try:
        missing = docker.missing_images(ALL_IMAGES)
    except SandboxError as error:
        pytest.skip(str(error))
    if missing:
        pytest.skip(f"Chưa dựng image {', '.join(missing)}")
    worker = JudgeWorker(queue, sessionmaker(bind=engine), SandboxRunnerService(docker_client=docker))
    wrong = submit("#include <stdio.h>\nint main(void) { puts(\"-1\"); }\n", "c")
    broken = submit("print(", "python")
    for _ in range(2):
        worker.process(queue.pop(1))

    result = result_of(client, as_user("sv1"), wrong)
    assert result["status"] == "WA"
    assert [row["actual_output"] for row in result["test_results"]] == ["-1\n", "-1\n", None, None]
    assert all(row["memory_kb"] > 0 for row in result["test_results"])
    assert "SyntaxError" in result_of(client, as_user("sv1"), broken)["compile_output"]
