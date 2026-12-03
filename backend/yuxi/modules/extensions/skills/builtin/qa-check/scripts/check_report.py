#!/usr/bin/env python3
"""交付前校验：勾稽、复算、残留扫描、数字溯源。

用法：
    uv run scripts/check_report.py --metrics metrics.json --report 周报.docx --out qa.json
    uv run scripts/check_report.py --metrics metrics.json --report 月报.xlsx --numbers error
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

REL_TOL = 0.005
ABS_TOL = 0.01
NUMBER = re.compile(r"(?<![\d.\-])[+-]?\d[\d,]*(?:\.\d+)?")
DATE_LIKE = re.compile(r"\d{4}[-/年]\d{1,2}(?:[-/月]\d{1,2}日?)?|\d{1,2}:\d{2}(?::\d{2})?")
PLACEHOLDER = re.compile(r"\{\{[^}]*\}\}")
ERROR_TOKENS = ("#DIV/0!", "#REF!", "#VALUE!", "#NAME?", "#N/A", "None", "nan", "NaN", "inf")
TRACE_SKIP_INT_RANGE = (1900, 2100)
TRACE_SKIP_SMALL_INT = 31


class CheckError(RuntimeError):
    """无法执行校验时抛出。"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="报表交付前校验")
    parser.add_argument("--metrics", required=True, help="metric-calc 输出的结果 JSON")
    parser.add_argument("--report", required=True, help="待校验的 docx / xlsx")
    parser.add_argument("--out", default="", help="校验报告输出路径")
    parser.add_argument("--numbers", choices=["off", "warn", "error"], default="warn", help="数字溯源等级")
    return parser.parse_args()


def close_enough(left: float, right: float) -> bool:
    if left == right:
        return True
    scale = max(abs(left), abs(right), 1e-9)
    return abs(left - right) <= max(ABS_TOL, REL_TOL * scale)


def collect_numbers(value: Any, bucket: list[float]) -> None:
    if isinstance(value, bool) or value is None:
        return
    if isinstance(value, (int, float)):
        if not (isinstance(value, float) and math.isnan(value)):
            bucket.append(float(value))
        return
    if isinstance(value, str):
        for match in NUMBER.finditer(value):
            try:
                bucket.append(float(match.group(0).replace(",", "")))
            except ValueError:
                continue
        return
    if isinstance(value, dict):
        for item in value.values():
            collect_numbers(item, bucket)
        return
    if isinstance(value, list):
        for item in value:
            collect_numbers(item, bucket)


def read_report_text(path: Path) -> tuple[str, list[str]]:
    suffix = path.suffix.lower()
    texts: list[str] = []
    notes: list[str] = []
    if suffix == ".docx":
        import docx

        document = docx.Document(str(path))
        for paragraph in document.paragraphs:
            texts.append(paragraph.text)
        for table in document.tables:
            for row in table.rows:
                for cell in row.cells:
                    texts.append(cell.text)
        for section in document.sections:
            for container in (section.header, section.footer):
                if container is not None:
                    texts.extend(paragraph.text for paragraph in container.paragraphs)
    elif suffix in (".xlsx", ".xlsm"):
        import openpyxl

        workbook = openpyxl.load_workbook(path, data_only=False)
        formulas = 0
        for worksheet in workbook.worksheets:
            for row in worksheet.iter_rows():
                for cell in row:
                    if isinstance(cell.value, str) and cell.value.startswith("="):
                        formulas += 1
                        continue
                    if cell.value is not None:
                        texts.append(str(cell.value))
        if formulas:
            notes.append(f"报表含 {formulas} 个公式单元格，公式结果未参与溯源校验（需 Excel 计算后方可核对）")
    else:
        raise CheckError(f"不支持的报表类型：{suffix}，仅支持 docx/xlsx")
    return "\n".join(texts), notes


def check_placeholders(text: str) -> dict[str, Any]:
    found = PLACEHOLDER.findall(text)
    return {
        "id": "placeholders",
        "status": "fail" if found else "pass",
        "detail": f"残留占位符 {len(found)} 处：{'、'.join(sorted(set(found))[:10])}" if found else "无残留占位符",
    }


def check_error_tokens(text: str) -> dict[str, Any]:
    hits = [token for token in ERROR_TOKENS if token in text]
    return {
        "id": "error_tokens",
        "status": "fail" if hits else "pass",
        "detail": f"出现错误值：{'、'.join(hits)}" if hits else "无错误值",
    }


