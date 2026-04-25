# School Spec DOCX Rule Candidate Extraction Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a local Windows web flow that accepts one school-specification `.docx`, extracts grouped candidate rules, shows them in the browser, and exports `rule_candidate_summary.json`.

**Architecture:** Build a thin web service around the existing DOCX reading path, extracting review-oriented candidate records grouped by the six rule-pack domains. Keep the feature non-executable: it previews candidates and writes JSON, but does not generate final CSVs or run normalization.

**Tech Stack:** Python, FastAPI, Jinja2, python-docx, pytest

---

## File Structure

### Existing files to reuse

- Reuse: `C:\Users\admin\Desktop\JJBand\src\paper_format_normalizer\parse.py`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\app.py`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\templates\index.html`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\static\app.css`
- Modify: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_routes.py`
- Modify: `C:\Users\admin\Desktop\JJBand\README.md`
- Modify: `C:\Users\admin\Desktop\JJBand\docs\网页项目使用说明.md`

### New files

- Create: `C:\Users\admin\Desktop\JJBand\webapp\services\spec_rule_candidates.py`
- Create: `C:\Users\admin\Desktop\JJBand\webapp\templates\rule_candidate_preview.html`
- Create: `C:\Users\admin\Desktop\JJBand\tests\test_spec_rule_candidates_service.py`

## Task 1: Add a School-Spec Candidate Extraction Service

**Files:**
- Create: `C:\Users\admin\Desktop\JJBand\webapp\services\spec_rule_candidates.py`
- Create: `C:\Users\admin\Desktop\JJBand\tests\test_spec_rule_candidates_service.py`

- [ ] **Step 1: Write the failing service tests**

```python
from pathlib import Path

from docx import Document

from webapp.services.spec_rule_candidates import extract_rule_candidates


def _build_spec_docx(path: Path) -> Path:
    document = Document()
    document.add_paragraph("页面设置：上边距2.54cm，下边距2.54cm，左边距3.18cm，右边距3.18cm。")
    document.add_paragraph("正文采用宋体小四，首行缩进2字符，1.5倍行距。")
    document.add_paragraph("一级标题使用黑体三号，居中。")
    document.add_paragraph("表格内文字使用宋体五号，表头加粗。")
    document.save(path)
    return path


def test_extract_rule_candidates_groups_candidates_by_domain(tmp_path: Path) -> None:
    spec_path = _build_spec_docx(tmp_path / "spec.docx")

    result = extract_rule_candidates(spec_path, tmp_path)

    assert result.summary_path.is_file()
    assert result.data["input_name"] == "spec.docx"
    assert "document_rules" in result.data
    assert "paragraph_rules" in result.data
    assert "table_rules" in result.data
    assert result.data["candidate_count"] >= 3


def test_extract_rule_candidates_writes_json_summary(tmp_path: Path) -> None:
    spec_path = _build_spec_docx(tmp_path / "spec.docx")

    result = extract_rule_candidates(spec_path, tmp_path)
    payload = result.summary_path.read_text(encoding="utf-8-sig")

    assert result.summary_path.name == "rule_candidate_summary.json"
    assert '"input_name": "spec.docx"' in payload
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
pytest tests/test_spec_rule_candidates_service.py -v
```

Expected:

```text
FAIL ... ModuleNotFoundError for missing spec_rule_candidates service
```

- [ ] **Step 3: Implement the minimal candidate extractor**

`webapp/services/spec_rule_candidates.py`

```python
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from docx import Document


@dataclass(frozen=True)
class RuleCandidateResult:
    summary_path: Path
    data: dict[str, object]


def extract_rule_candidates(document_path: Path, output_dir: Path) -> RuleCandidateResult:
    if document_path.suffix.lower() != ".docx":
        raise ValueError("仅支持 .docx 学校规范文档")

    document = Document(document_path)
    paragraphs = [paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip()]

    data = {
        "input_name": document_path.name,
        "candidate_count": 0,
        "document_rules": [],
        "paragraph_rules": [],
        "numbering_rules": [],
        "table_rules": [],
        "special_object_rules": [],
        "report_schema": [],
    }

    candidate_id = 1
    for text in paragraphs:
        lowered = text.lower()
        if "边距" in text or "页码" in text or "页面设置" in text:
            data["document_rules"].append(
                _candidate(candidate_id, "document_rules", "document", text)
            )
            candidate_id += 1
            continue
        if "表格" in text or "表头" in text:
            data["table_rules"].append(
                _candidate(candidate_id, "table_rules", "table", text)
            )
            candidate_id += 1
            continue
        if "标题" in text or "正文" in text or "摘要" in text or "关键词" in text:
            data["paragraph_rules"].append(
                _candidate(candidate_id, "paragraph_rules", "paragraph", text)
            )
            candidate_id += 1
            continue

    data["candidate_count"] = sum(
        len(data[key])
        for key in (
            "document_rules",
            "paragraph_rules",
            "numbering_rules",
            "table_rules",
            "special_object_rules",
            "report_schema",
        )
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    summary_path = output_dir / "rule_candidate_summary.json"
    summary_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8-sig",
    )
    return RuleCandidateResult(summary_path=summary_path, data=data)


def _candidate(candidate_id: int, target_domain: str, target_object: str, source_text: str) -> dict[str, str]:
    return {
        "candidate_id": f"CAND-{candidate_id:03d}",
        "target_domain": target_domain,
        "target_object": target_object,
        "candidate_property": "",
        "candidate_value": "",
        "source_text": source_text,
        "source_section": "",
        "confidence_label": "候选",
        "notes": "待人工确认",
    }
```

