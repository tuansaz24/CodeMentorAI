"""Trang cấu hình máy chấm (UC Bảng 2.6) và việc worker làm theo cấu hình đó. Redis được giả lập."""
from datetime import datetime, timedelta, timezone

import fakeredis
import pytest
from redis.exceptions import ConnectionError as RedisDown

from app.services import sandbox_config
from app.services.sandbox_config import CONFIG_KEY, WORKER_KEY, SandboxConfigStore
from sandbox import ContainerLimits, Machine

URL = "/api/admin/sandbox-config"
CHANGED = {"cpu_limit": 1.5, "memory_limit_mb": 768, "timeout_ms": 8000, "pids_limit": 100}


@pytest.fixture()
def store(monkeypatch) -> SandboxConfigStore:
    redis = fakeredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr(sandbox_config, "_redis", redis)
    for name, value in {"CPU": 1.0, "MEMORY_MB": 512, "TIMEOUT_MS": 10_000, "PIDS_LIMIT": 64}.items():
        monkeypatch.setattr(sandbox_config.settings, f"SANDBOX_DEFAULT_{name}", value)
    return SandboxConfigStore(redis)


def test_values_in_env_are_used_until_an_admin_saves(client, as_user, store) -> None:
    admin = as_user("admin")
    assert client.get(URL, headers=admin).json() == {
        "cpu_limit": 1.0,
        "memory_limit_mb": 512,
        "timeout_ms": 10_000,
        "pids_limit": 64,
        "updated_at": None,
    }

    saved = client.put(URL, headers=admin, json=CHANGED)
    assert saved.status_code == 200, saved.text
    assert client.get(URL, headers=admin).json() == saved.json()
    assert CHANGED.items() <= saved.json().items()
    age = datetime.now(timezone.utc) - datetime.fromisoformat(saved.json()["updated_at"])
    assert timedelta(0) <= age < timedelta(minutes=1)
    assert store.load().limits == ContainerLimits(cpus=1.5, memory_mb=768, timeout_ms=8000, pids_limit=100)


@pytest.mark.parametrize(("who", "expected"), [("lecturer", 403), ("sv1", 403), (None, 401)])
def test_only_admins_see_or_change_it(client, as_user, store, who, expected) -> None:
    headers = as_user(who) if who else {}
    assert client.get(URL, headers=headers).status_code == expected
    assert client.put(URL, headers=headers, json=CHANGED).status_code == expected
    assert store.redis.get(CONFIG_KEY) is None


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("cpu_limit", 0.4),
        ("cpu_limit", 9),
        ("memory_limit_mb", 255),
        ("memory_limit_mb", 5000),
        ("timeout_ms", 999),
        ("timeout_ms", 30_001),
        ("pids_limit", 31),
        ("pids_limit", 513),
        ("pids_limit", None),
    ],
)
def test_unsafe_values_are_refused_and_the_old_ones_stay(client, as_user, store, field, value) -> None:
    admin = as_user("admin")
    before = client.put(URL, headers=admin, json=CHANGED).json()
    response = client.put(URL, headers=admin, json=CHANGED | {field: value})
    assert response.status_code == 422
    assert [error["loc"][-1] for error in response.json()["detail"]] == [field]
    assert client.get(URL, headers=admin).json() == before


def test_values_beyond_the_judging_machine_are_refused(client, as_user, store) -> None:
    admin = as_user("admin")
    before = client.put(URL, headers=admin, json=CHANGED).json()
    store.announce("may-a:1", "may-a", Machine(cpus=4, memory_mb=4000), concurrency=2)
    store.announce("may-a:2", "may-a", Machine(cpus=4, memory_mb=4000), concurrency=2)
    store.announce("may-b:7", "may-b", Machine(cpus=8, memory_mb=16_000), concurrency=2)

    def save(**changes):
        response = client.put(URL, headers=admin, json=CHANGED | changes)
        return response.status_code, response.json().get("detail")

    assert save(cpu_limit=5) == (422, "Chưa lưu cấu hình. Máy chấm may-a chỉ có 4 nhân CPU.")
    status, detail = save(memory_limit_mb=1001)  # hai worker trên cùng máy, mỗi worker chấm hai bài
    assert status == 422
    assert "chấm cùng lúc 4 bài" in detail and "tối đa 1000 MB" in detail
    assert client.get(URL, headers=admin).json() == before
    assert save(cpu_limit=4, memory_limit_mb=1000)[0] == 200


def test_workers_that_stopped_no_longer_count(store) -> None:
    tiny = Machine(cpus=1, memory_mb=1000)
    too_much = ContainerLimits(cpus=2)
    store.announce("a:1", "a", tiny, concurrency=1)
    assert 0 < store.redis.ttl(f"{WORKER_KEY}a:1") <= 60  # bị tắt ngang thì tự hết hạn
    assert store.beyond_hardware(too_much)
    store.withdraw("a:1")
    assert store.beyond_hardware(too_much) is None


def test_redis_outage_is_reported_instead_of_pretending_to_save(client, as_user, store, monkeypatch) -> None:
    def refuse(*_args, **_options):
        raise RedisDown("Connection refused")

    monkeypatch.setattr(store.redis, "get", refuse)
    monkeypatch.setattr(store.redis, "set", refuse)
    admin = as_user("admin")
    for response in (client.get(URL, headers=admin), client.put(URL, headers=admin, json=CHANGED)):
        assert response.status_code == 503
        assert "Redis" in response.json()["detail"]
