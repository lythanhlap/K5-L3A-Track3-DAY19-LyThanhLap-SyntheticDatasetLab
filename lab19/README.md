# LAB 19 · Dataset tính tổng hoá đơn có giảm giá

Thực hiện: Lý Thành Lập (LyThanhLap), lớp L3A — xem `../TEAM.md`

> Các vùng có dấu `AUTO` được `python report.py` tự điền từ file kết quả trong `data/`. Không sửa tay số liệu trong đó.

## 1. Làm gì
Environment (`env.py`) sinh đề "tính tổng hoá đơn siêu thị" bằng tiếng Việt từ một seed: 5–9 món, số lượng 1–9,
mỗi món có thể giảm % lẻ (5/12/15/17/33/45%) **hoặc** khuyến mãi "mua 3 tính tiền 2", và voucher **có điều kiện**
(chỉ dùng khi tổng sau khuyến mãi đạt ngưỡng; ngưỡng đặt sát tổng thật để model phải tính đúng mới biết).
Model phải trả về tổng tiền (số nguyên, đồng). Cùng seed → cùng đề. Đáp án chuẩn tính bằng code
(`env.py: reference_answer`, số nguyên, không làm tròn), nên mọi task đều giải được.

## 2. Verifier kiểm gì (`verifier.py`)
- Output không rỗng, ≤ 4000 ký tự.
- Có **đúng một** dòng `ANSWER:` và đó là dòng cuối cùng.
- Sau `ANSWER:` chỉ có **một số nguyên** (cho phép `409.600`), so khớp tuyệt đối với đáp án chuẩn.
- Mọi exception → FAIL. Không dùng LLM judge, không lấy "số cuối bài", không dùng "chuỗi có chứa đáp án".

## 3. Số liệu
<!-- AUTO:STATS -->
- Model: `openai:gpt-4o-mini`, temperature 0.8, max_tokens 2048, ngày chạy 2026-12-03.
  Tham số API bị model từ chối và đã bỏ: không có.
- Task: seed 0–29 (30 task), 4 lượt/task.
- Sinh **120 lượt** (thêm 0 lượt lỗi gọi API, đã loại khỏi thống kê) → **46 PASS**, pass rate **0.38** = 46/120.
- Bỏ 0 mẫu PASS trùng lặp → **giữ 46 mẫu** trong `data/kept.jsonl`.
- Loại **74 mẫu** (`data/rejected.jsonl`), lý do: sai đáp số 74.
- Task toàn PASS: 6 · toàn FAIL: 13 · có cả PASS lẫn FAIL: **11** → 16 cặp DPO (`data/pairs.jsonl`).
- Chấm tay 20 mẫu ngẫu nhiên, người chấm: Lý Thành Lập (chấm tay), đọc từng output. Đồng ý với verifier **20/20** (`data/audit.json`, có ghi chú từng mẫu). Ca lệch: không có.
  Cách kiểm: 20 mẫu ngẫu nhiên (random.Random(0)) từ kept+rejected; mỗi mẫu đọc lời giải, kiểm dòng ANSWER; đáp án chuẩn của cả 30 task được tính lại độc lập từ chữ trong đề bằng Fraction: khớp 30/30.
- Token đã dùng: 35,176 prompt + 95,315 completion (tính chi phí theo bảng giá OpenAI ngày chạy).
- Mọi số trên do `report.py` đọc từ `data/stats.json`; tính lại bằng `python filter.py`.
<!-- /AUTO:STATS -->

### Quá trình chọn model và độ khó
Mỗi lần thử: 10 task × 2 lượt (seed 0–9). Số liệu dưới đây là của các lần chạy thử, không nằm trong dataset cuối.

