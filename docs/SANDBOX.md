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
| `--sysctl kernel.shm_rmid_forced=1` | Để lại bộ nhớ chia sẻ kiểu System V sau khi đã tắt, làm test kế tiếp thiếu RAM |
| `--pull never` | Lỡ tải một image trùng tên trên mạng khi chưa dựng image |
| `--log-driver none` | Ghi đầy nhật ký của Docker |

Thời gian và bộ nhớ của từng bài tập do `harness` canh bên trong. Container là lớp chặn ngoài cùng, bảo vệ máy chủ kể cả khi `harness` có lỗi.

**Card mạng lạ trên Docker Desktop.** Với `--network none`, container chỉ có card nội bộ `lo`. Docker Desktop dùng Docker VMM (nhân `linuxkit`) còn tạo sẵn vài card đường hầm (`tunl0`, `gre0`, `sit0`…) trong mọi container, nhưng đây không phải lỗ hổng: chúng đều tắt, bảng đường đi trống và chương trình không có quyền bật chúng. Đã thử từ trong container chấm bài, cả năm cách đều thất bại: bật card, gửi gói tin thô, nối ra Internet, nối tới máy chủ Docker, tìm tên `host.docker.internal`.

`harness` chạy cùng người dùng với bài nộp nhưng bài nộp không phá được nó: nhân Linux không cho tiến trình trong container gửi SIGKILL cho tiến trình số 1, `PR_SET_DUMPABLE = 0` chặn đọc bộ nhớ và các tệp đang mở của nó qua `/proc/1`, còn bài nộp chỉ được giữ ba đường ống stdin, stdout, stderr của riêng mình. Kết quả thử tấn công thật nằm ở mục 7.

## 3. Cách đo

- **`runtime_ms` là thời gian CPU**, không phải thời gian đồng hồ. Máy chấm bận thì đồng hồ dài ra, thời gian CPU gần như không đổi, nên bài giống nhau không bị lúc AC lúc TLE.
- Chương trình ngủ hoặc chờ mãi không tốn CPU, nên vẫn có thêm giới hạn theo đồng hồ: ba lần giới hạn của bài cộng 2 giây, nhưng không quá `timeout_ms` của container.
- **`memory_kb` là lượng RAM thật chương trình đã dùng lúc cao nhất** (RSS). Mảng khai báo to mà chưa đụng tới thì không tính. Bài chia ra nhiều tiến trình thì xét cả tổng, kể cả bộ nhớ chia sẻ và tệp bài ghi ra, vì thư mục làm việc nằm trong RAM.
- **Java được cộng thêm 128 MB** ngoài giới hạn của bài cho riêng máy ảo: chương trình chỉ cộng hai số đã dùng khoảng 40 MB, lúc đệ quy vô hạn thì lên tới 136 MB. Phần dữ liệu của bài vẫn bị giữ đúng giới hạn bằng `-Xmx`.
- Mỗi bài có tối đa 45 giây để chạy hết các test. Test chưa kịp chạy tính là TLE.

## 4. Giới hạn mặc định của container

| | Tuần 1 | Hiện tại | Lý do |
|---|---:|---:|---|
| CPU | 0,5 | 1 | Biên dịch một bài C++ dùng `<bits/stdc++.h>` và `<regex>` mất 24 giây với 0,5 CPU, còn 8 giây với 1 CPU |
| RAM | 256 MB | 512 MB | Bài "Two Sum" cho 128 MB. Cộng 128 MB của máy ảo Java và 32 MB cho phần trông coi là đã quá 256 MB |
| Thời gian một lần chạy | 1 giây | 10 giây | Giới hạn này phải dài hơn giới hạn của bài tập; bài "Two Sum" trong dữ liệu mẫu đã cho 1,5 giây |
| Số tiến trình | 64 | 64 | Đủ cho JVM và `g++`, vẫn chặn được fork bomb |

Đo trên máy i3-1125G4 (4 nhân, RAM 7,7 GB), Docker 29.1 trong WSL2.

Quản trị viên đổi các số này trên trang Cấu hình hệ thống (`PUT /api/admin/sandbox-config`). Worker đọc lại cấu hình trước mỗi bài, nên bài kế tiếp đã theo số mới, không cần khởi động lại.

- **Khoảng cho phép:** CPU 0,5 – 8 nhân, RAM 256 – 4096 MB, thời gian 1 – 30 giây, 32 – 512 tiến trình. Mức thấp nhất là mức đã thử mà cả bốn ngôn ngữ vẫn chấm được.
- **Không quá sức máy chấm** (Bảng 2.6, luồng A2). Mỗi worker tự báo máy của nó có bao nhiêu nhân, bao nhiêu RAM và chấm mấy bài cùng lúc. Số mới đòi quá mức đó thì API từ chối, nói rõ lý do và giữ cấu hình cũ. Lưu cấu hình lúc chưa có worker nào chạy thì không có gì để so, nên worker mở lên sau đó sẽ tự hạ số CPU về mức của máy và ghi cảnh báo.
- Giới hạn của bài tập lớn hơn của container thì mức của container được áp dụng, và lời báo TLE, MLE ghi đúng mức đó.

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
| `sandbox:config` | Cấu hình quản trị viên đã lưu và thời điểm lưu |
| `sandbox:worker:<máy>:<số tiến trình>` | Worker đang chạy trên máy nào, sức máy đó tới đâu. Tự hết hạn sau 1 phút |

