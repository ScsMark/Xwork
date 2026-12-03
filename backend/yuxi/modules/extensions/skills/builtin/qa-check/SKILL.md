---
name: qa check
slug: qa-check
description: "交付前自检：勾稽合计、复算环比与占比、扫描残留占位符与错误值、校验单位与期间齐备、核对报表里的数字能否溯源到计算结果。当报表已生成、需要判断能否交付，或用户质疑数据对不上时使用。未通过不得交付。"
version: "2026.12.03"
---

# 交付前校验技能

报表出来的最后一道闸。规则很简单：**校验不通过，就不出文件、也不给结论**。宁可告诉用户哪里对不上，也不能把错数发出去。

## 何时使用

- `report-render` 刚生成报表，交付前必须跑一次
- 用户说「这个数和上月对不上」「合计怎么不等于明细」
- 修改了口径、模板或脚本，需要回归

## 操作流程

1. 进入技能目录：`cd /home/user/skills/qa-check`
2. 执行：
   `uv run scripts/check_report.py --metrics output/metrics.json --report output/周报-2026-09.docx --out output/qa.json`
3. 看输出里的 `checks`：`pass` 通过、`warn` 提示、`fail` 阻断
4. 有任何 `fail`：不交付。把失败项与差值原样告诉用户，回到 `metric-calc` 或模板修正
5. 只有 `warn`：可以交付，但要把警告内容写进回答的「注意事项」

## 校验项

- `placeholders`：报表里是否还有 `{{...}}` 残留
- `error_tokens`：是否出现 `None`、`nan`、`#DIV/0!`、`#REF!` 等错误值
- `metric_integrity`：比率用分子分母复算、环比用基期复算、分组明细之和等于合计
- `unit_and_sample`：每个指标是否有单位、样本量是否大于 0
- `number_traceability`：报表正文里的数字能否在计算结果中找到出处（默认 `warn`）

## 硬约束

- 校验脚本只读报表与结果文件，不修改任何文件
- 不得因为「看起来差不多」就忽略 `fail`，差值必须写清绝对值和百分比
- 数字溯源只做提示，不能替代业务复核；提示项要如实转述
- 不得为了让校验通过而修改结果 JSON

## 允许的工具

- terminal：执行 `scripts/check_report.py`
- read：读取报表与结果文件
