#!/usr/bin/env python3
"""生成 Excel 结构画像：只读，不修改原始文件。

用法：
    uv run scripts/profile_workbook.py --file data.xlsx --out profile.json
    uv run scripts/profile_workbook.py --file data.xlsx --sheet 产量 --max-sample 3
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any

MAX_BYTES = 50 * 1024 * 1024
MAX_ROWS_HINT = 500_000
MAX_HEADER_SCAN = 12
MAX_HEADER_LEVELS = 4
NOTE_MIN_LEN = 24
SAMPLE_TEXT_LIMIT = 40

TOTAL_KEYWORDS = ("合计", "小计", "总计", "汇总", "累计", "平均")
NOTE_PREFIXES = ("注", "说明", "口径", "备注", "*", "★")
DATE_PATTERN = re.compile(r"^\d{4}[-/年.]\d{1,2}([-/月.]\d{1,2}日?)?$")


class ProfileError(RuntimeError):
    """可直接面向用户解释的画像失败。"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="生成 Excel 结构画像 JSON")
    parser.add_argument("--file", required=True, help="Excel 文件路径")
    parser.add_argument("--out", default="", help="画像输出路径，默认与输入同目录")
    parser.add_argument("--sheet", action="append", default=[], help="只处理指定 Sheet，可重复")
    parser.add_argument("--max-sample", type=int, default=5, help="每列/每表样本行数上限")
    parser.add_argument("--max-rows", type=int, default=MAX_ROWS_HINT, help="单表行数上限")
    return parser.parse_args()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalize_cell(value: Any) -> Any:
    """把单元格值压成可 JSON 序列化的形态，长文本截断。"""
    if value is None:
        return None
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str):
        text = value.replace("\u3000", " ").strip()
        if len(text) > SAMPLE_TEXT_LIMIT:
            return text[: SAMPLE_TEXT_LIMIT - 1] + "…"
        return text
    return value


def classify_cell(value: Any) -> str:
    if value is None or (isinstance(value, str) and not value.strip()):
        return "empty"
    if isinstance(value, bool):
        return "text"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, (datetime, date)):
        return "datetime"
    if isinstance(value, str):
        if DATE_PATTERN.match(value.strip()):
            return "datetime"
        try:
            float(value.replace(",", "").replace("，", ""))
        except ValueError:
            return "text"
        return "number"
    return "text"


def is_blank_row(row: list[Any]) -> bool:
    return all(cell is None or (isinstance(cell, str) and not cell.strip()) for cell in row)


def is_header_row(row: list[Any]) -> bool:
    """表头行判定：以短文本为主，且不含日期型单元格（日期一出现即进入数据区）。"""
    filled = [cell for cell in row if cell is not None and str(cell).strip() != ""]
    if len(filled) < 2:
        return False
    kinds = [classify_cell(cell) for cell in filled]
    if "datetime" in kinds:
        return False
    text_ratio = kinds.count("text") / len(kinds)
    if text_ratio < 0.8:
        return False
    return all(len(str(cell).strip()) <= 30 for cell in filled)


def detect_header(rows: list[list[Any]]) -> tuple[list[int], list[str]]:
    """从顶部若干行里识别表头块，返回表头行号与列名。

    规则：从首个非空行起，连续满足「短文本为主、无日期单元格」的行视为表头，
    最多 MAX_HEADER_LEVELS 层；遇到第一条数据行立即停止。
    """
    header_rows: list[int] = []
    for index in range(min(MAX_HEADER_SCAN, len(rows))):
        row = rows[index]
        if is_blank_row(row):
            if header_rows:
                break
            continue
        if is_header_row(row):
            header_rows.append(index)
            if len(header_rows) >= MAX_HEADER_LEVELS:
                break
            continue
        if header_rows:
            break
    return header_rows, build_column_names(rows, header_rows)


def cell_text(value: Any) -> str:
    """表头单元格转文本；空值与 NaN 都视为空。"""
    if value is None:
        return ""
    if isinstance(value, float) and value != value:  # NaN
        return ""
    return str(value).replace("\n", " ").strip()


def build_column_names(rows: list[list[Any]], header_rows: list[int]) -> list[str]:
    """把多层表头压成单层列名，横向沿用合并单元格的左侧值。"""
    if not header_rows:
        return []
    width = max(len(rows[index]) for index in header_rows)
    names: list[str] = []
    for column in range(width):
        parts: list[str] = []
        for row_index in header_rows:
            row = rows[row_index]
            text = cell_text(row[column] if column < len(row) else None)
            if text and (not parts or parts[-1] != text):
                parts.append(text)
        names.append("_".join(parts))
    return dedupe_names(names)


