# Paper Format Web App Design

## Goal

Build a local Windows web app around the existing `paper_format_normalizer` engine so a user can:

1. Upload a thesis document (`.doc` / `.docx`)
2. Upload a rule-pack zip containing the six CSV rule files
3. Run normalization through the existing pipeline
4. Download:
   - normalized `.docx`
   - strict change report `.csv`
   - annotated `.docx`
   - optional benchmark summary `.csv`

This first version is intentionally narrow. It does not attempt to parse a school spec document into rules automatically.

## Scope

### In scope

- Local Windows deployment only
- Single-document upload and processing
- Rule-pack zip upload
- Reuse existing pipeline:
  - `prepare_phase1_input`
  - `load_rule_set`
  - `normalize_document`
  - `benchmark_normalize_document`
- Browser-based upload form
- Result download page
- Basic error presentation

### Out of scope

- Cloud deployment
- User accounts
- Multi-user concurrency
- Background task queue
- Automatic rule extraction from `.docx` / `.pdf` spec documents
- Visual rule editor
- Batch web processing

## Why Local Windows First

The current `.doc -> .docx` conversion path depends on local Word COM automation. That path is faithful to the current engine and is practical on a Windows workstation, but it should not be assumed to work in Linux/cloud deployment.

By fixing deployment to local Windows in phase 1, the web app can preserve existing behavior without introducing alternative converters or fallback logic.

## User Flow

### Flow A: Direct normalization with rule pack

1. User opens the local web page
2. User uploads:
   - one thesis document
   - one rule-pack zip
3. User optionally checks:
   - generate annotated document
   - generate benchmark summary
4. User clicks `Process`
5. Backend validates uploads and runs the existing pipeline
6. Result page shows:
   - success/failure
   - download links
   - timing summary when benchmark is enabled

### Flow B: Validation failure

1. User uploads invalid rule zip or unsupported file
2. Backend returns a structured error
3. UI shows the error inline without pretending work succeeded

## Recommended Architecture

### Option A: FastAPI + Jinja2

Recommended for phase 1.

Pros:

- Fast to implement
- Minimal moving parts
- Easy to ship on one Windows machine
- Fits the existing Python codebase

Cons:

- UI is less dynamic than a SPA

### Option B: FastAPI + static HTML/JS

Viable, but more frontend wiring for little benefit in phase 1.

### Option C: React + API backend

Not recommended for phase 1 because the added frontend complexity is not justified by the current scope.

## Chosen Architecture

- Backend: FastAPI
- Templates: Jinja2
- Static assets: minimal CSS and vanilla JS
- Storage: local filesystem under a dedicated web app data directory

## Filesystem Layout

Proposed new app area:

```text
webapp/
  app.py
  templates/
    index.html
    result.html
  static/
    app.css
  services/
    jobs.py
    uploads.py
    rulepacks.py
    web_normalization.py
  data/
    uploads/
    jobs/
    outputs/
```

### Storage rules

- Every submission gets a `job_id`
- Each job gets its own directory
- Uploaded files are stored unchanged inside that job directory
- Extracted rule zip is stored in a dedicated rule directory for that job
- Outputs are written into the same job directory

This keeps the pipeline auditable and avoids hidden state.

## Rule-Pack Contract

The uploaded zip must contain exactly the six required CSV files:

- `document_rules.csv`
- `paragraph_rules.csv`
- `numbering_rules.csv`
- `table_rules.csv`
- `special_object_rules.csv`
- `report_schema.csv`

Validation behavior:

- Missing file -> reject
- Wrong header schema -> reject
- Invalid row values -> reject

The web app must not silently repair malformed rule packs.

## UI Design

### Page 1: Upload

Sections:

1. Document upload
2. Rule-pack zip upload
3. Options
   - generate annotated document: default on
   - generate benchmark summary: default off
4. Submit button

### Page 2: Result

Sections:

1. Job status
2. Download links
3. Error details when failed
4. Optional benchmark timings

The first version should remain intentionally simple and avoid dashboards, task tables, or complex job management UI.

## API Surface

### `GET /`

Render upload form.

### `POST /process`

Multipart form:

- `document_file`
- `rule_pack_zip`
- `with_annotated`
- `with_benchmark`

Behavior:

- Save upload files
- Extract and validate rule pack
- Call existing normalization pipeline
- Redirect to result page

### `GET /jobs/{job_id}`

Render result page.

### `GET /jobs/{job_id}/download/{kind}`

`kind` is one of:

- `normalized`
- `report`
- `annotated`
- `benchmark`

### `GET /health`

Simple health endpoint.

## Backend Service Responsibilities

### `uploads.py`

- Save uploaded document
- Save uploaded zip
- Enforce allowed extensions

### `rulepacks.py`

- Extract zip
- Validate presence of six CSV files
- Return extracted rule-pack directory

### `jobs.py`

- Create `job_id`
- Allocate per-job directories
- Read/write job metadata

### `web_normalization.py`

- Orchestrate:
  - `prepare_phase1_input`
  - `load_rule_set`
  - `normalize_document`
  - optional `benchmark_normalize_document`

## Error Handling

Errors must be explicit and user-facing:

- unsupported input suffix
- `.doc` conversion failure
- malformed zip
- missing rule files
- invalid CSV schema
- normalization failure

The app should display errors plainly; it must not fallback to partial processing or guess missing inputs.

## Benchmark Integration

If `with_benchmark` is enabled:

- Run `benchmark_normalize_document`
- Write benchmark summary CSV into the job output directory
- Display timing summary on the result page

If disabled:

- Only run the normal normalization pipeline

## Security / Operational Boundaries

Because this is local-only in phase 1:

- no authentication in first version
- no remote multi-user access assumptions
- no background workers

Still required:

- isolate jobs by directory
- reject suspicious zip contents like directory traversal on extraction

## Testing Strategy

### Unit tests

- upload validation
- zip extraction and six-file validation
- job directory allocation

### Integration tests

- upload a sample `.docx` + valid rule zip -> outputs exist
- upload malformed rule zip -> fail with message
- upload `.doc` with mocked conversion path -> outputs exist
- benchmark-enabled request -> benchmark CSV exists

### Non-goal for phase 1

- browser automation or end-to-end visual tests

## Phased Delivery

### Phase 1

- Upload thesis
- Upload rule-pack zip
- Process one document
- Download outputs

### Phase 2

- Optional benchmark display improvements
- Better result page detail

### Phase 3

- Spec-document parsing assistant
- Candidate rule generation and confirmation UI

## Decision Summary

For the first web version:

- deploy locally on Windows
- use FastAPI + Jinja2
- accept one document plus one rule-pack zip
- keep processing synchronous
- reuse the current normalization engine directly
- reject malformed inputs explicitly rather than guessing
