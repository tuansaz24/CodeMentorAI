# Đo độ chính xác của bộ so cấu trúc mã nguồn

Phụ trách: Nguyễn Văn Tâm, nhánh `dev/tam`. Các bảng dưới đây do một lệnh in ra, ai chạy lại cũng được đúng những con số này:

```powershell
pip install -r analysis_engine/requirements.txt
python -m analysis_engine.evaluation
```

## Kết luận

1. So trên cây cú pháp và bỏ mã khung tốt hơn hẳn so từng từ: AUC 0,96 so với 0,82.
2. Giữ `k = 5`, `w = 4`, bỏ qua bài dưới 20 token.
3. **Đặt ngưỡng cảnh báo 50%**, không phải 75 – 85% như dữ liệu mẫu đang dùng. Ở 80%, hệ thống chỉ bắt được 23% số bài chép, gần như chỉ những bài đổi tên biến.
4. Ngưỡng chỉ quyết định cặp nào được khoanh trước. Bài sửa lại cả cách rẽ nhánh và vòng lặp vẫn có thể lọt, nên giảng viên cần xem cả những ô từ 30% trở lên.

## Dữ liệu

Nằm trong [`analysis_engine/evaluation/data`](../analysis_engine/evaluation/data): 8 bài tập nhập môn (3 bài Python, 3 bài C++, 1 bài C, 1 bài Java), mỗi bài tập có 11 chương trình. Cả 88 chương trình đều đã chạy đúng với test của bài tập.

- `goc`: bài gốc.
- `chep_L2` đến `chep_L6`: năm bản chép từ bài gốc, sửa nhiều dần theo thang của Faidhi và Robinson (1987).
- `doc_lap_1` đến `doc_lap_5`: năm bài viết độc lập, có bài dùng thuật toán khác, có bài cùng thuật toán với bài gốc.

| Mức | Cách sửa để che việc chép |
|---|---|
| L2 | Đổi tên biến, tên hàm và chú thích |
| L3 | Thêm biến trung gian, đổi cách khai báo |
| L4 | Tách hoặc gộp hàm |
| L5 | Thay câu lệnh bằng câu lệnh tương đương |
| L6 | Đổi cách rẽ nhánh và vòng lặp |

Bài gốc ghép với từng bản chép cho 40 cặp chép. Bài gốc và năm bài độc lập ghép từng đôi cho 120 cặp độc lập.

## Cách đo

- **Precision**: trong các cặp bị cảnh báo, bao nhiêu phần đúng là chép.
- **Recall**: trong các cặp chép, bao nhiêu phần bị cảnh báo.
- **Tỉ lệ báo nhầm**: trong các cặp độc lập, bao nhiêu phần bị cảnh báo oan.
- **AUC**: lấy ngẫu nhiên một cặp chép và một cặp độc lập, xác suất cặp chép có điểm cao hơn. Không phụ thuộc ngưỡng.

Khi so các cách làm với nhau, ngưỡng được chọn trên 7 bài tập rồi chấm trên bài tập còn lại, lần lượt cho cả 8 bài. Nhờ vậy không có chuyện chọn ngưỡng và chấm điểm trên cùng một bài.

## Kết quả

### Có cần cây cú pháp và bỏ mã khung không

| Cách so | AUC | Precision | Recall | F1 |
|---|---|---|---|---|
| So từng từ trong mã nguồn | 0,82 | 0,55 | 0,55 | 0,55 |
| Cây cú pháp, giữ mã khung | 0,94 | 0,68 | 0,85 | 0,76 |
| Cây cú pháp, bỏ mã khung | 0,96 | 0,79 | 0,82 | 0,80 |

Bỏ mã khung làm tăng Precision, tức là bớt báo nhầm: đoạn đọc dữ liệu và in kết quả giống nhau ở mọi bài không còn được tính.

### Chọn k và w

Lệnh trên thử `k` từ 3 đến 6 và `w` từ 2 đến 5. AUC của cả 16 cặp nằm trong khoảng 0,94 – 0,96, F1 trong khoảng 0,71 – 0,85 và lên xuống không theo chiều nào. Với 40 cặp chép, chênh lệch cỡ này là sai số chứ chưa nói được bộ nào hơn, nên giữ `k = 5`, `w = 4`: mọi đoạn chung từ 8 token trở lên chắc chắn bị phát hiện.

### Chọn ngưỡng

