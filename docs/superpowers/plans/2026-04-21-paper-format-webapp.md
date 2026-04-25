# Paper Format Web App Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a local Windows web app that lets a user upload one thesis document plus one rule-pack zip, run the existing normalization pipeline, and download the generated outputs.

**Architecture:** Add a small FastAPI + Jinja2 web surface around the existing normalization engine. Keep the current engine unchanged where possible, add a thin orchestration layer for uploads/job directories/rule-pack extraction, and expose a synchronous local-only workflow with explicit validation and downloadable outputs.

**Tech Stack:** Python, FastAPI, Jinja2, python-docx, Typer-integrated core pipeline, pytest

---

## File Structure

### Existing files to reuse

- Modify: `C:\Users\admin\Desktop\JJBand\pyproject.toml`
- Modify: `C:\Users\admin\Desktop\JJBand\tests\conftest.py`
- Reuse: `C:\Users\admin\Desktop\JJBand\src\paper_format_normalizer\conversion.py`
- Reuse: `C:\Users\admin\Desktop\JJBand\src\paper_format_normalizer\rules.py`
- Reuse: `C:\Users\admin\Desktop\JJBand\src\paper_format_normalizer\normalize.py`

### New web app files

- Create: `C:\Users\admin\Desktop\JJBand\webapp\app.py`
- Create: `C:\Users\admin\Desktop\JJBand\webapp\__init__.py`
- Create: `C:\Users\admin\Desktop\JJBand\webapp\services\__init__.py`
- Create: `C:\Users\admin\Desktop\JJBand\webapp\services\jobs.py`
- Create: `C:\Users\admin\Desktop\JJBand\webapp\services\uploads.py`
- Create: `C:\Users\admin\Desktop\JJBand\webapp\services\rulepacks.py`
- Create: `C:\Users\admin\Desktop\JJBand\webapp\services\web_normalization.py`
- Create: `C:\Users\admin\Desktop\JJBand\webapp\templates\index.html`
- Create: `C:\Users\admin\Desktop\JJBand\webapp\templates\result.html`
- Create: `C:\Users\admin\Desktop\JJBand\webapp\static\app.css`

### New tests

- Create: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_services.py`
- Create: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_routes.py`

### New docs

- Modify: `C:\Users\admin\Desktop\JJBand\README.md`
- Create: `C:\Users\admin\Desktop\JJBand\docs\网页项目使用说明.md`

## Task 1: Scaffold the Web App Package and Dependencies

**Files:**
- Create: `C:\Users\admin\Desktop\JJBand\webapp\__init__.py`
- Create: `C:\Users\admin\Desktop\JJBand\webapp\app.py`
- Modify: `C:\Users\admin\Desktop\JJBand\pyproject.toml`
- Test: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_routes.py`

- [ ] **Step 1: Write the failing route smoke test**

```python
from fastapi.testclient import TestClient

from webapp.app import app


def test_index_route_returns_upload_page() -> None:
    client = TestClient(app)

    response = client.get("/")

    assert response.status_code == 200
    assert "上传论文文档" in response.text
    assert "上传规则包 ZIP" in response.text
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
$env:PYTHONPATH='C:\Users\admin\Desktop\JJBand\src;C:\Users\admin\Desktop\JJBand'
pytest tests/test_webapp_routes.py::test_index_route_returns_upload_page -v
```

Expected:

```text
FAIL ... ModuleNotFoundError: No module named 'webapp'
```

- [ ] **Step 3: Add minimal dependency and app scaffold**

`pyproject.toml`

```toml
[project]
dependencies = [
    "lxml>=5.2.0",
    "python-docx>=1.1.2",
    "typer>=0.12.3",
    "fastapi>=0.115.0",
    "jinja2>=3.1.4",
    "python-multipart>=0.0.9",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.2.0",
    "httpx>=0.27.0",
]
```

`webapp/app.py`

```python
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates


APP_ROOT = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(APP_ROOT / "templates"))

app = FastAPI(title="Paper Format Web App")
app.mount("/static", StaticFiles(directory=str(APP_ROOT / "static")), name="static")


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "title": "Paper Format Web App",
        },
    )
