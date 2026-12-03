"""Tự điền số liệu vào README.md từ các file kết quả (không gõ tay số -> không sai, không bịa).

Đọc: data/runs.jsonl, data/stats.json, data/kept.jsonl, data/rejected.jsonl, data/audit.json (nếu có),
     và chạy redteam.py để lấy kết quả thử lừa verifier (lưu vào data/redteam.txt).
Ghi: thay nội dung giữa các cặp dấu <!-- AUTO:XXX --> ... <!-- /AUTO:XXX --> trong README.md.
Chạy: python report.py   (chạy lại bao nhiêu lần cũng được)
"""
import json, os, re, subprocess, sys

sys.stdout.reconfigure(encoding="utf-8")


def load_jsonl(path):
    if not os.path.exists(path):
        return []
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def short(s, n):
    s = (s or "").strip()
    return s if len(s) <= n else "…" + s[-n:]


def block(text, name, body):
    pat = re.compile(rf"(<!-- AUTO:{name} -->\n).*?(\n<!-- /AUTO:{name} -->)", re.S)
    if not pat.search(text):
        sys.exit(f"README.md thiếu cặp dấu <!-- AUTO:{name} --> ... <!-- /AUTO:{name} -->")
    return pat.sub(lambda m: m.group(1) + body.rstrip() + m.group(2), text)


def main():
    if not os.path.exists("data/stats.json"):
        sys.exit("Chưa có data/stats.json -> chạy generate.py rồi filter.py trước.")
    st = json.load(open("data/stats.json", encoding="utf-8"))
    runs = [r for r in load_jsonl("data/runs.jsonl") if not r.get("error")]
    kept, rej = load_jsonl("data/kept.jsonl"), load_jsonl("data/rejected.jsonl")
    if any(r.get("model") == "MOCK" for r in runs):
        sys.exit("data/runs.jsonl đang chứa dữ liệu MOCK (model giả) -> KHÔNG dùng để nộp. Chạy generate.py với model thật.")

    seeds = sorted({r["seed"] for r in runs})
    ks = sorted({r["sample"] for r in runs})
    dates = sorted({r.get("date", "?") for r in runs})
    n = st["n_runs"]
    reasons = ", ".join(f"{k} {v}" for k, v in st["reject_reasons"].items()) or "không có"

    # --- audit (chấm tay)
    if os.path.exists("data/audit.json"):
        au = json.load(open("data/audit.json", encoding="utf-8"))
        bad = [f"{x['task_id']}#{x['sample']} ({x['verdict']}: {x['note'] or 'không ghi lý do'})"
               for x in au["items"] if not x["agree"]]
        who = au.get("auditor", "nhóm (python audit.py)")
        audit_line = (f"- Chấm tay {au['n']} mẫu ngẫu nhiên, người chấm: {who}. Đồng ý với verifier "
                      f"**{au['agree']}/{au['n']}** (`data/audit.json`, có ghi chú từng mẫu). "
                      f"Ca lệch: {'; '.join(bad) if bad else 'không có'}."
                      + (f"\n  Cách kiểm: {au['method']}." if au.get("method") else ""))
    else:
        audit_line = "- Chấm tay: **chưa làm** (chạy `python audit.py --n 20` rồi `python report.py` lại)."

    stats_md = f"""- Model: `{', '.join(st['model'])}`, temperature {', '.join(st['temperature'])}, max_tokens 2048, ngày chạy {', '.join(dates)}.
  Tham số API bị model từ chối và đã bỏ: {', '.join(st.get('api_params_dropped', [])) or 'không có'}.
- Task: seed {seeds[0]}–{seeds[-1]} ({st['n_tasks']} task), {len(ks)} lượt/task.
- Sinh **{n} lượt** (thêm {st['n_api_errors_excluded']} lượt lỗi gọi API, đã loại khỏi thống kê) → **{st['n_pass']} PASS**, pass rate **{st['pass_rate']:.2f}** = {st['n_pass']}/{n}.
- Bỏ {st['n_pass_duplicates_removed']} mẫu PASS trùng lặp → **giữ {st['n_kept']} mẫu** trong `data/kept.jsonl`.
- Loại **{st['n_rejected']} mẫu** (`data/rejected.jsonl`), lý do: {reasons}.
- Task toàn PASS: {st['tasks_all_pass']} · toàn FAIL: {st['tasks_all_fail']} · có cả PASS lẫn FAIL: **{st['tasks_mixed']}** → {st['n_dpo_pairs']} cặp DPO (`data/pairs.jsonl`).
{audit_line}
- Token đã dùng: {st.get('tokens_prompt', 0):,} prompt + {st.get('tokens_completion', 0):,} completion (tính chi phí theo bảng giá OpenAI ngày chạy).
- Mọi số trên do `report.py` đọc từ `data/stats.json`; tính lại bằng `python filter.py`."""

    # --- redteam
    rt = subprocess.run([sys.executable, "redteam.py"], capture_output=True, text=True, encoding="utf-8",
                        env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    rt_out = rt.stdout.strip() or rt.stderr.strip()
    open("data/redteam.txt", "w", encoding="utf-8").write(rt_out + "\n")
    m = re.search(r"(\d+)/(\d+) ca verifier chấm đúng", rt_out)
    rt_md = (f"Kết quả: **{m.group(1)}/{m.group(2)} ca** verifier chấm đúng kỳ vọng (`python redteam.py`, lưu ở `data/redteam.txt`):\n\n"
             if m else "Kết quả (`python redteam.py`):\n\n") + "```\n" + rt_out + "\n```"

    # --- ví dụ
    ex = []
    if kept:
        k = kept[0]
        ex.append(f"**Mẫu giữ** — `{k['task_id']}` #{k['sample']}, đáp án đúng {k['answer']}:\n```\n{short(k['output'], 500)}\n```")
    seen = set()
    for r in rej:
        key = re.sub(r":.*", "", r["reason"])
        if key in seen:
            continue
        seen.add(key)
        ex.append(f"**Mẫu bị loại** — `{r['task_id']}` #{r['sample']}, lý do: *{r['reason']}*\n```\n{short(r['output'], 300)}\n```")
        if len(seen) == 2:
            break
    ex_md = "\n\n".join(ex) or "(chưa có mẫu)"

    text = open("README.md", encoding="utf-8").read()
    text = block(text, "STATS", stats_md)
    text = block(text, "REDTEAM", rt_md)
    text = block(text, "EXAMPLES", ex_md)
    open("README.md", "w", encoding="utf-8").write(text)
    print("Đã cập nhật README.md:")
    print(stats_md)


if __name__ == "__main__":
    main()