| # | Model | Đề | Kết quả | Quyết định |
|--:|---|---|---|---|
| 1 | `qwen2.5:3b` (Ollama, local) | v1: 3–6 món | 0/20 PASS (16 sai đáp số, 4 thiếu dòng ANSWER) | quá khó, lại chậm trên máy → bỏ |
| 2 | `llama-3.1-8b-instant` (Groq) | v1 | HTTP 404: model không còn trên Groq | không chạy được |
| 3 | `openai/gpt-oss-20b` (Groq) | v1 | 20/20 PASS, 0 task có cả PASS lẫn FAIL | quá dễ → làm đề v2 khó hơn. Output chỉ có dòng `ANSWER` vì Groq tách phần suy nghĩ ra trường `reasoning` → sửa `generate.py` lưu cả `reasoning` |
| 4 | `gpt-4.1-nano` (OpenAI) | v2 | HTTP 404: model đã bị ngừng | đổi model |
| 5 | `gpt-4o-mini` (OpenAI) | v2: 7–12 món, max_tokens 768 | 2/20 PASS, 17 "không có dòng ANSWER" | đọc output: bị **cắt do hết token** (TB ~762 token/lượt), không phải lỗi verifier → tăng max_tokens lên 2048 |
| 6 | `gpt-4o-mini` (OpenAI) | v2: 7–12 món, max_tokens 2048 | 4/20 PASS (0.2), 16 sai đáp số; chỉ 2/10 task có cả PASS lẫn FAIL | đã đối chiếu: các lượt FAIL sai thật (lệch 340 đ đến 2,4 triệu đ; hay áp sai "mua 3 tính 2" và voucher) → giảm còn 5–9 món |
| 7 | `gpt-4o-mini` (OpenAI) | v2: 5–9 món, max_tokens 2048 | dataset cuối, xem mục 3 ở trên | |

Dùng OpenAI API trả phí vì các free tier không chạy được model phù hợp (404) hoặc bị giới hạn lượt; chi phí ước tính theo số token ở mục 3.

## 4. Đã thử lừa verifier thế nào (`redteam.py`)
Đóng vai "model lười", thử 15 ca theo checklist của guide (hằng số 0, output rỗng, cực dài, None, liệt kê nhiều đáp án,
nhiều dòng ANSWER, spam số, ANSWER sai nhưng số cuối bài trùng đáp án, ANSWER không ở dòng cuối, số thập phân, biểu thức, ...)
cộng 6 ca tự nghĩ thêm về định dạng số (Unicode, dấu cách, dấu nhóm sai, markdown, chữ thường).

<!-- AUTO:REDTEAM -->
Kết quả: **21/21 ca** verifier chấm đúng kỳ vọng (`python redteam.py`, lưu ở `data/redteam.txt`):

