import io
import json
import re
from types import SimpleNamespace
from pathlib import Path
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient
from docx import Document

from tests.test_normalize import build_normalization_sample_docx
from webapp.app import JOB_RESULTS, app


def _build_spec_docx(path: Path) -> Path:
    document = Document()
    document.add_paragraph("页面设置：上边距2.54cm，下边距2.54cm，左边距3.18cm，右边距3.18cm。")
    document.add_paragraph("正文采用宋体小四，首行缩进2字符，1.5倍行距。")
    document.add_paragraph("一级标题使用黑体三号，居中。")
    document.add_paragraph("表格内文字使用宋体五号，表头加粗。")
    document.add_paragraph("页眉采用宋体五号，页脚设置页码。")
    document.add_paragraph("修改报告需要输出 object_id、location、before、after 字段。")
    document.save(path)
    return path


def _extract_job_id(response_text: str) -> str:
    marker = "/jobs/"
    start = response_text.index(marker) + len(marker)
    end = response_text.index("/download/rule_candidates_json", start)
    return response_text[start:end]


def _load_rule_candidate_summary(job_id: str) -> dict[str, object]:
    summary_path = Path(JOB_RESULTS[job_id]["rule_candidates_json"])
    return json.loads(summary_path.read_text(encoding="utf-8-sig"))


def _pick_exportable_candidate(summary: dict[str, object]) -> dict[str, object]:
    for domain_name in ("document_rules", "paragraph_rules"):
        candidates = summary.get(domain_name, [])
        if candidates:
            candidate = candidates[0]
            assert isinstance(candidate, dict)
            return candidate
    raise AssertionError("expected at least one exportable candidate")


def _zip_bytes_from_download(client: TestClient, job_id: str) -> bytes:
    download_response = client.get(f"/jobs/{job_id}/download/draft_rulepack_zip")
    assert download_response.status_code == 200
    return download_response.content


def test_index_route_returns_upload_page() -> None:
    client = TestClient(app)

    response = client.get("/")

    assert response.status_code == 200
    assert "论文格式处理工作台" in response.text
    assert "上传规则包 ZIP" in response.text
    assert "解析论文结构" in response.text
    assert "提取候选规则" in response.text
    assert "生成 benchmark 汇总" in response.text


def test_health_route_returns_ok() -> None:
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_process_route_returns_result_page(tmp_path: Path) -> None:
    document_path = build_normalization_sample_docx(tmp_path / "paper.docx")
    rule_zip = tmp_path / "rules.zip"
    fixture_dir = Path(__file__).resolve().parent / "fixtures" / "sample_rules"

    with ZipFile(rule_zip, "w") as handle:
        for name in (
            "document_rules.csv",
            "paragraph_rules.csv",
            "numbering_rules.csv",
            "table_rules.csv",
            "special_object_rules.csv",
            "report_schema.csv",
        ):
            handle.write(fixture_dir / name, arcname=name)

    client = TestClient(app)
    with document_path.open("rb") as document_handle, rule_zip.open("rb") as rule_handle:
        response = client.post(
            "/process",
            files={
                "document_file": (
                    "paper.docx",
                    document_handle,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                ),
                "rule_pack_zip": ("rules.zip", rule_handle, "application/zip"),
            },
            data={"with_annotated": "on"},
        )

    assert response.status_code == 200
    assert "下载规范化文档" in response.text
    assert "下载修改报告" in response.text
    assert "下载红字标注版" in response.text


def test_process_route_returns_benchmark_download_when_requested(tmp_path: Path) -> None:
    document_path = build_normalization_sample_docx(tmp_path / "paper.docx")
    rule_zip = tmp_path / "rules.zip"
    fixture_dir = Path(__file__).resolve().parent / "fixtures" / "sample_rules"

    with ZipFile(rule_zip, "w") as handle:
        for name in (
            "document_rules.csv",
            "paragraph_rules.csv",
            "numbering_rules.csv",
            "table_rules.csv",
            "special_object_rules.csv",
            "report_schema.csv",
        ):
            handle.write(fixture_dir / name, arcname=name)

    client = TestClient(app)
    with document_path.open("rb") as document_handle, rule_zip.open("rb") as rule_handle:
        response = client.post(
            "/process",
            files={
                "document_file": (
                    "paper.docx",
                    document_handle,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                ),
                "rule_pack_zip": ("rules.zip", rule_handle, "application/zip"),
            },
            data={"with_annotated": "on", "with_benchmark": "on"},
        )

    assert response.status_code == 200
    assert "下载 benchmark 汇总" in response.text


