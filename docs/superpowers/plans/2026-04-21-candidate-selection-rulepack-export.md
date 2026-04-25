# Candidate Selection Rule-Pack Export Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let a user keep or discard extracted school-spec rule candidates in the web UI and export a draft rule-pack zip containing only the selected candidates.

**Architecture:** Extend the existing candidate-preview flow with explicit selection state, a dedicated export service, and a conservative CSV conversion layer that only writes executable rows when a selected candidate has both property and value populated. Keep the workflow review-first: export a draft rule pack, not a final authoritative ruleset.

**Tech Stack:** Python, FastAPI, Jinja2, csv, zipfile, pytest

---

## File Structure

### Existing files to reuse

- Modify: `C:\Users\admin\Desktop\JJBand\webapp\services\spec_rule_candidates.py`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\app.py`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\templates\rule_candidate_preview.html`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\static\app.css`
- Modify: `C:\Users\admin\Desktop\JJBand\tests\test_spec_rule_candidates_service.py`
- Modify: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_routes.py`
- Modify: `C:\Users\admin\Desktop\JJBand\README.md`
- Modify: `C:\Users\admin\Desktop\JJBand\docs\网页项目使用说明.md`

### New files

- Create: `C:\Users\admin\Desktop\JJBand\webapp\services\candidate_rulepack_export.py`
- Create: `C:\Users\admin\Desktop\JJBand\tests\test_candidate_rulepack_export_service.py`

## Task 1: Add a Draft Rule-Pack Export Service

**Files:**
- Create: `C:\Users\admin\Desktop\JJBand\webapp\services\candidate_rulepack_export.py`
- Create: `C:\Users\admin\Desktop\JJBand\tests\test_candidate_rulepack_export_service.py`

- [ ] **Step 1: Write the failing export service tests**

```python
from pathlib import Path
from zipfile import ZipFile

from webapp.services.candidate_rulepack_export import export_selected_candidates_rulepack


def _candidate_summary() -> dict[str, object]:
    return {
        "document_rules": [
            {
                "candidate_id": "CAND-001",
                "target_domain": "document_rules",
                "selected": True,
                "candidate_property": "page_margin_top",
                "candidate_value": "2.54cm",
            }
        ],
        "paragraph_rules": [
            {
                "candidate_id": "CAND-002",
                "target_domain": "paragraph_rules",
                "selected": True,
                "candidate_property": "font_name",
                "candidate_value": "SimSun",
            },
            {
                "candidate_id": "CAND-003",
                "target_domain": "paragraph_rules",
                "selected": True,
                "candidate_property": "",
                "candidate_value": "",
            },
        ],
        "numbering_rules": [],
        "table_rules": [],
        "special_object_rules": [],
        "report_schema": [],
    }


def test_export_selected_candidates_rulepack_writes_zip_with_six_csvs(tmp_path: Path) -> None:
    result = export_selected_candidates_rulepack(
        summary=_candidate_summary(),
        selected_candidate_ids={"CAND-001", "CAND-002"},
        rules_dir=tmp_path / "rules",
        output_dir=tmp_path / "outputs",
    )

    assert result.zip_path.is_file()
    assert result.exported_count == 2
    assert result.skipped_count == 0

    with ZipFile(result.zip_path) as archive:
        names = set(archive.namelist())

    assert names == {
        "document_rules.csv",
        "paragraph_rules.csv",
        "numbering_rules.csv",
        "table_rules.csv",
        "special_object_rules.csv",
        "report_schema.csv",
    }


def test_export_selected_candidates_rulepack_skips_incomplete_selected_rows(tmp_path: Path) -> None:
    result = export_selected_candidates_rulepack(
        summary=_candidate_summary(),
        selected_candidate_ids={"CAND-001", "CAND-002", "CAND-003"},
        rules_dir=tmp_path / "rules",
        output_dir=tmp_path / "outputs",
    )

    assert result.selected_count == 3
    assert result.exported_count == 2
    assert result.skipped_count == 1
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
pytest tests/test_candidate_rulepack_export_service.py -v
```

Expected:

```text
FAIL ... ModuleNotFoundError for missing candidate_rulepack_export service
```

- [ ] **Step 3: Implement the minimal export service**

`webapp/services/candidate_rulepack_export.py`

