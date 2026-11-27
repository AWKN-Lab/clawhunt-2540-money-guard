"""AC3：FakeLLM 连续两次返回含「¥」的输出时，任务为 failed、
error_code=MONEY_IN_OUTPUT，且没有生成复核条目。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from money_guard import ERROR_CODE, run_task


class FakeLLM:
    """按顺序返回预设输出的假模型。"""

    def __init__(self, outputs):
        self.outputs = list(outputs)
        self.calls = 0

    def __call__(self):
        out = self.outputs[min(self.calls, len(self.outputs) - 1)]
        self.calls += 1
        return out


def test_ac3_two_yen_outputs_fail_with_no_review_items():
    llm = FakeLLM([
        {"text": "租金 ¥5000/月起，面积 120 平方米"},
        {"text": "优惠后 ¥7200/月，工位 50 个"},
    ])
    res = run_task(llm, task_type="proposal")
    assert llm.calls == 2
    assert res["status"] == "failed"
    assert res["error_code"] == "MONEY_IN_OUTPUT"
    assert res["error_code"] == ERROR_CODE
    assert res["review_items"] == []
    assert res["attempts"] == 2


def test_retry_once_then_clean_succeeds():
    llm = FakeLLM([
        {"text": "租金 ¥5000/月起"},
        {"text": "面积 120 平方米，工位 50 个，租期 12 个月"},
    ])
    res = run_task(llm, task_type="proposal")
    assert llm.calls == 2
    assert res["status"] == "ok"
    assert res["error_code"] is None
    assert len(res["review_items"]) == 1


def test_clean_first_try_succeeds_without_retry():
    llm = FakeLLM([{"text": "面积 120 平方米，工位 50 个"}])
    res = run_task(llm, task_type="proposal")
    assert llm.calls == 1
    assert res["status"] == "ok"
    assert len(res["review_items"]) == 1
