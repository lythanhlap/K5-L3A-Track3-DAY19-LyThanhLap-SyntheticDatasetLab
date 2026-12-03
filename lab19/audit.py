"""Chấm tay ngẫu nhiên để đo verifier: in N mẫu, bạn tự đọc và gõ y (đồng ý) / n (không đồng ý).
Chạy: python audit.py --n 20
Kết quả ghi vào data/audit.json để đưa số vào README (vd "đồng ý 19/20").
"""
import argparse, json, random, sys

sys.stdout.reconfigure(encoding="utf-8")
ap = argparse.ArgumentParser()
ap.add_argument("--n", type=int, default=20)
args = ap.parse_args()

rows = [json.loads(l) for f in ("data/kept.jsonl", "data/rejected.jsonl")
        for l in open(f, encoding="utf-8") if l.strip()]
random.Random(0).shuffle(rows)
agree, log = 0, []
for i, r in enumerate(rows[: args.n], 1):
    print("=" * 70)
    print(f"[{i}/{args.n}] {r['task_id']}  đáp án đúng = {r['answer']}")
    print("-" * 70)
    if r.get("reasoning"):
        print("[lời giải / reasoning, 800 ký tự cuối]\n" + r["reasoning"][-800:])
        print("[câu trả lời]")
    print(r["output"][-1200:])
    print("-" * 70)
    print(f"Verifier: {r['verdict']}  ({r['reason']})")
    a = input("Bạn đồng ý với verifier? [y/n]: ").strip().lower()
    note = "" if a == "y" else input("  Vì sao không đồng ý? ")
    agree += a == "y"
    log.append({"task_id": r["task_id"], "sample": r["sample"], "verdict": r["verdict"],
                "agree": a == "y", "note": note})
json.dump({"n": len(log), "agree": agree, "items": log},
          open("data/audit.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(f"\nĐồng ý với verifier {agree}/{len(log)}. Đã lưu data/audit.json")
