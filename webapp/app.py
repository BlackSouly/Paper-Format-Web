import json
from pathlib import Path
from zipfile import BadZipFile

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from paper_format_normalizer.conversion import Phase1ConversionError
from webapp.services.candidate_rulepack_export import (
    DraftRulepackExportResult,
    export_selected_candidates_rulepack,
)
from webapp.services.jobs import create_job_paths
from webapp.services.rulepacks import extract_and_validate_rulepack
from webapp.services.spec_rule_candidates import extract_rule_candidates
from webapp.services.structure_preview import build_structure_preview
from webapp.services.uploads import save_uploaded_bytes
from webapp.services.web_normalization import run_web_normalization


APP_ROOT = Path(__file__).resolve().parent
DATA_ROOT = APP_ROOT / "data" / "jobs"
templates = Jinja2Templates(directory=str(APP_ROOT / "templates"))

app = FastAPI(title="Paper Format Web App")
app.mount("/static", StaticFiles(directory=str(APP_ROOT / "static")), name="static")

JOB_RESULTS: dict[str, dict[str, str]] = {}


@app.get("/", response_class=HTMLResponse)
def index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "title": "Paper Format Web App",
        },
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/process", response_class=HTMLResponse)
async def process(
    request: Request,
    document_file: UploadFile = File(...),
    rule_pack_zip: UploadFile = File(...),
    with_annotated: str | None = Form(default="on"),
    with_benchmark: str | None = Form(default=None),
) -> HTMLResponse:
    job = create_job_paths(DATA_ROOT)
    document_name = Path(document_file.filename or "document.docx").name
    rule_pack_name = Path(rule_pack_zip.filename or "rules.zip").name

    try:
        document_path = save_uploaded_bytes(
            job.uploads / document_name,
            await document_file.read(),
        )
        rule_zip_path = save_uploaded_bytes(
            job.uploads / rule_pack_name,
            await rule_pack_zip.read(),
        )
        rules_dir = extract_and_validate_rulepack(rule_zip_path, job.rules)
        result = run_web_normalization(
            document_path=document_path,
            rules_dir=rules_dir,
            output_dir=job.outputs,
            with_benchmark=with_benchmark == "on",
        )
    except BadZipFile as exc:
        return _render_result(
            request=request,
            job_id=job.job_id,
            result=None,
            error=f"规则包校验失败：{exc}",
            status_code=400,
        )
    except Phase1ConversionError as exc:
        return _render_result(
            request=request,
            job_id=job.job_id,
            result=None,
            error=f"文档预处理失败：{exc}",
            status_code=400,
        )
    except ValueError as exc:
        return _render_result(
            request=request,
            job_id=job.job_id,
            result=None,
            error=f"规则包校验失败：{exc}",
            status_code=400,
        )

    JOB_RESULTS[job.job_id] = {
        "normalized": str(result.normalized_docx),
        "report": str(result.report_csv),
        "annotated": str(result.annotated_docx) if with_annotated == "on" else "",
        "benchmark": str(result.benchmark_csv) if result.benchmark_csv is not None else "",
    }

    return _render_result(
        request=request,
        job_id=job.job_id,
        result=JOB_RESULTS[job.job_id],
        error=None,
        status_code=200,
    )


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
        return templates.TemplateResponse(
            request,
            "structure_preview.html",
            {
                "job_id": job.job_id,
                "error": f"文档预处理失败：{exc}",
                "preview": None,
            },
            status_code=400,
        )
    except ValueError as exc:
        return templates.TemplateResponse(
            request,
            "structure_preview.html",
            {
                "job_id": job.job_id,
                "error": f"结构解析失败：{exc}",
                "preview": None,
            },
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
            "error": None,
            "preview": preview.data,
            "preview_json": json.dumps(preview.data, ensure_ascii=False, indent=2),
        },
        status_code=200,
    )


