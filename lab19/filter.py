"""Chấm + lọc: đọc data/runs.jsonl, chấm bằng verifier, dedupe, ghi:
  data/kept.jsonl       mẫu PASS (sau dedupe)  -> dataset SFT
  data/rejected.jsonl   mẫu FAIL kèm lý do
  data/pairs.jsonl      cặp (chosen=PASS, rejected=FAIL) cùng task -> dùng cho DPO
  data/stats.json       mọi con số để ghi vào README
Chạy: python filter.py
"""
import json, re, sys
from collections import Counter, defaultdict
from env import reset
from verifier import verify

RUNS = "data/runs.jsonl"


def norm(s):
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    runs = [json.loads(l) for l in open(RUNS, encoding="utf-8") if l.strip()]
    tasks = {}
    kept, rejected, seen = [], [], set()
    n_pass = n_dup = 0
    reasons = Counter()
    per_task = defaultdict(lambda: [0, 0])  # [pass, fail]

    errors = [r for r in runs if r.get("error")]       # lỗi API/mạng: không phải lỗi của model
    runs = [r for r in runs if not r.get("error")]     # -> loại khỏi mọi thống kê, đếm riêng
    for r in runs:
        if r["seed"] not in tasks:
            tasks[r["seed"]] = reset(r["seed"])
        task = tasks[r["seed"]]
        ok, why = verify(r["output"], task)
        r["verdict"], r["reason"], r["answer"] = ("PASS" if ok else "FAIL"), why, task["answer"]
        per_task[r["task_id"]][0 if ok else 1] += 1
        if ok:
            n_pass += 1
            # trùng = cùng task, cùng đáp án VÀ cùng lời giải (reasoning khác nhau thì giữ cả hai)
            key = (r["task_id"], norm(r["output"]), norm(r.get("reasoning")))
            if key in seen:
                n_dup += 1
                continue
            seen.add(key)
            kept.append(r)
        else:
            reasons[re.sub(r":.*", "", why)] += 1
            rejected.append(r)

    # Cặp DPO: task có cả PASS lẫn FAIL
    by_task = defaultdict(lambda: {"PASS": [], "FAIL": []})
    for r in kept + rejected:
        by_task[r["task_id"]][r["verdict"]].append(r)
    pairs = []
    for tid, d in by_task.items():
        for c, rj in zip(d["PASS"], d["FAIL"]):
            pairs.append({"task_id": tid, "prompt": c["prompt"], "chosen": c["output"],
                          "rejected": rj["output"], "rejected_reason": rj["reason"]})

    def dump(path, rows):
        with open(path, "w", encoding="utf-8") as f:
            for x in rows:
                f.write(json.dumps(x, ensure_ascii=False) + "\n")

    dump("data/kept.jsonl", kept)
    dump("data/rejected.jsonl", rejected)
    dump("data/pairs.jsonl", pairs)

    n_tasks = len(per_task)
    all_pass = sum(1 for p, f in per_task.values() if f == 0)
    all_fail = sum(1 for p, f in per_task.values() if p == 0)
    mixed = n_tasks - all_pass - all_fail
    stats = {
        "model": sorted({r["model"] for r in runs}),
        "temperature": sorted({str(r["temperature"]) for r in runs}),
        "api_params_dropped": sorted({p for r in runs for p in r.get("api_params_dropped", [])}),
        "tokens_prompt": sum((r.get("usage") or {}).get("prompt_tokens", 0) for r in runs),
        "tokens_completion": sum((r.get("usage") or {}).get("completion_tokens", 0) for r in runs),
        "n_tasks": n_tasks,
        "n_runs": len(runs),
        "n_api_errors_excluded": len(errors),
        "n_pass": n_pass,
        "pass_rate": round(n_pass / len(runs), 4) if runs else 0,
        "n_pass_duplicates_removed": n_dup,
        "n_kept": len(kept),
        "n_rejected": len(rejected),
        "reject_reasons": dict(reasons.most_common()),
        "tasks_all_pass": all_pass,
        "tasks_all_fail": all_fail,
        "tasks_mixed": mixed,
        "n_dpo_pairs": len(pairs),
    }
    json.dump(stats, open("data/stats.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
