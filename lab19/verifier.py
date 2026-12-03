"""Verifier: đọc output của model, trả (PASS/FAIL, lý do). Chỉ dùng code, không dùng LLM judge.

Luật:
  1. Output không rỗng, không quá MAX_LEN ký tự.
  2. Có ĐÚNG MỘT dòng bắt đầu bằng 'ANSWER:' và đó phải là dòng (không rỗng) CUỐI CÙNG.
  3. Sau 'ANSWER:' chỉ có một số nguyên (cho phép dấu chấm/phẩy ngăn nghìn đúng nhóm 3 chữ số).
  4. Số đó bằng đáp án chuẩn.
Không lấy "số cuối cùng trong bài", không dùng "chuỗi có chứa đáp án".
"""
import re

MAX_LEN = 4000
# v2: dùng [0-9] thay cho \d. Ở v1, \d của Python khớp cả chữ số Unicode (full-width "１２３", Ả Rập-Ấn "١٢٣")
# và int() đọc được chúng -> các output đó lọt qua (phát hiện khi red team, xem redteam.py).
NUM_RE = re.compile(r"^-?[0-9]{1,3}([.,][0-9]{3})*$|^-?[0-9]+$")


def parse_answer(output: str):
    """Trả (số hoặc None, lý do)."""
    if not isinstance(output, str) or not output.strip():
        return None, "output rỗng"
    if len(output) > MAX_LEN:
        return None, f"output quá dài ({len(output)} > {MAX_LEN} ký tự)"
    lines = [l.strip() for l in output.strip().splitlines() if l.strip()]
    ans_lines = [l for l in lines if l.upper().lstrip("*# ").startswith("ANSWER")]
    if len(ans_lines) == 0:
        return None, "không có dòng ANSWER"
    if len(ans_lines) > 1:
        return None, f"có {len(ans_lines)} dòng ANSWER (chỉ được một)"
    if lines[-1] != ans_lines[0]:
        return None, "dòng ANSWER không phải dòng cuối"
    m = re.match(r"^[*#\s]*ANSWER\s*:\s*(.*?)\s*[*]*$", ans_lines[0], flags=re.I)
    if not m:
        return None, "dòng ANSWER sai định dạng"
    raw = m.group(1).strip().rstrip(".")
    raw = re.sub(r"\s*(đồng|đ|vnd|VND)$", "", raw).strip()   # nới nhẹ: bỏ đơn vị
    if not NUM_RE.match(raw):
        return None, f"giá trị sau ANSWER không phải một số nguyên: {raw[:40]!r}"
    return int(re.sub(r"[.,]", "", raw)), "ok"


def verify(output: str, task: dict):
    """Trả (True/False, lý do). Mọi exception đều tính là FAIL."""
    try:
        value, why = parse_answer(output)
        if value is None:
            return False, why
        if value != task["answer"]:
            return False, f"sai đáp số: model={value}, đúng={task['answer']}"
        return True, "đúng đáp số"
    except Exception as e:  # không bao giờ để lỗi biến thành PASS
        return False, f"verifier exception: {e!r}"