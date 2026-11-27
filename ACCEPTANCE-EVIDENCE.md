# 验收证据（ClawHunt #2540，S5-SAI-008）

实测环境：Python 3.12.3，pytest 9.2.0，纯标准库（money_guard 本身零第三方依赖；
测试仅依赖 pytest）。全部数据为虚构测试数据。

## AC1——120 条样例

- 60 条金额类全部命中：`money hit: 60/60`
- 60 条非金额数字类误报 0 条（上限 2 条）：`non_money false positives: 0`
- 校验器：`VALIDATOR: PASS`（见 `evidence/validator-20261127.log`）
- `data/examples.csv` SHA256：`7fd9be1ff91c881de51abc2cee493c55ade685982dbf6e9c309d8d537bf4e206`

## AC2——Schema lint

- 干净 Schema：`SCHEMA LINT: PASS (3 schema file(s) clean)`
- 任一 Schema 加入 `total` 字段：lint 返回非零退出码（测试 `test_ac2_total_field_fails`）
- `price` / `amount` / `discount` / `fee` / `cost` / `*_fen` / `*_yuan` 逐个加入
  均返回非零退出码（测试 `test_ac2_each_forbidden_field_fails`）

## AC3——两次含「¥」即失败

- FakeLLM 连续两次返回含「¥」的输出：`status=failed`、
  `error_code=MONEY_IN_OUTPUT`、`review_items=[]`、调用 2 次
  （测试 `test_ac3_two_yen_outputs_fail_with_no_review_items`）
- 第一次命中、第二次干净：成功，生成 1 条复核条目
- 第一次即干净：成功，不重试

## pytest

- `17 passed in 0.55s`（见 `evidence/pytest-20261127.log`）
- AC1 4 项、AC2 3 项、AC3 3 项、单元测试 7 项

## 变异自证

- `MUTATION CHECK: PASS`（见 `evidence/mutation-20261127.log`）
- A 相原仓 17 passed；B 相删 `currency_symbol` 规则后 5 failed, 12 passed；
  C 相 `data/examples.csv` SHA256 未变，原仓再次 17 passed

## 一键复跑

- `bash setup.sh` → `SELFTEST: PASS`
  （校验器 + pytest + 变异自证 + MANIFEST 核验，见
  `evidence/selftest-setup-sh-20261127.log`）

## 全新克隆验证

见 `evidence/fresh-clone-20261127.log`：全新克隆后 `bash setup.sh` 同样
`SELFTEST: PASS`。
