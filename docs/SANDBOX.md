# Docker Sandbox và Judge Worker: thiết kế và lý do

Phần này ứng với §1.4, Bảng 1.6, Hình 2.10 và lớp `SandboxRunnerService` ở Hình 2.13 của báo cáo. Cách chạy thử nằm ở [`sandbox/README.md`](../sandbox/README.md).

## 1. Một bài nộp đi qua sandbox

```mermaid
sequenceDiagram
    participant W as SandboxRunnerService (ngoài container)
    participant H as harness (tiến trình số 1)
    participant P as Bài nộp
    W->>H: docker run, chờ READY
    W->>H: FILE mã nguồn
    W->>H: EXEC lệnh biên dịch
    H-->>W: DONE, lỗi biên dịch nếu có (CE)
    loop Từng test, test công khai trước, test ẩn sau
        W->>H: EXEC lệnh chạy, dữ liệu vào của đúng test này
        H->>P: chạy, đo CPU, bộ nhớ, đồng hồ
        H-->>W: DONE, số đo và những gì bài in ra
        W->>W: so với đáp án
    end
    W->>H: đóng stdin
    Note over H: tự thoát, Docker xóa container
```

- **Đáp án không bao giờ vào container.** Bài nộp chỉ nhận dữ liệu vào của test đang chạy, việc so kết quả nằm ở phía ngoài. Vì vậy không có tệp test ẩn nào để đọc trộm.
- **Tách pha biên dịch và pha chạy.** Biên dịch có hạn riêng 30 giây và không tính vào thời gian của bài, nên `javac` chậm không làm bài Java bị TLE.
- **Container tự biến mất.** Khi Worker đóng đường ống, hoặc Worker chết đột ngột, `harness` thấy hết dữ liệu vào và thoát. Nó là tiến trình số 1 nên mọi tiến trình khác trong container bị hệ điều hành dừng theo, còn cờ `--rm` xóa container.

## 2. Các lớp cô lập

| Cờ của `docker run` | Chặn điều gì |
|---|---|
| `--network none` | Tải mã độc, gửi đề và dữ liệu test ra ngoài |
| `--pids-limit 64` | Fork bomb |
| `--memory`, `--memory-swap` bằng nhau | Chiếm hết RAM của máy chủ, kể cả bằng swap |
| `--cpus` | Chiếm hết CPU của máy chủ |
| `--user 10001:10001` | Chạy quyền root. Không dùng 1000 vì đó thường là người dùng thật của máy chủ |
| `--cap-drop ALL`, `no-new-privileges` | Leo thang đặc quyền |
| `--read-only` cùng `--tmpfs /work` 64 MB | Sửa hệ thống tệp, ghi đầy ổ đĩa. Chỉ `/work` ghi được và nằm trong RAM |
| `--ipc none` | Dùng bộ nhớ chia sẻ `/dev/shm` để giấu dữ liệu |
| `--pull never` | Lỡ tải một image trùng tên trên mạng khi chưa dựng image |
| `--log-driver none` | Ghi đầy nhật ký của Docker |

Thời gian và bộ nhớ của từng bài tập do `harness` canh bên trong. Container là lớp chặn ngoài cùng, bảo vệ máy chủ kể cả khi `harness` có lỗi.

`harness` chạy cùng người dùng với bài nộp nhưng bài nộp không phá được nó: nhân Linux không cho tiến trình trong container gửi SIGKILL cho tiến trình số 1, `PR_SET_DUMPABLE = 0` chặn đọc bộ nhớ và các tệp đang mở của nó qua `/proc/1`, còn bài nộp chỉ được giữ ba đường ống stdin, stdout, stderr của riêng mình.

## 3. Cách đo

- **`runtime_ms` là thời gian CPU**, không phải thời gian đồng hồ. Máy chấm bận thì đồng hồ dài ra, thời gian CPU gần như không đổi, nên bài giống nhau không bị lúc AC lúc TLE.
- Chương trình ngủ hoặc chờ mãi không tốn CPU, nên vẫn có thêm giới hạn theo đồng hồ: ba lần giới hạn của bài cộng 2 giây, nhưng không quá `timeout_ms` của container.
- **`memory_kb` là lượng RAM thật chương trình đã dùng lúc cao nhất** (RSS). Mảng khai báo to mà chưa đụng tới thì không tính.
- **Java được cộng thêm 64 MB** ngoài giới hạn của bài cho riêng máy ảo, vì một chương trình Java chỉ cộng hai số đã dùng khoảng 41 MB. Phần dữ liệu của bài vẫn bị giữ đúng giới hạn bằng `-Xmx`.
- Mỗi bài có tối đa 45 giây để chạy hết các test. Test chưa kịp chạy tính là TLE.

