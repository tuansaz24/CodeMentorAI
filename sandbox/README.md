# Docker Sandbox — CodeMentor AI (C/C++, Java, Python)

Thư mục khung trên nhánh `main` — đã đồng bộ theo `Bao_cao_KLTN_CodeMentor_AI_Phan_1_va_2.docx` và `Huong_dan_2_Sau_khi_chia_nhanh_va_Phoi_hop_nhom-v3.docx`.

## Phụ trách (Tuần 2 – Tuần 4)
- **Vũ Xuân Tuấn** — nhánh riêng duy nhất: `dev/tuan` (commit theo từng tuần `week1` → `week4`).

## Nguyên tắc kỹ thuật bắt buộc (`SandboxRunnerService` — §1.4 & Hình 2.10)
- Backend `POST /api/submissions` ghi trạng thái `PENDING`, đẩy job vào Redis bằng `LPUSH` và trả ngay `202 Accepted`.
- Judge Worker nhận job bằng `BRPOP`, nạp mã nguồn và test-case ẩn/hiện phía máy chủ.
- Cô lập container: `--network=none`, `--pids-limit`, giới hạn `--cpus` / `--memory`, chạy user `non-root`, timeout cứng.
- Tách riêng pha biên dịch (`compile time`: `gcc/g++`, `javac`) và pha chạy (`run time`: binary, JVM `java`, `python3`) để tránh báo TLE/MLE giả đối với Java.
- Trả 7 trạng thái `PENDING / AC / WA / TLE / MLE / CE / RE`, đo `runtime_ms` và `memory_kb`, xóa container ngay sau mỗi lượt chấm.
