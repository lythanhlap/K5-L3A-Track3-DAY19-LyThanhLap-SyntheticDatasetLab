"""Environment: tính tổng hoá đơn có giảm giá.

Bốn phần: reset(seed) -> task, action = model trả lời văn bản,
step = gửi prompt cho model, verify = verifier.py.
Cùng seed -> cùng task (dùng random.Random(seed), không dùng random toàn cục).

v2 (khó hơn, vì gpt-oss-20b đạt 20/20 ở v1):
  - 5–9 món (ban đầu 7–12), số lượng 1–9, % giảm lẻ (khó tính nhẩm)
  - khuyến mãi "mua 3 tính tiền 2" trên một số món
  - voucher CÓ ĐIỀU KIỆN: chỉ dùng được khi hoá đơn (sau giảm từng món) đạt ngưỡng
Mọi số đều là bội của 1000 x (100 - %)/100 nên đáp án luôn là số nguyên, không cần làm tròn.
"""
import random

ITEMS = [
    ("bánh mì", 15000), ("sữa tươi", 32000), ("trứng gà (vỉ 10)", 35000),
    ("gạo (kg)", 22000), ("nước mắm", 45000), ("mì gói", 4000),
    ("dầu ăn", 58000), ("cà phê", 85000), ("đường (kg)", 24000),
    ("táo (kg)", 60000), ("thịt heo (kg)", 130000), ("rau cải (bó)", 12000),
    ("nước suối", 6000), ("bột giặt", 99000), ("kem đánh răng", 37000),
]
DISCOUNTS = [0, 0, 5, 12, 15, 17, 33, 45]   # % giảm lẻ; 0 = không giảm
PROMO3_RATE = 0.25                          # tỉ lệ món (không giảm %) được "mua 3 tính tiền 2"
MIN_ITEMS, MAX_ITEMS = 5, 9                 # độ khó: số món (v2: 7–12 -> gpt-4o-mini chỉ đúng 0.2, giảm còn 5–9)


def reset(seed: int, n_items: int | None = None) -> dict:
    """Tạo một task từ seed. Trả về dict có prompt và đáp án chuẩn."""
    rng = random.Random(seed)
    if n_items is None:
        n_items = rng.randint(MIN_ITEMS, MAX_ITEMS)
    picked = rng.sample(ITEMS, n_items)
    lines = []
    for name, price in picked:
        qty = rng.randint(1, 9)
        disc = rng.choice(DISCOUNTS)
        promo3 = disc == 0 and rng.random() < PROMO3_RATE   # một món chỉ có MỘT loại khuyến mãi
        lines.append({"name": name, "price": price, "qty": qty, "disc": disc, "promo3": promo3})
    voucher = rng.choice([0, 20000, 50000, 100000])
    # ngưỡng voucher đặt gần tổng thật để model phải tính đúng mới biết có được dùng hay không
    before = items_total(lines)
    threshold = round(before * rng.uniform(0.85, 1.15), -4) if voucher else 0
    task = {"task_id": f"bill-{seed}", "seed": seed, "lines": lines,
            "voucher": voucher, "threshold": int(threshold)}
    task["answer"] = reference_answer(task)
    task["prompt"] = make_prompt(task)
    return task


def paid_qty(ln: dict) -> int:
    """'Mua 3 tính tiền 2': cứ mỗi 3 sản phẩm thì 1 sản phẩm miễn phí."""
    return ln["qty"] - ln["qty"] // 3 if ln["promo3"] else ln["qty"]


def items_total(lines: list) -> int:
    total = 0
    for ln in lines:
        sub = ln["price"] * paid_qty(ln)
        total += sub * (100 - ln["disc"]) // 100   # luôn chia hết vì price là bội của 1000
    return total


def reference_answer(task: dict) -> int:
    """Lời giải tham chiếu, tính bằng số nguyên (đồng)."""
    total = items_total(task["lines"])
    if task["voucher"] and total >= task["threshold"]:
        total -= task["voucher"]
    return max(total, 0)


def vnd(x: int) -> str:
    """125000 -> '125.000' (kiểu viết tiền Việt)."""
    return f"{x:,}".replace(",", ".")


def make_prompt(task: dict) -> str:
    rows = []
    for i, ln in enumerate(task["lines"], 1):
        extra = (f", giảm {ln['disc']}%" if ln["disc"]
                 else ", khuyến mãi mua 3 tính tiền 2" if ln["promo3"] else "")
        rows.append(f"{i}. {ln['name']}: {ln['qty']} x {vnd(ln['price'])} đồng{extra}")
    v = (f"\nKhách có voucher giảm thẳng {vnd(task['voucher'])} đồng, chỉ dùng được nếu tổng hoá đơn "
         f"(sau khi đã áp dụng các khuyến mãi từng món) từ {vnd(task['threshold'])} đồng trở lên."
         if task["voucher"] else "")
    return (
        "Một khách hàng mua các món sau ở siêu thị:\n" + "\n".join(rows) + v +
        "\n\nQuy tắc: giảm theo % chỉ áp dụng cho đúng món đó. "
        "\"Mua 3 tính tiền 2\" nghĩa là cứ mỗi 3 sản phẩm của món đó thì 1 sản phẩm được miễn phí "
        "(ví dụ mua 7 thì trả tiền 5).\n"
        "Hỏi khách phải trả tổng cộng bao nhiêu đồng?\n"
        "Hãy suy nghĩ từng bước, rồi kết thúc bằng MỘT dòng cuối cùng đúng định dạng:\n"
        "ANSWER: <số nguyên, không có đơn vị>"
    )


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    t = reset(0)
    print(t["prompt"])
    print("\nĐáp án chuẩn:", t["answer"])
