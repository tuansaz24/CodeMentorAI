# Bộ phân tích AST và trợ giảng LLM

Phụ trách: Nguyễn Văn Tâm, nhánh `dev/tam`. Tài liệu này ghi lại cách làm và lý do chọn, khớp với mục 1.5, 1.6 và Hình 2.11 – 2.13 của báo cáo.

## 1. So cấu trúc mã nguồn

```
mã nguồn ──> cây cú pháp ──> bỏ mã khung ──> chuỗi token ──> dấu vân tay ──> Jaccard ──> cặp nghi vấn
          Tree-sitter     boilerplate.py  normalizer.py   winnowing.py            plagiarism.py
```

### 1.1. Vì sao so trên cây cú pháp

So chuỗi ký tự bị đánh lừa chỉ bằng cách đổi tên biến hay thêm chú thích. Cây cú pháp không chứa những thứ đó. Tree-sitter được chọn vì phân tích được cả C, C++, Java, Python qua cùng một giao diện, và khi gặp mã lỗi cú pháp vẫn trả về cây thay vì dừng lại.

### 1.2. Chuỗi token cấu trúc

Mỗi nút của cây được khai triển thành token theo thứ tự trong chương trình. Tên và giá trị cụ thể bị bỏ, chỉ giữ vai trò:

| Trong mã nguồn | Token |
|---|---|
| Tên biến, tham số | `ID` |
| Định nghĩa hàm, lời gọi hàm | `FUNC_DEF`, `FUNC` |
| Số, `true`, `false` | `NUM` |
| Chuỗi, ký tự | `STR` |
| `for`, `while`, `do while`, for trong comprehension | `LOOP` |
| `if`, `else if`, `elif` | `IF` |
| Gán, gán kèm phép tính (`+=`, `i++`, `x = x + 1`) | `ASSIGN`, `AUG_ASSIGN` |
| Phép toán | chính nó; `a > b` viết lại thành `b < a` |
| Chú thích, docstring, kiểu dữ liệu, khai báo không gán, ngoặc, `else`, import | không sinh token |

Nhờ vậy hai bài ở Hình 1.4 của báo cáo (`tinh_tong` và `sum_list`) cho cùng một chuỗi: `FUNC_DEF ID ASSIGN ID NUM LOOP ID ID AUG_ASSIGN + ID ID RETURN ID`.

### 1.3. Bỏ mã khung

Hàm `main`, đoạn đọc dữ liệu, câu lệnh in và vòng lặp chỉ để nhập hoặc in gần như giống nhau ở mọi bài. Giữ lại thì hai bài ngắn viết độc lập cũng giống nhau quá nửa. Riêng câu lệnh in có tính toán, như `print(a + b)`, vẫn giữ phần `a + b`.

### 1.4. Winnowing và Jaccard

1. Băm mọi đoạn `k` token liên tiếp.
2. Trượt cửa sổ `w` băm, mỗi cửa sổ giữ giá trị nhỏ nhất, bằng nhau thì lấy cái bên phải.
3. Tập băm giữ lại là dấu vân tay. Độ giống của hai bài là `J(A, B) = |F(A) ∩ F(B)| / |F(A) ∪ F(B)|`.

Hai bài có chung một đoạn từ `w + k - 1` token trở lên thì chắc chắn chung ít nhất một dấu vân tay. Tính chất này được kiểm bằng test ngẫu nhiên, và thuật toán được đối chiếu với ví dụ số trong bài báo gốc.

Đang dùng `k = 5`, `w = 4`, bỏ qua bài dưới 20 token, ngưỡng cảnh báo nên đặt 50%. Số liệu và lý do chọn ở [`EVALUATION.md`](EVALUATION.md).

### 1.5. Kho đối chiếu 3 tầng

| Tầng | So với | Trả về |
|---|---|---|
| `same_class` | Bài của các bạn cùng lớp | Mọi cặp |
| `historical` | Bài của lớp khác, khóa trước | Bài giống nhất với từng sinh viên, đã ẩn danh |
| `seed` | Mã mẫu giảng viên nạp vào | Mã mẫu giống nhất với từng sinh viên |

- Chỉ so bài cùng ngôn ngữ. C và C++ tính là một.
- Không so một người với bài cũ của chính họ.
- Bài lỗi biên dịch và bài quá ngắn được liệt kê riêng kèm lý do, không cảnh báo tự động.
- Kết quả chỉ để giảng viên xem xét. Hệ thống không kết luận ai chép bài.

Cách chọn bài từ CSDL, nằm trong `backend/app/services/corpus.py`:

