#!/usr/bin/env python3
"""Excel 报表渲染：填充 {{占位符}} 与命名单元格，保留公式与版式。

用法：
    uv run scripts/render_xlsx.py --template 月报模板.xlsx --data data.json --out 月报.xlsx \
        --meta '{"template_version":"v3","run_id":"r-001"}'
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any

PLACEHOLDER = re.compile(r"^\s*\{\{\s*([A-Za-z0-9_.\-]+)\s*\}\}\s*$")
INLINE = re.compile(r"\{\{\s*([A-Za-z0-9_.\-]+)\s*\}\}")
MAX_CELLS = 2_000_000


class RenderError(RuntimeError):
    """可直接面向用户解释的渲染失败。"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="按 Excel 模板渲染报表")
    parser.add_argument("--template", required=True)
    parser.add_argument("--data", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--meta", default="{}")
    parser.add_argument("--sheet", action="append", default=[], help="只填充指定 Sheet，可重复")
    parser.add_argument("--allow-missing", action="store_true")
    return parser.parse_args()


def load_json(source: str) -> Any:
    path = Path(source)
    if path.exists() and path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return json.loads(source)


def lookup(data: Any, dotted: str) -> Any:
    current = data
    for part in dotted.split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
        elif isinstance(current, list) and part.isdigit() and int(part) < len(current):
            current = current[int(part)]
        else:
            return None
    return current


def write_value(cell, value: Any, meta: dict[str, Any]) -> None:
    """写入值，尽量保留单元格既有数字格式。"""
    if isinstance(value, (datetime, date)):
        cell.value = value
        if not cell.number_format or cell.number_format == "General":
            cell.number_format = "yyyy-mm-dd"
        return
    if isinstance(value, bool):
        cell.value = value
        return
    if isinstance(value, (int, float)):
        cell.value = value
        if cell.number_format in (None, "General") and isinstance(value, float):
            cell.number_format = "#,##0.00"
        return
    if isinstance(value, list):
        cell.value = "、".join(str(item) for item in value)
        return
    if isinstance(value, dict):
        cell.value = json.dumps(value, ensure_ascii=False)
        return
    cell.value = "" if value is None else str(value)


def fill_names(workbook, names: dict[str, Any], meta: dict[str, Any], missing: set[str]) -> int:
    filled = 0
    try:
        defined = dict(workbook.defined_names)
    except Exception:  # noqa: BLE001
        return 0
    for name, value in names.items():
        entry = defined.get(name)
        if entry is None:
            missing.add(f"name:{name}")
            continue
        try:
            destinations = list(entry.destinations)
        except Exception:  # noqa: BLE001
            missing.add(f"name:{name}")
            continue
        for sheet_title, coordinate in destinations:
            if sheet_title not in workbook.sheetnames:
                continue
            write_value(workbook[sheet_title][coordinate], value, meta)
            filled += 1
    return filled


def main() -> int:
    args = parse_args()
    try:
        import openpyxl
    except ImportError as exc:  # pragma: no cover
        raise RenderError("沙箱缺少 openpyxl，请先扩展沙箱镜像") from exc

    template = Path(args.template)
    if not template.exists():
        raise RenderError(f"模板不存在：{template}")
    if template.suffix.lower() not in (".xlsx", ".xlsm"):
        raise RenderError(f"模板必须是 .xlsx/.xlsm：{template.suffix}")

    data = load_json(args.data)
    if not isinstance(data, dict):
        raise RenderError("数据文件必须是 JSON 对象")
    meta = load_json(args.meta) if args.meta else {}
    if not isinstance(meta, dict):
        raise RenderError("--meta 必须是 JSON 对象")

    workbook = openpyxl.load_workbook(template, data_only=False, keep_links=False)
    targets = [name for name in (args.sheet or []) if name]
    unknown = [name for name in targets if name not in workbook.sheetnames]
    if unknown:
        raise RenderError(f"Sheet 不存在：{'、'.join(unknown)}；可用：{'、'.join(workbook.sheetnames)}")

    missing: set[str] = set()
    replaced = 0
    scanned = 0
    for worksheet in workbook.worksheets:
        if targets and worksheet.title not in targets:
            continue
        for row in worksheet.iter_rows():
            for cell in row:
                scanned += 1
                if scanned > MAX_CELLS:
                    raise RenderError("模板单元格数量超过上限，请拆分模板")
                if not isinstance(cell.value, str) or "{{" not in cell.value:
                    continue
                text = cell.value
                exact = PLACEHOLDER.match(text)
                if exact:
                    key = exact.group(1)
                    value = lookup(data, key)
                    if value is None:
                        missing.add(key)
                        continue
                    write_value(cell, value, meta)
                    replaced += 1
                    continue

                def replace(match: re.Match[str]) -> str:
                    key = match.group(1)
                    value = lookup(data, key)
                    if value is None:
                        missing.add(key)
                        return match.group(0)
                    if isinstance(value, (datetime, date)):
                        return value.isoformat()
                    if isinstance(value, float):
                        return f"{value:,.4f}".rstrip("0").rstrip(".")
                    return str(value)

                cell.value = INLINE.sub(replace, text)
                replaced += 1

    names = data.get("__names__")
    if isinstance(names, dict):
        replaced += fill_names(workbook, names, meta, missing)

    if missing and not args.allow_missing:
        print(
            json.dumps({"error": "模板占位符未解析，未生成文件", "missing": sorted(missing)}, ensure_ascii=False),
            file=sys.stderr,
        )
        return 2

    trace = (
        f"模板版本 {meta.get('template_version', '未标注')}｜"
        f"数据指纹 {str(meta.get('file_sha256') or '')[:8] or 'unknown'}｜"
        f"run_id {meta.get('run_id', '未标注')}｜"
        f"生成于 {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    )
    workbook.properties.description = trace
    workbook.properties.title = str(meta.get("title") or workbook.properties.title or "")

    try:
        workbook.calculation = openpyxl.workbook.properties.CalcProperties(fullCalcOnLoad=True)
    except Exception:  # noqa: BLE001
        workbook.calculation.fullCalcOnLoad = True

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(out_path)
    print(
        json.dumps(
            {
                "out": str(out_path),
                "size_bytes": out_path.stat().st_size,
                "replaced": replaced,
                "missing": sorted(missing),
                "trace": trace,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except RenderError as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(2)
