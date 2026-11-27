# clawhunt-2540-money-guard

ClawHunt #2540（S5-SAI-008）最小可验证样品：会员空间平台 · AI 不算钱——
招商 AI 输出中的金额字样拦截器。

落实「金额一律由程序按价格规则表计算，AI 不算钱」在 AI 输出侧的拦截。
实现 `money_guard.check(output_json, task_type)`：

1. **Schema 层**——招商 AI 全部输出 Schema 中禁止出现 `price`、`amount`、
   `total`、`discount`、`fee`、`cost` 等字段名及以 `_fen`、`_yuan` 结尾的字段，
   提供 lint 脚本扫描 `schemas/sai/*.json`；
2. **内容层**——扫描所有字符串字段中的货币符号（¥、￥、RMB、CNY）、
   与数字相邻的「元」「块」「折」、百分比折扣写法、中文大写金额，
   命中即判定 `MONEY_IN_OUTPUT`；
3. **允许名单**——面积（平方米）、人数、工位数、月数、日期、楼层等
   非金额数字不拦截。

命中后由模型调用层触发一次纠错重试，仍命中则任务失败，不生成复核条目，
也不展示给用户。规则表放配置文件，新增规则无需改代码。

## 运行

```bash
bash setup.sh   # 一键自测：校验器 + pytest + 变异自证 + MANIFEST 核验
```

## 单独运行

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
PYTHONPATH=src python3 -m money_guard          # 校验器：120 条样例
python3 scripts/lint_schemas.py                # Schema lint
.venv/bin/python -m pytest -q                   # 全部测试
.venv/bin/python scripts/mutation_check.py .venv/bin/python   # 变异自证
```

## 结构

- `src/money_guard/guard.py`——`check(output_json, task_type)`，Schema 层 + 内容层
- `src/money_guard/runner.py`——`run_task(llm, task_type)`，命中重试一次，仍命中则失败
- `config/rules.json`——规则表（禁字段、内容正则、允许名单说明）
- `schemas/sai/*.json`——3 个招商 AI 输出 Schema（均不含金额字段）
- `data/examples.csv`——120 条虚构正反样例（60 金额类 / 60 非金额数字类）
- `tests/`——AC1 / AC2 / AC3 对照测试 + 单元测试
- `scripts/lint_schemas.py`——Schema lint 脚本
- `scripts/mutation_check.py`——变异自证脚本

## 规则与允许名单

见 `config/rules.json`。内容规则（8 条）：货币符号、货币代码、
数字相邻的元/块、数字折扣、中文数字折扣、百分比折扣（两种写法）、
中文大写金额。允许名单（不拦截）：面积（平方米/平米）、人数、
工位数、月数、日期、楼层及其他不含金额写法的数字。

## 对接点

- 模型调用层在 `money_guard.runner.run_task` 中接 `check`：
  首调命中 → 纠错重试一次 → 仍命中 → `failed` + `MONEY_IN_OUTPUT`，
  不生成复核条目；干净即成功并生成一条复核条目。
- 依赖其他工单的接口时用接口桩或 mock 先行：本样品用 `FakeLLM`
 （见 `tests/test_ac3_retry.py`）作模型桩，无真实模型调用。
- 金额计算本身不在本单范围：金额一律由程序按价格规则表计算，
  本单只拦截 AI 输出中的金额字样。

## 数据与保密

只用虚构的测试数据，不出现客户名称与任何真实个人信息或企业信息。

## MANIFEST

`MANIFEST` 列出仓内全部文件（除 MANIFEST 自身与自测输出日志
`evidence/selftest-setup-sh-20261127.log`——后者是自测的输出文件，
写入即改变自身哈希，无法列入清单自证；该日志仍在仓内）。
`bash setup.sh` 第 4 步用 `sha256sum -c MANIFEST` 全量核验。
