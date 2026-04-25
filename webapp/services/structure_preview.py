from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from paper_format_normalizer.conversion import prepare_phase1_input
from paper_format_normalizer.parse import (
    ParsedBodyParagraph,
    ParsedBodyTable,
    ParsedFooter,
    ParsedHeader,
    parse_docx,
)


@dataclass(frozen=True)
class StructurePreviewResult:
    summary_path: Path
    data: dict[str, object]


def build_structure_preview(
    document_path: Path,
    output_dir: Path,
) -> StructurePreviewResult:
    working_input = prepare_phase1_input(document_path)
    parsed = parse_docx(working_input)

    body_paragraphs = [
        item for item in parsed.body_items if isinstance(item, ParsedBodyParagraph)
    ]
    body_tables = [item for item in parsed.body_items if isinstance(item, ParsedBodyTable)]

    style_counter = Counter(
        paragraph.style_name or "<none>"
        for paragraph in body_paragraphs
    )
    dominant_style = style_counter.most_common(1)[0][0] if style_counter else None
    title_candidates = [
        {
            "text": paragraph.text,
            "style_name": paragraph.style_name or "",
        }
        for paragraph in body_paragraphs
        if paragraph.style_name and paragraph.style_name != dominant_style
    ]

    data = {
        "input_name": document_path.name,
        "working_input_name": working_input.name,
        "paragraph_count": len(body_paragraphs),
        "table_count": len(body_tables),
        "header_count": len(parsed.headers),
        "footer_count": len(parsed.footers),
        "title_candidates": title_candidates,
        "headers": [_build_header_footer_entry(header) for header in parsed.headers],
        "footers": [_build_header_footer_entry(footer) for footer in parsed.footers],
        "header_summary": _build_header_footer_summary(parsed.headers),
        "footer_summary": _build_header_footer_summary(parsed.footers),
        "tables": [
            _build_table_entry(index, table) for index, table in enumerate(body_tables)
        ],
        "table_summary": _build_table_summary(body_tables),
        "style_distribution": [
            {
                "style_name": style_name,
                "count": count,
                "ratio": round(count / len(body_paragraphs), 4),
            }
            for style_name, count in style_counter.most_common()
        ],
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    summary_path = output_dir / "document_structure_summary.json"
    summary_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8-sig",
    )
    return StructurePreviewResult(summary_path=summary_path, data=data)


def _build_header_footer_entry(
    entry: ParsedHeader | ParsedFooter,
) -> dict[str, object]:
    paragraphs = [
        item for item in entry.items if isinstance(item, ParsedBodyParagraph)
    ]
    tables = [item for item in entry.items if isinstance(item, ParsedBodyTable)]
    text_preview = [paragraph.text for paragraph in paragraphs if paragraph.text][:3]
    table_shapes = [
        f"{len(table.rows)}x{len(table.rows[0]) if table.rows else 0}"
        for table in tables
    ]
    return {
        "variant": entry.variant,
        "section_indices": list(entry.section_indices),
        "item_count": len(entry.items),
        "paragraph_count": len(paragraphs),
        "table_count": len(tables),
        "text_preview": text_preview,
        "table_shapes": table_shapes,
    }


def _build_header_footer_summary(
    entries: tuple[ParsedHeader, ...] | tuple[ParsedFooter, ...],
) -> dict[str, object]:
    paragraph_count = 0
    table_count = 0
    variants: list[str] = []
    for entry in entries:
        if entry.variant not in variants:
            variants.append(entry.variant)
        paragraph_count += sum(
            1 for item in entry.items if isinstance(item, ParsedBodyParagraph)
        )
        table_count += sum(
            1 for item in entry.items if isinstance(item, ParsedBodyTable)
        )
    return {
        "count": len(entries),
        "variants": variants,
        "paragraph_count": paragraph_count,
        "table_count": table_count,
    }


def _build_table_entry(index: int, table: ParsedBodyTable) -> dict[str, object]:
    row_count = len(table.rows)
    column_count = len(table.rows[0]) if table.rows else 0
    cell_count = sum(len(row) for row in table.rows)
    return {
        "index": index,
        "row_count": row_count,
        "column_count": column_count,
        "cell_count": cell_count,
        "first_row_preview": list(table.rows[0]) if table.rows else [],
    }


def _build_table_summary(
    tables: list[ParsedBodyTable],
) -> dict[str, int]:
    return {
        "count": len(tables),
        "total_rows": sum(len(table.rows) for table in tables),
        "total_cells": sum(sum(len(row) for row in table.rows) for table in tables),
        "max_columns": max(
            (len(table.rows[0]) if table.rows else 0 for table in tables),
            default=0,
        ),
    }