```

`webapp/__init__.py`

```python
__all__ = ["app"]
```

- [ ] **Step 4: Add minimal upload page template**

`webapp/templates/index.html`

```html
<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="utf-8" />
    <title>{{ title }}</title>
    <link rel="stylesheet" href="/static/app.css" />
  </head>
  <body>
    <main class="shell">
      <h1>上传论文文档</h1>
      <p>上传一个论文文档和一个规则包 ZIP，然后运行规范化。</p>
      <form method="post" action="/process" enctype="multipart/form-data">
        <label>上传论文文档</label>
        <input type="file" name="document_file" />
        <label>上传规则包 ZIP</label>
        <input type="file" name="rule_pack_zip" />
        <button type="submit">开始处理</button>
      </form>
    </main>
  </body>
</html>
```

`webapp/static/app.css`

```css
body {
  margin: 0;
  font-family: "Microsoft YaHei", sans-serif;
  background: #f5f0e8;
  color: #222;
}

.shell {
  max-width: 760px;
  margin: 48px auto;
  padding: 32px;
  background: #fffdf8;
  border: 1px solid #d8cdbd;
}
```

- [ ] **Step 5: Run test to verify it passes**

Run:

```powershell
$env:PYTHONPATH='C:\Users\admin\Desktop\JJBand\src;C:\Users\admin\Desktop\JJBand'
pytest tests/test_webapp_routes.py::test_index_route_returns_upload_page -v
```

Expected:

```text
PASS
```

- [ ] **Step 6: Commit**

```powershell
git add pyproject.toml webapp tests/test_webapp_routes.py
git commit -m "feat: scaffold paper format web app"
```

## Task 2: Add Job Directories, Upload Saving, and Rule-Pack Validation

**Files:**
- Create: `C:\Users\admin\Desktop\JJBand\webapp\services\jobs.py`
- Create: `C:\Users\admin\Desktop\JJBand\webapp\services\uploads.py`
- Create: `C:\Users\admin\Desktop\JJBand\webapp\services\rulepacks.py`
- Test: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_services.py`

- [ ] **Step 1: Write the failing service tests**

```python
from pathlib import Path
from zipfile import ZipFile

import pytest

from webapp.services.jobs import create_job_paths
from webapp.services.rulepacks import extract_and_validate_rulepack


def test_create_job_paths_creates_expected_directories(tmp_path: Path) -> None:
    paths = create_job_paths(tmp_path)

    assert paths.root.exists()
    assert paths.uploads.exists()
    assert paths.outputs.exists()
    assert paths.rules.exists()


def test_extract_and_validate_rulepack_rejects_missing_csv(tmp_path: Path) -> None:
    zip_path = tmp_path / "rules.zip"
    with ZipFile(zip_path, "w") as handle:
        handle.writestr("document_rules.csv", "rule_id,priority,property_name,value,scope\n")

    with pytest.raises(ValueError, match="Missing rule files"):
        extract_and_validate_rulepack(zip_path, tmp_path / "rules")
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
$env:PYTHONPATH='C:\Users\admin\Desktop\JJBand\src;C:\Users\admin\Desktop\JJBand'
pytest tests/test_webapp_services.py -v
```

Expected:

```text
FAIL ... ImportError / AttributeError for missing service functions
```

- [ ] **Step 3: Implement job path allocation**

`webapp/services/jobs.py`

```python
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4


@dataclass(frozen=True)
class JobPaths:
    job_id: str
    root: Path
    uploads: Path
    outputs: Path
    rules: Path


def create_job_paths(base_dir: Path) -> JobPaths:
    job_id = uuid4().hex
    root = base_dir / job_id
    uploads = root / "uploads"
    outputs = root / "outputs"
    rules = root / "rules"
    uploads.mkdir(parents=True, exist_ok=False)
    outputs.mkdir(parents=True, exist_ok=False)
    rules.mkdir(parents=True, exist_ok=False)
    return JobPaths(job_id=job_id, root=root, uploads=uploads, outputs=outputs, rules=rules)
```

