# Document Structure Preview Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a local Windows web flow that lets a user upload one thesis document, inspect its parsed structure in the browser, and download `document_structure_summary.json`.

**Architecture:** Reuse the existing `prepare_phase1_input` and `parse_docx` pipeline behind a thin new web service that builds a stable preview summary. Extend the current FastAPI + Jinja2 web surface with one new action, one preview template, and one extra download kind, without changing normalization behavior.

**Tech Stack:** Python, FastAPI, Jinja2, python-docx parser layer, pytest

---

## File Structure

### Existing files to reuse

- Reuse: `C:\Users\admin\Desktop\JJBand\src\paper_format_normalizer\conversion.py`
- Reuse: `C:\Users\admin\Desktop\JJBand\src\paper_format_normalizer\parse.py`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\app.py`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\templates\index.html`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\static\app.css`
- Modify: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_routes.py`
- Modify: `C:\Users\admin\Desktop\JJBand\README.md`
- Modify: `C:\Users\admin\Desktop\JJBand\docs\网页项目使用说明.md`

### New files

- Create: `C:\Users\admin\Desktop\JJBand\webapp\services\structure_preview.py`
- Create: `C:\Users\admin\Desktop\JJBand\webapp\templates\structure_preview.html`
- Create: `C:\Users\admin\Desktop\JJBand\tests\test_structure_preview_service.py`

## Task 1: Add a Structure Preview Service

**Files:**
- Create: `C:\Users\admin\Desktop\JJBand\webapp\services\structure_preview.py`
- Create: `C:\Users\admin\Desktop\JJBand\tests\test_structure_preview_service.py`

- [ ] **Step 1: Write the failing service tests**

```python
from pathlib import Path

from tests.test_normalize import build_normalization_sample_docx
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
    assert "tables" in preview.data
    assert "style_distribution" in preview.data


def test_build_structure_preview_writes_json_summary(tmp_path: Path) -> None:
    document_path = build_normalization_sample_docx(tmp_path / "paper.docx")

    preview = build_structure_preview(document_path, tmp_path)
    payload = preview.summary_path.read_text(encoding="utf-8-sig")

    assert "document_structure_summary.json" == preview.summary_path.name
    assert "\"input_name\": \"paper.docx\"" in payload
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
pytest tests/test_structure_preview_service.py -v
```

Expected:

```text
FAIL ... ModuleNotFoundError or ImportError for missing structure_preview service
```

- [ ] **Step 3: Implement the minimal preview builder**

`webapp/services/structure_preview.py`

```python
from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from paper_format_normalizer.conversion import prepare_phase1_input
from paper_format_normalizer.parse import ParsedBodyParagraph, ParsedBodyTable, parse_docx


@dataclass(frozen=True)
class StructurePreviewResult:
    summary_path: Path
    data: dict[str, object]


def build_structure_preview(document_path: Path, output_dir: Path) -> StructurePreviewResult:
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
        "headers": [
            {
                "variant": header.variant,
                "section_indices": list(header.section_indices),
                "item_count": len(header.items),
            }
            for header in parsed.headers
        ],
        "footers": [
            {
                "variant": footer.variant,
                "section_indices": list(footer.section_indices),
                "item_count": len(footer.items),
            }
            for footer in parsed.footers
        ],
        "tables": [
            {
                "row_count": len(table.rows),
                "first_row_preview": list(table.rows[0]) if table.rows else [],
            }
            for table in body_tables
        ],
        "style_distribution": [
            {"style_name": style_name, "count": count}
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run:

```powershell
pytest tests/test_structure_preview_service.py -v
```

Expected:

```text
PASS
```

- [ ] **Step 5: Commit**

```powershell
git add webapp/services/structure_preview.py tests/test_structure_preview_service.py
git commit -m "feat: add document structure preview service"
```

## Task 2: Add a Web Route and Preview Page

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\app.py`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\templates\index.html`
- Create: `C:\Users\admin\Desktop\JJBand\webapp\templates\structure_preview.html`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\static\app.css`
- Modify: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_routes.py`

- [ ] **Step 1: Write the failing route tests**

Add to `tests/test_webapp_routes.py`:

```python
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
    assert "文档结构预览" in response.text
    assert "标题候选" in response.text
    assert "下载结构摘要 JSON" in response.text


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
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
pytest tests/test_webapp_routes.py::test_parse_structure_route_returns_preview_page -v
```

Expected:

```text
FAIL with 404 or missing route error
```

- [ ] **Step 3: Add the route and template**

`webapp/app.py`

```python
from webapp.services.structure_preview import build_structure_preview


