#!/usr/bin/env python3
"""Word 报表渲染：替换 {{占位符}}、展开 {{table:key}} 明细表、写留痕页脚。

用法：
    uv run scripts/render_docx.py --template 周报模板.docx --data data.json --out 周报.docx \
        --meta '{"template_version":"v3","run_id":"r-001"}'
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

PLACEHOLDER = re.compile(r"\{\{\s*([A-Za-z0-9_.\-]+)\s*\}\}")
TABLE_PLACEHOLDER = re.compile(r"^\s*\{\{\s*table:([A-Za-z0-9_.\-]+)\s*\}\}\s*$")


class RenderError(RuntimeError):
    """可直接面向用户解释的渲染失败。"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="按 Word 模板渲染报表")
    parser.add_argument("--template", required=True)
    parser.add_argument("--data", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--meta", default="{}", help="JSON 字符串或 JSON 文件路径")
    parser.add_argument("--allow-missing", action="store_true", help="允许残留占位符（默认禁止）")
    parser.add_argument("--no-footer", action="store_true", help="不写留痕页脚")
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


def format_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "是" if value else "否"
    if isinstance(value, float):
        if value.is_integer():
            return f"{int(value):,}"
        return f"{value:,.4f}".rstrip("0").rstrip(".")
    if isinstance(value, int):
        return f"{value:,}"
    if isinstance(value, list):
        return "、".join(format_value(item) for item in value)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def substitute(text: str, data: Any, missing: set[str]) -> str:
    def replace(match: re.Match[str]) -> str:
        key = match.group(1)
        value = lookup(data, key)
        if value is None:
            missing.add(key)
            return match.group(0)
        return format_value(value)

    return PLACEHOLDER.sub(replace, text)


def replace_in_paragraph(paragraph, data: Any, missing: set[str]) -> None:
    if not paragraph.runs:
        if "{{" in paragraph.text:
            paragraph.text = substitute(paragraph.text, data, missing)
        return
    full = "".join(run.text for run in paragraph.runs)
    if "{{" not in full:
        return
    updated = substitute(full, data, missing)
    paragraph.runs[0].text = updated
    for run in paragraph.runs[1:]:
        run.text = ""


def iterate_paragraphs(document):
    for paragraph in document.paragraphs:
        yield paragraph
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    yield paragraph
    for section in document.sections:
        containers = [section.header, section.footer, section.first_page_header, section.first_page_footer]
        for container in containers:
            if container is None:
                continue
            for paragraph in container.paragraphs:
                yield paragraph
            for table in container.tables:
                for row in table.rows:
                    for cell in row.cells:
                        for paragraph in cell.paragraphs:
                            yield paragraph


def expand_tables(document, data: Any, missing: set[str]) -> int:
    """把形如 {{table:key}} 的独立段落替换成真实表格。"""
    expanded = 0
    for paragraph in list(document.paragraphs):
        match = TABLE_PLACEHOLDER.match(paragraph.text)
        if not match:
            continue
        key = match.group(1)
        rows = lookup(data, key)
        if not isinstance(rows, list) or not rows or not isinstance(rows[0], dict):
            raise RenderError(f"表格数据 {{table:{key}}} 不是非空对象数组")
        columns = list(rows[0].keys())
        table = document.add_table(rows=1, cols=len(columns))
        try:
            table.style = "Table Grid"
        except Exception:  # noqa: BLE001
            pass
        for index, column in enumerate(columns):
            cell = table.rows[0].cells[index]
            cell.text = ""
            run = cell.paragraphs[0].add_run(str(column))
            run.bold = True
        for item in rows:
            cells = table.add_row().cells
            for index, column in enumerate(columns):
                cells[index].text = format_value(item.get(column))
        paragraph._p.addnext(table._tbl)
        paragraph._p.getparent().remove(paragraph._p)
        expanded += 1
    return expanded


def write_footer(document, meta: dict[str, Any]) -> None:
    fingerprint = str(meta.get("file_sha256") or meta.get("fingerprint") or "")[:8] or "unknown"
    line = (
        f"模板版本 {meta.get('template_version', '未标注')} ｜ "
        f"数据指纹 {fingerprint} ｜ "
        f"run_id {meta.get('run_id', '未标注')} ｜ "
        f"生成于 {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    )
    for section in document.sections:
        footer = section.footer
        paragraph = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
        if paragraph.text.strip():
            paragraph = footer.add_paragraph()
        run = paragraph.add_run(line)
        size = document.styles["Normal"].font.size
        if size is not None:
            run.font.size = size


def main() -> int:
    args = parse_args()
    try:
        import docx
    except ImportError as exc:  # pragma: no cover
        raise RenderError("沙箱缺少 python-docx，请先扩展沙箱镜像") from exc

    template = Path(args.template)
    if not template.exists():
        raise RenderError(f"模板不存在：{template}")
    if template.suffix.lower() != ".docx":
        raise RenderError(f"模板必须是 .docx：{template.suffix}")

    data = load_json(args.data)
    meta = load_json(args.meta) if args.meta else {}
    if not isinstance(meta, dict):
        raise RenderError("--meta 必须是 JSON 对象")

    document = docx.Document(str(template))
    missing: set[str] = set()

    expanded = expand_tables(document, data, missing)
    for paragraph in iterate_paragraphs(document):
        replace_in_paragraph(paragraph, data, missing)

    if not args.no_footer:
        write_footer(document, meta)

    if missing and not args.allow_missing:
        print(
            json.dumps(
                {"error": "模板占位符未解析，未生成文件", "missing": sorted(missing)},
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        return 2

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    document.save(str(out_path))
    print(
        json.dumps(
            {
                "out": str(out_path),
                "size_bytes": out_path.stat().st_size,
                "expanded_tables": expanded,
                "unresolved": sorted(missing),
                "missing": sorted(missing),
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