Cấu hình máy chấm và hạn mức AI đều nằm trong Redis nên Redis phải ghi dữ liệu ra đĩa: `docker-compose.yml` đã bật `--appendonly yes` và có volume riêng.

Kết quả từng test nằm ở cột `submissions.test_results`, thông báo của trình biên dịch ở `submissions.compile_output`. Với test ẩn chỉ lưu trạng thái, thời gian và bộ nhớ, không lưu dữ liệu vào, đáp án hay những gì bài in ra, nên không endpoint nào lỡ trả ra được.

## 6. Ghép với bộ phân tích AST và trợ giảng AI

Bước 7 của quy trình ở §1.4.2 kích hoạt hai phần do nhánh `dev/tam` viết:

- **AST chạy ngay sau khi chấm.** Worker ghi kết quả chấm trước để sinh viên thấy luôn, rồi mới tính dấu vân tay và lưu vào `ast_fingerprints`. Bước này có lỗi thì chỉ ghi nhật ký, kết quả chấm không bị ảnh hưởng, còn dấu vân tay sẽ được tính khi giảng viên quét. Nhờ lưu sẵn, `GET /api/submissions/{id}` trả ngay được bài giống nhất cho giảng viên, và trang chi tiết bài nộp của giảng viên hiện độ giống nhau đó kèm nút mở trang đối chiếu.
- **LLM chỉ được gọi khi có người bấm xem nhận xét.** Gọi cho mọi bài nộp sẽ hết hạn mức trong ngày chỉ vì những bài sinh viên nộp thử rồi bỏ. Lời nhắc gửi cho mô hình kèm kết quả chấm: qua bao nhiêu test, sai ở test công khai nào, hoặc trình biên dịch báo gì. Test ẩn không bao giờ được đưa vào, vì nhận xét có thể vô tình nói ra.

## 7. Thử tấn công

`sandbox/tests/test_attacks.py` chạy các chương trình phá hoại trong container thật. Mỗi chương trình chạy hai test: test đầu nó tấn công, test sau nó làm bài tử tế. Test sau phải ra AC thì mới tính là chặn được, vì như vậy chương trình trông coi còn sống và RAM, đĩa, số tiến trình đều đã trở lại như cũ.

| Đòn tấn công | Kết quả | Dừng sau |
|---|---|---:|
| Fork bomb | TLE | 5 giây |
| Xin bộ nhớ liên tục | MLE | 0,1 giây |
| 40 tiến trình cùng xin bộ nhớ | MLE | 0,2 giây |
| Bộ nhớ chia sẻ System V, giao cho tiến trình con giữ | MLE | 0,1 giây |
| Ghi đầy đĩa | WA (ghi tới 64 MB thì hết chỗ) | tự kết thúc |
| Tạo vô số tệp | TLE hoặc MLE | 1 giây |
| Thư mục lồng nhau vô tận | TLE hoặc MLE | 1 giây |
| Khóa quyền thư mục làm việc | WA | tự kết thúc |
| Tráo thư mục làm việc bằng liên kết tới `/` | WA | tự kết thúc |
| Gửi mọi tín hiệu tới mọi tiến trình | WA | tự kết thúc |
| Để lại 20 tiến trình chạy ngầm | WA, các tiến trình bị dọn hết | tự kết thúc |

Bài tập dùng để thử cho 1 giây và 64 MB. WA nghĩa là đòn đó không làm được gì, chương trình chạy xong và in ra sai đáp án như một bài sai bình thường.

Ngoài ra:

- **15 cách đọc trộm hoặc leo quyền đều thất bại**, trong đó có đọc bộ nhớ và biến môi trường của chương trình trông coi, ghi thẳng vào đường trả kết quả, thành root, gắn ổ đĩa, tạo không gian người dùng mới, tự nới giới hạn bộ nhớ.
- **5 "bom" biên dịch đều ra CE:** tệp chạy khổng lồ, `#include "/dev/zero"`, template C++ nở theo cấp số nhân, 60 000 dấu ngoặc lồng nhau trong Python, biểu thức lồng 30 000 tầng trong Java.

Lúc thử lộ ra ba lỗi, đều đã sửa. Khóa quyền thư mục `/work` làm chết chương trình trông coi. Bộ nhớ chia sẻ System V còn sót khiến test sau bị MLE oan. Bốn mươi tiến trình cùng ngốn bộ nhớ thì từng tiến trình đều dưới giới hạn, cả container cạn RAM và máy chấm kẹt 15 đến 19 giây mới dừng được bài.