- [ ] **Step 4: Run tests to verify they pass**

Run:

```powershell
pytest tests/test_spec_rule_candidates_service.py -v
```

Expected:

```text
PASS
```

- [ ] **Step 5: Commit**

```powershell
git add webapp/services/spec_rule_candidates.py tests/test_spec_rule_candidates_service.py
git commit -m "feat: add school spec candidate extraction service"
```

## Task 2: Add a Web Route and Candidate Preview Page

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\app.py`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\templates\index.html`
- Create: `C:\Users\admin\Desktop\JJBand\webapp\templates\rule_candidate_preview.html`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\static\app.css`
- Modify: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_routes.py`

- [ ] **Step 1: Write the failing route tests**

Add to `tests/test_webapp_routes.py`:

```python
from docx import Document


def _build_spec_docx(path: Path) -> Path:
    document = Document()
    document.add_paragraph("页面设置：上边距2.54cm，下边距2.54cm。")
    document.add_paragraph("正文采用宋体小四。")
    document.save(path)
    return path


def test_extract_rule_candidates_route_returns_preview_page(tmp_path: Path) -> None:
    spec_path = _build_spec_docx(tmp_path / "spec.docx")
    client = TestClient(app)

    with spec_path.open("rb") as spec_handle:
        response = client.post(
            "/extract-rule-candidates",
            files={
                "spec_file": (
                    "spec.docx",
                    spec_handle,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                ),
            },
        )

    assert response.status_code == 200
    assert "候选规则预览" in response.text
    assert "document_rules" in response.text
    assert "paragraph_rules" in response.text
    assert "下载候选规则 JSON" in response.text


def test_extract_rule_candidates_route_rejects_non_docx() -> None:
    client = TestClient(app)

    response = client.post(
        "/extract-rule-candidates",
        files={
            "spec_file": ("spec.pdf", b"bad-pdf", "application/pdf"),
        },
    )

    assert response.status_code == 400
    assert "仅支持 .docx 学校规范文档" in response.text
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
pytest tests/test_webapp_routes.py::test_extract_rule_candidates_route_returns_preview_page -v
```

Expected:

```text
FAIL with 404 or missing route error
```

- [ ] **Step 3: Implement the route and preview page**

`webapp/app.py`

```python
from webapp.services.spec_rule_candidates import extract_rule_candidates


@app.post("/extract-rule-candidates", response_class=HTMLResponse)
async def extract_rule_candidates_route(
    request: Request,
    spec_file: UploadFile = File(...),
) -> HTMLResponse:
    job = create_job_paths(DATA_ROOT)
    document_name = Path(spec_file.filename or "spec.docx").name

    try:
        document_path = save_uploaded_bytes(
            job.uploads / document_name,
            await spec_file.read(),
        )
        preview = extract_rule_candidates(document_path, job.outputs)
    except ValueError as exc:
        return templates.TemplateResponse(
            request,
            "rule_candidate_preview.html",
            {
                "job_id": job.job_id,
                "error": str(exc),
                "preview": None,
            },
            status_code=400,
        )

    JOB_RESULTS[job.job_id] = {
        "rule_candidates_json": str(preview.summary_path),
    }
    return templates.TemplateResponse(
        request,
        "rule_candidate_preview.html",
        {
            "job_id": job.job_id,
            "error": None,
            "preview": preview.data,
        },
        status_code=200,
    )
```

`webapp/templates/index.html`

```html
<section class="panel">
  <h2>提取候选规则</h2>
  <p class="panel-copy">上传学校规范 .docx，提取候选规则并按 6 个规则域分组展示。</p>
  <form method="post" action="/extract-rule-candidates" enctype="multipart/form-data">
    <label>上传学校规范文档 .docx</label>
    <input type="file" name="spec_file" required />
    <button type="submit">提取候选规则</button>
  </form>
</section>
```

`webapp/templates/rule_candidate_preview.html`

