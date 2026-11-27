"""单元测试：Schema 层禁字段、内容层各写法、允许名单、规则表可配置。"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from money_guard import check

ROOT = Path(__file__).resolve().parent.parent


def test_schema_forbidden_field_names():
    for field in ["price", "amount", "total", "discount", "fee", "cost"]:
        res = check({"proposal": {"space": {"area_sqm": 120}, field: 100}})
        assert not res["ok"], field
        assert res["error_code"] == "MONEY_IN_OUTPUT"
        assert any(h["layer"] == "schema" for h in res["hits"])


def test_schema_forbidden_suffixes():
    for field in ["rent_fen", "price_yuan", "TOTAL_FEN"]:
        res = check({field: 100})
        assert not res["ok"], field


def test_schema_field_name_case_insensitive():
    res = check({"Total": 100})
    assert not res["ok"]


def test_schema_nested_and_list_fields_checked():
    res = check({"chapters": [{"summary": "面积 120 平方米", "total": 5}]})
    assert not res["ok"]
    assert any(h["location"].endswith("total") for h in res["hits"])


def test_allowlist_numbers_do_not_hit():
    allowed = [
        "场地面积 120 平方米",
        "活动容纳 100 人",
        "开放工位 50 个",
        "租期 12 个月",
        "活动日期 2026 年 12 月 28 日",
        "办公室位于第 8 层",
        "会议室有 2 间",
        "电话 010-12345678",
    ]
    for text in allowed:
        res = check({"text": text})
        assert res["ok"], (text, res["hits"])
        assert res["hits"] == []


def test_content_layers_cover_all_money_forms():
    cases = [
        "租金 ¥5000/月",
        "场地租赁 ￥6500/月",
        "月租金 RMB 12000",
        "租金 CNY 9800/月",
        "月租金 12000 元",
        "会议室 300 块一小时",
        "限时 8 折优惠",
        "限时八折优惠",
        "折扣 15%，仅限本周",
        "合同金额壹万元整",
    ]
    for text in cases:
        res = check({"text": text})
        assert not res["ok"], text
        assert any(h["layer"] == "content" for h in res["hits"])


def test_rules_config_driven_new_rule_without_code_change():
    """新增规则只改配置文件：临时规则表加一条“万”金额写法，无需改代码即生效。"""
    with tempfile.TemporaryDirectory() as tmp:
        rules_path = Path(tmp) / "rules.json"
        raw = json.loads((ROOT / "config" / "rules.json").read_text(encoding="utf-8"))
        raw["content_patterns"].append(
            {"name": "wan_amount", "regex": r"\d+\s*万元", "note": "临时新增规则"}
        )
        rules_path.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
        assert not check({"text": "总价 120 万元"}, rules_path=rules_path)["ok"]
        # 原规则表无此条，不命中
        assert check({"text": "总价 120 万元"})["ok"]