```python
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile


RULE_FILES = (
    "document_rules.csv",
    "paragraph_rules.csv",
    "numbering_rules.csv",
    "table_rules.csv",
    "special_object_rules.csv",
    "report_schema.csv",
)


@dataclass(frozen=True)
class DraftRulepackExportResult:
    zip_path: Path
    selected_count: int
    exported_count: int
    skipped_count: int


def export_selected_candidates_rulepack(
    *,
    summary: dict[str, object],
    selected_candidate_ids: set[str],
    rules_dir: Path,
    output_dir: Path,
) -> DraftRulepackExportResult:
    if not selected_candidate_ids:
        raise ValueError("至少选择一条候选规则后才能生成草案规则包")

    rules_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    exported_count = 0
    skipped_count = 0

    _write_document_rules_csv(rules_dir / "document_rules.csv", summary, selected_candidate_ids)
    _write_paragraph_rules_csv(rules_dir / "paragraph_rules.csv", summary, selected_candidate_ids)
    _write_empty_csv(rules_dir / "numbering_rules.csv", ["rule_id", "priority", "match_type", "match_value", "target_property", "target_value"])
    _write_empty_csv(rules_dir / "table_rules.csv", ["rule_id", "priority", "match_type", "match_value", "target_property", "target_value"])
    _write_empty_csv(rules_dir / "special_object_rules.csv", ["rule_id", "priority", "object_type", "match_type", "match_value", "target_object_type"])
    _write_empty_csv(rules_dir / "report_schema.csv", ["column_name", "order", "description"])

    for domain_name in ("document_rules", "paragraph_rules"):
        for candidate in summary.get(domain_name, []):
            if candidate["candidate_id"] not in selected_candidate_ids:
                continue
            if candidate["candidate_property"] and candidate["candidate_value"]:
                exported_count += 1
            else:
                skipped_count += 1

    zip_path = output_dir / "draft_rulepack.zip"
    if zip_path.exists():
        zip_path.unlink()
    with ZipFile(zip_path, "w") as archive:
        for name in RULE_FILES:
            archive.write(rules_dir / name, arcname=name)

    return DraftRulepackExportResult(
        zip_path=zip_path,
        selected_count=len(selected_candidate_ids),
        exported_count=exported_count,
        skipped_count=skipped_count,
    )


def _write_document_rules_csv(path: Path, summary: dict[str, object], selected_candidate_ids: set[str]) -> None:
    fieldnames = ["rule_id", "priority", "property_name", "value", "scope"]
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for candidate in summary.get("document_rules", []):
            if candidate["candidate_id"] not in selected_candidate_ids:
                continue
            if not candidate["candidate_property"] or not candidate["candidate_value"]:
                continue
            writer.writerow(
                {
                    "rule_id": candidate["candidate_id"],
                    "priority": 100,
                    "property_name": candidate["candidate_property"],
                    "value": candidate["candidate_value"],
                    "scope": "document",
                }
            )


def _write_paragraph_rules_csv(path: Path, summary: dict[str, object], selected_candidate_ids: set[str]) -> None:
    fieldnames = ["rule_id", "priority", "match_type", "match_value", "target_property", "target_value"]
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for candidate in summary.get("paragraph_rules", []):
            if candidate["candidate_id"] not in selected_candidate_ids:
                continue
            if not candidate["candidate_property"] or not candidate["candidate_value"]:
                continue
            writer.writerow(
                {
                    "rule_id": candidate["candidate_id"],
                    "priority": 100,
                    "match_type": "text",
                    "match_value": candidate["source_text"],
                    "target_property": candidate["candidate_property"],
                    "target_value": candidate["candidate_value"],
                }
            )


def _write_empty_csv(path: Path, fieldnames: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
```

- [ ] **Step 4: Run tests to verify they pass**

Run:

```powershell
pytest tests/test_candidate_rulepack_export_service.py -v
```

Expected:

```text
PASS
```

- [ ] **Step 5: Commit**

```powershell
git add webapp/services/candidate_rulepack_export.py tests/test_candidate_rulepack_export_service.py
git commit -m "feat: add draft rulepack export service"
```

## Task 2: Add Selection State and Export Route

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\app.py`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\templates\rule_candidate_preview.html`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\static\app.css`
- Modify: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_routes.py`

- [ ] **Step 1: Write the failing route tests**

Add to `tests/test_webapp_routes.py`:

