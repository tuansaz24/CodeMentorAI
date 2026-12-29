"""Kiểm thử đối chiếu mã nguồn 3 tầng qua API (dev/tam)."""
from uuid import UUID

import pytest
from sqlalchemy import select

from app.models import ASTFingerprint, ClassRoom, Problem, Submission, User

BRUTE_FORCE = """\
n, k = map(int, input().split())
a = list(map(int, input().split()))
for i in range(n):
    for j in range(i + 1, n):
        if a[i] + a[j] == k:
            print(i, j)
            break
"""
COPIED = """\
# Sinh viên: Trần Đức Long
so_luong, tong = map(int, input().split())
day = list(map(int, input().split()))
for dau in range(so_luong):
    for cuoi in range(dau + 1, so_luong):
        if day[dau] + day[cuoi] == tong:
            print(dau, cuoi)
            break
"""
HASH_MAP = """\
n, k = map(int, input().split())
a = list(map(int, input().split()))
seen = {}
for i, x in enumerate(a):
    if k - x in seen:
        print(seen[k - x], i)
        break
    seen[x] = i
"""
TWO_POINTERS = """\
n, k = map(int, input().split())
a = list(map(int, input().split()))
order = sorted(range(n), key=lambda i: a[i])
left, right = 0, n - 1
while left < right:
    total = a[order[left]] + a[order[right]]
    if total == k:
        print(min(order[left], order[right]), max(order[left], order[right]))
        break
    if total < k:
        left += 1
    else:
        right -= 1
"""


@pytest.fixture()
def problem(db) -> Problem:
    return db.scalar(select(Problem).where(Problem.title.like("Two Sum%")))


@pytest.fixture()
def student(db):
    """Lấy sinh viên mẫu theo email, hoặc tạo sinh viên mới."""

    def _student(account: str, full_name: str = "Sinh viên mới") -> User:
        email = f"{account}@codementor.local"
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(full_name=full_name, email=email, password_hash="!", role="student")
            db.add(user)
            db.commit()
        return user

    return _student


@pytest.fixture()
def same_problem_in(db, problem):
    """Ra lại đúng bài tập đó ở một lớp khác, của giảng viên khác."""

    def _class(semester: str) -> Problem:
        lecturer = User(full_name="GV B", email=f"gv-{semester}@codementor.local", password_hash="!", role="lecturer")
        classroom = ClassRoom(name="Lớp khác", semester=semester, lecturer=lecturer)
        copy = Problem(
            classroom=classroom,
            title=f"  {problem.title.upper()} ",  # khác chữ hoa và khoảng trắng vẫn là cùng bài tập
            description=problem.description,
            time_limit_ms=1000,
            memory_limit_kb=65536,
            plagiarism_threshold=0.5,
        )
        db.add_all([lecturer, classroom, copy])
        db.commit()
        return copy

    return _class