## 4. Giới hạn mặc định của container

| | Tuần 1 | Hiện tại | Lý do |
|---|---:|---:|---|
| CPU | 0,5 | 1 | Biên dịch một bài C++ dùng `<bits/stdc++.h>` và `<regex>` mất 20 đến 24 giây với 0,5 CPU, còn 10 giây với 1 CPU (cùng 512 MB) |
| RAM | 256 MB | 512 MB | Với 256 MB, chính bài đó hết bộ nhớ khi biên dịch và bị báo CE oan |
| Thời gian một lần chạy | 1 giây | 10 giây | Giới hạn này phải dài hơn giới hạn của bài tập; bài "Two Sum" trong dữ liệu mẫu đã cho 1,5 giây |
| Số tiến trình | 64 | 64 | Đủ cho JVM và `g++`, vẫn chặn được fork bomb |

Đo trên máy i3-1125G4 (4 nhân, RAM 7,7 GB), Docker 29.1 trong WSL2.

## 5. Hàng đợi và Judge Worker

`POST /api/submissions` lưu bài với trạng thái `PENDING`, đẩy mã bài vào Redis bằng `LPUSH` rồi trả `202` ngay. Việc chấm nằm ở tiến trình khác, `python -m app.worker`: lấy bài bằng `BRPOP`, nạp mã nguồn và test-case từ PostgreSQL, gọi sandbox, ghi kết quả. Một worker chấm cùng lúc nhiều bài (`JUDGE_CONCURRENCY`), và có thể mở nhiều worker, kể cả trên nhiều máy.

Redis chỉ giữ mã bài nộp. Bài nào chưa chấm thì xem cột `submissions.status`, nên mất dữ liệu trong Redis cũng không mất bài.

| Sự cố | Hệ thống làm gì |
|---|---|
| Redis tắt lúc sinh viên nộp | Vẫn nhận bài. Redis chạy lại thì trong vòng 20 giây worker tìm ra bài chưa có trong hàng đợi và đẩy vào. |
| Worker bị tắt ngang | Bài đang chấm vẫn là `PENDING`, container tự xóa. Khóa giữ bài hết hạn sau 3 phút, rồi worker khác chấm lại từ đầu. |
| Docker tắt hoặc thiếu image | Bài được trả về đầu hàng đợi, cứ 5 giây thử lại một lần. Không bài nào bị ghi RE oan. |
| Bài làm container chết khi đang chấm | Xếp lại cuối hàng để không cản bài khác. Đủ 3 lần thì kết luận RE. |
| Một bài nằm hai lần trong hàng đợi | Chỉ chấm một lần, nhờ khóa trong Redis và nhờ xem lại trạng thái trước khi ghi. |
| Giảng viên xóa hết test-case sau khi có bài nộp | Bài nằm chờ, có test-case trở lại thì được chấm. |

| Khóa trong Redis | Nội dung |
|---|---|
| `judge:queue` | Danh sách mã bài nộp đang chờ |
| `judge:running:<mã bài>` | Có worker đang chấm bài này, tự hết hạn sau 3 phút |
| `judge:crashes:<mã bài>` | Số lần bài này làm chết container |
| `judge:sweep` | Vừa có worker tìm bài bị rơi, 20 giây sau mới cần tìm lại |

Kết quả từng test nằm ở cột `submissions.test_results`, thông báo của trình biên dịch ở `submissions.compile_output`. Với test ẩn chỉ lưu trạng thái, thời gian và bộ nhớ, không lưu dữ liệu vào, đáp án hay những gì bài in ra, nên không endpoint nào lỡ trả ra được.

## 6. Giới hạn đã biết

- Container dùng chung nhân Linux với máy chủ. Lỗ hổng của nhân có thể bị lợi dụng để thoát ra ngoài; muốn chặn hẳn phải dùng máy ảo hoặc gVisor.
- Sinh viên vẫn suy ra được chút ít về test ẩn qua trạng thái và thời gian chạy, như ở mọi hệ thống chấm tự động.
- So kết quả theo từng ký tự, chưa có sai số cho số thực. Đề bài nên ghi rõ số chữ số sau dấu phẩy.
