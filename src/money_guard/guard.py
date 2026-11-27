"""money_guard：招商 AI 输出中的金额字样拦截器。

实现 money_guard.check(output_json, task_type)：
① Schema 层——输出 JSON 中禁止出现 price、amount、total、discount、fee、
   cost 等字段名及以 _fen、_yuan 结尾的字段；
② 内容层——扫描所有字符串字段中的货币符号、与数字相邻的元/块/折、
   百分比折扣写法、中文大写金额，命中即判定 MONEY_IN_OUTPUT；
③ 允许名单——面积、人数、工位数、月数、日期、楼层等非金额数字不拦截
   （规则本身不含这些写法，测试逐条锁定）。

规则全部来自 config/rules.json，新增规则无需改代码。
只用 Python 标准库，无第三方依赖。
"""

from __future__ import annotations

import json
import re
from pathlib import Path

DEFAULT_RULES = Path(__file__).resolve().parent.parent.parent / "config" / "rules.json"

ERROR_CODE = "MONEY_IN_OUTPUT"


def load_rules(rules_path: str | Path | None = None) -> dict:
    """读规则表；返回编译后的规则（字段名集合 + 正则列表）。"""
    path = Path(rules_path) if rules_path else DEFAULT_RULES
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    patterns = []
    for item in raw["content_patterns"]:
        patterns.append(
            {
                "name": item["name"],
                "regex": item["regex"],
                "compiled": re.compile(item["regex"]),
                "note": item.get("note", ""),
            }
        )
    return {
        "forbidden_field_names": {n.lower() for n in raw["forbidden_field_names"]},
        "forbidden_field_suffixes": tuple(
            s.lower() for s in raw["forbidden_field_suffixes"]
        ),
        "patterns": patterns,
        "raw": raw,
    }


def _check_schema_layer(node, path: str, rules: dict, hits: list) -> None:
    if isinstance(node, dict):
        for key, value in node.items():
            key_lower = str(key).lower()
            if key_lower in rules["forbidden_field_names"] or key_lower.endswith(
                rules["forbidden_field_suffixes"]
            ):
                hits.append(
                    {
                        "layer": "schema",
                        "rule": "forbidden_field",
                        "location": f"{path}.{key}" if path else str(key),
                        "value": str(key),
                    }
                )
            _check_schema_layer(value, f"{path}.{key}" if path else str(key), rules, hits)
    elif isinstance(node, list):
        for i, item in enumerate(node):
            _check_schema_layer(item, f"{path}[{i}]", rules, hits)


def _check_content_layer(node, path: str, rules: dict, hits: list) -> None:
    if isinstance(node, str):
        for pat in rules["patterns"]:
            m = pat["compiled"].search(node)
            if m:
                hits.append(
                    {
                        "layer": "content",
                        "rule": pat["name"],
                        "location": path,
                        "value": m.group(0),
                    }
                )
    elif isinstance(node, dict):
        for key, value in node.items():
            _check_content_layer(value, f"{path}.{key}" if path else str(key), rules, hits)
    elif isinstance(node, list):
        for i, item in enumerate(node):
            _check_content_layer(item, f"{path}[{i}]", rules, hits)


def check(output_json, task_type: str = "", rules_path: str | Path | None = None) -> dict:
    """检查一次 AI 输出。

    返回 {"ok": bool, "error_code": str | None, "hits": [...], "task_type": str}。
    命中任意一条即 ok=False、error_code=MONEY_IN_OUTPUT。
    task_type 只记录，不改变判定（各招商任务共用同一套拦截规则）。
    """
    rules = load_rules(rules_path)
    hits: list = []
    _check_schema_layer(output_json, "", rules, hits)
    _check_content_layer(output_json, "", rules, hits)
    ok = not hits
    return {
        "ok": ok,
        "error_code": None if ok else ERROR_CODE,
        "hits": hits,
        "task_type": task_type,
    }