def test_process_route_shows_rulepack_error() -> None:
    client = TestClient(app)

    response = client.post(
        "/process",
        files={
            "document_file": (
                "paper.docx",
                b"bad-docx",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            ),
            "rule_pack_zip": ("rules.zip", b"not-a-zip", "application/zip"),
        },
    )

    assert response.status_code == 400
    assert "规则包校验失败" in response.text


def test_parse_structure_route_returns_preview_page(tmp_path: Path) -> None:
    document_path = build_normalization_sample_docx(tmp_path / "paper.docx")

    client = TestClient(app)
    with document_path.open("rb") as document_handle:
        response = client.post(
            "/parse-structure",
            files={
                "document_file": (
                    "paper.docx",
                    document_handle,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                ),
            },
        )

    assert response.status_code == 200
    assert "论文结构预览" in response.text
    assert "基础统计" in response.text
    assert "标题候选" in response.text
    assert "下载结构摘要 JSON" in response.text


def test_parse_structure_download_route_returns_json(tmp_path: Path) -> None:
    document_path = build_normalization_sample_docx(tmp_path / "paper.docx")

    client = TestClient(app)
    with document_path.open("rb") as document_handle:
        response = client.post(
            "/parse-structure",
            files={
                "document_file": (
                    "paper.docx",
                    document_handle,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                ),
            },
        )

    assert response.status_code == 200
    marker = "/jobs/"
    start = response.text.index(marker) + len(marker)
    end = response.text.index("/download/structure_json", start)
    job_id = response.text[start:end]

    download_response = client.get(f"/jobs/{job_id}/download/structure_json")

    assert download_response.status_code == 200
    assert '"input_name": "paper.docx"' in download_response.text


def test_parse_structure_route_shows_document_error() -> None:
    client = TestClient(app)

    response = client.post(
        "/parse-structure",
        files={
            "document_file": (
                "paper.pdf",
                b"bad-pdf",
                "application/pdf",
            ),
        },
    )

    assert response.status_code == 400
    assert "文档预处理失败" in response.text


def test_extract_rule_candidates_route_returns_preview_page(tmp_path: Path) -> None:
    document_path = _build_spec_docx(tmp_path / "spec.docx")

    client = TestClient(app)
    with document_path.open("rb") as document_handle:
        response = client.post(
            "/extract-rule-candidates",
            files={
                "spec_file": (
                    "spec.docx",
                    document_handle,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                ),
            },
        )

    assert response.status_code == 200
    assert "候选规则预览" in response.text
    assert "规则域分组" in response.text
    job_id = _extract_job_id(response.text)
    for kind in (
        "draft_document_rules_csv",
        "draft_paragraph_rules_csv",
        "draft_numbering_rules_csv",
        "draft_table_rules_csv",
        "draft_special_object_rules_csv",
        "draft_report_schema_csv",
    ):
        assert f'/jobs/{job_id}/download/{kind}' not in response.text
    assert "下载候选规则 JSON" in response.text
    assert "生成草案规则包" in response.text
    assert re.search(r'name="candidate_property_CAND-\d{3}"', response.text)
    assert re.search(r'name="candidate_value_CAND-\d{3}"', response.text)
    assert "目标领域" in response.text
    assert "目标对象" in response.text
    assert "筛选候选" in response.text
    assert 'id="filter-selected-only"' in response.text
    assert 'id="filter-incomplete-only"' in response.text
    assert 'id="filter-suggested-only"' in response.text
    assert 'name="filter_selected_only"' in response.text
    assert 'name="filter_incomplete_only"' in response.text
    assert 'name="filter_suggested_only"' in response.text
    assert 'data-candidate-filter="selected"' in response.text
    assert 'data-candidate-filter="incomplete"' in response.text
    assert 'data-candidate-filter="suggested"' in response.text
    assert 'data-domain-card="document_rules"' in response.text
    assert 'data-candidate-list="document_rules"' in response.text
    assert 'data-candidate-item="true"' in response.text
    assert 'data-candidate-id="CAND-' in response.text
    assert 'data-candidate-property-input="true"' in response.text
    assert 'data-candidate-value-input="true"' in response.text
    assert 'data-domain-empty-state="true"' in response.text
    assert "当前筛选条件下无候选。" in response.text


