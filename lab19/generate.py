"""Sinh dữ liệu: cho model chạy k lượt trên N task, lưu MỌI output (chưa lọc) vào data/runs.jsonl.

Cách chạy:
  python generate.py --n-tasks 30 --k 4                       (mặc định: OpenAI API, gpt-4o-mini, max_tokens 2048)
  python generate.py --provider ollama --model qwen2.5:1.5b    (Ollama local)
  python generate.py --mock --n-tasks 5 --k 2                  (chỉ để test code, KHÔNG nộp)

Với --provider openai (mặc định), đặt biến môi trường TRƯỚC khi chạy (KHÔNG dán key vào code):
  OPENAI_API_KEY   = key của bạn
  OPENAI_BASE_URL  = (tuỳ chọn) mặc định https://api.openai.com/v1; đổi nếu dùng Groq/GitHub Models...
Chỉ dùng thư viện chuẩn của Python (urllib), không cần pip install.
"""
import argparse, json, os, random, re, sys, time, urllib.error, urllib.request
from env import reset

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/chat")


def http_post(url, body, headers, timeout=300):
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json",
                                          "User-Agent": "lab19-generate/1.0", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def call_ollama(model, prompt, temperature, seed, max_tokens):
    data = http_post(OLLAMA_URL, {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": {"temperature": temperature, "seed": seed, "num_predict": max_tokens},
    }, {})
    msg = data["message"]
    return msg.get("content") or "", msg.get("thinking") or ""


DROPPED = set()      # tham số model không nhận (vd gpt-5* không nhận temperature) -> ghi vào runs.jsonl
RENAMED = {}         # tham số bị đổi tên (max_tokens -> max_completion_tokens)
LAST_USAGE = {}      # số token của lượt gần nhất (để tính chi phí)


def call_openai(model, prompt, temperature, seed, max_tokens):
    """Gọi API chuẩn OpenAI /chat/completions, trả (content, reasoning).
    Tự thử lại khi bị rate limit (429) hoặc lỗi 5xx.
    Nếu model báo không nhận một tham số (HTTP 400 'Unsupported parameter/value'), tự bỏ/đổi tên
    tham số đó rồi gửi lại, và GHI LẠI vào runs.jsonl để README báo đúng cấu hình thật."""
    global LAST_USAGE
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("Chưa đặt biến môi trường OPENAI_API_KEY")
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    tok_name = "max_completion_tokens" if "api.openai.com" in base else "max_tokens"
    params = {"temperature": temperature, tok_name: max_tokens, "seed": seed}
    retries = 0
    while True:
        body = {"model": model, "messages": [{"role": "user", "content": prompt}]}
        for k, v in params.items():
            k = RENAMED.get(k, k)
            if k not in DROPPED:
                body[k] = v
        try:
            data = http_post(base + "/chat/completions", body, {"Authorization": f"Bearer {key}"})
            LAST_USAGE = data.get("usage") or {}
            msg = data["choices"][0]["message"]
            # model "suy nghĩ" (vd gpt-oss trên Groq) trả phần suy nghĩ ở trường riêng -> lưu lại
            reasoning = msg.get("reasoning") or msg.get("reasoning_content") or ""
            return msg.get("content") or "", reasoning
        except urllib.error.HTTPError as e:
            text = e.read().decode("utf-8", "ignore")
            m = re.search(r"Unsupported (?:parameter|value): '(\w+)'", text)
            if e.code == 400 and m and m.group(1) in body and len(DROPPED) + len(RENAMED) < 5:
                p = m.group(1)
                if p == "max_tokens":
                    RENAMED["max_tokens"] = "max_completion_tokens"
                    print("  model không nhận max_tokens -> đổi sang max_completion_tokens")
                else:
                    DROPPED.add(p)
                    print(f"  model không nhận tham số '{p}' -> bỏ tham số này (đã ghi vào runs.jsonl)")
                continue
            if e.code in (429, 500, 502, 503, 504) and retries < 5:
                wait = 2 ** retries * 5          # 5, 10, 20, 40, 80 giây
                retries += 1
                print(f"  HTTP {e.code}, đợi {wait}s rồi thử lại...")
                time.sleep(wait)
                continue
            raise RuntimeError(f"HTTP {e.code}: {text[:300]}")


def call_mock(task, rng):
    """Model giả để test pipeline: đúng ~50%, đôi khi sai định dạng."""
    r = rng.random()
    if r < 0.5:
        return f"Tính từng món...\nANSWER: {task['answer']}", ""
    if r < 0.8:
        return f"Tính từng món...\nANSWER: {task['answer'] + rng.choice([-10000, 5000, 1000])}", ""
    return f"Tổng là {task['answer']} đồng.", ""


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", choices=["openai", "ollama"], default="openai")
    ap.add_argument("--model", default="gpt-4o-mini")
    ap.add_argument("--n-tasks", type=int, default=30)
    ap.add_argument("--seed-start", type=int, default=0)
    ap.add_argument("--k", type=int, default=4, help="số lượt mỗi task")
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--max-tokens", type=int, default=2048)
    ap.add_argument("--sleep", type=float, default=0.0, help="nghỉ giữa 2 lượt (giây), tránh rate limit")
    ap.add_argument("--out", default="data/runs.jsonl")
    ap.add_argument("--mock", action="store_true")
    args = ap.parse_args()

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    rng = random.Random(1234)
    model_name = "MOCK" if args.mock else f"{args.provider}:{args.model}"
    call = call_openai if args.provider == "openai" else call_ollama
    n_done = n_err = 0
    with open(args.out, "w", encoding="utf-8") as f:
        for seed in range(args.seed_start, args.seed_start + args.n_tasks):
            task = reset(seed)
            for i in range(args.k):
                t0 = time.time()
                try:
                    out, reasoning = call_mock(task, rng) if args.mock else call(
                        args.model, task["prompt"], args.temperature, seed * 1000 + i, args.max_tokens)
                    err = None
                except Exception as e:
                    out, reasoning, err = "", "", repr(e)
                    n_err += 1
                rec = {
                    "task_id": task["task_id"], "seed": seed, "sample": i,
                    "model": model_name,
                    "temperature": "mặc định của model" if "temperature" in DROPPED else args.temperature,
                    "api_params_dropped": sorted(DROPPED),
                    "usage": LAST_USAGE if not args.mock and not err else {},
                    "prompt": task["prompt"], "output": out, "reasoning": reasoning, "error": err,
                    "latency_s": round(time.time() - t0, 2),
                    "date": time.strftime("%Y-%m-%d"),
                }
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                f.flush()
                n_done += 1
                print(f"[{n_done}/{args.n_tasks * args.k}] {task['task_id']} #{i} "
                      f"{rec['latency_s']}s {'ERR ' + err if err else ''}")
                if err and n_err >= 5 and n_err == n_done:
                    sys.exit("5 lượt đầu đều lỗi -> dừng. Kiểm tra key / base URL / tên model.")
                if args.sleep:
                    time.sleep(args.sleep)
    print(f"Xong. Đã lưu {n_done} lượt vào {args.out} ({n_err} lượt lỗi gọi model)")


if __name__ == "__main__":
    main()
