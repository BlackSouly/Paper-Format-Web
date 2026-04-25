from pathlib import Path

from tests.test_normalize import (
    build_header_footer_variant_docx,
    build_normalization_sample_docx,
    build_sample_docx,
)
from webapp.services.structure_preview import build_structure_preview


def test_build_structure_preview_returns_expected_top_level_keys(tmp_path: Path) -> None:
    document_path = build_normalization_sample_docx(tmp_path / "paper.docx")

    preview = build_structure_preview(document_path, tmp_path)

    assert preview.summary_path.is_file()
    assert preview.data["input_name"] == "paper.docx"
    assert "paragraph_count" in preview.data
    assert "table_count" in preview.data
    assert "title_candidates" in preview.data
    assert "headers" in preview.data
    assert "footers" in preview.data
    assert "header_summary" in preview.data
    assert "footer_summary" in preview.data
    assert "tables" in preview.data
    assert "table_summary" in preview.data
    assert "style_distribution" in preview.data


def test_build_structure_preview_writes_json_summary(tmp_path: Path) -> None:
    document_path = build_normalization_sample_docx(tmp_path / "paper.docx")

    preview = build_structure_preview(document_path, tmp_path)
    payload = preview.summary_path.read_text(encoding="utf-8-sig")

    assert preview.summary_path.name == "document_structure_summary.json"
    assert '"input_name": "paper.docx"' in payload


def test_build_structure_preview_summarizes_header_and_footer_variants(tmp_path: Path) -> None:
    document_path = build_header_footer_variant_docx(tmp_path / "variants.docx")

    preview = build_structure_preview(document_path, tmp_path)

    assert preview.data["header_summary"] == {
        "count": 3,
        "variants": ["default", "first_page", "even_page"],
        "paragraph_count": 3,
        "table_count": 0,
    }
    assert preview.data["footer_summary"] == {
        "count": 3,
        "variants": ["default", "first_page", "even_page"],
        "paragraph_count": 3,
        "table_count": 0,
    }
    assert preview.data["headers"][0]["text_preview"] == ["Shared header"]
    assert preview.data["footers"][1]["text_preview"] == ["Section 1 first-page footer"]


def test_build_structure_preview_summarizes_tables_and_styles(tmp_path: Path) -> None:
    document_path = build_sample_docx(tmp_path / "sample.docx")

    preview = build_structure_preview(document_path, tmp_path)

    assert preview.data["table_summary"] == {
        "count": 1,
        "total_rows": 2,
        "total_cells": 4,
        "max_columns": 2,
    }
    assert preview.data["tables"][0]["column_count"] == 2
    assert preview.data["tables"][0]["cell_count"] == 4
    assert preview.data["tables"][0]["first_row_preview"] == ["Cell 1", "Cell 2"]
    assert preview.data["style_distribution"][0] == {
        "style_name": "Normal",
        "count": 2,
        "ratio": 1.0,
    }


def test_structure_preview_template_mentions_new_summary_sections() -> None:
    template_path = (
        Path(__file__).resolve().parents[1]
        / "webapp"
        / "templates"
        / "structure_preview.html"
    )
    template = template_path.read_text(encoding="utf-8")

    assert "页眉页脚摘要" in template
    assert "表格摘要" in template
    assert "样式分布" in template
    assert "JSON 字段说明" in template
    assert "JSON 字段示例" in template
    assert "它不是正式的标题层级识别结果" in template