def test_extract_rule_candidates_route_shows_suggestion_metadata_and_exports_overrides(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    document_path = _build_spec_docx(tmp_path / "spec.docx")

    fake_summary = {
        "input_name": "spec.docx",
        "working_input_name": "spec_working.docx",
        "paragraph_count": 1,
        "candidate_count": 1,
        "metadata": {
            "supported_input": ".docx",
            "summary_file": "rule_candidate_summary.json",
            "domain_order": [
                "document_rules",
                "paragraph_rules",
                "numbering_rules",
                "table_rules",
                "special_object_rules",
                "report_schema",
            ],
            "domain_labels": {
                "document_rules": "鏂囨。绾ц鍒?",
                "paragraph_rules": "娈佃惤绾ц鍒?",
                "numbering_rules": "缂栧彿瑙勫垯",
                "table_rules": "琛ㄦ牸瑙勫垯",
                "special_object_rules": "鐗规畩瀵硅薄瑙勫垯",
                "report_schema": "鎶ュ憡瀛楁",
            },
        },
        "domain_summary": [
            {
                "domain": "document_rules",
                "label": "鏂囨。绾ц鍒?",
                "count": 1,
                "target_object": "document",
                "matched_keywords": ["椤甸潰璁剧疆"],
                "sample_candidate_ids": ["CAND-101"],
            },
            {
                "domain": "paragraph_rules",
                "label": "娈佃惤绾ц鍒?",
                "count": 0,
                "target_object": "paragraph",
                "matched_keywords": [],
                "sample_candidate_ids": [],
            },
            {
                "domain": "numbering_rules",
                "label": "缂栧彿瑙勫垯",
                "count": 0,
                "target_object": "numbering",
                "matched_keywords": [],
                "sample_candidate_ids": [],
            },
            {
                "domain": "table_rules",
                "label": "琛ㄦ牸瑙勫垯",
                "count": 0,
                "target_object": "table",
                "matched_keywords": [],
                "sample_candidate_ids": [],
            },
            {
                "domain": "special_object_rules",
                "label": "鐗规畩瀵硅薄瑙勫垯",
                "count": 0,
                "target_object": "special_object",
                "matched_keywords": [],
                "sample_candidate_ids": [],
            },
            {
                "domain": "report_schema",
                "label": "鎶ュ憡瀛楁",
                "count": 0,
                "target_object": "report_schema",
                "matched_keywords": [],
                "sample_candidate_ids": [],
            },
        ],
        "document_rules": [
            {
                "candidate_id": "CAND-101",
                "target_domain": "document_rules",
                "target_domain_label": "鏂囨。绾ц鍒?",
                "target_object": "document",
                "selected": False,
                "candidate_property": "page_margin_top",
                "candidate_value": "2.54cm",
                "suggested_property": "page_margin_top",
                "suggested_value": "2.54cm",
                "suggestion_source": "explicit_terminology_mapping:涓婅竟璺?.54cm",
                "suggestion_confidence_label": "自动建议 / 确定性建议",
                "source_text": "椤甸潰璁剧疆锛氫笂杈硅窛2.54cm",
                "source_paragraph_index": 1,
                "source_style_name": "",
                "matched_keywords": ["椤甸潰璁剧疆"],
                "confidence_label": "自动建议 / 确定性建议",
                "notes": "预填值可以直接编辑或清空后再导出。",
            }
        ],
        "paragraph_rules": [],
        "numbering_rules": [],
        "table_rules": [],
        "special_object_rules": [],
        "report_schema": [],
    }

    def fake_extract_rule_candidates(document_path: Path, output_dir: Path) -> SimpleNamespace:
        summary_path = output_dir / "rule_candidate_summary.json"
        summary_path.write_text(
            json.dumps(fake_summary, ensure_ascii=False, indent=2),
            encoding="utf-8-sig",
        )
        return SimpleNamespace(summary_path=summary_path, data=fake_summary)

    monkeypatch.setattr("webapp.app.extract_rule_candidates", fake_extract_rule_candidates)

    client = TestClient(app)
    with document_path.open("rb") as document_handle:
        response = client.post(
            "/extract-rule-candidates",
            files={
                "spec_file": (
                    "spec.docx",
                    document_handle,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                ),
            },
        )

    assert response.status_code == 200
    assert "建议标识" in response.text
    assert "自动建议 / 确定性建议" in response.text
    assert "建议类型" in response.text
    assert 'name="candidate_property_CAND-101"' in response.text
    assert 'value="page_margin_top"' in response.text
    assert 'name="candidate_value_CAND-101"' in response.text
    assert 'value="2.54cm"' in response.text
    assert "document_rules" in response.text
    assert "document" in response.text
    assert 'data-has-suggestion="true"' in response.text
    assert 'class="candidate-property-input"' in response.text
    assert 'class="candidate-value-input"' in response.text
    assert "refreshCandidateFiltering" in response.text

    job_id = _extract_job_id(response.text)
    export_response = client.post(
        f"/jobs/{job_id}/export-rulepack",
        data={
            "selected_candidate_ids": "CAND-101",
            "candidate_property_CAND-101": "edited_property",
            "candidate_value_CAND-101": "edited_value",
        },
    )

    assert export_response.status_code == 200
    assert "edited_property" in export_response.text
    assert "edited_value" in export_response.text

    updated_summary = _load_rule_candidate_summary(job_id)
    updated_candidate = updated_summary["document_rules"][0]
    assert updated_candidate["candidate_property"] == "edited_property"
    assert updated_candidate["candidate_value"] == "edited_value"

    zip_bytes = _zip_bytes_from_download(client, job_id)
    with ZipFile(io.BytesIO(zip_bytes)) as archive:
        csv_text = archive.read("document_rules.csv").decode("utf-8-sig")
    assert "edited_property" in csv_text
    assert "edited_value" in csv_text


def test_extract_rule_candidates_download_route_returns_json(tmp_path: Path) -> None:
    document_path = _build_spec_docx(tmp_path / "spec.docx")

    client = TestClient(app)
    with document_path.open("rb") as document_handle:
        response = client.post(
            "/extract-rule-candidates",
            files={
                "spec_file": (
                    "spec.docx",
                    document_handle,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                ),
            },
        )

    assert response.status_code == 200
    marker = "/jobs/"
    start = response.text.index(marker) + len(marker)
    end = response.text.index("/download/rule_candidates_json", start)
    job_id = response.text[start:end]

    download_response = client.get(f"/jobs/{job_id}/download/rule_candidates_json")

    assert download_response.status_code == 200
    assert '"input_name": "spec.docx"' in download_response.text


def test_export_rulepack_route_returns_export_summary_and_download(tmp_path: Path) -> None:
    document_path = _build_spec_docx(tmp_path / "spec.docx")
    client = TestClient(app)

    with document_path.open("rb") as document_handle:
        response = client.post(
            "/extract-rule-candidates",
            files={
                "spec_file": (
                    "spec.docx",
                    document_handle,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                ),
            },
        )

    assert response.status_code == 200
    job_id = _extract_job_id(response.text)
    summary = _load_rule_candidate_summary(job_id)
    candidate = _pick_exportable_candidate(summary)
    candidate_id = str(candidate["candidate_id"])
    edited_property = "edited_property"
    edited_value = "edited_value"

    export_response = client.post(
        f"/jobs/{job_id}/export-rulepack",
        data={
            "selected_candidate_ids": candidate_id,
            f"candidate_property_{candidate_id}": edited_property,
            f"candidate_value_{candidate_id}": edited_value,
        },
    )

    assert export_response.status_code == 200
    assert "下载草案规则包 ZIP" in export_response.text
    assert "已选择" in export_response.text
    assert "已导出" in export_response.text
    assert "已跳过" in export_response.text
    assert edited_property in export_response.text
    assert edited_value in export_response.text

    updated_summary = _load_rule_candidate_summary(job_id)
    updated_candidate = next(
        item
        for item in updated_summary[str(candidate["target_domain"])]
        if item["candidate_id"] == candidate_id
    )
    assert updated_candidate["candidate_property"] == edited_property
    assert updated_candidate["candidate_value"] == edited_value

    zip_bytes = _zip_bytes_from_download(client, job_id)
    csv_name = "document_rules.csv" if candidate["target_domain"] == "document_rules" else "paragraph_rules.csv"
    with ZipFile(io.BytesIO(zip_bytes)) as archive:
        csv_text = archive.read(csv_name).decode("utf-8-sig")
    assert edited_property in csv_text
    assert edited_value in csv_text

    download_response = client.get(f"/jobs/{job_id}/download/draft_rulepack_zip")
    assert download_response.status_code == 200
    assert "attachment" in download_response.headers.get("content-disposition", "")
    assert "draft_rulepack.zip" in download_response.headers.get("content-disposition", "")


def test_export_rulepack_route_registers_csv_downloads(tmp_path: Path) -> None:
    document_path = _build_spec_docx(tmp_path / "spec.docx")
    client = TestClient(app)

    with document_path.open("rb") as document_handle:
        response = client.post(
            "/extract-rule-candidates",
            files={
                "spec_file": (
                    "spec.docx",
                    document_handle,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                ),
            },
        )

    assert response.status_code == 200
    job_id = _extract_job_id(response.text)
    summary = _load_rule_candidate_summary(job_id)
    candidate = _pick_exportable_candidate(summary)
    candidate_id = str(candidate["candidate_id"])

    export_response = client.post(
        f"/jobs/{job_id}/export-rulepack",
        data={"selected_candidate_ids": candidate_id},
    )

    assert export_response.status_code == 200
    for kind, filename in {
        "draft_document_rules_csv": "document_rules.csv",
        "draft_paragraph_rules_csv": "paragraph_rules.csv",
        "draft_numbering_rules_csv": "numbering_rules.csv",
        "draft_table_rules_csv": "table_rules.csv",
        "draft_special_object_rules_csv": "special_object_rules.csv",
        "draft_report_schema_csv": "report_schema.csv",
    }.items():
        assert f'/jobs/{job_id}/download/{kind}' in export_response.text
        assert filename in export_response.text

    expected_files = {
        "draft_document_rules_csv": "document_rules.csv",
        "draft_paragraph_rules_csv": "paragraph_rules.csv",
        "draft_numbering_rules_csv": "numbering_rules.csv",
        "draft_table_rules_csv": "table_rules.csv",
        "draft_special_object_rules_csv": "special_object_rules.csv",
        "draft_report_schema_csv": "report_schema.csv",
    }
    for kind, filename in expected_files.items():
        download_response = client.get(f"/jobs/{job_id}/download/{kind}")

        assert download_response.status_code == 200
        content_disposition = download_response.headers.get("content-disposition", "")
        assert "attachment" in content_disposition
        assert filename in content_disposition


def test_export_rulepack_route_requires_selection(tmp_path: Path) -> None:
    document_path = _build_spec_docx(tmp_path / "spec.docx")
    client = TestClient(app)

    with document_path.open("rb") as document_handle:
        response = client.post(
            "/extract-rule-candidates",
            files={
                "spec_file": (
                    "spec.docx",
                    document_handle,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                ),
            },
        )

    assert response.status_code == 200
    marker = "/jobs/"
    start = response.text.index(marker) + len(marker)
    end = response.text.index("/download/rule_candidates_json", start)
    job_id = response.text[start:end]

    export_response = client.post(f"/jobs/{job_id}/export-rulepack", data={})

    assert export_response.status_code == 400
    assert "至少选择一条候选规则后才能生成草案规则包" in export_response.text


def test_extract_rule_candidates_route_shows_document_error() -> None:
    client = TestClient(app)

    response = client.post(
        "/extract-rule-candidates",
        files={
            "spec_file": (
                "spec.pdf",
                b"bad-pdf",
                "application/pdf",
            ),
        },
    )

    assert response.status_code == 400
    assert "候选规则提取失败" in response.text or "规范文档预处理失败" in response.text
