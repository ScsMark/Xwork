---
name: metric calc
slug: metric-calc
description: "按口径定义在沙箱内计算经营指标：求和、均值、计数、分组、环比、同比、占比、人均等，输出带分子分母与样本量的结果 JSON。当用户问某个指标的数值、要对比期间、要按工厂/班组/产品拆分时使用。禁止模型心算，数值一律由本技能产出。"
version: "2026.12.03"
---

# 指标计算技能

把「自然语言里的问题」翻译成一份可审计的计算规格，再交给脚本算。所有数字只有一个来源：本脚本输出的 JSON。

## 何时使用

- 用户问「9 月产量多少」「A 线比 B 线高多少」「环比怎么样」
- 需要按维度拆分：工厂、班组、产品、区域
- 需要比率类指标：占比、人均、达成率、同比环比

## 操作流程

1. 先跑 `excel-profiling`，拿到列名与表头行号。**没有画像不要直接算。**
2. 进入技能目录：`cd /home/user/skills/metric-calc`
3. 按下面的结构写规格文件（写到工作区 `output/spec-<时间戳>.json`）：

```json
{
  "file": "/home/user/workspace/upload/产量.xlsx",
  "sheet": "产量",
  "header_rows": [1, 2],
  "data_start_row": 3,
  "drop_total_rows": true,
  "metrics": [
    {
      "id": "output_202609",
      "label": "2026年9月总产量",
      "type": "sum",
      "value": "产量",
      "unit": "吨",
      "where": [
        {"column": "日期", "op": "between", "value": ["2026-09-01", "2026-09-30"]}
      ]
    },
    {
      "id": "output_by_team",
      "label": "各班组产量",
      "type": "sum_by",
      "value": "产量",
      "group_by": ["班组"],
      "unit": "吨"
    },
    {
      "id": "mom_202609",
      "label": "9月环比",
      "type": "growth",
      "current": {"type": "sum", "value": "产量", "where": [{"column": "日期", "op": "between", "value": ["2026-09-01", "2026-09-30"]}]},
      "previous": {"type": "sum", "value": "产量", "where": [{"column": "日期", "op": "between", "value": ["2026-08-01", "2026-08-31"]}]}
    }
  ]
}
```

4. 执行：`uv run scripts/run_metric.py --spec output/spec.json --out output/metrics.json`
5. 只把 `metrics[].value` 与 `label` 用在回答里，逐条注明 `source`

## 支持的指标类型

- `sum` / `count` / `count_distinct` / `mean` / `min` / `max`：单值聚合
- `sum_by` / `mean_by` / `count_by`：按 `group_by` 拆分，返回明细数组
- `ratio`：`numerator` 与 `denominator` 两个子表达式相除，输出分子分母
- `growth`：`current` 与 `previous` 相除减一，输出基期值与变化率

## 支持的筛选算子

`eq` `ne` `in` `not_in` `gt` `gte` `lt` `lte` `between` `contains` `not_empty`

## 硬约束

- 每个指标必须带 `unit` 与期间；缺失时先问用户，不要默认「吨」「元」
- 脚本报「列不存在」时，把 `available_columns` 原样告诉用户并停止，不要换列猜
- 筛选后样本量为 0 或分母为 0 时，明确回复「该期间无数据 / 分母为零」，不要输出 0
- 合计行默认排除（`drop_total_rows`），若用户明确要求含合计，必须显式说明
- 计算结果只用于当前问题，不得跨期间自行外推
- 不要把原始明细行贴进回答

## 允许的工具

- terminal：执行 `scripts/run_metric.py`
- read / write：读写规格与结果 JSON
