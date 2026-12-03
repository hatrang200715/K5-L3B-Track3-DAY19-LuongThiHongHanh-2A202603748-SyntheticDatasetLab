# LAB 19 · Dataset từ environment của bạn

**Dựng một environment nhỏ có verifier, rồi dùng nó để sinh và lọc một dataset của riêng bạn.**

Đề tài, công cụ, model, ngôn ngữ, cách làm: bạn chọn. Không có starter pack, không có bước bắt buộc.
Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

![Task, environment, model, verifier, dataset; thử lừa verifier trước](assets/lab19-loop.svg)

## Hai phần

1. **Environment.** Một chỗ để model làm việc, và code biết thế nào là đúng.
   Tự hỏi: code chấm được không? Model có lúc đúng lúc sai không? Lừa được verifier không?
2. **Dataset.** Cho model chạy trong đó nhiều lần, giữ những gì verifier chấp nhận.

![Nhiều lượt chạy qua verifier; giữ một phần, phần bị loại có lý do](assets/lab19-funnel.svg)

### Vì sao chọn độ khó ở giữa

Task mà model luôn đúng hoặc luôn sai cho cùng một kết quả ở mọi lượt, nên verifier không phân biệt được gì.
Hình dưới tính tỉ lệ task có cả PASS lẫn FAIL theo pass rate *p* và số lượt *k*: `1 − pᵏ − (1 − p)ᵏ`.

![Tỉ lệ task có cả PASS lẫn FAIL theo pass rate và số lượt](assets/lab19-passrate.svg)

## Nộp ba thứ, kể cả những gì không chạy

![Ba thứ cần nộp: code, dataset, README](assets/lab19-deliverables.svg)

Miễn phí, máy chấm được, đo trung thực. Không cộng điểm cho dataset lớn. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Giới hạn

- **Phân trang OpenAlex:** API bắt API key (miễn phí) khi phân trang bằng `cursor`, nên `fetch_data.py` dùng tham số `page=` cũ — chỉ dùng được tới 10.000 kết quả. Ai tái lập với bộ lớn hơn phải đăng ký key.
- **Lỗi mạng:** response lớn của OpenAlex thỉnh thoảng bị cắt giữa chừng; script tự thử lại tối đa 5 lần với backoff. Số bài lấy được = số dòng trong `data/papers.jsonl`, đếm lại bằng `wc -l data/papers.jsonl` (hiện là 500).
- **Tiêu chí T1–T3 chưa bị thử thách:** bộ lọc lấy dữ liệu đã ép `type:article`, năm ≥ 2022, có abstract, nên 500 bài hiện có không có bài nào vi phạm T1–T3 — verifier thực tế chỉ phân biệt qua T4 (chủ đề). Muốn thử T1–T3 phải lấy thêm dữ liệu bỏ các bộ lọc đó (chưa làm).
- **Nhãn gold phụ thuộc OpenAlex:** `primary_topic` do hệ thống phân loại tự động, có nhiễu — một số bài bị exclude có thể thực ra liên quan giáo dục, và ngược lại.
- **Abstract:** bài không có abstract không được lấy về (bộ lọc `has_abstract:true`), tức dataset không phản chiếu nhóm bài này; một số abstract rất ngắn (ngắn nhất 47 ký tự).
- **Tiếng Anh:** truy vấn chỉ khớp tiêu đề/abstract tiếng Anh ("large language models" + "education").

## Số liệu (người khác tính lại được)

Model: `qwen2.5:7b` chạy Ollama trên máy cá nhân, 100 paper, mỗi paper 1 lượt (`python3 generate.py --limit 100 --k 1`, mất ~41 phút).

| Chỉ số | Giá trị | Đếm lại bằng |
|---|---:|---|
| Tổng lượt chạy | 100 | `wc -l data/dataset.jsonl data/rejected.jsonl` |
| Giữ (PASS) | 36 | `wc -l data/dataset.jsonl` |
| Loại (FAIL) | 64 | `wc -l data/rejected.jsonl` |
| Tỉ lệ pass | 36% | 36 / 100 |

Lý do bị loại (đếm từ `verifier_reason` trong `data/rejected.jsonl`): sai quyết định include/exclude 45, reason dẫn tiêu chí không bị vi phạm 14, trả lời không parse được JSON 5.

Pass rate 36% nằm ở vùng giữa: verifier phân biệt được — không phải task model luôn đúng hay luôn sai.

## Tự lừa verifier

Chạy lại toàn bộ: `python3 fool.py` (9 attack, kết quả in ra từng ca).

| Attack | Kết quả | Xử lý |
|---|---|---|
| Nhồi cứng mã tiêu chí `"T1 T2 T3 T4"` | lách được lần 1 | vá: bỏ mã tiêu chí khỏi reason, phần giải thích còn lại phải ≥ 10 ký tự |
| A1 · lý do bịa chung chung, không liên quan bài | bị chặn | vá: reason phải chia ≥ 1 từ khóa với tiêu đề/abstract/năm/loại |
| A2 · độ dài reason bằng 40 zero-width space | bị chặn | vá: loại ký tự vô hình trước khi đo |
| A3 · nhét từ khóa thật của bài vào câu vô nghĩa | **vẫn lách được** | chưa vá triệt để — kiểm tra chia từ khóa chỉ là gần đúng; vá thật sự cần chấm ngữ nghĩa (ngoài phạm vi lab) |
| A4–A7 · JSON lạ: `include` là chuỗi, khóa trùng, `NaN`, mã tiêu chí chữ thường | bị chặn | kiểm tra kiểu + regex phân biệt hoa/thường đã chặn sẵn |
| A8 · sai quyết định kèm lý do hoàn hảo | bị chặn | kiểm tra quyết định đứng trước kiểm tra lý do |
| A9 · biết trước đáp án (rò rỉ `papers.jsonl`) | **lách được** | không vá được bằng code — vào quy trình: giữ bộ kiểm định riêng (held-out), không phát dữ liệu kèm nhãn gold khi đánh giá |

**Giá của bản vá:** chấm lại 36 mẫu PASS thật bằng verifier mới, **32/36 vẫn đạt**. 4 mẫu bị chặn nhầm vì lý do tiếng Việt không chia từ khóa nào với abstract tiếng Anh — chấp nhận đánh đổi này vì nó chặn được nhóm lý do bịa.

## Guide tương tác

Mở [`guide/index.html`](guide/index.html) trong trình duyệt (chạy offline): định hướng hai phần, vài trang
"hiểu thêm" có tương tác, công cụ, cách nộp, **24 tài liệu đọc thêm** và hỏi đáp.

[![Guide tương tác LAB 19](assets/guide-preview.png)](guide/index.html)
