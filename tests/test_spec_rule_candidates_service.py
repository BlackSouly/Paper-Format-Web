from pathlib import Path

import pytest
from docx import Document

from webapp.services.spec_rule_candidates import extract_rule_candidates


def _build_spec_docx(path: Path) -> Path:
    document = Document()
    document.add_paragraph("页面设置：上边距2.54cm，下边距2.54cm，左边距3.18cm，右边距3.18cm。")
    document.add_paragraph("正文采用宋体小四，首行缩进2字符，1.5倍行距。")
    document.add_paragraph("一级标题居中，黑体三号。")
    document.add_paragraph("表格内文字加粗，使用宋体五号。")
    document.add_paragraph("页眉采用宋体五号，页脚设置页码。")
    document.add_paragraph("修改报告需要输出object_id、location、before、after 字段。")
    document.save(path)
    return path


def test_extract_rule_candidates_groups_candidates_by_domain(tmp_path: Path) -> None:
    spec_path = _build_spec_docx(tmp_path / "spec.docx")

    result = extract_rule_candidates(spec_path, tmp_path)

    assert result.summary_path.is_file()
    assert result.data["input_name"] == "spec.docx"
    assert result.data["candidate_count"] == 8
    assert result.data["document_rules"]
    assert result.data["paragraph_rules"]
    assert result.data["numbering_rules"]
    assert result.data["table_rules"]
    assert result.data["special_object_rules"]
    assert result.data["report_schema"]


def test_extract_rule_candidates_includes_candidate_metadata(tmp_path: Path) -> None:
    spec_path = _build_spec_docx(tmp_path / "spec.docx")

    result = extract_rule_candidates(spec_path, tmp_path)
    document_candidate = result.data["document_rules"][0]
    paragraph_candidate = result.data["paragraph_rules"][0]
    title_candidate = result.data["paragraph_rules"][1]
    table_candidate = result.data["table_rules"][0]
    special_candidate = result.data["special_object_rules"][0]
    domain_summary = next(
        item for item in result.data["domain_summary"] if item["domain"] == "paragraph_rules"
    )

    assert result.data["metadata"]["supported_input"] == ".docx"

    assert document_candidate["suggested_property"] == "page_margin_top"
    assert document_candidate["suggested_value"] == "2.54cm"
    assert document_candidate["suggestion_source"] == "explicit_terminology_mapping:上边距2.54cm"
    assert document_candidate["suggestion_confidence_label"] == "确定性建议"
    assert document_candidate["candidate_property"] == "page_margin_top"
    assert document_candidate["candidate_value"] == "2.54cm"

    assert paragraph_candidate["selected"] is False
    assert paragraph_candidate["target_domain_label"] == "段落级规则"
    assert paragraph_candidate["suggested_property"] == "font_name"
    assert paragraph_candidate["suggested_value"] == "SimSun"
    assert paragraph_candidate["suggestion_source"] == "explicit_terminology_mapping:宋体"
    assert paragraph_candidate["suggestion_confidence_label"] == "确定性建议"
    assert paragraph_candidate["candidate_property"] == "font_name"
    assert paragraph_candidate["candidate_value"] == "SimSun"
    assert paragraph_candidate["source_paragraph_index"] == 2
    assert paragraph_candidate["matched_keywords"] == ["正文"]

    assert title_candidate["source_paragraph_index"] == 3
    assert title_candidate["matched_keywords"] == ["标题"]
    assert title_candidate["suggested_property"] == "alignment"
    assert title_candidate["suggested_value"] == "center"
    assert title_candidate["suggestion_source"] == "explicit_terminology_mapping:居中"
    assert title_candidate["candidate_property"] == "alignment"
    assert title_candidate["candidate_value"] == "center"

    assert table_candidate["suggested_property"] == "bold"
    assert table_candidate["suggested_value"] == "true"
    assert table_candidate["candidate_property"] == "bold"
    assert table_candidate["candidate_value"] == "true"

    assert domain_summary["label"] == "段落级规则"
    assert domain_summary["count"] == 2
    assert domain_summary["matched_keywords"] == ["正文", "标题"]

    assert special_candidate["source_paragraph_index"] == 5
    assert special_candidate["matched_keywords"] == ["页眉", "页脚"]
    assert special_candidate["suggested_property"] == "font_name"
    assert special_candidate["suggested_value"] == "SimSun"


def test_extract_rule_candidates_writes_json_summary(tmp_path: Path) -> None:
    spec_path = _build_spec_docx(tmp_path / "spec.docx")

    result = extract_rule_candidates(spec_path, tmp_path)
    payload = result.summary_path.read_text(encoding="utf-8-sig")

    assert result.summary_path.name == "rule_candidate_summary.json"
    assert '"input_name": "spec.docx"' in payload
    assert '"domain_summary"' in payload
    assert '"matched_keywords"' in payload
    assert '"selected": false' in payload


def test_rule_candidate_preview_template_contains_metadata_sections() -> None:
    template_path = Path("C:/Users/admin/Desktop/JJBand/webapp/templates/rule_candidate_preview.html")
    payload = template_path.read_text(encoding="utf-8")

    assert "candidate_property" in payload
    assert "candidate_value" in payload
    assert "skipped" in payload
    assert "selected_candidate_ids" in payload


def test_extract_rule_candidates_rejects_non_docx_input(tmp_path: Path) -> None:
    spec_path = tmp_path / "spec.pdf"
    spec_path.write_bytes(b"not-a-docx")

    with pytest.raises(ValueError, match=r"仅支持 \.docx 学校规范文档"):
        extract_rule_candidates(spec_path, tmp_path)
