# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm (`TenNhom`, không dấu, không khoảng trắng): LyThanhLap
- Lớp: L3A
- Nơi nộp (repo, notebook hoặc thư mục; hình thức tự do, miễn người khác mở ra và hiểu được): https://github.com/lythanhlap/K5-L3A-Track3-DAY19-LyThanhLap-SyntheticDatasetLab, thư mục `lab19/`
- Task nhóm chọn: tính tổng hoá đơn siêu thị có giảm giá (tiếng Việt, đáp án số nguyên, verifier so đáp số)

## Thành viên

Họ tên đầy đủ và MSSV của mọi thành viên. Nhóm một người chỉ điền dòng 1; nhóm hai người để trống dòng 3.

Vai do nhóm tự chia theo hai phần của lab:

- **Environment:** task, `reset` / action / `step`, chỗ model làm việc.
- **Verifier:** code trả PASS hoặc FAIL kèm lý do, và một ca đã thử lừa verifier (kết quả, và cách vá nếu lách được).
- **Dataset và README:** số lượt sinh, số giữ, vài mẫu bị loại kèm lý do, giới hạn còn thiếu.

| STT | Họ và tên    | MSSV        | Vai                                      |
| --: | ------------ | ----------- | ---------------------------------------- |
|   1 | Lý Thành Lập | 2A202603414 | Environment, Verifier, Dataset và README |
|   2 |              |             |                                          |
|   3 |              |             |                                          |

## Cá nhân

Mỗi thành viên tự viết một mục bên dưới (chép mẫu, đổi tiêu đề thành họ tên không dấu và MSSV, ví dụ `## NguyenVanAn-20241234`).

## LyThanhLap-2A202603414

### Phần việc phụ trách

Cả hai phần (làm một người): environment + verifier (`lab19/env.py`, `lab19/verifier.py`, `lab19/redteam.py`) và sinh, chấm, lọc
(`lab19/generate.py`, `lab19/filter.py`, `lab19/audit.py`, `lab19/report.py`, `lab19/run_all.py`), README `lab19/README.md`.

### Đóng góp cụ thể

- Task: tính tổng hoá đơn tiếng Việt, 5–9 món, giảm % lẻ hoặc "mua 3 tính tiền 2", voucher có ngưỡng. Đáp án chuẩn tính bằng code.
- Verifier: đúng một dòng `ANSWER:` ở cuối, chỉ một số nguyên, khớp tuyệt đối đáp án chuẩn; exception → FAIL.
- Thử lừa: 21 ca (15 theo checklist + 6 tự nghĩ). Ca chữ số Unicode lọt ở v1 (`\d` khớp chữ số full-width/Ả Rập-Ấn) → vá v2 bằng `[0-9]`, chấm lại cả pool: số liệu không đổi.
- Dataset: gpt-4o-mini, 30 task × 4 lượt = 120 lượt → 46 PASS (0.38), giữ 46, loại 74 (đều sai đáp số), 11 task có cả PASS lẫn FAIL → 16 cặp DPO.
- Đã thử 6 cấu hình model/độ khó trước khi chạy thật (bảng trong `lab19/README.md`).
- Có dùng AI coding assistant (Claude) để viết khung code. Tự chấm tay 20 mẫu audit (`lab19/data/audit.json`): đồng ý với verifier 20/20.

### Bằng chứng

- Chạy lại: `cd lab19` → `$env:OPENAI_API_KEY = "sk-..."` → `python run_all.py` (sinh → lọc → điền README).
- Tính lại số từ dữ liệu có sẵn, không cần key: `python filter.py` (in `data/stats.json`), `python redteam.py`.