@app.post("/extract-rule-candidates", response_class=HTMLResponse)
async def extract_rule_candidates_preview(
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
    except Phase1ConversionError as exc:
        return _render_rule_candidate_preview(
            request=request,
            job_id=job.job_id,
            preview=None,
            preview_json=None,
            error=f"规范文档预处理失败：{exc}",
            status_code=400,
            selected_candidate_ids=set(),
            export_result=None,
        )
    except ValueError as exc:
        return _render_rule_candidate_preview(
            request=request,
            job_id=job.job_id,
            preview=None,
            preview_json=None,
            error=f"候选规则提取失败：{exc}",
            status_code=400,
            selected_candidate_ids=set(),
            export_result=None,
        )

    JOB_RESULTS[job.job_id] = {
        "rule_candidates_json": str(preview.summary_path),
    }

    return _render_rule_candidate_preview(
        request=request,
        job_id=job.job_id,
        preview=preview.data,
        preview_json=json.dumps(preview.data, ensure_ascii=False, indent=2),
        error=None,
        status_code=200,
        selected_candidate_ids=set(),
        export_result=None,
    )


@app.post("/jobs/{job_id}/export-rulepack", response_class=HTMLResponse)
async def export_rulepack(
    request: Request,
    job_id: str,
    selected_candidate_ids: list[str] = Form(default=[]),
) -> HTMLResponse:
    job_result = JOB_RESULTS.get(job_id)
    if job_result is None:
        raise HTTPException(status_code=404, detail="job not found")

    summary_path_value = job_result.get("rule_candidates_json", "")
    if not summary_path_value:
        raise HTTPException(status_code=404, detail="rule candidate summary not found")

    summary_path = Path(summary_path_value)
    if not summary_path.is_file():
        raise HTTPException(status_code=404, detail="rule candidate summary missing")

    summary = json.loads(summary_path.read_text(encoding="utf-8-sig"))
    form_data = await request.form()
    summary = _apply_candidate_field_edits(summary, form_data)
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8-sig",
    )
    selected_ids = {
        str(candidate_id).strip()
        for candidate_id in form_data.getlist("selected_candidate_ids")
        if str(candidate_id).strip()
    }

    try:
        export_result = export_selected_candidates_rulepack(
            summary=summary,
            selected_candidate_ids=selected_ids,
            rules_dir=DATA_ROOT / job_id / "rules",
            output_dir=DATA_ROOT / job_id / "outputs",
        )
    except ValueError as exc:
        return _render_rule_candidate_preview(
            request=request,
            job_id=job_id,
            preview=summary,
            preview_json=json.dumps(summary, ensure_ascii=False, indent=2),
            error=str(exc),
            status_code=400,
            selected_candidate_ids=selected_ids,
            export_result=None,
        )

    rules_dir = DATA_ROOT / job_id / "rules"
    job_result["draft_rulepack_zip"] = str(export_result.zip_path)
    job_result.update(
        {
            "draft_document_rules_csv": str(rules_dir / "document_rules.csv"),
            "draft_paragraph_rules_csv": str(rules_dir / "paragraph_rules.csv"),
            "draft_numbering_rules_csv": str(rules_dir / "numbering_rules.csv"),
            "draft_table_rules_csv": str(rules_dir / "table_rules.csv"),
            "draft_special_object_rules_csv": str(rules_dir / "special_object_rules.csv"),
            "draft_report_schema_csv": str(rules_dir / "report_schema.csv"),
        }
    )

    return _render_rule_candidate_preview(
        request=request,
        job_id=job_id,
        preview=summary,
        preview_json=json.dumps(summary, ensure_ascii=False, indent=2),
        error=None,
        status_code=200,
        selected_candidate_ids=selected_ids,
        export_result=export_result,
    )


@app.get("/jobs/{job_id}/download/{kind}")
def download(job_id: str, kind: str) -> FileResponse:
    job_result = JOB_RESULTS.get(job_id)
    if job_result is None:
        raise HTTPException(status_code=404, detail="job not found")
    path_value = job_result.get(kind, "")
    if not path_value:
        raise HTTPException(status_code=404, detail="artifact not found")
    path = Path(path_value)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="artifact file missing")
    return FileResponse(path, filename=path.name)


def _render_result(
    *,
    request: Request,
    job_id: str,
    result: dict[str, str] | None,
    error: str | None,
    status_code: int,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "result.html",
        {
            "job_id": job_id,
            "result": result,
            "error": error,
        },
        status_code=status_code,
    )


def _render_rule_candidate_preview(
    *,
    request: Request,
    job_id: str,
    preview: dict[str, object] | None,
    preview_json: str | None,
    error: str | None,
    status_code: int,
    selected_candidate_ids: set[str],
    export_result: DraftRulepackExportResult | None,
) -> HTMLResponse:
    normalized_preview = _normalize_candidate_preview(preview)
    return templates.TemplateResponse(
        request,
        "rule_candidate_preview.html",
        {
            "job_id": job_id,
            "error": error,
            "preview": normalized_preview,
            "preview_json": preview_json,
            "selected_candidate_ids": selected_candidate_ids,
            "export_result": export_result,
            "suggestion_banner": "自动建议 / 确定性建议",
        },
        status_code=status_code,
    )


def _apply_candidate_field_edits(
    summary: dict[str, object],
    form_data: object,
) -> dict[str, object]:
    for domain_name in _rule_candidate_domain_names(summary):
        candidates = summary.get(domain_name, [])
        if not isinstance(candidates, list):
            continue
        for candidate in candidates:
            if not isinstance(candidate, dict):
                continue
            candidate_id = str(candidate.get("candidate_id", "")).strip()
            if not candidate_id:
                continue
            property_key = f"candidate_property_{candidate_id}"
            value_key = f"candidate_value_{candidate_id}"
            property_value = _get_form_value(form_data, property_key)
            value_value = _get_form_value(form_data, value_key)
            if property_value is not None:
                candidate["candidate_property"] = property_value
            if value_value is not None:
                candidate["candidate_value"] = value_value
    return summary


def _normalize_candidate_preview(
    preview: dict[str, object] | None,
) -> dict[str, object] | None:
    if preview is None:
        return None

    for domain_name in _rule_candidate_domain_names(preview):
        candidates = preview.get(domain_name, [])
        if not isinstance(candidates, list):
            continue
        for candidate in candidates:
            if not isinstance(candidate, dict):
                continue
            if candidate.get("candidate_property") is None:
                candidate["candidate_property"] = ""
            if candidate.get("candidate_value") is None:
                candidate["candidate_value"] = ""
    return preview


def _rule_candidate_domain_names(summary: dict[str, object]) -> list[str]:
    metadata = summary.get("metadata")
    if isinstance(metadata, dict):
        domain_order = metadata.get("domain_order")
        if isinstance(domain_order, list):
            return [str(domain_name) for domain_name in domain_order]
    return [
        "document_rules",
        "paragraph_rules",
        "numbering_rules",
        "table_rules",
        "special_object_rules",
        "report_schema",
    ]


def _get_form_value(form_data: object, key: str) -> str | None:
    if hasattr(form_data, "get"):
        value = form_data.get(key)  # type: ignore[call-arg]
        if value is None:
            return None
        return str(value).strip()
    return None