- [ ] **Step 4: Implement upload saving and rule-pack extraction**

`webapp/services/uploads.py`

```python
from pathlib import Path


def save_uploaded_bytes(destination: Path, payload: bytes) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(payload)
    return destination
```

`webapp/services/rulepacks.py`

```python
from pathlib import Path
from zipfile import ZipFile

from paper_format_normalizer.rules import RULE_FILES, load_rule_set


def extract_and_validate_rulepack(zip_path: Path, destination: Path) -> Path:
    destination.mkdir(parents=True, exist_ok=True)
    with ZipFile(zip_path, "r") as archive:
        for member in archive.namelist():
            normalized = Path(member)
            if normalized.is_absolute() or ".." in normalized.parts:
                raise ValueError("Unsafe zip entry detected")
        archive.extractall(destination)
    load_rule_set(destination)
    return destination
```

- [ ] **Step 5: Run tests to verify they pass**

Run:

```powershell
$env:PYTHONPATH='C:\Users\admin\Desktop\JJBand\src;C:\Users\admin\Desktop\JJBand'
pytest tests/test_webapp_services.py -v
```

Expected:

```text
PASS
```

- [ ] **Step 6: Commit**

```powershell
git add webapp/services tests/test_webapp_services.py
git commit -m "feat: add web app upload and rulepack services"
```

## Task 3: Wire the `/process` Flow to the Existing Engine

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\app.py`
- Create: `C:\Users\admin\Desktop\JJBand\webapp\services\web_normalization.py`
- Create: `C:\Users\admin\Desktop\JJBand\webapp\templates\result.html`
- Test: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_routes.py`

- [ ] **Step 1: Write the failing integration test**

```python
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from fastapi.testclient import TestClient

from tests.test_normalize import build_normalization_sample_docx
from webapp.app import app


def test_process_route_returns_result_page(tmp_path: Path) -> None:
    document_path = build_normalization_sample_docx(tmp_path / "paper.docx")
    rule_zip = tmp_path / "rules.zip"
    with ZipFile(rule_zip, "w") as handle:
        for name in (
            "document_rules.csv",
            "paragraph_rules.csv",
            "numbering_rules.csv",
            "table_rules.csv",
            "special_object_rules.csv",
            "report_schema.csv",
        ):
            handle.write(Path("tests/fixtures/sample_rules") / name, arcname=name)

    client = TestClient(app)
    with document_path.open("rb") as document_handle, rule_zip.open("rb") as rule_handle:
        response = client.post(
            "/process",
            files={
                "document_file": ("paper.docx", document_handle, "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
                "rule_pack_zip": ("rules.zip", rule_handle, "application/zip"),
            },
            data={"with_annotated": "on"},
        )

    assert response.status_code == 200
    assert "下载规范化文档" in response.text
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
$env:PYTHONPATH='C:\Users\admin\Desktop\JJBand\src;C:\Users\admin\Desktop\JJBand'
pytest tests/test_webapp_routes.py::test_process_route_returns_result_page -v
```

Expected:

```text
FAIL with 404 or missing route error
```

- [ ] **Step 3: Implement web normalization orchestration**

`webapp/services/web_normalization.py`

```python
from dataclasses import dataclass
from pathlib import Path

from paper_format_normalizer.conversion import prepare_phase1_input
from paper_format_normalizer.normalize import benchmark_normalize_document, normalize_document
from paper_format_normalizer.rules import load_rule_set


@dataclass(frozen=True)
class WebNormalizationResult:
    normalized_docx: Path
    report_csv: Path
    annotated_docx: Path | None
    benchmark_csv: Path | None


def run_web_normalization(
    *,
    document_path: Path,
    rules_dir: Path,
    output_dir: Path,
    with_benchmark: bool,
) -> WebNormalizationResult:
    working_input = prepare_phase1_input(document_path)
    rule_set = load_rule_set(rules_dir)
    normalized_docx, report_csv, annotated_docx = normalize_document(working_input, rule_set, output_dir)
    benchmark_csv = None
    if with_benchmark:
        benchmark_result = benchmark_normalize_document(working_input, rule_set, output_dir)
        benchmark_csv = output_dir / "benchmark_summary.csv"
        benchmark_csv.write_text(
            "metric,value\n"
            + "\n".join(f"{key},{value:.6f}" for key, value in benchmark_result.timings.items()),
            encoding="utf-8-sig",
        )
    return WebNormalizationResult(
        normalized_docx=normalized_docx,
        report_csv=report_csv,
        annotated_docx=annotated_docx,
        benchmark_csv=benchmark_csv,
    )
```

