# Docker Sandbox — CodeMentor AI (C/C++, Java, Python)

Thư mục này được giữ làm khung nền tảng trên nhánh `main` ở **Giai đoạn 1**.

## Phụ trách (Giai đoạn 2)
- **Vũ Xuân Tuấn** — các nhánh: `feat/docker-sandbox`, `feat/redis-queue`.

## Nguyên tắc bảo mật bắt buộc khi cài đặt ở Tuần 2
- Tắt mạng hoàn toàn: `--network=none`
- Giới hạn tiến trình chống fork bomb: `--pids-limit`
- Giới hạn CPU và RAM (`--cpus`, `--memory`)
- Chạy dưới user `non-root`
- Tách riêng pha biên dịch (`compile time`) và pha chạy (`run time`) để tránh TLE/MLE giả đối với Java
- Tách dữ liệu test-case ẩn phía worker và xóa container ngay sau mỗi lần chấm
