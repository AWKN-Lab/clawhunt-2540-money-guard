"""AC2：在任一 Schema 中加入 total 字段时 lint 脚本返回非零退出码。"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINT = ROOT / "scripts" / "lint_schemas.py"


def run_lint(schemas_dir):
    return subprocess.run(
        [sys.executable, str(LINT), str(schemas_dir)],
        capture_output=True, text=True, cwd=str(ROOT),
    )


def test_ac2_clean_schemas_pass():
    res = run_lint(ROOT / "schemas" / "sai")
    assert res.returncode == 0, res.stdout + res.stderr
    assert "SCHEMA LINT: PASS" in res.stdout


def test_ac2_total_field_fails():
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "sai"
        shutil.copytree(ROOT / "schemas" / "sai", d)
        schema = json.loads((d / "proposal_outline.json").read_text(encoding="utf-8"))
        schema["properties"]["total"] = {"type": "number"}
        (d / "proposal_outline.json").write_text(
            json.dumps(schema, ensure_ascii=False), encoding="utf-8"
        )
        res = run_lint(d)
        assert res.returncode != 0, res.stdout + res.stderr
        assert "total" in res.stdout


def test_ac2_each_forbidden_field_fails():
    for field in ["price", "amount", "discount", "fee", "cost", "rent_fen", "rent_yuan"]:
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "sai"
            shutil.copytree(ROOT / "schemas" / "sai", d)
            schema = json.loads((d / "pitch_summary.json").read_text(encoding="utf-8"))
            schema["properties"][field] = {"type": "number"}
            (d / "pitch_summary.json").write_text(
                json.dumps(schema, ensure_ascii=False), encoding="utf-8"
            )
            res = run_lint(d)
            assert res.returncode != 0, field