@app.post("/parse-structure", response_class=HTMLResponse)
async def parse_structure(
    request: Request,
    document_file: UploadFile = File(...),
) -> HTMLResponse:
    job = create_job_paths(DATA_ROOT)
    document_name = Path(document_file.filename or "document.docx").name

    try:
        document_path = save_uploaded_bytes(
            job.uploads / document_name,
            await document_file.read(),
        )
        preview = build_structure_preview(document_path, job.outputs)
    except Phase1ConversionError as exc:
        return _render_result(
            request=request,
            job_id=job.job_id,
            result=None,
            error=f"文档预处理失败：{exc}",
            status_code=400,
        )

    JOB_RESULTS[job.job_id] = {
        "structure_json": str(preview.summary_path),
    }
    return templates.TemplateResponse(
        request,
        "structure_preview.html",
        {
            "job_id": job.job_id,
            "preview": preview.data,
        },
        status_code=200,
    )
```

`webapp/templates/index.html`

```html
<button type="submit" formaction="/parse-structure" formmethod="post">
  解析论文结构
</button>
```

`webapp/templates/structure_preview.html`

```html
<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="utf-8" />
    <title>文档结构预览</title>
    <link rel="stylesheet" href="/static/app.css" />
  </head>
  <body>
    <main class="shell">
      <h1>文档结构预览</h1>
      <p>任务 ID：{{ job_id }}</p>
      <section>
        <h2>基础统计</h2>
        <ul>
          <li>正文段落数：{{ preview.paragraph_count }}</li>
          <li>正文表格数：{{ preview.table_count }}</li>
          <li>页眉数量：{{ preview.header_count }}</li>
          <li>页脚数量：{{ preview.footer_count }}</li>
        </ul>
      </section>
      <section>
        <h2>标题候选</h2>
        <ul>
          {% for item in preview.title_candidates %}
          <li>{{ item.text }}{% if item.style_name %}（样式：{{ item.style_name }}）{% endif %}</li>
          {% endfor %}
        </ul>
      </section>
      <p><a href="/jobs/{{ job_id }}/download/structure_json">下载结构摘要 JSON</a></p>
      <p><a href="/">返回上传页</a></p>
    </main>
  </body>
</html>
```

- [ ] **Step 4: Extend download support**

Update `webapp/app.py` download route behavior expectation:

```python
path_value = job_result.get(kind, "")
```

No additional branching is needed as long as `structure_json` is stored in `JOB_RESULTS`.

- [ ] **Step 5: Run route tests to verify they pass**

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
git add webapp/app.py webapp/templates/index.html webapp/templates/structure_preview.html webapp/static/app.css tests/test_webapp_routes.py
git commit -m "feat: add document structure preview page"
```