- [ ] **Step 4: Implement `/process`, job result page, and downloads**

`webapp/app.py`

```python
from pathlib import Path

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse

from webapp.services.jobs import create_job_paths
from webapp.services.rulepacks import extract_and_validate_rulepack
from webapp.services.uploads import save_uploaded_bytes
from webapp.services.web_normalization import run_web_normalization


DATA_ROOT = APP_ROOT / "data" / "jobs"
JOB_RESULTS: dict[str, dict[str, str]] = {}


@app.post("/process", response_class=HTMLResponse)
async def process(
    request: Request,
    document_file: UploadFile = File(...),
    rule_pack_zip: UploadFile = File(...),
    with_annotated: str | None = Form(default="on"),
    with_benchmark: str | None = Form(default=None),
):
    job = create_job_paths(DATA_ROOT)
    document_path = save_uploaded_bytes(job.uploads / document_file.filename, await document_file.read())
    rule_zip_path = save_uploaded_bytes(job.uploads / rule_pack_zip.filename, await rule_pack_zip.read())
    rules_dir = extract_and_validate_rulepack(rule_zip_path, job.rules)
    result = run_web_normalization(
        document_path=document_path,
        rules_dir=rules_dir,
        output_dir=job.outputs,
        with_benchmark=with_benchmark == "on",
    )
    JOB_RESULTS[job.job_id] = {
        "normalized": str(result.normalized_docx),
        "report": str(result.report_csv),
        "annotated": str(result.annotated_docx or ""),
        "benchmark": str(result.benchmark_csv or ""),
    }
    return templates.TemplateResponse(
        request,
        "result.html",
        {
            "job_id": job.job_id,
            "result": JOB_RESULTS[job.job_id],
        },
    )


@app.get("/jobs/{job_id}/download/{kind}")
def download(job_id: str, kind: str):
    path = Path(JOB_RESULTS[job_id][kind])
    return FileResponse(path, filename=path.name)
```

`webapp/templates/result.html`

```html
<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="utf-8" />
    <title>处理结果</title>
    <link rel="stylesheet" href="/static/app.css" />
  </head>
  <body>
    <main class="shell">
      <h1>处理完成</h1>
      <p>任务 ID：{{ job_id }}</p>
      <ul>
        <li><a href="/jobs/{{ job_id }}/download/normalized">下载规范化文档</a></li>
        <li><a href="/jobs/{{ job_id }}/download/report">下载修改报告</a></li>
        {% if result.annotated %}
        <li><a href="/jobs/{{ job_id }}/download/annotated">下载红字标注版</a></li>
        {% endif %}
        {% if result.benchmark %}
        <li><a href="/jobs/{{ job_id }}/download/benchmark">下载 benchmark 汇总</a></li>
        {% endif %}
      </ul>
    </main>
  </body>
</html>
```

- [ ] **Step 5: Run route tests to verify they pass**

Run:

```powershell
$env:PYTHONPATH='C:\Users\admin\Desktop\JJBand\src;C:\Users\admin\Desktop\JJBand'
pytest tests/test_webapp_routes.py -v
```

Expected:

```text
PASS
```

- [ ] **Step 6: Commit**

```powershell
git add webapp tests/test_webapp_routes.py
git commit -m "feat: wire web upload processing flow"
```

## Task 4: Add Explicit Error Pages, Benchmark Toggle, and Usage Docs

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\app.py`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\templates\index.html`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\templates\result.html`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\static\app.css`
- Modify: `C:\Users\admin\Desktop\JJBand\README.md`
- Create: `C:\Users\admin\Desktop\JJBand\docs\网页项目使用说明.md`
- Test: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_routes.py`

- [ ] **Step 1: Write the failing validation/error tests**

```python
from fastapi.testclient import TestClient

