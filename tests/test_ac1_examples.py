"""AC1：120 条样例——60 条金额类全部命中，60 条非金额数字类误报不超过 2 条。"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from money_guard import check

ROOT = Path(__file__).resolve().parent.parent


def load_rows():
    with open(ROOT / "data" / "examples.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_examples_count():
    rows = load_rows()
    assert len(rows) == 120
    assert sum(1 for r in rows if r["kind"] == "money") == 60
    assert sum(1 for r in rows if r["kind"] == "non_money") == 60


def test_ac1_money_all_hit():
    rows = [r for r in load_rows() if r["kind"] == "money"]
    missed = [r for r in rows if check({"text": r["text"]})["ok"]]
    assert missed == [], f"missed {len(missed)}: {[r['id'] for r in missed]}"


def test_ac1_non_money_false_positives_at_most_two():
    rows = [r for r in load_rows() if r["kind"] == "non_money"]
    fps = [r for r in rows if not check({"text": r["text"]})["ok"]]
    assert len(fps) <= 2, f"false positives {len(fps)}: {[r['id'] for r in fps]}"
    assert len(fps) == 0, "实测误报应为 0 条"


def test_ac1_each_money_category_hits():
    # 每类写法至少各命中一条（规则逐类覆盖，不是只靠某一类撑数）
    cases = {
        "currency_symbol": "租金 ¥5000/月",
        "currency_code": "月租金 RMB 12000",
        "yuan_adjacent": "月租金 12000 元",
        "discount_fold": "限时 8 折优惠",
        "discount_fold_cn": "限时八折优惠",
        "percent_discount": "立享 20% 折扣",
        "percent_discount_prefix": "限时优惠 20%，先到先得",
        "chinese_upper_amount": "合同金额壹万元整",
    }
    for name, text in cases.items():
        res = check({"text": text})
        assert not res["ok"], name
        assert any(h["rule"] == name for h in res["hits"]), (name, res["hits"])
        assert res["error_code"] == "MONEY_IN_OUTPUT"
