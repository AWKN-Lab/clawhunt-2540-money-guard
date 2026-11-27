#!/usr/bin/env python3
"""Schema lint：扫描 schemas/sai/*.json，禁字段出现即非零退出。

禁字段：price、amount、total、discount、fee、cost，及以 _fen、_yuan 结尾的字段
（大小写不敏感，递归扫描全部嵌套 properties / 键）。
用法：python3 scripts/lint_schemas.py [schemas 目录，默认 schemas/sai]
"""
import json
import sys
from pathlib import Path

FORBIDDEN = {"price", "amount", "total", "discount", "fee", "cost"}
SUFFIXES = ("_fen", "_yuan")


def scan(node, path, hits):
    if isinstance(node, dict):
        for key, value in node.items():
            kl = str(key).lower()
            if kl in FORBIDDEN or kl.endswith(SUFFIXES):
                hits.append(f"{path}: {key}")
            scan(value, f"{path}.{key}", hits)
    elif isinstance(node, list):
        for i, item in enumerate(node):
            scan(item, f"{path}[{i}]", hits)


def main() -> int:
    schemas_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("schemas/sai")
    files = sorted(schemas_dir.glob("*.json"))
    if not files:
        print(f"no schemas found in {schemas_dir}")
        return 1
    hits = []
    for f in files:
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            print(f"{f}: invalid JSON: {exc}")
            return 1
        scan(data, str(f), hits)
    if hits:
        print(f"SCHEMA LINT: FAIL ({len(hits)} forbidden field(s))")
        for h in hits:
            print(f"  {h}")
        return 1
    print(f"SCHEMA LINT: PASS ({len(files)} schema file(s) clean)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
