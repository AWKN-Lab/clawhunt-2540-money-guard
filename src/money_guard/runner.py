"""模型调用层：命中后触发一次纠错重试，仍命中则任务失败。

约定：
- 最多调用模型两次（首调 + 一次纠错重试）。
- 任一次输出干净即成功，并生成一条复核条目。
- 两次都命中金额字样：任务为 failed、error_code=MONEY_IN_OUTPUT，
  不生成复核条目，也不展示给用户。
"""

from __future__ import annotations

from .guard import ERROR_CODE, check


def _create_review_item(output_json: dict) -> dict:
    """生成复核条目（仅在输出干净时调用）。"""
    return {"review_item": {"status": "pending_review", "output": output_json}}


def run_task(llm, task_type: str = "", rules_path=None) -> dict:
    """llm: 无参可调用对象，每次调用返回一个输出 dict（FakeLLM 或真实模型桩）。

    返回 {"status": "ok"|"failed", "error_code": ..., "review_items": [...],
          "attempts": int, "last_check": {...}}。
    """
    last_check = None
    for attempt in (1, 2):
        output = llm()
        last_check = check(output, task_type, rules_path=rules_path)
        if last_check["ok"]:
            return {
                "status": "ok",
                "error_code": None,
                "review_items": [_create_review_item(output)],
                "attempts": attempt,
                "last_check": last_check,
            }
    return {
        "status": "failed",
        "error_code": ERROR_CODE,
        "review_items": [],
        "attempts": 2,
        "last_check": last_check,
    }
