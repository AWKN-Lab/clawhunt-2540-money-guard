"""校验器：对 120 条样例跑一遍 money_guard，打印命中 / 误报数。

供 setup.sh 第 1 步调用。退出码 0 = 60 条金额类全部命中且误报不超过 2 条；
否则退出码 1。只读 data/examples.csv，不写任何文件。
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "src"))

from money_guard import check  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent.parent


def main() -> int:
    rows = list(csv.DictReader(open(ROOT / "data" / "examples.csv", encoding="utf-8")))
    money = [r for r in rows if r["kind"] == "money"]
    non_money = [r for r in rows if r["kind"] == "non_money"]
    missed = [r for r in money if check({"text": r["text"]})["ok"]]
    false_positives = [r for r in non_money if not check({"text": r["text"]})["ok"]]
    print(f"examples: {len(rows)} (money {len(money)}, non_money {len(non_money)})")
    print(f"money hit: {len(money) - len(missed)}/{len(money)}")
    print(f"non_money false positives: {len(false_positives)} (limit 2)")
    for r in missed:
        print(f"  MISSED {r['id']}: {r['text']}")
    for r in false_positives:
        print(f"  FALSE POSITIVE {r['id']}: {r['text']}")
    if missed or len(false_positives) > 2:
        print("VALIDATOR: FAIL")
        return 1
    print("VALIDATOR: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