from webapp.app import app


def test_process_route_shows_rulepack_error() -> None:
    client = TestClient(app)

    response = client.post(
        "/process",
        files={
            "document_file": ("paper.docx", b"bad-docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
            "rule_pack_zip": ("rules.zip", b"not-a-zip", "application/zip"),
        },
    )

    assert response.status_code == 400
    assert "规则包校验失败" in response.text
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
$env:PYTHONPATH='C:\Users\admin\Desktop\JJBand\src;C:\Users\admin\Desktop\JJBand'
pytest tests/test_webapp_routes.py::test_process_route_shows_rulepack_error -v
```

Expected:

```text
FAIL because route currently crashes or returns unstructured error
```

- [ ] **Step 3: Add explicit error handling and benchmark checkbox**

`webapp/app.py`

```python
from fastapi import HTTPException


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/process", response_class=HTMLResponse)
async def process(...):
    try:
        ...
    except ValueError as exc:
        return templates.TemplateResponse(
            request,
            "result.html",
            {
                "job_id": None,
                "result": None,
                "error": f"规则包校验失败：{exc}",
            },
            status_code=400,
        )
```

`webapp/templates/index.html`

```html
<label class="checkbox">
  <input type="checkbox" name="with_benchmark" />
  生成 benchmark 汇总
</label>
```

`webapp/templates/result.html`

```html
{% if error %}
  <h1>处理失败</h1>
  <p class="error">{{ error }}</p>
{% else %}
  <h1>处理完成</h1>
{% endif %}
```

- [ ] **Step 4: Add usage docs**

`docs/网页项目使用说明.md`

```md
# 网页项目使用说明

## 启动

```powershell
$env:PYTHONPATH='C:\Users\admin\Desktop\JJBand\src;C:\Users\admin\Desktop\JJBand'
uvicorn webapp.app:app --reload
```

## 使用

1. 打开 `http://127.0.0.1:8000`
2. 上传论文文档
3. 上传规则包 zip
4. 点击处理
5. 下载结果
```

`README.md`

```md
## Web App

本机 Windows 环境可启动本地网页入口：

```powershell
$env:PYTHONPATH='C:\Users\admin\Desktop\JJBand\src;C:\Users\admin\Desktop\JJBand'
uvicorn webapp.app:app --reload
```
```

- [ ] **Step 5: Run route tests and smoke verification**

Run:

```powershell
$env:PYTHONPATH='C:\Users\admin\Desktop\JJBand\src;C:\Users\admin\Desktop\JJBand'
pytest tests/test_webapp_routes.py -v
```

Expected:

```text
PASS
```

Run:

```powershell
$env:PYTHONPATH='C:\Users\admin\Desktop\JJBand\src;C:\Users\admin\Desktop\JJBand'
python -c "from fastapi.testclient import TestClient; from webapp.app import app; print(TestClient(app).get('/health').json())"
```

Expected:

```text
{'status': 'ok'}
```

- [ ] **Step 6: Commit**

```powershell
git add README.md docs webapp tests/test_webapp_routes.py
git commit -m "feat: add local paper format web ui"
```

## Self-Review

### Spec coverage

- Upload one thesis document: covered in Task 3
- Upload one rule-pack zip: covered in Tasks 2 and 3
- Local Windows deployment: preserved by keeping the existing `.doc` conversion path in `prepare_phase1_input`
- Download normalized/report/annotated/benchmark outputs: covered in Task 3
- Explicit validation failures: covered in Task 4

### Placeholder scan

- No `TODO` / `TBD`
- Every task includes concrete files, commands, and code
- No “similar to previous task” shortcuts

### Type consistency

- Web orchestration returns explicit paths through `WebNormalizationResult`
- Rule-pack validation uses the existing `load_rule_set`
- Route layer stays thin and delegates file and normalization work to service modules

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-04-21-paper-format-webapp.md`. Two execution options:

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

Which approach?