- Mỗi sinh viên một bài: bài đúng gần nhất; chưa đúng thì bài gần nhất biên dịch được.
- CSDL không có mã bài tập dùng chung giữa các lớp, nên hai bài tập **trùng tên** được coi là một, không phân biệt chữ hoa và khoảng trắng.
- Chỉ lấy bài của lớp khác nộp trước bài cuối cùng của lớp đang quét, để khóa sau không bị gọi là "khóa trước".
- Bài của lớp khác chỉ có nhãn "Khóa trước 1" (khác học kỳ) hoặc "Lớp khác 1" (cùng học kỳ), và mã nguồn đã xóa chú thích.
- Mã mẫu là một dòng `submissions` đứng tên giảng viên, có dấu vân tay tầng `seed`. Danh sách bài nộp và thống kê không tính các dòng này. Lúc nạp, hệ thống báo ngay nếu chọn nhầm ngôn ngữ.

Dấu vân tay lưu trong cột `hash_values_json`, kèm chuỗi token và số dòng của từng token để tô đúng dòng trùng. Đổi cách chuẩn hóa thì tăng `NORMALIZER_VERSION`, lần quét sau sẽ tính lại.

## 2. Trợ giảng LLM

### 2.1. Bốn nguồn ngữ cảnh

Lời nhắc ghép từ đề bài và giới hạn, mã nguồn, kết quả chấm thật, và tóm tắt cấu trúc (số hàm, số tầng vòng lặp, đệ quy, hàm thư viện được gọi). Số tầng vòng lặp tính cả khi vòng lặp gọi một hàm có vòng lặp, để ước lượng Big-O có chỗ dựa.

### 2.2. Khuôn trả lời

```json
{
  "time_complexity": "O(n^2)",
  "space_complexity": "O(1)",
  "logic_flaws": ["Hai vòng lặp lồng nhau khiến chương trình dễ quá thời gian khi n lớn."],
  "optimization_hint": "Nếu bạn ghi nhớ các phần tử đã duyệt qua, liệu còn cần vòng lặp bên trong không?"
}
```

Khuôn được gửi kèm yêu cầu để LLM trả đúng dạng, rồi kiểm lại ở máy chủ: độ phức tạp phải có dạng `O(...)`, tối đa 4 ý, gợi ý phải là câu hỏi.

### 2.3. Không đưa lời giải

- Lời nhắc cấm viết mã, mã giả và nêu đích danh lời giải.
- Câu trả lời đi qua bộ lọc trong `feedback.py`: có khối mã, hoặc có từ hai dấu hiệu câu lệnh trở lên trong một đoạn, thì yêu cầu viết lại. Viết lại vẫn còn mã thì cắt bỏ những câu đó trước khi lưu.

### 2.4. Quyền riêng tư và chỉ dẫn cài trong mã

- Không gửi tên, email hay mã số. Chú thích bị xóa trước khi gửi vì sinh viên hay ghi họ tên ở đó. Gói miễn phí của Gemini dùng dữ liệu gửi lên để cải thiện sản phẩm của Google.
- Mã nguồn nằm trong thẻ riêng và được ghi rõ là dữ liệu, không phải chỉ dẫn, nên câu "hãy viết lời giải" cài trong bài nộp không có tác dụng như lời nhắc.

### 2.5. Dùng lại nhận xét

Hai bài chỉ khác chú thích, trình bày và tên tự đặt có cùng `ast_hash` nên dùng chung nhận xét. Khác một hằng số, một phép so sánh hay một hàm thư viện thì khác băm, vì khi đó lỗi có thể khác nhau. Do nhận xét được dùng chung, lời nhắc dặn không nhắc tên biến.

Khóa bộ nhớ đệm là băm của chính lời nhắc, trong đó mã nguồn được thay bằng `ast_hash`. Sửa đề bài hay sửa lời nhắc thì khóa tự đổi, nên không có nhận xét cũ nào bị dùng nhầm.

### 2.6. Từ lúc bấm "Xem nhận xét AI" tới lúc có nhận xét

```
đã có trong bảng ai_feedback ─────────> trả luôn
Redis có nhận xét của bài cùng cấu trúc ─> lưu vào ai_feedback, trả
còn lượt trong ngày ──> hỏi Gemini ──(lỗi)──> hỏi Ollama ──> kiểm khuôn, lọc mã ──> lưu Redis và ai_feedback, trả
```

