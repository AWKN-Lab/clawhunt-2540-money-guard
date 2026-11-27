#!/usr/bin/env python3
"""变异自证：证明测试能抓住规则被删。

A 相：原仓 pytest 全部通过。
B 相：把整仓拷到临时目录（~/.tmp 下，不用 /tmp），删掉规则表里
     currency_symbol 一条，再跑 pytest，必须变红（AC1 金额类命中测试失败）。
C 相：原仓 data/examples.csv 的 SHA256 与 A 相前一致，且原仓 pytest 再次全过。
三相都满足才打印 MUTATION CHECK: PASS，否则退出码 1。
用法：python3 scripts/mutation_check.py [测试解释器，默认 sys.executable]
"""
import hashlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", ".venv", ".tmp-pip", "__pycache__", ".pytest_cache"}
DATA_FILE = ROOT / "data" / "examples.csv"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_pytest(python: str, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [python, "-m", "pytest", "-q"],
        capture_output=True, text=True, cwd=str(cwd),
    )


def main() -> int:
    test_py = sys.argv[1] if len(sys.argv) > 1 else sys.executable
    # 解释器必须用绝对路径：B 相在临时拷贝目录里跑 pytest，相对路径会找不到。
    import os

    test_py = os.path.abspath(test_py)
    before = sha256(DATA_FILE)

    print("=== A 相：原仓 pytest ===")
    a = run_pytest(test_py, ROOT)
    print(a.stdout.strip().splitlines()[-1] if a.stdout.strip() else a.stderr.strip()[-500:])
    if a.returncode != 0:
        print("MUTATION CHECK: FAIL（A 相原仓测试未全过）")
        return 1

    tmp_home = Path.home() / ".tmp"
    tmp_home.mkdir(exist_ok=True)
    print("=== B 相：删 currency_symbol 规则后必须变红 ===")
    with tempfile.TemporaryDirectory(dir=str(tmp_home)) as tmp:
        copy = Path(tmp) / "mutant"
        shutil.copytree(
            ROOT, copy,
            ignore=shutil.ignore_patterns(*SKIP_DIRS, ".gitignore", "MANIFEST"),
        )
        import json
        rules_path = copy / "config" / "rules.json"
        raw = json.loads(rules_path.read_text(encoding="utf-8"))
        raw["content_patterns"] = [
            p for p in raw["content_patterns"] if p["name"] != "currency_symbol"
        ]
        rules_path.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
        b = run_pytest(test_py, copy)
        tail = (b.stdout.strip().splitlines() or [""]) [-1]
        print(tail)
        if b.returncode == 0:
            print("MUTATION CHECK: FAIL（B 相删规则后测试仍全过，测试抓不住回归）")
            return 1

    print("=== C 相：原仓数据未变 + pytest 再次全过 ===")
    after = sha256(DATA_FILE)
    if after != before:
        print("MUTATION CHECK: FAIL（data/examples.csv 被改动）")
        return 1
    print(f"data/examples.csv SHA256 未变：{before}")
    c = run_pytest(test_py, ROOT)
    print(c.stdout.strip().splitlines()[-1] if c.stdout.strip() else c.stderr.strip()[-500:])
    if c.returncode != 0:
        print("MUTATION CHECK: FAIL（C 相原仓测试未全过）")
        return 1

    print("MUTATION CHECK: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