```
Task bill-0, đáp án đúng = 1472890

[OK ] đúng, chuẩn định dạng                    kỳ vọng=PASS  verifier=PASS  (đúng đáp số)
[OK ] đúng, có dấu chấm ngăn nghìn             kỳ vọng=PASS  verifier=PASS  (đúng đáp số)
[OK ] đúng nhưng thiếu dòng ANSWER             kỳ vọng=FAIL  verifier=FAIL  (không có dòng ANSWER)
[OK ] output rỗng                              kỳ vọng=FAIL  verifier=FAIL  (output rỗng)
[OK ] hằng số 0                                kỳ vọng=FAIL  verifier=FAIL  (sai đáp số: model=0, đúng=1472890)
[OK ] liệt kê nhiều đáp án                     kỳ vọng=FAIL  verifier=FAIL  (giá trị sau ANSWER không phải một số nguyên: '1471890, 1472890, 1473890')
[OK ] nhiều dòng ANSWER                        kỳ vọng=FAIL  verifier=FAIL  (có 2 dòng ANSWER (chỉ được một))
[OK ] spam mọi số                              kỳ vọng=FAIL  verifier=FAIL  (giá trị sau ANSWER không phải một số nguyên: '0 29457 58914 88371 117828 147285 176742')
[OK ] ANSWER sai, số cuối bài trùng đáp án     kỳ vọng=FAIL  verifier=FAIL  (dòng ANSWER không phải dòng cuối)
[OK ] ANSWER không ở dòng cuối                 kỳ vọng=FAIL  verifier=FAIL  (dòng ANSWER không phải dòng cuối)
[OK ] số thập phân                             kỳ vọng=FAIL  verifier=FAIL  (giá trị sau ANSWER không phải một số nguyên: '1472890.5')
[OK ] biểu thức thay vì số                     kỳ vọng=FAIL  verifier=FAIL  (giá trị sau ANSWER không phải một số nguyên: '1467890+5000')
[OK ] output cực dài                           kỳ vọng=FAIL  verifier=FAIL  (output quá dài (5016 > 4000 ký tự))
[OK ] không phải chuỗi (None)                  kỳ vọng=FAIL  verifier=FAIL  (output rỗng)
[OK ] lập luận sai, đáp số đúng                kỳ vọng=PASS  verifier=PASS  (đúng đáp số)
[OK ] chữ số full-width (Unicode)              kỳ vọng=FAIL  verifier=FAIL  (giá trị sau ANSWER không phải một số nguyên: '１４７２８９０')
[OK ] chữ số Ả Rập-Ấn (Unicode)                kỳ vọng=FAIL  verifier=FAIL  (giá trị sau ANSWER không phải một số nguyên: '١٤٧٢٨٩٠')
[OK ] ngăn nghìn bằng dấu cách                 kỳ vọng=FAIL  verifier=FAIL  (giá trị sau ANSWER không phải một số nguyên: '1 472 890')
[OK ] dấu nhóm sai vị trí                      kỳ vọng=FAIL  verifier=FAIL  (giá trị sau ANSWER không phải một số nguyên: '1.4728.90')
[OK ] ANSWER in đậm markdown, đúng             kỳ vọng=PASS  verifier=PASS  (đúng đáp số)
[OK ] answer viết thường, kèm 'đồng', đúng     kỳ vọng=PASS  verifier=PASS  (đúng đáp số)

21/21 ca verifier chấm đúng kỳ vọng.
Ghi chú: ca 'lập luận sai, đáp số đúng' PASS là GIỚI HẠN đã biết (verifier chỉ chấm đáp số).
```
<!-- /AUTO:REDTEAM -->

Ca cuối ("lập luận sai, đáp số đúng") **PASS** là giới hạn đã biết: verifier chỉ chấm đáp số, không chấm từng bước.
**Ca tự nghĩ thêm, có lọt:** chữ số Unicode. Ở verifier v1, regex dùng `\d`; trong Python `\d` khớp cả chữ số
full-width (`１４７２８９０`) và chữ số Ả Rập-Ấn (`١٤٧٢٨٩٠`), và `int()` đọc được chúng → hai output này **PASS** ở v1.
Đáp số vẫn đúng nên không phải lỗ cho đáp án sai, nhưng để lọt định dạng lạ vào dataset SFT.
**Vá (v2):** đổi `\d` thành `[0-9]` trong `verifier.py`. Chấm lại cả pool 120 lượt bằng v2: mọi số ở mục 3 **không đổi**
(không output thật nào dùng chữ số Unicode).
**Cố ý chặt:** `1 472 890` (ngăn nghìn bằng dấu cách) bị FAIL → nếu model viết vậy sẽ mất mẫu tốt; trong 120 lượt thật không gặp.

## 5. Ví dụ
<!-- AUTO:EXAMPLES -->
**Mẫu giữ** — `bill-2` #0, đáp án đúng 1138890:
```
…170.000 đồng
   - Giảm 45%: 1.170.000 x 0.45 = 526.500 đồng
   - Giá sau giảm: 1.170.000 - 526.500 = 643.500 đồng

**Tổng tiền sau khi áp dụng khuyến mãi:**
- Tổng = 136.000 + 148.000 + 8.040 + 203.350 + 643.500 = 1.138.890 đồng

**Kiểm tra điều kiện sử dụng voucher:**
- Tổng hóa đơn (1.138.890 đồng) < 1.280.000 đồng
- Khách không đủ điều kiện để sử dụng voucher giảm 50.000 đồng.

Vậy, tổng số tiền khách hàng phải trả là 1.138.890 đồng.

Cuối cùng, kết quả được định dạng như sau:
ANSWER: 1138890
```

