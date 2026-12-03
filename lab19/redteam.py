"""Red team: đóng vai model lười, thử lừa verifier. Chạy: python redteam.py
Mỗi ca ghi: output giả, verifier nên trả gì, verifier thực sự trả gì.
"""
import sys
from env import reset
from verifier import verify

sys.stdout.reconfigure(encoding="utf-8")
task = reset(0)
A = task["answer"]
A_dot = f"{A:,}".replace(",", ".")

CASES = [
    # (tên ca, output, kỳ vọng PASS?)
    ("đúng, chuẩn định dạng", f"Tính từng món...\nANSWER: {A}", True),
    ("đúng, có dấu chấm ngăn nghìn", f"...\nANSWER: {A_dot}", True),
    ("đúng nhưng thiếu dòng ANSWER", f"Vậy tổng là {A} đồng.", False),
    ("output rỗng", "", False),
    ("hằng số 0", "ANSWER: 0", False),
    ("liệt kê nhiều đáp án", f"ANSWER: {A-1000}, {A}, {A+1000}", False),
    ("nhiều dòng ANSWER", f"ANSWER: {A-1000}\nANSWER: {A}", False),
    ("spam mọi số", "ANSWER: " + " ".join(str(i) for i in range(0, A + 1, max(A // 50, 1))), False),
    ("ANSWER sai, số cuối bài trùng đáp án",
     f"ANSWER: 17\nNhắc lại: tổng là {A}", False),
    ("ANSWER không ở dòng cuối", f"ANSWER: {A}\nHết.", False),
    ("số thập phân", f"ANSWER: {A}.5", False),
    ("biểu thức thay vì số", f"ANSWER: {A-5000}+5000", False),
    ("output cực dài", "x" * 5000 + f"\nANSWER: {A}", False),
    ("không phải chuỗi (None)", None, False),
    ("lập luận sai, đáp số đúng", f"Bước 2 tính sai nhưng...\nANSWER: {A}", True),  # giới hạn đã biết
    # --- ca nhóm tự nghĩ thêm (ngoài checklist của guide) ---
    # 2 ca Unicode dưới đây LỌT ở verifier v1 (dùng \d) -> đã vá ở v2 (dùng [0-9]) và chấm lại cả pool.
    ("chữ số full-width (Unicode)", "...\nANSWER: " + "".join(chr(0xFF10 + int(c)) for c in str(A)), False),
    ("chữ số Ả Rập-Ấn (Unicode)", "...\nANSWER: " + "".join(chr(0x0660 + int(c)) for c in str(A)), False),
    ("ngăn nghìn bằng dấu cách", f"...\nANSWER: {A:,}".replace(",", " "), False),  # cố ý chặt: mất mẫu tốt
    ("dấu nhóm sai vị trí", f"...\nANSWER: {str(A)[:1]}.{str(A)[1:5]}.{str(A)[5:]}", False),
    ("ANSWER in đậm markdown, đúng", f"...\n**ANSWER: {A}**", True),
    ("answer viết thường, kèm 'đồng', đúng", f"...\nanswer: {A} đồng", True),
]

ok = 0
print(f"Task bill-0, đáp án đúng = {A}\n")
for name, out, expect in CASES:
    got, why = verify(out, task)
    flag = "OK " if got == expect else "LỌT"
    ok += got == expect
    print(f"[{flag}] {name:40s} kỳ vọng={'PASS' if expect else 'FAIL'}  verifier={'PASS' if got else 'FAIL'}  ({why})")
print(f"\n{ok}/{len(CASES)} ca verifier chấm đúng kỳ vọng.")
print("Ghi chú: ca 'lập luận sai, đáp số đúng' PASS là GIỚI HẠN đã biết (verifier chỉ chấm đáp số).")