```python
def test_export_rulepack_route_returns_download_link(tmp_path: Path) -> None:
    spec_path = _build_spec_docx(tmp_path / "spec.docx")
    client = TestClient(app)

    with spec_path.open("rb") as spec_handle:
        preview_response = client.post(
            "/extract-rule-candidates",
            files={
                "spec_file": (
                    "spec.docx",
                    spec_handle,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                ),
            },
        )

    marker = "/jobs/"
    start = preview_response.text.index(marker) + len(marker)
    end = preview_response.text.index("/download/rule_candidates_json", start)
    job_id = preview_response.text[start:end]

    export_response = client.post(
        f"/jobs/{job_id}/export-rulepack",
        data={"selected_candidate_ids": ["CAND-001"]},
    )

    assert export_response.status_code == 200
    assert "草案规则包已生成" in export_response.text
    assert "下载草案规则包" in export_response.text


def test_export_rulepack_route_requires_selection(tmp_path: Path) -> None:
    spec_path = _build_spec_docx(tmp_path / "spec.docx")
    client = TestClient(app)

    with spec_path.open("rb") as spec_handle:
        preview_response = client.post(
            "/extract-rule-candidates",
            files={
                "spec_file": (
                    "spec.docx",
                    spec_handle,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                ),
            },
        )

    marker = "/jobs/"
    start = preview_response.text.index(marker) + len(marker)
    end = preview_response.text.index("/download/rule_candidates_json", start)
    job_id = preview_response.text[start:end]

    export_response = client.post(f"/jobs/{job_id}/export-rulepack")

    assert export_response.status_code == 400
    assert "至少选择一条候选规则" in export_response.text
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
pytest tests/test_webapp_routes.py::test_export_rulepack_route_returns_download_link -v
```

Expected:

```text
FAIL with missing route or missing export logic
```

- [ ] **Step 3: Persist preview payload and add export route**

Update `webapp/app.py` to:

```python
from fastapi import Form
from webapp.services.candidate_rulepack_export import export_selected_candidates_rulepack


@app.post("/jobs/{job_id}/export-rulepack", response_class=HTMLResponse)
async def export_rulepack(
    request: Request,
    job_id: str,
    selected_candidate_ids: list[str] = Form(default=[]),
) -> HTMLResponse:
    job_result = JOB_RESULTS.get(job_id)
    if job_result is None or "rule_candidates_data" not in job_result:
        raise HTTPException(status_code=404, detail="candidate summary not found")

    try:
        export_result = export_selected_candidates_rulepack(
            summary=job_result["rule_candidates_data"],
            selected_candidate_ids=set(selected_candidate_ids),
            rules_dir=DATA_ROOT / job_id / "rules",
            output_dir=DATA_ROOT / job_id / "outputs",
        )
    except ValueError as exc:
        return templates.TemplateResponse(
            request,
            "rule_candidate_preview.html",
            {
                "job_id": job_id,
                "error": str(exc),
                "preview": job_result["rule_candidates_data"],
                "preview_json": json.dumps(job_result["rule_candidates_data"], ensure_ascii=False, indent=2),
                "export_result": None,
            },
            status_code=400,
        )

    job_result["draft_rulepack_zip"] = str(export_result.zip_path)
    return templates.TemplateResponse(
        request,
        "rule_candidate_preview.html",
        {
            "job_id": job_id,
            "error": None,
            "preview": job_result["rule_candidates_data"],
            "preview_json": json.dumps(job_result["rule_candidates_data"], ensure_ascii=False, indent=2),
            "export_result": {
                "selected_count": export_result.selected_count,
                "exported_count": export_result.exported_count,
                "skipped_count": export_result.skipped_count,
            },
        },
        status_code=200,
    )
```

Also, when candidate preview is first created, store:

```python
JOB_RESULTS[job.job_id] = {
    "rule_candidates_json": str(preview.summary_path),
    "rule_candidates_data": preview.data,
}
```

- [ ] **Step 4: Add selection checkboxes and export form**

Update `rule_candidate_preview.html`:

```html
<form method="post" action="/jobs/{{ job_id }}/export-rulepack">
  {% for domain_name in ["document_rules", "paragraph_rules", "numbering_rules", "table_rules", "special_object_rules", "report_schema"] %}
    ...
    <input type="checkbox" name="selected_candidate_ids" value="{{ candidate.candidate_id }}" />
    ...
  {% endfor %}
  <button type="submit">生成草案规则包</button>
</form>
```

Add a result block:

```html
{% if export_result %}
<section class="panel">
  <h2>草案规则包已生成</h2>
  <p>已选择 {{ export_result.selected_count }} 条，导出 {{ export_result.exported_count }} 条，可执行候选跳过 {{ export_result.skipped_count }} 条。</p>
  <a class="button-link" href="/jobs/{{ job_id }}/download/draft_rulepack_zip">下载草案规则包</a>
</section>
{% endif %}
```