## Task 3: Expand the Preview Page with Header/Footer, Table, and Style Summaries

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\services\structure_preview.py`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\templates\structure_preview.html`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\static\app.css`
- Modify: `C:\Users\admin\Desktop\JJBand\tests\test_structure_preview_service.py`

- [ ] **Step 1: Write the failing detail tests**

Add to `tests/test_structure_preview_service.py`:

```python
def test_build_structure_preview_includes_header_footer_table_and_style_details(tmp_path: Path) -> None:
    document_path = build_normalization_sample_docx(tmp_path / "paper.docx")

    preview = build_structure_preview(document_path, tmp_path)

    assert isinstance(preview.data["headers"], list)
    assert isinstance(preview.data["footers"], list)
    assert isinstance(preview.data["tables"], list)
    assert isinstance(preview.data["style_distribution"], list)
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
pytest tests/test_structure_preview_service.py::test_build_structure_preview_includes_header_footer_table_and_style_details -v
```

Expected:

```text
FAIL if preview service has not yet populated all detail collections
```

- [ ] **Step 3: Render all summary sections**

Update `webapp/templates/structure_preview.html` to include:

```html
<section>
  <h2>页眉页脚摘要</h2>
  <h3>页眉</h3>
  <ul>
    {% for item in preview.headers %}
    <li>{{ item.variant }} / sections={{ item.section_indices }} / items={{ item.item_count }}</li>
    {% endfor %}
  </ul>
  <h3>页脚</h3>
  <ul>
    {% for item in preview.footers %}
    <li>{{ item.variant }} / sections={{ item.section_indices }} / items={{ item.item_count }}</li>
    {% endfor %}
  </ul>
</section>

<section>
  <h2>表格摘要</h2>
  <ul>
    {% for item in preview.tables %}
    <li>行数：{{ item.row_count }} / 首行：{{ item.first_row_preview }}</li>
    {% endfor %}
  </ul>
</section>

<section>
  <h2>样式分布</h2>
  <ul>
    {% for item in preview.style_distribution %}
    <li>{{ item.style_name }}：{{ item.count }}</li>
    {% endfor %}
  </ul>
</section>
```

- [ ] **Step 4: Run tests to verify they pass**

Run:

```powershell
pytest tests/test_structure_preview_service.py tests/test_webapp_routes.py -v
```

Expected:

```text
PASS
```

- [ ] **Step 5: Commit**

```powershell
git add webapp/services/structure_preview.py webapp/templates/structure_preview.html webapp/static/app.css tests/test_structure_preview_service.py
git commit -m "feat: expand structure preview summaries"
```

## Task 4: Add Docs and Final Verification

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\README.md`
- Modify: `C:\Users\admin\Desktop\JJBand\docs\网页项目使用说明.md`

- [ ] **Step 1: Update README with the new structure-preview entry**

Add a section like:

```md
## 网页项目结构预览

网页入口现支持两类动作：

- 上传论文 + 规则包 zip 后直接规范化
- 只上传论文并解析文档结构

结构预览会输出：

- 页面中的结构摘要
- `document_structure_summary.json`
```

- [ ] **Step 2: Update the web usage doc**

Add a section like:

```md
## 解析论文结构

上传论文后点击“解析论文结构”会：

1. 调用 `prepare_phase1_input`
2. 调用 `parse_docx`
3. 展示结构预览页
4. 生成 `document_structure_summary.json`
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

- [ ] **Step 4: Smoke-test the web route**

Run:

```powershell
$env:PYTHONPATH='C:\Users\admin\Desktop\JJBand;C:\Users\admin\Desktop\JJBand\src'
python -c "from fastapi.testclient import TestClient; from webapp.app import app; print(TestClient(app).post('/parse-structure', files={'document_file': ('paper.docx', open('tests/fixtures/sample.docx','rb'), 'application/vnd.openxmlformats-officedocument.wordprocessingml.document')}).status_code)"
```

Expected:

```text
200
```

- [ ] **Step 5: Commit**

```powershell
git add README.md docs/网页项目使用说明.md
git commit -m "docs: add document structure preview guidance"
```

## Self-Review

### Spec coverage

- Upload one document without rule pack: covered in Task 2
- Reuse phase-1 conversion and DOCX parser: covered in Task 1
- Structure preview page: covered in Tasks 2 and 3
- JSON export: covered in Task 1 and route storage in Task 2
- Explicit error display: covered in Task 2

### Placeholder scan

- No `TODO` / `TBD`
- Every route and service task includes concrete file paths and code
- No “similar to previous task” shortcuts

### Type consistency

- `StructurePreviewResult` is introduced once and reused consistently
- `structure_json` is the single download key used across route and template flow
- Preview data keys are consistent across service tests and template rendering

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-04-21-document-structure-preview.md`. Two execution options:

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

Which approach?