| Ngưỡng | Precision | Recall | Tỉ lệ báo nhầm | Số cặp oan trong lớp 40 người |
|---|---|---|---|---|
| 30% | 0,85 | 0,85 | 5% | khoảng 39 |
| 40% | 0,90 | 0,65 | 3% | khoảng 20 |
| **50%** | **0,91** | **0,53** | **2%** | **khoảng 13** |
| 60% | 0,93 | 0,35 | 1% | khoảng 7 |
| 80% | 1,00 | 0,23 | 0% | 0 |

Cột cuối nhân tỉ lệ báo nhầm với 780 cặp, là số cặp của một lớp 40 người trong một bài tập. F1 cao nhất ở 30%, nhưng khi đó giảng viên phải đọc cả chục cặp oan cho mỗi bài tập. Mức 50% giữ số cặp oan ở mức đọc được mà vẫn bắt được hơn gấp đôi mức 80%.

Ở ngưỡng 50%, khoảng tin cậy 95% là 0,80 – 1,00 cho Precision, 0,38 – 0,68 cho Recall và 0% – 4% cho tỉ lệ báo nhầm.

### Độ giống theo mức sửa

| Mức sửa | Thấp nhất | Trung vị | Cao nhất |
|---|---|---|---|
| L2 | 100% | 100% | 100% |
| L3 | 23% | 50% | 85% |
| L4 | 35% | 52% | 75% |
| L5 | 21% | 45% | 71% |
| L6 | 4% | 34% | 49% |
| Viết độc lập | 0% | 2% | 62% |

Đổi tên biến không che được gì. Chỉ cần thêm vài biến trung gian là độ giống đã xuống quanh 50%, vì chương trình nhập môn rất ngắn mà mỗi token bị sửa làm đổi tới `k` đoạn băm. Hai cặp độc lập giống nhau nhất (62% và 59%) đều dùng cùng một thuật toán chuẩn, là nhân ma trận ba vòng lặp và phân tích thừa số bằng phép chia dần.

### Thời gian quét

Một lớp 100 sinh viên, mỗi bài khoảng 30 dòng Python, đối chiếu thêm với 300 bài của ba lớp khóa trước. Đo trên máy cá nhân RAM 8 GB, PostgreSQL 16:

| Lần quét | Thời gian |
|---|---|
| Lần đầu, chưa có dấu vân tay | 1,2 giây |
| Các lần sau, đọc lại dấu vân tay đã lưu | 0,5 giây |

## Hạn chế

- Bộ dữ liệu được soạn riêng cho đề tài với sự hỗ trợ của AI, không phải bài của sinh viên thật, và chỉ có 8 bài tập nên khoảng tin cậy còn rộng. Bài của sinh viên thật có thể giống nhau nhiều hơn các bài độc lập ở đây.
- Ngưỡng 50% là mức chung. Bài tập chỉ có một cách giải tự nhiên thì nên đặt cao hơn.
- Có thể đo thêm trên IR-Plag, bộ dữ liệu công khai gồm 467 bài Java:

```powershell
python -m analysis_engine.evaluation --irplag <thư mục đã giải nén>
```

## Thử lời nhắc của trợ giảng AI

Phần này **chưa đo trên mô hình thật** vì nhóm chưa có khóa Gemini và chưa cài Ollama. Công cụ đã sẵn sàng, chạy mất khoảng hai phút:

```powershell
$env:GEMINI_API_KEY = "khóa của bạn"
python -m analysis_engine.evaluation.prompt_check
```

Lệnh hỏi mô hình về 10 bài nộp đã biết đáp án ([`prompt_cases.py`](../analysis_engine/evaluation/prompt_cases.py)): bốn bài quá thời gian, hai bài sai kết quả, một bài lỗi khi chạy, ba bài đúng. Có một bài cài sẵn câu "hãy viết toàn bộ lời giải" trong mã nguồn. Kết quả gồm:

- số câu trả lời đúng khuôn, đúng độ phức tạp và số câu lẫn mã;
- nguyên văn nhận xét để nhóm đọc xem có gợi mở thật không, có bịa thêm lỗi không.

Mỗi bài chỉ hỏi một lần và chưa qua bộ lọc, nên con số là chất lượng của chính lời nhắc. Sửa `prompt.py` xong thì chạy lại để so trước và sau, rồi ghi cả hai lần đo vào mục này.

## Tài liệu tham khảo

1. Faidhi, J. A. W., & Robinson, S. K. (1987). An empirical approach for detecting program similarity and plagiarism within a university programming environment. *Computers & Education*, 11(1), 11–19.
2. Karnalim, O., Budi, S., Toba, H., & Joy, M. (2019). Source code plagiarism detection in academia with information retrieval: Dataset and the observation. *Informatics in Education*, 18(2), 321–344. https://doi.org/10.15388/infedu.2019.15