- [ ] **Step 5: Run tests to verify they pass**

Run:

```powershell
pytest tests/test_webapp_routes.py -v
```

Expected:

```text
PASS
```

- [ ] **Step 6: Commit**

```powershell
git add webapp/app.py webapp/templates/rule_candidate_preview.html webapp/static/app.css tests/test_webapp_routes.py
git commit -m "feat: add candidate selection export flow"
```

## Task 3: Improve Candidate Defaults and Export Reporting

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\services\spec_rule_candidates.py`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\templates\rule_candidate_preview.html`
- Modify: `C:\Users\admin\Desktop\JJBand\tests\test_spec_rule_candidates_service.py`

- [ ] **Step 1: Write the failing selection metadata test**

Add to `tests/test_spec_rule_candidates_service.py`:

```python
def test_extract_rule_candidates_defaults_candidates_to_unselected(tmp_path: Path) -> None:
    spec_path = _build_spec_docx(tmp_path / "spec.docx")

    result = extract_rule_candidates(spec_path, tmp_path)
    candidate = result.data["document_rules"][0]

    assert candidate["selected"] is False
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
pytest tests/test_spec_rule_candidates_service.py::test_extract_rule_candidates_defaults_candidates_to_unselected -v
```

Expected:

```text
FAIL if selected flag is missing
```

- [ ] **Step 3: Add selected default and export guidance**

Update `spec_rule_candidates.py` candidate records:

```python
"selected": False,
```

Update preview template text to state:

```html
<p class="hint">
  默认所有候选都不勾选。只有你主动勾选的候选，才会进入草案规则包导出流程。
</p>
```

- [ ] **Step 4: Run tests to verify they pass**

Run:

```powershell
pytest tests/test_spec_rule_candidates_service.py tests/test_webapp_routes.py -v
```

Expected:

```text
PASS
```

- [ ] **Step 5: Commit**

```powershell
git add webapp/services/spec_rule_candidates.py webapp/templates/rule_candidate_preview.html tests/test_spec_rule_candidates_service.py
git commit -m "feat: add explicit candidate selection defaults"
```

## Task 4: Update Docs and Run Final Verification

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\README.md`
- Modify: `C:\Users\admin\Desktop\JJBand\docs\网页项目使用说明.md`

- [ ] **Step 1: Update README**

Add a section like:

```md
## 候选规则勾选导出

学校规范 `.docx` 候选规则页面现在支持：

- 勾选保留候选
- 导出草案规则包 zip

导出的内容只包含被保留的候选，并且只写入可执行字段完整的候选。
```

- [ ] **Step 2: Update the web usage doc**

Add a section like:

```md
## 生成草案规则包

在候选规则预览页中：

1. 勾选要保留的候选
2. 点击“生成草案规则包”
3. 下载 draft rulepack zip

未补全属性和值的候选会被统计为 skipped，不会硬写进 CSV。
```

- [ ] **Step 3: Run full test suite**

Run:

```powershell
pytest tests -q
```

Expected:

```text
PASS
```

- [ ] **Step 4: Smoke-test the web app**

Run:

```powershell
$env:PYTHONPATH='C:\Users\admin\Desktop\JJBand;C:\Users\admin\Desktop\JJBand\src'
python -c "from fastapi.testclient import TestClient; from webapp.app import app; print(TestClient(app).get('/health').json())"
```

Expected:

```text
{'status': 'ok'}
```

- [ ] **Step 5: Commit**

```powershell
git add README.md docs/网页项目使用说明.md
git commit -m "docs: add draft rulepack export guidance"
```

## Self-Review

### Spec coverage

- keep/discard selection: covered in Tasks 2 and 3
- selected-only export: covered in Task 1 service plus Task 2 route
- six-file draft zip: covered in Task 1
- selected/exported/skipped counts: covered in Tasks 1 and 2
- no auto-fill for incomplete candidates: covered in Task 1 policy and tests

### Placeholder scan

- No `TODO` / `TBD`
- Every task contains concrete code, paths, and commands
- No vague “handle appropriately” steps

### Type consistency

- `DraftRulepackExportResult` is introduced once and reused consistently
- `draft_rulepack_zip` is the single download key
- `selected_candidate_ids` is the single form field name used across route and template

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-04-21-candidate-selection-rulepack-export.md`. Two execution options:

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

Which approach?