def scan(client, headers, problem):
    response = client.post(f"/api/problems/{problem.id}/plagiarism/scan", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    labels = {entry["submission_id"]: entry["label"] for entry in body["entries"]}
    pairs = {(labels[p["submission_a"]], labels[p["submission_b"]]): p for p in body["pairs"]}
    return body, pairs


def test_quet_du_ba_tang(client, as_user, add_submission, student, same_problem_in, problem):
    add_submission(student("sv1"), problem, HASH_MAP, minutes=5)
    add_submission(student("sv2"), problem, COPIED, minutes=6)
    add_submission(student("cu"), same_problem_in("HK1_2025_2026"), "# Nguyễn Văn Cũ\n" + BRUTE_FORCE)
    seed = {"language": "python", "source_code": HASH_MAP.replace("seen", "da_gap")}
    assert client.post(f"/api/problems/{problem.id}/seed-code", headers=as_user("lecturer"), json=seed).status_code == 200

    body, pairs = scan(client, as_user("lecturer"), problem)
    assert body["problem_id"] == str(problem.id) and body["threshold"] == problem.plagiarism_threshold
    assert {(e["label"], e["tier"]) for e in body["entries"]} == {
        ("Vũ Xuân Tuấn", "same_class"),
        ("Trần Đức Long", "same_class"),
        ("Khóa trước 1", "historical"),
        ("Mã mẫu 1", "seed"),
    }
    copied = pairs["Trần Đức Long", "Khóa trước 1"]
    assert copied["similarity"] == 1.0 and copied["tier"] == "historical"
    assert [5, 5] in copied["matched_lines"]
    assert pairs["Vũ Xuân Tuấn", "Mã mẫu 1"]["similarity"] == 1.0
    in_class = pairs.get(("Vũ Xuân Tuấn", "Trần Đức Long")) or pairs["Trần Đức Long", "Vũ Xuân Tuấn"]
    assert in_class["similarity"] < 0.5
    assert len(pairs) == 5  # một cặp trong lớp, và mỗi sinh viên một cặp với từng tầng còn lại


def test_bai_lop_khac_duoc_an_danh(client, as_user, add_submission, student, same_problem_in, problem):
    add_submission(student("sv1"), problem, HASH_MAP, minutes=9)
    add_submission(student("cu", "Nguyễn Văn Cũ"), same_problem_in("HK1_2025_2026"), "# Nguyễn Văn Cũ\n" + BRUTE_FORCE)
    parallel = same_problem_in("HK1_2026_2027")
    add_submission(student("song-song", "Lê Thị Bên Cạnh"), parallel, '"""Lê Thị Bên Cạnh"""\n' + TWO_POINTERS)
    response = client.post(f"/api/problems/{problem.id}/plagiarism/scan", headers=as_user("lecturer"))
    assert "Nguyễn Văn Cũ" not in response.text and "Bên Cạnh" not in response.text
    entries = {entry["label"]: entry for entry in response.json()["entries"]}
    assert set(entries) == {"Vũ Xuân Tuấn", "Khóa trước 1", "Lớp khác 1"}
    assert entries["Khóa trước 1"]["source_code"].splitlines()[1:] == BRUTE_FORCE.splitlines()


def test_bai_nop_sau_khong_tinh_la_khoa_truoc(client, as_user, add_submission, student, same_problem_in, problem):
    add_submission(student("sv1"), problem, HASH_MAP, minutes=0)
    add_submission(student("moi"), same_problem_in("HK1_2027_2028"), HASH_MAP, minutes=60)
    body, _ = scan(client, as_user("lecturer"), problem)
    assert [entry["label"] for entry in body["entries"]] == ["Vũ Xuân Tuấn"]


def test_khong_so_nguoi_hoc_lai_voi_bai_cu_cua_minh(client, as_user, add_submission, student, same_problem_in, problem):
    add_submission(student("sv1"), same_problem_in("HK1_2025_2026"), HASH_MAP)
    add_submission(student("sv1"), problem, HASH_MAP, minutes=5)
    add_submission(student("sv2"), problem, TWO_POINTERS, minutes=5)
    _, pairs = scan(client, as_user("lecturer"), problem)
    assert ("Vũ Xuân Tuấn", "Khóa trước 1") not in pairs and ("Trần Đức Long", "Khóa trước 1") in pairs


def test_moi_sinh_vien_lay_bai_dung_gan_nhat(client, as_user, add_submission, student, problem):
    first = student("sv1")
    add_submission(first, problem, HASH_MAP, "AC", minutes=1)
    chosen = add_submission(first, problem, TWO_POINTERS, "AC", minutes=2)
    add_submission(first, problem, BRUTE_FORCE, "TLE", minutes=3)
    second = student("sv2")
    compiled = add_submission(second, problem, BRUTE_FORCE, "WA", minutes=4)
    add_submission(second, problem, "for i in range(", "CE", minutes=5)
    body, _ = scan(client, as_user("lecturer"), problem)
    assert {entry["submission_id"] for entry in body["entries"]} == {str(chosen.id), str(compiled.id)}


def test_bao_bai_khong_so_duoc(client, as_user, add_submission, student, problem):
    add_submission(student("sv1"), problem, "print(0, 1)")
    add_submission(student("sv2"), problem, "for i in range(", "CE")
    body, _ = scan(client, as_user("lecturer"), problem)
    assert body["entries"] == [] and body["pairs"] == []
    reasons = {item["label"]: item["reason"] for item in body["skipped"]}
    assert "quá ngắn" in reasons["Vũ Xuân Tuấn"] and "lỗi biên dịch" in reasons["Trần Đức Long"]


def test_trung_ho_ten_thi_kem_tai_khoan(client, as_user, add_submission, student, problem):
    add_submission(student("b21dc001", "Nguyễn Văn An"), problem, HASH_MAP)
    add_submission(student("b21dc002", "Nguyễn Văn An"), problem, BRUTE_FORCE)
    _, pairs = scan(client, as_user("lecturer"), problem)
    assert set(*pairs) == {"Nguyễn Văn An (b21dc001)", "Nguyễn Văn An (b21dc002)"}


def test_dau_van_tay_duoc_luu_va_dung_lai(client, as_user, add_submission, student, problem, db, monkeypatch):
    source = HASH_MAP.replace(" in seen", " not in seen")  # toán tử có dấu cách từng làm lệch số dòng khi đọc lại
    add_submission(student("sv1"), problem, source)
    add_submission(student("sv2"), problem, "# bài chép\n" + source)
    first, _ = scan(client, as_user("lecturer"), problem)
    rows = db.scalars(select(ASTFingerprint)).all()
    assert [row.tier for row in rows] == ["same_class", "same_class"]

    monkeypatch.setattr("analysis_engine.plagiarism.normalize", lambda *_: pytest.fail("phải dùng dấu vân tay đã lưu"))
    again, _ = scan(client, as_user("lecturer"), problem)
    assert again == first


def test_bai_tap_chua_ai_nop(client, as_user, problem, same_problem_in, add_submission, student):
    add_submission(student("cu"), same_problem_in("HK1_2025_2026"), BRUTE_FORCE)
    body, pairs = scan(client, as_user("admin"), problem)
    assert body["entries"] == [] and body["skipped"] == [] and not pairs


def test_nap_ma_mau(client, as_user, db, problem):
    url = f"/api/problems/{problem.id}/seed-code"
    r = client.post(url, headers=as_user("lecturer"), json={"language": "python", "source_code": HASH_MAP})
    seed = db.get(Submission, UUID(r.json()["submission_id"]))
    assert seed.user.role == "lecturer" and [row.tier for row in seed.ast_fingerprints] == ["seed"]
    # Mã mẫu không lẫn vào danh sách bài nộp của sinh viên.
    assert client.get("/api/submissions", headers=as_user("lecturer")).json()["total"] == 0


@pytest.mark.parametrize(
    "language, code, message",
    [
        ("java", HASH_MAP, "Đây là mã Python, không phải Java."),
        ("c", "#include <iostream>\nint main() { std::vector<int> a; for (int x : a) x++; }", "Đây là mã C++"),
        ("python", "   \n ", None),
        ("python", "x = 1\x00", None),
        pytest.param("python", "x = 1\n" * 20000, None, id="qua dai"),
        ("pascal", "x := 1", None),
    ],
)
def test_ma_mau_khong_hop_le(client, as_user, problem, language, code, message):
    url = f"/api/problems/{problem.id}/seed-code"
    r = client.post(url, headers=as_user("lecturer"), json={"language": language, "source_code": code})
    assert r.status_code == 422
    if message:
        assert message in r.json()["detail"]


def test_quyen_doi_chieu(client, as_user, problem, same_problem_in):
    others = same_problem_in("HK1_2025_2026")
    seed = {"language": "python", "source_code": HASH_MAP}
    for path, body in [("plagiarism/scan", None), ("seed-code", seed)]:
        assert client.post(f"/api/problems/{problem.id}/{path}", json=body).status_code == 401
        assert client.post(f"/api/problems/{problem.id}/{path}", json=body, headers=as_user("sv1")).status_code == 403
        assert client.post(f"/api/problems/{others.id}/{path}", json=body, headers=as_user("lecturer")).status_code == 403
        assert client.post(f"/api/problems/{others.id}/{path}", json=body, headers=as_user("admin")).status_code == 200