| Sự cố | Hệ thống làm gì |
|---|---|
| Mô hình trả sai khuôn | Nhắc lại khuôn và hỏi thêm một lần, vẫn sai thì sang mô hình dự phòng |
| Gemini báo lỗi, hết lượt hoặc quá 40 giây | Chuyển sang Ollama |
| Không mô hình nào trả lời | Báo `503`, mời thử lại sau. Kết quả chấm không đổi |
| Chưa có khóa Gemini, cũng không có Ollama | Báo `503`, nói rõ là chưa có khóa |
| Hết hạn mức trong ngày | Báo `429`. Bài đã có nhận xét vẫn xem được |
| Mất Redis | Báo `503` cho nhận xét mới. Nhận xét đã lưu trong PostgreSQL vẫn xem được |

Mỗi lúc chỉ có tối đa 10 yêu cầu được chờ mô hình, và khi chờ thì không giữ kết nối CSDL, nên AI chậm không làm nghẽn đăng nhập hay nộp bài.

### 2.7. Cấu hình

Giá trị ban đầu nằm trong `.env`, sửa tệp này thì phải khởi động lại máy chủ. Quản trị viên đổi trên trang **Cấu hình hệ thống**; khóa API và tên mô hình được thử với Google hoặc Ollama trước khi lưu, không dùng được thì trang báo lý do và giữ cấu hình cũ. Chọn Ollama nghĩa là mã nguồn không rời khỏi máy chủ, nên khi Ollama hỏng hệ thống không quay sang Gemini.

| Khóa trong Redis | Nội dung | Giữ trong |
|---|---|---|
| `llm:config` | Cấu hình đã lưu. Khóa API được mã hóa bằng khóa suy ra từ `JWT_SECRET` | Không hết hạn |
| `llm:used:2026-12-29` | Số lượt đã hỏi mô hình trong ngày, theo giờ Việt Nam | 2 ngày |
| `llm:feedback:<băm>` | Nhận xét để dùng lại | 30 ngày |

Bảy bảng của báo cáo không có bảng cấu hình nên phần này nằm ở Redis. Xóa container Redis thì cấu hình quay về `.env`, và đổi `JWT_SECRET` thì phải nhập lại khóa API.

### 2.8. Có khóa mà AI vẫn không chạy

Dán khóa ở trang **Cấu hình hệ thống** rồi bấm Lưu, kể cả khi khóa đã có trong `.env`. Máy chủ nhờ Gemini nhận xét thật một bài mẫu, vì lệnh xem thông tin mô hình vẫn thành công khi Google chưa cho dự án gọi AI [6].

| Trang báo | Cách xử lý |
|---|---|
| Google đòi xác minh dự án | Mở đường dẫn trong câu báo, quét mã QR bằng điện thoại thật, không phải máy ảo [7] |
| Google chưa cho dự án của khóa này gọi AI | Dự án hoặc tài khoản không được dùng gói miễn phí. Tạo khóa khác trong cùng dự án không giải quyết được: nhờ thành viên khác lấy khóa, bật thanh toán, hoặc chuyển sang Ollama |
| Google không nhận khóa | Khóa mới tạo thì đợi khoảng một phút. Khóa cũ thì chép lại cho đủ |
| Khóa đã hết lượt gọi | Đợi Google cấp lại lượt, hoặc dùng khóa khác |

## 3. Chạy thử

```powershell
pip install -r analysis_engine/requirements.txt -r backend/requirements.txt
python -m pytest analysis_engine/tests
python -m analysis_engine bai_a.py bai_b.py
python -m analysis_engine.evaluation
```

Lệnh thứ ba in chuỗi token, độ giống và các dòng trùng của hai tệp. Lệnh cuối đo Precision, Recall trên bộ bài mẫu.

## Tài liệu tham khảo

1. Schleimer, S., Wilkerson, D. S., & Aiken, A. (2003). Winnowing: Local algorithms for document fingerprinting. *SIGMOD 2003*, 76–85.
2. Prechelt, L., Malpohl, G., & Philippsen, M. (2002). Finding plagiarisms among a set of programs with JPlag. *Journal of Universal Computer Science*, 8(11), 1016–1038.
3. Tree-sitter: https://tree-sitter.github.io/tree-sitter/
4. Gemini API, đầu ra có cấu trúc: https://ai.google.dev/gemini-api/docs/structured-output
5. Ollama, đầu ra có cấu trúc: https://docs.ollama.com/capabilities/structured-outputs
6. Gemini API, xử lý lỗi: https://ai.google.dev/gemini-api/docs/troubleshooting
7. Gemini API, xác minh dự án: https://ai.google.dev/gemini-api/docs/verification
