#!/usr/bin/env python3
"""按规格计算经营指标，输出带分子、分母、样本量的结果 JSON。

用法：
    uv run scripts/run_metric.py --spec spec.json --out metrics.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any

MAX_ROWS = 500_000
TOTAL_PATTERN = re.compile(r"^(合计|小计|总计|汇总|累计|平均)")
MAX_HEADER_LEVELS = 4


class CalcError(RuntimeError):
    """可直接面向用户解释的计算失败。"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="按口径规格计算指标")
    parser.add_argument("--spec", required=True, help="计算规格 JSON 路径")
    parser.add_argument("--out", required=True, help="结果输出路径")
    return parser.parse_args()


def is_numeric(value: Any) -> bool:
    if isinstance(value, bool) or value is None:
        return False
    if isinstance(value, (int, float)):
        return not (isinstance(value, float) and math.isnan(value))
    if isinstance(value, str):
        try:
            float(value.replace(",", "").replace("，", "").strip())
            return True
        except ValueError:
            return False
    return False


def to_number(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return None if isinstance(value, float) and math.isnan(value) else float(value)
    if isinstance(value, str):
        text = value.replace(",", "").replace("，", "").strip()
        if not text:
            return None
        try:
            return float(text)
        except ValueError:
            return None
    return None


def dedupe(names: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    result: list[str] = []
    for index, name in enumerate(names):
        base = (name or "").strip() or f"column_{index + 1}"
        count = seen.get(base, 0) + 1
        seen[base] = count
        result.append(base if count == 1 else f"{base}__{count}")
    return result


def cell_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value != value:  # NaN
        return ""
    return str(value).replace("\n", " ").strip()


def is_header_row(row: list[Any]) -> bool:
    """表头行判定：以短文本为主，且不含日期型单元格。"""
    filled = [cell for cell in row if cell is not None and str(cell).strip() != ""]
    if len(filled) < 2:
        return False
    kinds = []
    for cell in filled:
        if isinstance(cell, (datetime, date)):
            return False
        kinds.append("text" if isinstance(cell, str) else "other")
    if kinds.count("text") / len(kinds) < 0.8:
        return False
    return all(len(str(cell).strip()) <= 30 for cell in filled)


def detect_header_rows(raw: list[list[Any]]) -> list[int]:
    rows: list[int] = []
    for index in range(min(12, len(raw))):
        row = raw[index]
        if not any(cell is not None and str(cell).strip() != "" for cell in row):
            if rows:
                break
            continue
        if is_header_row(row):
            rows.append(index)
            if len(rows) >= MAX_HEADER_LEVELS:
                break
            continue
        if rows:
            break
    return rows


def build_columns(raw: list[list[Any]], header_rows: list[int]) -> list[str]:
    width = max(len(raw[index]) for index in header_rows) if header_rows else max((len(row) for row in raw), default=0)
    names: list[str] = []
    for column in range(width):
        parts: list[str] = []
        for row_index in header_rows:
            row = raw[row_index]
            text = cell_text(row[column] if column < len(row) else None)
            if text and (not parts or parts[-1] != text):
                parts.append(text)
        names.append("_".join(parts))
    return dedupe(names)


def load_frame(spec: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
    import pandas as pd
    import openpyxl

    file_path = Path(str(spec.get("file", ""))).expanduser()
    if not file_path.exists():
        raise CalcError(f"数据文件不存在：{file_path}")
    if file_path.suffix.lower() not in (".xlsx", ".xlsm"):
        raise CalcError(f"不支持的数据文件类型：{file_path.suffix}")

    workbook = openpyxl.load_workbook(file_path, data_only=True, read_only=True)
    try:
        sheet_name = str(spec.get("sheet") or "").strip()
        if not sheet_name:
            sheet_name = workbook.sheetnames[0]
        if sheet_name not in workbook.sheetnames:
            raise CalcError(f"Sheet「{sheet_name}」不存在；可用：{'、'.join(workbook.sheetnames)}")
    finally:
        workbook.close()

    frame = pd.read_excel(file_path, sheet_name=sheet_name, header=None, dtype=object)
    if len(frame) > MAX_ROWS:
        raise CalcError(f"Sheet「{sheet_name}」行数 {len(frame)} 超过上限 {MAX_ROWS}，请先聚合或拆分")

    raw = frame.values.tolist()
    header_rows = spec.get("header_rows")
    if not isinstance(header_rows, list) or not header_rows:
        header_rows = detect_header_rows(raw)
    header_rows = sorted({int(item) for item in header_rows if isinstance(item, (int, float))})
    if not header_rows:
        raise CalcError("未能识别表头，请先在画像结果里确认表头行号后填入 header_rows")
    if header_rows[0] < 0 or header_rows[-1] >= len(raw):
        raise CalcError(f"header_rows 超出数据范围：{header_rows}")

    columns = build_columns(raw, header_rows)
    data_start = spec.get("data_start_row")
    data_start = int(data_start) if isinstance(data_start, (int, float)) else header_rows[-1] + 1
    if data_start < header_rows[-1] + 1:
        raise CalcError("data_start_row 不能落在表头区域内")

    body = frame.iloc[data_start:].reset_index(drop=True)
    body = body.iloc[:, : len(columns)]
    body.columns = columns
    body = body.dropna(how="all")

    warnings: list[str] = []
    dropped_total = 0
    if spec.get("drop_total_rows", True):
        keep_mask = []
        for _, row in body.iterrows():
            texts = [str(value).strip() for value in row.tolist() if isinstance(value, str)]
            hit = any(TOTAL_PATTERN.match(text) for text in texts)
            keep_mask.append(not hit)
            if hit:
                dropped_total += 1
        if dropped_total:
            body = body[keep_mask]
            warnings.append(f"已排除 {dropped_total} 行疑似合计/小计行")

    return body, {
        "file": str(file_path),
        "file_sha256": hashlib.sha256(file_path.read_bytes()).hexdigest(),
        "sheet": sheet_name,
        "header_rows": header_rows,
        "data_start_row": data_start,
        "row_count": int(len(body)),
        "columns": columns,
        "warnings": warnings,
    }


def coerce_pair(series, target: Any):
    """把列与比较值对齐类型：优先数值，其次日期，最后字符串。"""
    import pandas as pd

    if is_numeric(target):
        return pd.to_numeric(series, errors="coerce"), float(target)
    if isinstance(target, (datetime, date)):
        return pd.to_datetime(series, errors="coerce"), pd.Timestamp(target)
    text = str(target)
    if re.match(r"^\d{4}[-/]\d{1,2}([-/]\d{1,2})?$", text):
        return pd.to_datetime(series, errors="coerce"), pd.Timestamp(text)
    return series.astype(str).str.strip(), text


def apply_where(frame, conditions: list[dict[str, Any]], warnings: list[str]):
    import pandas as pd

    mask = pd.Series(True, index=frame.index)
    for condition in conditions or []:
        column = str(condition.get("column", "")).strip()
        if column not in frame.columns:
            raise CalcError(
                f"列「{column}」不存在；available_columns：{json.dumps(list(frame.columns), ensure_ascii=False)}"
            )
        op = str(condition.get("op", "eq")).strip()
        raw_value = condition.get("value")
        series = frame[column]

        if op in ("in", "not_in"):
            values = raw_value if isinstance(raw_value, list) else [raw_value]
            if not values:
                raise CalcError(f"筛选条件 {column} 的 {op} 缺少取值")
            current = series.astype(str).str.strip()
            mask &= current.isin([str(item).strip() for item in values]) if op == "in" else ~current.isin(
                [str(item).strip() for item in values]
            )
            continue

        if op == "between":
            if not isinstance(raw_value, list) or len(raw_value) != 2:
                raise CalcError(f"筛选条件 {column} 的 between 需要两个端点值")
            low_series, low = coerce_pair(series, raw_value[0])
            high_series, high = coerce_pair(series, raw_value[1])
            if low > high:
                low, high = high, low
            mask &= (low_series >= low) & (high_series <= high)
            continue

        if op == "contains":
            mask &= series.astype(str).str.contains(str(raw_value), na=False, regex=False)
            continue

        if op == "not_empty":
            mask &= series.notna() & (series.astype(str).str.strip() != "")
            continue

        aligned, value = coerce_pair(series, raw_value)
        if op == "eq":
            mask &= aligned == value
        elif op == "ne":
            mask &= aligned != value
        elif op == "gt":
            mask &= aligned > value
        elif op == "gte":
            mask &= aligned >= value
        elif op == "lt":
            mask &= aligned < value
        elif op == "lte":
            mask &= aligned <= value
        else:
            raise CalcError(f"不支持的筛选算子：{op}")
        if aligned.isna().all():
            warnings.append(f"列「{column}」无法转换为与取值同类型，筛选结果可能为空")
    return frame[mask]


def numeric_column(frame, column: str, warnings: list[str]):
    import pandas as pd

    if column not in frame.columns:
        raise CalcError(f"列「{column}」不存在；available_columns：{json.dumps(list(frame.columns), ensure_ascii=False)}")
    series = frame[column]
    converted = pd.to_numeric(series, errors="coerce")
    dropped = int(series.notna().sum() - converted.notna().sum())
    if dropped:
        warnings.append(f"列「{column}」有 {dropped} 个非数值单元格已忽略")
    return converted


def scalar_node(node: dict[str, Any], frame, scope: dict[str, Any], warnings: list[str]) -> dict[str, Any]:
    node_type = str(node.get("type", "sum")).strip()
    filtered = apply_where(frame, node.get("where") or [], warnings)
    value_column = str(node.get("value") or "").strip()

    if node_type == "count" and not value_column:
        return {"value": float(len(filtered)), "numerator": None, "denominator": None, "sample_size": len(filtered)}

    if node_type in ("sum", "mean", "min", "max"):
        series = numeric_column(filtered, value_column, warnings)
        series = series.dropna()
        if series.empty:
            raise CalcError(f"指标「{node.get('label') or node.get('id')}」筛选后无有效数值（期间或筛选条件可能不匹配）")
        if node_type in ("sum", "mean"):
            total = float(series.sum())
            count = int(series.count())
            value = total if node_type == "sum" else total / count
            return {"value": value, "numerator": total, "denominator": count if node_type == "mean" else None, "sample_size": count}
        if node_type == "min":
            return {"value": float(series.min()), "numerator": None, "denominator": None, "sample_size": int(series.count())}
        if node_type == "max":
            return {"value": float(series.max()), "numerator": None, "denominator": None, "sample_size": int(series.count())}

    if node_type == "count":
        series = filtered[value_column] if value_column else filtered
        return {"value": float(series.notna().sum()), "numerator": None, "denominator": None, "sample_size": len(filtered)}

    if node_type == "count_distinct":
        series = filtered[value_column].dropna().astype(str).str.strip()
        return {"value": float(series.nunique()), "numerator": None, "denominator": None, "sample_size": int(series.size)}

    raise CalcError(f"指标类型 {node_type} 不能作为单值聚合，请检查规格")


def evaluate(metric: dict[str, Any], frame, scope: dict[str, Any], warnings: list[str]) -> dict[str, Any]:
    metric_id = str(metric.get("id") or "").strip()
    if not metric_id:
        raise CalcError("每个指标必须提供 id")
    metric_type = str(metric.get("type", "sum")).strip()
    label = str(metric.get("label") or metric_id)
    unit = str(metric.get("unit") or "").strip()
    result: dict[str, Any] = {"id": metric_id, "label": label, "type": metric_type, "unit": unit}

    if metric_type in ("sum", "mean", "count", "count_distinct", "min", "max"):
        payload = scalar_node({"type": metric_type, **metric}, frame, scope, warnings)
        if not unit:
            warnings.append(f"指标「{label}」未声明单位")
        result.update(payload)
        result["display"] = round(payload["value"], 4)

    elif metric_type in ("sum_by", "mean_by", "count_by"):
        group_by = metric.get("group_by") or []
        if not isinstance(group_by, list) or not group_by:
            raise CalcError(f"指标「{label}」缺少 group_by")
        missing = [column for column in group_by if column not in frame.columns]
        if missing:
            raise CalcError(f"分组列不存在：{'、'.join(missing)}；available_columns：{json.dumps(list(frame.columns), ensure_ascii=False)}")
        filtered = apply_where(frame, metric.get("where") or [], warnings)
        if filtered.empty:
            raise CalcError(f"指标「{label}」筛选后无数据")
        base_type = metric_type.replace("_by", "")
        if base_type in ("sum", "mean"):
            values = numeric_column(filtered, str(metric.get("value") or ""), warnings)
            working = filtered.assign(__metric_value=values).dropna(subset=["__metric_value"])
            grouped = working.groupby(group_by, dropna=False)["__metric_value"]
            pairs = grouped.sum() if base_type == "sum" else grouped.mean()
            counts = grouped.count()
        else:
            working = filtered
            pairs = working.groupby(group_by, dropna=False).size().astype(float)
            counts = pairs
        rows = []
        total = float(pairs.sum())
        for key, value in pairs.items():
            key_tuple = key if isinstance(key, tuple) else (key,)
            rows.append(
                {
                    "group": {column: (None if _is_nan(key_tuple[idx]) else str(key_tuple[idx])) for idx, column in enumerate(group_by)},
                    "value": float(value),
                    "share": round(float(value) / total, 6) if total else None,
                    "sample_size": int(counts.loc[key]) if hasattr(counts, "loc") else None,
                }
            )
        rows.sort(key=lambda item: item["value"], reverse=True)
        result.update({"value": total, "numerator": total, "denominator": None, "sample_size": int(len(working)), "groups": rows})

    elif metric_type == "ratio":
        numerator = scalar_node(metric.get("numerator") or {}, frame, scope, warnings)
        denominator = scalar_node(metric.get("denominator") or {}, frame, scope, warnings)
        if not denominator["value"]:
            raise CalcError(f"指标「{label}」分母为零，无法计算比率")
        result.update(
            {
                "value": numerator["value"] / denominator["value"],
                "numerator": numerator["value"],
                "denominator": denominator["value"],
                "sample_size": numerator["sample_size"],
            }
        )
        result["display"] = round(result["value"], 6)

    elif metric_type == "growth":
        current = scalar_node(metric.get("current") or {}, frame, scope, warnings)
        previous = scalar_node(metric.get("previous") or {}, frame, scope, warnings)
        if not previous["value"]:
            raise CalcError(f"指标「{label}」基期值为零，环比无法计算")
        result.update(
            {
                "value": current["value"] / previous["value"] - 1,
                "numerator": current["value"],
                "denominator": previous["value"],
                "sample_size": current["sample_size"],
                "previous_value": previous["value"],
            }
        )
        result["display"] = f"{result['value'] * 100:.2f}%"

    else:
        raise CalcError(f"不支持的指标类型：{metric_type}；支持 sum/mean/count/count_distinct/min/max/sum_by/mean_by/count_by/ratio/growth")

    result["source"] = {
        "file": scope["file"],
        "file_sha256": scope["file_sha256"],
        "sheet": scope["sheet"],
        "data_start_row": scope["data_start_row"],
        "metric_id": metric_id,
    }
    return result


def _is_nan(value: Any) -> bool:
    return isinstance(value, float) and math.isnan(value)


def main() -> int:
    args = parse_args()
    spec_path = Path(args.spec).expanduser()
    if not spec_path.exists():
        raise CalcError(f"规格文件不存在：{spec_path}")
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    if not isinstance(spec, dict):
        raise CalcError("规格文件必须是 JSON 对象")
    metrics_spec = spec.get("metrics")
    if not isinstance(metrics_spec, list) or not metrics_spec:
        raise CalcError("规格文件缺少 metrics 数组")

    frame, scope = load_frame(spec)
    warnings = list(scope["warnings"])
    results = [evaluate(metric, frame, scope, warnings) for metric in metrics_spec]

    output = {
        "spec": str(spec_path),
        "scope": {key: value for key, value in scope.items() if key != "warnings"},
        "metrics": results,
        "warnings": warnings,
    }
    out_path = Path(args.out).expanduser()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        json.dumps(
            {
                "out": str(out_path),
                "row_count": scope["row_count"],
                "metrics": [
                    {"id": item["id"], "label": item["label"], "display": item.get("display", item["value"]), "unit": item["unit"]}
                    for item in results
                ],
                "warnings": warnings,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except CalcError as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(2)