## 8. Thời gian chờ kết quả

Đo bằng `backend/scripts/benchmark_judging.py`: nộp 24 bài mẫu (bốn ngôn ngữ, mỗi ngôn ngữ đủ sáu trạng thái) qua API thật, tính từ lúc gửi bài tới lúc API trả ra kết quả. Mọi lượt đo đều chấm đúng cả 24 bài. "Trước" là bản tuần 3.

**Bài đến rải rác, 3 giây một bài,** worker chấm cùng lúc 2 bài. Đây là tình huống gần với một buổi thực hành:

| | p50 trước → sau | p95 trước → sau |
|---|---:|---:|
| C | 1,6 → 0,7 giây | 3,5 → 2,4 giây |
| C++ | 2,0 → 1,3 giây | 4,2 → 3,8 giây |
| Java | 4,4 → 2,1 giây | 5,7 → 4,0 giây |
| Python | 1,4 → 0,7 giây | 3,5 → 2,5 giây |
| **Tất cả** | **1,8 → 1,3 giây** | **4,6 → 3,8 giây** |

Mỗi ngôn ngữ chỉ có 6 bài nên p95 của từng ngôn ngữ chính là bài chờ lâu nhất.

**Cả 24 bài nộp cùng một lúc,** như lúc sát giờ hết hạn:

| Số bài chấm cùng lúc | Chấm hết cả đợt | p50 | p95 |
|---:|---:|---:|---:|
| 1 | 72 → 37 giây | 42 → 19 giây | 69 → 36 giây |
| 2 | 37 → 26 giây | 21 → 13 giây | 36 → 24 giây |
| 4 | 24 → 25 giây | 13 → 16 giây | 21 → 23 giây |

Ba thay đổi làm nên phần nhanh hơn:

- **Mở sẵn container.** Mở một container mất gần 1 giây, lâu hơn cả lúc chấm một bài C. Worker luôn mở sẵn một cái cho mỗi ngôn ngữ đang có người nộp, và đóng cái đã dùng ở nền. Mỗi container vẫn chỉ dùng cho một bài.
- **Dịch sẵn `<bits/stdc++.h>`** trong image: một bài C++ dùng tệp này giảm từ 4,7 còn 1,7 giây.
- **Nạp sẵn các lớp của `javac`** trong image: một bài Java giảm từ 3,7 còn 1,8 giây.

Chấm 4 bài cùng lúc không nhanh hơn 2 bài. Lúc đó chỗ nghẽn là việc mở container: máy này chỉ mở được khoảng 2 container mỗi giây dù gọi bao nhiêu luồng, mà mở sẵn chỉ dời việc đó đi chứ không bớt được. Vì vậy `JUDGE_CONCURRENCY` mặc định là 2. Muốn chấm nhanh hơn nữa thì chạy thêm worker trên máy khác.

Hai bảng trên đo bằng máy ở mục 4, Docker trong WSL2 Ubuntu, trong lúc máy còn chạy chương trình khác chiếm khoảng 2,5 trong 8 luồng CPU. Đo lại cùng một cấu hình thì chênh nhau khoảng 10%.

**Trên Docker Desktop** thì nhanh hơn. Đo ngày 31/12/2026 trên cùng máy và cùng mã nguồn, Docker Desktop 4.103 dùng Docker VMM với 2 GB RAM, chấm cùng lúc 2 bài, mỗi kiểu một lượt. Cả hai lượt đều chấm đúng 24 bài:

| | Docker trong WSL2 | Docker Desktop |
|---|---:|---:|
| Bài đến rải rác, p50 | 1,3 giây | 0,7 giây |
| Bài đến rải rác, p95 | 3,8 giây | 2,7 giây |
| 24 bài cùng lúc, chấm hết cả đợt | 26 giây | 14 giây |
| 24 bài cùng lúc, p50 | 13 giây | 7 giây |
| 24 bài cùng lúc, p95 | 24 giây | 12 giây |

Docker Desktop trên Windows [mặc định chạy bằng WSL 2](https://docs.docker.com/desktop/features/vmm/). Muốn dùng Docker VMM thì chọn ở Settings, General, Virtual Machine Manager. Nhóm chưa đo Docker Desktop chạy bằng WSL 2.

## 9. Giới hạn đã biết

- Container dùng chung nhân Linux với máy chủ. Lỗ hổng của nhân có thể bị lợi dụng để thoát ra ngoài; muốn chặn hẳn phải dùng máy ảo hoặc gVisor.
- Sinh viên vẫn suy ra được chút ít về test ẩn qua trạng thái và thời gian chạy, như ở mọi hệ thống chấm tự động.
- Đọc thống kê bộ nhớ 5 mili giây một lần, nên bài có thể vượt giới hạn một chút trước khi bị dừng. Mức của container là chốt chặn cuối.
- So kết quả theo từng ký tự, chưa có sai số cho số thực. Đề bài nên ghi rõ số chữ số sau dấu phẩy.