def dedupe_names(names: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    result: list[str] = []
    for index, name in enumerate(names):
        base = name or f"column_{index + 1}"
        count = seen.get(base, 0) + 1
        seen[base] = count
        result.append(base if count == 1 else f"{base}__{count}")
    return result


def column_profile(name: str, values: list[Any], max_sample: int) -> dict[str, Any]:
    filled = [value for value in values if classify_cell(value) != "empty"]
    kinds: dict[str, int] = {}
    for value in filled:
        kinds[classify_cell(value)] = kinds.get(classify_cell(value), 0) + 1
    dominant = max(kinds, key=kinds.get) if kinds else "empty"
    if len(kinds) > 1 and dominant != "empty":
        non_dominant = sum(count for kind, count in kinds.items() if kind != dominant)
        if filled and non_dominant / len(filled) > 0.05:
            dominant = "mixed"
    samples = [normalize_cell(value) for value in filled[: max(0, max_sample)]]
    return {
        "name": name,
        "dtype": dominant,
        "non_null": len(filled),
        "null_ratio": round(1 - len(filled) / len(values), 4) if values else 1.0,
        "kind_counts": kinds,
        "sample": samples,
    }


def find_total_rows(rows: list[list[Any]], names: list[str], data_start: int) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    for offset, row in enumerate(rows[data_start:], start=data_start):
        texts = [str(cell).strip() for cell in row if isinstance(cell, str)]
        if not texts:
            continue
        for keyword in TOTAL_KEYWORDS:
            if any(text == keyword or text.startswith(keyword) for text in texts):
                hits.append({"row": offset, "reason": f"含合计类关键词「{keyword}」", "values": [normalize_cell(c) for c in row[: len(names)]]})
                break
    return hits


def find_notes(rows: list[list[Any]]) -> list[dict[str, Any]]:
    notes: list[dict[str, Any]] = []
    for row_index, row in enumerate(rows):
        for column, cell in enumerate(row):
            if not isinstance(cell, str):
                continue
            text = cell.strip()
            if len(text) >= NOTE_MIN_LEN or text.startswith(NOTE_PREFIXES):
                notes.append({"row": row_index, "column": column, "text": text[:200]})
    return notes[:20]


def profile_sheet(worksheet, max_sample: int, max_rows: int) -> dict[str, Any]:
    rows: list[list[Any]] = []
    for row in worksheet.iter_rows(values_only=True):
        rows.append(list(row))
        if len(rows) > max_rows:
            raise ProfileError(f"Sheet「{worksheet.title}」行数超过上限 {max_rows}，请拆分后再分析")
    header_rows, names = detect_header(rows)
    data_start = (header_rows[-1] + 1) if header_rows else 0
    data_rows = rows[data_start:] if header_rows else []
    width = len(names) or max((len(row) for row in rows), default=0)
    columns = []
    for column in range(width):
        values = [(row[column] if column < len(row) else None) for row in data_rows]
        columns.append(column_profile(names[column] if column < len(names) else f"column_{column + 1}", values, max_sample))
    dropped = [item["name"] for item in columns if item["dtype"] == "empty" and item["name"].startswith("column_")]
    columns = [item for item in columns if not (item["dtype"] == "empty" and item["name"].startswith("column_"))]
    note_columns = [
        item["name"]
        for item in columns
        if item["null_ratio"] == 1.0 and (item["name"].startswith(NOTE_PREFIXES) or len(item["name"]) >= NOTE_MIN_LEN)
    ]
    columns = [item for item in columns if item["name"] not in note_columns]
    sample_rows = [
        [normalize_cell(cell) for cell in row[:width]]
        for row in data_rows[: max(0, max_sample)]
    ]
    warnings: list[str] = []
    if not header_rows:
        warnings.append("未能识别表头，请人工确认首行是否为标题或空白")
    if data_rows and all(is_blank_row(row) for row in data_rows):
        warnings.append("表头之下没有数据行")
    if any(not name for name in names):
        warnings.append("存在空白表头列，已按位置命名")
    if dropped:
        warnings.append(f"已忽略无表头且整列为空的尾部列：{'、'.join(dropped[:8])}")
    if note_columns:
        warnings.append(f"识别到疑似口径备注列（无数据，未纳入字段清单）：{'、'.join(note_columns[:3])}")
    return {
        "name": worksheet.title,
        "sheet_state": worksheet.sheet_state,
        "dimensions": worksheet.dimensions,
        "row_count": len(rows),
        "column_count": width,
        "merged_ranges": [str(item) for item in worksheet.merged_cells.ranges][:50],
        "header": {"rows": header_rows, "levels": len(header_rows), "names": [item["name"] for item in columns], "raw_names": names},
        "data_start_row": data_start,
        "columns": columns,
        "suspected_total_rows": find_total_rows(rows, names, data_start),
        "notes": find_notes(rows),
        "sample_rows": sample_rows,
        "warnings": warnings,
    }


def count_uncached_formulas(path: Path, value_workbook) -> dict[str, dict[str, int]]:
    """统计公式单元格及其缓存值缺失数量。

    公式表若从未被 Excel 重算保存，openpyxl 读到的值是 None，
    直接计算会把整列当空值，这是最常见的「表看着有数、算出来是空」根因。
    """
    import openpyxl

    stats: dict[str, dict[str, int]] = {}
    formula_workbook = openpyxl.load_workbook(path, data_only=False, read_only=False)
    try:
        for worksheet in formula_workbook.worksheets:
            value_sheet = value_workbook[worksheet.title]
            formulas = 0
            uncached = 0
            for row in worksheet.iter_rows():
                for cell in row:
                    if cell.data_type != "f":
                        continue
                    formulas += 1
                    if value_sheet[cell.coordinate].value is None:
                        uncached += 1
            if formulas:
                stats[worksheet.title] = {"formulas": formulas, "uncached": uncached}
    finally:
        formula_workbook.close()
    return stats


def main() -> int:
    args = parse_args()
    path = Path(args.file).expanduser()
    if not path.exists():
        raise ProfileError(f"文件不存在：{path}")
    if path.suffix.lower() not in (".xlsx", ".xlsm"):
        raise ProfileError(f"暂不支持 {path.suffix}，请用 Excel 另存为 .xlsx 后再上传")
    size = path.stat().st_size
    if size > MAX_BYTES:
        raise ProfileError(f"文件大小 {size / 1024 / 1024:.1f}MB 超过 50MB 上限，请拆分后再分析")

    try:
        import openpyxl
    except ImportError as exc:  # pragma: no cover
        raise ProfileError("沙箱缺少 openpyxl，请先扩展沙箱镜像") from exc

    try:
        workbook = openpyxl.load_workbook(path, data_only=True, read_only=False)
    except Exception as exc:  # noqa: BLE001
        raise ProfileError(f"无法打开工作簿：{exc}") from exc

    targets = [name for name in (args.sheet or []) if name]
    missing = [name for name in targets if name not in workbook.sheetnames]
    if missing:
        raise ProfileError(f"Sheet 不存在：{'、'.join(missing)}；可选：{'、'.join(workbook.sheetnames)}")

    sheets = []
    for worksheet in workbook.worksheets:
        if targets and worksheet.title not in targets:
            continue
        sheets.append(profile_sheet(worksheet, args.max_sample, args.max_rows))

    formula_stats: dict[str, dict[str, int]] = {}
    if size <= 20 * 1024 * 1024:
        try:
            formula_stats = count_uncached_formulas(path, workbook)
        except Exception as exc:  # noqa: BLE001
            formula_stats = {}
            for sheet in sheets:
                sheet["warnings"].append(f"公式缓存检查失败：{exc}")
    for sheet in sheets:
        stats = formula_stats.get(sheet["name"])
        if stats:
            sheet["formula_cells"] = stats
            if stats["uncached"]:
                sheet["warnings"].append(
                    f"有 {stats['uncached']} 个公式单元格没有缓存值（共 {stats['formulas']} 个公式），"
                    "计算结果可能为空，请让用户用 Excel 打开后重算保存再上传"
                )

    warnings = [f"{sheet['name']}: {item}" for sheet in sheets for item in sheet["warnings"]]
    result = {
        "file": str(path),
        "file_fingerprint": {"sha256": file_sha256(path), "size_bytes": size, "mtime": datetime.fromtimestamp(path.stat().st_mtime).isoformat()},
        "sheet_names": workbook.sheetnames,
        "profiled_sheets": [sheet["name"] for sheet in sheets],
        "sheets": sheets,
        "warnings": warnings,
    }

    out_path = Path(args.out) if args.out else path.with_suffix(".profile.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    summary = {
        "out": str(out_path),
        "sheets": [
            {"name": sheet["name"], "rows": sheet["row_count"], "columns": sheet["column_count"], "header_rows": sheet["header"]["rows"], "total_rows": len(sheet["suspected_total_rows"]), "notes": len(sheet["notes"])}
            for sheet in sheets
        ],
        "warnings": warnings,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ProfileError as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(2)

