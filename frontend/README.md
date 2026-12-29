# Frontend — CodeMentor AI

Giao diện cho ba cổng sinh viên, giảng viên và quản trị viên. Phụ trách: **Trần Đức Long**, nhánh `dev/long`.

Công nghệ: Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS 4, Monaco Editor.

## Chạy trên máy

Cần Node.js 22.12 trở lên.

```powershell
cd frontend
npm install                              # cài gói và chép Monaco vào public/monaco
Copy-Item .env.example .env.local
npm run dev                              # http://localhost:3000
```

Mặc định giao diện gọi Backend ở `http://localhost:8000` (đổi bằng `NEXT_PUBLIC_API_URL`).

### Chạy không cần Backend

Đặt `NEXT_PUBLIC_USE_MOCK=true` trong `.env.local` rồi chạy lại `npm run dev`. Giao diện dùng dữ liệu mẫu dựng sẵn trong
trình duyệt và luôn hiện dòng **Dữ liệu mẫu** ở đầu trang. Chế độ này để dựng giao diện khi Backend chưa sẵn sàng;
nó **không chấm bài thật** và không gọi AI.

Riêng ma trận đối chiếu mẫu là kết quả thật của bộ phân tích AST trên các bài trong `src/lib/mock/sources.ts`, tính sẵn vào
`scan.json`. Sửa các bài đó thì chạy lại `python scripts/mock_scan.py` (cần thư mục `analysis_engine` của nhánh `dev/tam`).

## Kiểm tra trước khi đẩy

```powershell
npm run typecheck
npm run lint
npm test
npm run build
```

## Cấu trúc

| Thư mục | Nội dung |
| :--- | :--- |
| `src/app/` | Định tuyến: `/login`, `/student`, `/lecturer`, `/admin`. Mỗi `page.tsx` chỉ gọi một thành phần trong `features/`. |
| `src/features/` | Từng màn hình, chia theo cổng. |
| `src/components/` | Thành phần dùng chung: khung trang, chặn theo vai trò, nút, ô nhập, hộp thoại. |
| `src/lib/types.ts` | Kiểu dữ liệu theo hợp đồng API (`docs/API_CONTRACT.md`). |
| `src/lib/api/` | Hợp đồng API phía giao diện (`contract.ts`) và bản gọi Backend. |
| `src/lib/mock/` | Dữ liệu mẫu, cùng tuân theo `contract.ts`. |

## Quy ước màu

Giao diện lấy hình ảnh vở học trò. **Mực tím** cho bài làm và hành động chính, **bút đỏ** chỉ dành cho lời chấm và cảnh báo,
**xanh lá** chỉ dành cho bài đúng. Câu gợi mở của AI viết bằng phông Playwrite VN, mô phỏng chữ học sinh Việt Nam. Trạng thái luôn có biểu tượng và chữ, không dựa riêng vào màu.