def check_metric_integrity(metrics: list[dict[str, Any]]) -> dict[str, Any]:
    problems: list[str] = []
    for metric in metrics:
        label = metric.get("label") or metric.get("id")
        metric_type = str(metric.get("type", ""))
        value = metric.get("value")
        if not isinstance(value, (int, float)):
            problems.append(f"{label}：缺少数值结果")
            continue
        if metric_type == "growth":
            numerator = metric.get("numerator")
            denominator = metric.get("denominator")
            if not isinstance(numerator, (int, float)) or not isinstance(denominator, (int, float)) or not denominator:
                problems.append(f"{label}：环比缺少分子或基期值，无法复算")
            else:
                expected = numerator / denominator - 1
                if not close_enough(expected, float(value)):
                    problems.append(f"{label}：环比复算不符，报告值 {value:.6f} 应为 {expected:.6f}")
        elif metric_type == "ratio":
            numerator = metric.get("numerator")
            denominator = metric.get("denominator")
            if not isinstance(numerator, (int, float)) or not isinstance(denominator, (int, float)) or not denominator:
                problems.append(f"{label}：比率缺少分子或分母")
            else:
                expected = numerator / denominator
                if not close_enough(expected, float(value)):
                    problems.append(f"{label}：比率复算不符，报告值 {value:.6f} 应为 {expected:.6f}")
        elif metric_type in ("sum_by", "mean_by", "count_by"):
            groups = metric.get("groups") or []
            if not groups:
                problems.append(f"{label}：分组结果为空")
                continue
            group_total = sum(float(item.get("value", 0)) for item in groups)
            if metric_type == "sum_by" and not close_enough(group_total, float(value)):
                problems.append(f"{label}：分组明细之和 {group_total:,.4f} 与合计 {float(value):,.4f} 不符")
            shares = [item.get("share") for item in groups if isinstance(item.get("share"), (int, float))]
            if shares and abs(sum(shares) - 1) > 0.01:
                problems.append(f"{label}：各组占比之和为 {sum(shares):.4f}，应为 1")
    return {
        "id": "metric_integrity",
        "status": "fail" if problems else "pass",
        "detail": problems if problems else "比率、环比与分组勾稽一致",
    }


def check_unit_and_sample(metrics: list[dict[str, Any]]) -> dict[str, Any]:
    problems: list[str] = []
    for metric in metrics:
        label = metric.get("label") or metric.get("id")
        if not str(metric.get("unit") or "").strip():
            problems.append(f"{label}：未声明单位")
        sample = metric.get("sample_size")
        if not isinstance(sample, (int, float)) or sample <= 0:
            problems.append(f"{label}：样本量为 0 或缺失")
    return {
        "id": "unit_and_sample",
        "status": "fail" if problems else "pass",
        "detail": problems if problems else "单位与样本量齐备",
    }


def check_number_traceability(text: str, allowed: list[float], mode: str) -> dict[str, Any]:
    if mode == "off":
        return {"id": "number_traceability", "status": "pass", "detail": "已关闭数字溯源校验"}
    cleaned = DATE_LIKE.sub(" ", text)
    unmatched: list[str] = []
    for raw in NUMBER.findall(cleaned):
        token = raw.replace(",", "")
        try:
            number = float(token)
        except ValueError:
            continue
        if number == int(number):
            integer = int(number)
            if TRACE_SKIP_INT_RANGE[0] <= integer <= TRACE_SKIP_INT_RANGE[1] or 0 <= integer <= TRACE_SKIP_SMALL_INT:
                continue
        if any(close_enough(number, value) for value in allowed):
            continue
        unmatched.append(raw)
    if not unmatched:
        return {"id": "number_traceability", "status": "pass", "detail": "报表数字均可在结果 JSON 中找到出处"}
    unique = sorted(set(unmatched))
    return {
        "id": "number_traceability",
        "status": "fail" if mode == "error" else "warn",
        "detail": f"{len(unique)} 个数字未在结果中找到出处：{'、'.join(unique[:15])}",
    }


def main() -> int:
    args = parse_args()
    metrics_path = Path(args.metrics)
    report_path = Path(args.report)
    if not metrics_path.exists():
        raise CheckError(f"结果文件不存在：{metrics_path}")
    if not report_path.exists():
        raise CheckError(f"报表文件不存在：{report_path}")

    payload = json.loads(metrics_path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise CheckError("结果文件必须是 JSON 对象（metric-calc 的输出）")
    metrics = payload.get("metrics") or []
    if not isinstance(metrics, list):
        raise CheckError("结果文件缺少 metrics 数组")

    text, notes = read_report_text(report_path)
    allowed: list[float] = []
    collect_numbers(metrics, allowed)
    collect_numbers(payload.get("scope"), allowed)
    # 比率与环比常以百分数呈现，把 ×100 后的值也纳入出处集合。
    for metric in metrics:
        if metric.get("type") in ("ratio", "growth") and isinstance(metric.get("value"), (int, float)):
            allowed.append(float(metric["value"]) * 100)

    checks = [
        check_placeholders(text),
        check_error_tokens(text),
        check_metric_integrity(metrics),
        check_unit_and_sample(metrics),
        check_number_traceability(text, allowed, args.numbers),
    ]
    failures = [check for check in checks if check["status"] == "fail"]
    result = {
        "report": str(report_path),
        "metrics": str(metrics_path),
        "verdict": "fail" if failures else "pass",
        "checks": checks,
        "notes": notes,
        "metric_count": len(metrics),
    }

    out_path = Path(args.out) if args.out else report_path.with_suffix(".qa.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if failures else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except CheckError as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(2)
