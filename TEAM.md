# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm: `LuongThiHongHanh`
- Lớp: `L3B`
- Nơi nộp: https://github.com/hatrang200715/K5-L3A-Track3-DAY19-LuongThiHongHanh-2A202603748-SyntheticDatasetLab
- Task nhóm chọn: Sàng lọc include/exclude cho tổng quan hệ thống "LLM hỗ trợ dạy học" — model đọc tiêu đề + abstract từ OpenAlex, quyết định nhận/bài loại; verifier chấm đúng/sai bằng code

## Thành viên

Họ tên đầy đủ và MSSV của mọi thành viên. Nhóm một người chỉ điền dòng 1; nhóm hai người để trống dòng 3.

Vai do nhóm tự chia theo hai phần của lab:

- **Environment:** task, `reset` / action / `step`, chỗ model làm việc.
- **Verifier:** code trả PASS hoặc FAIL kèm lý do, và một ca đã thử lừa verifier (kết quả, và cách vá nếu lách được).
- **Dataset và README:** số lượt sinh, số giữ, vài mẫu bị loại kèm lý do, giới hạn còn thiếu.

| STT | Họ và tên | MSSV | Vai |
| --: | --------- | ---- | --- |
|   1 | Lương Thị Hồng Hạnh | 2A202603748 | Cả hai phần: environment + verifier (`env.py`, `fool.py`) và dataset + README (`fetch_data.py`, `generate.py`) |
|   2 |           |      |     |
|   3 |           |      |     |

## Cá nhân

## LuongThiHongHanh-2A202603748

### Phần việc phụ trách

Một người đảm nhiệm cả hai phần:

- Phần 1 (environment, verifier): `env.py` — `reset(paper)` trả prompt (tiêu đề, abstract, năm, loại + 4 tiêu chí T1–T4, không lộ `primary_topic`); `step(paper, answer)` chấm PASS/FAIL.
- Phần 2 (sinh, chấm, lọc): `fetch_data.py` lấy 500 bài từ OpenAlex; `generate.py` chạy model `qwen2.5:7b` (Ollama) và lọc bằng verifier; `fool.py` thử lừa verifier.

### Đóng góp cụ thể

- **Task:** sàng lọc include/exclude cho câu hỏi tổng quan "LLM hỗ trợ dạy học hiệu quả ra sao?". Độ khó ở giữa: pass rate 36%.
- **Verifier kiểm 4 điều kiện:** T1 có abstract, T2 năm ≥ 2022, T3 loại article, T4 chủ đề chính liên quan giáo dục (nhãn gold suy ra từ metadata `primary_topic` của OpenAlex — model không được thấy trường này). Câu trả lời phải là JSON đúng dạng `{include, reason}`, reason phải nêu đúng mã tiêu chí và có từ khóa trùng với những gì model được thấy.
- **Ca đã thử lừa verifier** (`fool.py`, 9 attack, chạy lại được):
  - Lách được lần 1 rồi vá: nhồi cứng `"T1 T2 T3 T4"` → vá bằng cách loại mã tiêu chí khỏi reason, phần giải thích còn lại phải ≥ 10 ký tự; lý do bịa chung chung → vá bằng kiểm tra reason phải chia ≥ 1 từ khóa với tiêu đề/abstract/năm/loại; độ dài reason bằng 40 zero-width space → vá bằng cách loại ký tự vô hình.
  - Còn 2 lỗ hổng đã ghi rõ trong README, không che: nhét từ khóa thật của bài vào câu vô nghĩa vẫn qua (vá triệt để cần chấm ngữ nghĩa); ai giữ `papers.jsonl` đều tính được nhãn gold (vá bằng quy trình: bộ kiểm định held-out).
  - **Giá của bản vá, đo thật:** chấm lại 36 mẫu PASS bằng verifier mới, 32/36 vẫn đạt; 4 mẫu bị chặn nhầm vì lý do tiếng Việt không chia từ nào với abstract tiếng Anh.
- **Dataset:** 100 lượt sinh (100 paper × 1 lượt, ~41 phút), giữ 36 (PASS), loại 64 (FAIL) kèm lý do trong `data/rejected.jsonl`. Lý do loại: sai quyết định 45, reason dẫn tiêu chí không bị vi phạm 14, JSON không parse được 5. Số liệu ai cũng tính lại được bằng `wc -l data/dataset.jsonl data/rejected.jsonl`.

### Bằng chứng

- File: `env.py` (environment + verifier, self-test 6/6 ca gồm ca zero-width), `fetch_data.py`, `generate.py`, `fool.py`, `data/papers.jsonl` (500 bài), `data/dataset.jsonl` (36 PASS), `data/rejected.jsonl` (64 FAIL kèm lý do), README (mục Giới hạn, Số liệu, Tự lừa verifier).
- Lệnh tính lại:
  - `python3 env.py` — self-test verifier
  - `python3 fool.py` — chạy lại 9 attack lừa verifier + đo giá bản vá
  - `wc -l data/dataset.jsonl data/rejected.jsonl` — số giữ / số loại
  - `python3 fetch_data.py --max 500` — tái lập bộ dữ liệu gốc từ OpenAlex
- Mã commit: *(điền sau khi commit và push)*
- Phần chưa chạy: không có — cả 4 file đều đã chạy thật và số liệu đã ghi trong README. Giới hạn còn lại là về thiết kế (T1–T3 chưa bị thử thách vì bộ lọc dữ liệu đã ép sẵn, nhãn gold phụ thuộc phân loại tự động của OpenAlex) — liệt kê ở README mục Giới hạn.