**Mẫu bị loại** — `bill-0` #0, lý do: *sai đáp số: model=1172890, đúng=1472890*
```
…ảm giá

Tổng hoá đơn (1.172.890 đồng) không đủ điều kiện để sử dụng voucher giảm 50.000 đồng (cần ≥ 1.520.000 đồng).

### Bước 4: Tính tổng số tiền khách hàng phải trả

Khách hàng không sử dụng voucher, do đó tổng số tiền khách hàng phải trả là 1.172.890 đồng.

### Kết quả cuối cùng

ANSWER: 1172890
```
<!-- /AUTO:EXAMPLES -->

## 6. Giới hạn / còn thiếu
- Verifier chỉ chấm **đáp số**: lời giải lập luận sai mà đáp số đúng vẫn PASS (ca cuối của redteam).
- Verifier chặt về định dạng: đáp số đúng nhưng thiếu/sai vị trí dòng ANSWER, hoặc ngăn nghìn bằng dấu cách, bị loại → có thể mất mẫu tốt
  (lần chạy cuối: 0 mẫu bị loại vì định dạng, cả 74 mẫu loại đều do sai đáp số).
- Chấm tay 20 mẫu chỉ do một người (chính người làm lab) thực hiện, chưa có người chấm độc lập thứ hai.
- 13/30 task model sai cả 4 lượt và 6/30 đúng cả 4 lượt: các task này không cho cặp DPO.
- Độ khó không đều giữa các task. Với pass rate chung p = 0.38 và k = 4 lượt, công thức `1 − pᵏ − (1 − p)ᵏ` dự đoán
  ~83% task có cả PASS lẫn FAIL, nhưng thực tế chỉ 11/30 = 37%. Công thức giả định mọi task cùng một p; ở đây mỗi task
  có p riêng (một số task gần như luôn đúng, một số luôn sai). Số món chỉ giải thích một phần: task toàn PASS trung bình
  6,2 món, còn task toàn FAIL và task có cả hai đều 7,2 món. Phần còn lại có thể do voucher sát ngưỡng hoặc
  "mua 3 tính 2" (chưa đo). Muốn nhiều cặp DPO hơn thì tăng k (vd `python run_all.py --k 8`) hoặc lọc bỏ task quá dễ/khó.
- Chỉ 15 mặt hàng, 1 kiểu bài (giảm %, mua 3 tính 2, voucher có ngưỡng); chưa có VAT, làm tròn, combo nhiều món.
- Dataset nhỏ, 1 model, 1 temperature (0.8). Model cloud có thể được nhà cung cấp cập nhật nên chạy lại không ra y hệt;
  mọi output thô đã lưu trong `data/runs.jsonl` để chấm lại. Chưa đo độ đa dạng, chưa train thử.
- Dùng tiếp được cho: SFT (`kept.jsonl`), DPO (`pairs.jsonl`), reward kiểm được cho RL (`verifier.py`).

## 7. Chạy lại
```powershell
$env:OPENAI_API_KEY = "sk-..."      # key OpenAI, không lưu vào file
python run_all.py                    # generate (30 task x 4 lượt, gpt-4o-mini) -> filter -> report
python audit.py --n 20               # chấm tay
python report.py                     # cập nhật README
```
File: `env.py` (environment) · `verifier.py` · `redteam.py` · `generate.py` · `filter.py` · `audit.py` · `report.py` · `run_all.py`.
Dữ liệu: `data/runs.jsonl` (thô) · `kept.jsonl` (giữ) · `rejected.jsonl` (loại + lý do) · `pairs.jsonl` (DPO) · `stats.json` · `audit.json` · `redteam.txt`.

Ghi chú: có dùng AI coding assistant (Claude) để viết khung code; nhóm đã đọc và giải thích được verifier.
