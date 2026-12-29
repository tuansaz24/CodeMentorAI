# Docker Sandbox — chấm bài C/C++, Java, Python

Nhận mã nguồn và các test-case, trả về trạng thái `AC / WA / TLE / MLE / CE / RE` kèm thời gian và bộ nhớ của từng test. Mỗi bài nộp chạy trong một container riêng, không có mạng, chấm xong là xóa.

Phụ trách: **Vũ Xuân Tuấn**, nhánh `dev/tuan`. Thiết kế và lý do chọn: [`docs/SANDBOX.md`](../docs/SANDBOX.md).

## Chạy thử

Đứng ở thư mục gốc của kho:

```powershell
# Dựng 3 image, làm lại mỗi khi harness/ hoặc Dockerfile thay đổi
docker compose --profile sandbox build

# Chấm 24 bài mẫu trong samples/
python -m sandbox --demo

# Chấm một tệp với một test, dữ liệu gõ thẳng hoặc đọc từ tệp
python -m sandbox bai.cpp --input "3 5" --expect "8"
python -m sandbox bai.py --input "@vao.txt" --expect "@ra.txt" --time 2000 --memory 131072

# Kiểm thử. Máy chưa bật Docker thì phần chấm thật được bỏ qua.
python -m pytest sandbox/tests
```

Gói này chỉ dùng thư viện chuẩn của Python (chạy kiểm thử thì cần thêm `pytest`).

Gặp `parent snapshot … does not exist` khi dựng image thì chạy lại lệnh. Docker đôi khi lỗi như vậy lúc dựng ba image cùng lúc.

**Docker cài trong WSL, không có Docker Desktop:** Python chạy trên Windows cần biết cách gọi sang WSL. Đặt trong `.env`:

```
SANDBOX_DOCKER="wsl -d Ubuntu -u root -e docker"
```

## Các tệp

| Tệp | Việc |
|---|---|
| `Dockerfile` | Ba image: `cpp` (gcc, g++), `java` (OpenJDK 21), `python` (Python 3.13) |
| `harness/harness.c` | Chương trình trông coi trong container: chạy từng lệnh, đo, chặn, dọn dẹp |
| `harness/Warmup.java` | Chỉ dùng lúc dựng image, để lần sau `javac` khởi động nhanh hơn |
| `container.py` | Khởi động container với đủ cờ cô lập, nói chuyện với `harness` |
| `pool.py` | Mở sẵn container cho bài kế tiếp, đóng container cũ ở nền |
| `languages.py` | Lệnh biên dịch và lệnh chạy của từng ngôn ngữ, tìm lớp chứa `main` của Java |
| `runner.py` | `SandboxRunnerService`: biên dịch, chạy test-case, kết luận trạng thái |
| `samples/` | 24 bài mẫu, tên tệp là trạng thái mong đợi |

## Dùng trong mã Python

```python
from sandbox import Case, SandboxError, SandboxRunnerService

service = SandboxRunnerService()
result = service.judge(code, "cpp", [Case("3 5\n", "8\n")], time_limit_ms=1000, memory_limit_kb=65536)
result.status, result.runtime_ms, result.memory_kb   # ("AC", 2, 3464)
```

Chấm liên tục nhiều bài thì thêm `spare_containers=1` để lúc nào cũng có một container mở sẵn cho mỗi ngôn ngữ, và gọi `service.shutdown()` khi xong. Mỗi container vẫn chỉ dùng cho một bài.

`SandboxError` nghĩa là Docker hoặc container hỏng, không phải lỗi của bài nộp. Nơi gọi phải chấm lại sau, không được ghi thành RE. Riêng `ContainerCrashed` là container chết khi đang chấm: chấm lại vài lần vẫn vậy thì lỗi nằm ở bài nộp.

Nộp bài qua web thì `backend/app/worker.py` là nơi gọi gói này.

## Quy tắc kết luận

| Trạng thái | Khi nào |
|---|---|
| `CE` | Trình biên dịch báo lỗi. Với Python là lỗi cú pháp. |
| `MLE` | Bộ nhớ vượt giới hạn của bài, hoặc chương trình chết vì xin bộ nhớ không được (`std::bad_alloc`, `OutOfMemoryError`, `MemoryError`). |
| `TLE` | Thời gian CPU vượt giới hạn của bài, hoặc quá lâu theo đồng hồ mà chưa kết thúc. |
| `RE` | Bị dừng vì tín hiệu (chia cho 0, truy cập sai vùng nhớ...) hoặc kết thúc với mã khác 0. |
| `WA` | Chạy xong bình thường nhưng in ra khác đáp án. |
| `AC` | Khớp đáp án. Khoảng trắng cuối dòng và dòng trống ở cuối được bỏ qua. |

Mọi test đều được chạy. Trạng thái của cả bài là lỗi của test sai đầu tiên; `runtime_ms` và `memory_kb` của cả bài là số lớn nhất trong các test.

Thư viện có sẵn chỉ gồm thư viện chuẩn của từng ngôn ngữ, ví dụ Python không có `numpy`.
