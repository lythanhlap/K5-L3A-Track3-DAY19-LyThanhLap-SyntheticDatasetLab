"""Chạy cả pipeline bằng một lệnh: sinh -> chấm/lọc -> điền README.

  python run_all.py                 (mặc định 30 task x 4 lượt, gpt-4o-mini)
  python run_all.py --n-tasks 10 --k 2      (chạy thử nhỏ)

Cần đặt trước:  $env:OPENAI_API_KEY = "sk-..."
Sau khi xong: chạy `python audit.py --n 20` (chấm tay, phải tự gõ y/n) rồi `python report.py` để cập nhật README.
"""
import argparse, os, subprocess, sys

sys.stdout.reconfigure(encoding="utf-8")
ap = argparse.ArgumentParser()
ap.add_argument("--n-tasks", type=int, default=30)
ap.add_argument("--k", type=int, default=4)
ap.add_argument("--model", default="gpt-4o-mini")
args = ap.parse_args()

if not os.environ.get("OPENAI_API_KEY"):
    sys.exit('Chưa đặt key. Chạy trước:  $env:OPENAI_API_KEY = "sk-..."')

env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
# kết quả chấm tay cũ thuộc về dữ liệu cũ -> xoá để không lẫn vào README của lần chạy mới
if os.path.exists("data/audit.json"):
    os.remove("data/audit.json")
    print("Đã xoá data/audit.json cũ (thuộc lần chạy trước).")
steps = [
    ["generate.py", "--model", args.model, "--n-tasks", str(args.n_tasks), "--k", str(args.k), "--max-tokens", "2048"],
    ["filter.py"],
    ["report.py"],
]
for step in steps:
    print(f"\n===== python {' '.join(step)} =====", flush=True)
    rc = subprocess.run([sys.executable, *step], env=env).returncode
    if rc != 0:
        sys.exit(f"Dừng: bước {step[0]} lỗi (mã {rc}).")

print("\nXONG. Việc còn lại:")
print("  1) python audit.py --n 20      (đọc từng mẫu, gõ y/n)")
print("  2) python report.py            (điền kết quả chấm tay vào README)")
print("  3) mở README.md, điền tên nhóm + 'Ca tự nghĩ thêm' nếu có")