```html
<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="utf-8" />
    <title>候选规则预览</title>
    <link rel="stylesheet" href="/static/app.css" />
  </head>
  <body>
    <main class="shell shell-wide">
      <h1>候选规则预览</h1>
      <p>任务 ID：{{ job_id }}</p>

      {% if error %}
      <div class="error">{{ error }}</div>
      {% else %}
      <p class="hint">以下内容只是候选规则，不是最终可执行规则包。</p>
      <section class="panel">
        <h2>document_rules</h2>
        <pre class="json-preview">{{ preview.document_rules }}</pre>
      </section>
      <section class="panel">
        <h2>paragraph_rules</h2>
        <pre class="json-preview">{{ preview.paragraph_rules }}</pre>
      </section>
      <section class="panel">
        <h2>table_rules</h2>
        <pre class="json-preview">{{ preview.table_rules }}</pre>
      </section>
      <section class="panel actions">
        <a class="button-link" href="/jobs/{{ job_id }}/download/rule_candidates_json">下载候选规则 JSON</a>
        <a href="/">返回上传页</a>
      </section>
      {% endif %}
    </main>
  </body>
</html>
```

- [ ] **Step 4: Run route tests to verify they pass**

Run:

```powershell
pytest tests/test_webapp_routes.py -v
```

Expected:

```text
PASS
```

- [ ] **Step 5: Commit**

```powershell
git add webapp/app.py webapp/templates/index.html webapp/templates/rule_candidate_preview.html webapp/static/app.css tests/test_webapp_routes.py
git commit -m "feat: add school spec candidate preview route"
```

## Task 3: Improve Candidate Presentation and JSON Export Clarity

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\services\spec_rule_candidates.py`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\templates\rule_candidate_preview.html`
- Modify: `C:\Users\admin\Desktop\JJBand\tests\test_spec_rule_candidates_service.py`

- [ ] **Step 1: Write the failing detail tests**

Add to `tests/test_spec_rule_candidates_service.py`:

```python
def test_extract_rule_candidates_keeps_candidate_metadata(tmp_path: Path) -> None:
    spec_path = _build_spec_docx(tmp_path / "spec.docx")

    result = extract_rule_candidates(spec_path, tmp_path)
    first = result.data["document_rules"][0]

    assert first["candidate_id"].startswith("CAND-")
    assert first["source_text"]
    assert first["confidence_label"] == "候选"
    assert first["notes"] == "待人工确认"
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
pytest tests/test_spec_rule_candidates_service.py::test_extract_rule_candidates_keeps_candidate_metadata -v
```

Expected:

```text
FAIL if candidate metadata is incomplete
```

- [ ] **Step 3: Improve preview rendering**

Update `rule_candidate_preview.html` to render grouped lists rather than raw dumps:

```html
<section class="panel">
  <h2>document_rules</h2>
  <ul class="list-block compact-list">
    {% for item in preview.document_rules %}
    <li>
      <strong>{{ item.candidate_id }}</strong>
      <div class="preview-snippet">{{ item.source_text }}</div>
      <div class="muted">{{ item.confidence_label }} / {{ item.notes }}</div>
    </li>
    {% endfor %}
  </ul>
</section>
```

Repeat for:

- `paragraph_rules`
- `numbering_rules`
- `table_rules`
- `special_object_rules`
- `report_schema`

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
git commit -m "feat: improve candidate rule preview detail"
```

## Task 4: Update Docs and Run Final Verification

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\README.md`
- Modify: `C:\Users\admin\Desktop\JJBand\docs\网页项目使用说明.md`

- [ ] **Step 1: Update README**

Add a section like:

```md
## 学校规范候选规则提取

网页入口支持上传学校规范 `.docx`，提取候选规则，并导出：

- `rule_candidate_summary.json`

这一步只做候选提取和分组展示，不直接生成正式规则包。
```

- [ ] **Step 2: Update the web usage doc**

Add a section like:

```md
## 提取候选规则

上传学校规范 `.docx` 后点击“提取候选规则”会：

1. 解析规范文档
2. 提取候选规则
3. 按六个规则域分组展示
4. 生成 `rule_candidate_summary.json`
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

- [ ] **Step 4: Smoke-test the route**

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
git commit -m "docs: add school spec candidate extraction guidance"
```

## Self-Review

### Spec coverage

- `.docx`-only school spec input: covered in Task 1 service validation and Task 2 route behavior
- grouped candidate preview: covered in Tasks 1, 2, and 3
- JSON export: covered in Task 1 and download wiring in Task 2
- explicit candidate-only messaging: covered in Task 2 template and Task 4 docs
- no final rule-pack generation: maintained throughout all tasks

### Placeholder scan

- No `TODO` / `TBD`
- Every task includes exact files, code blocks, and test commands
- No shortcut references to “similar tasks”

### Type consistency

- `RuleCandidateResult` is introduced once and reused consistently
- `rule_candidates_json` is the single download key used across route and preview flow
- Candidate metadata keys are consistent between service tests and template rendering

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-04-21-spec-docx-rule-candidate-extraction.md`. Two execution options:

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

Which approach?
