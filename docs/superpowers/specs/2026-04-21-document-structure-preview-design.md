# Document Structure Preview Design

## Goal

Add a local Windows web feature that lets a user upload one thesis document and inspect its parsed structure before any normalization is attempted.

This feature is intentionally limited to structure preview and export. It does not generate rules automatically and does not modify the uploaded document.

## Scope

### In scope

- Local Windows web app only
- Upload one `.doc` or `.docx` document
- Reuse the existing phase-1 input conversion path
- Reuse the existing DOCX parser
- Render a structure preview page
- Export one machine-readable structure summary JSON

### Out of scope

- Automatic rule generation
- Automatic school-spec parsing
- Heuristic title guessing beyond explicit preview labeling
- Batch preview
- Cloud deployment

## Why This Feature

The current web app already supports:

1. upload thesis document
2. upload rule-pack zip
3. normalize
4. download outputs

What is still missing is a transparent way to inspect what the engine can already see inside a document before rules are applied.

This preview feature fills that gap. It gives the user:

- a fast structural sanity check
- a way to see headers, footers, tables, and paragraph-style distribution
- a reusable JSON artifact for future rule-generation work

## User Flow

### Flow A: Parse structure only

1. User opens the upload page
2. User uploads one thesis document
3. User clicks `解析论文结构`
4. Backend:
   - runs `prepare_phase1_input`
   - runs `parse_docx`
   - builds a structure summary
5. Browser shows a structure preview page
6. User can download `document_structure_summary.json`

### Flow B: Parse failure

1. User uploads an unsupported file or a document that cannot enter the phase-1 pipeline
2. Backend returns a structured error page
3. UI shows the error explicitly

## Recommended Approach

### Option A: Preview facts only

Show only directly parsed document facts.

Pros:

- faithful to current engine
- no heuristics
- easiest to audit

Cons:

- less “smart” feeling

### Option B: Preview facts plus light candidate grouping

Show parsed facts and a small number of clearly labeled “title candidates”.

Pros:

- more useful to a human reader
- still possible without mutating the document

Cons:

- requires careful wording to avoid overclaiming

### Option C: Preview plus automatic candidate rules

Not recommended for this phase because it pushes the feature into heuristic inference and overlaps with future rule-generation work.

## Chosen Design

Use **Option B**:

- show parsed facts as the primary output
- include a lightweight “标题候选” section as a labeled preview aid
- do not claim that those candidates are final title classifications

## Backend Architecture

### Reused engine pieces

- `paper_format_normalizer.conversion.prepare_phase1_input`
- `paper_format_normalizer.parse.parse_docx`

### New web service

Add one new service module:

- `webapp/services/structure_preview.py`

Responsibilities:

- convert uploaded input into phase-1 working input
- parse the document
- summarize structure into a stable dict/dataclass
- write `document_structure_summary.json`

## Data Contract

### Input

- one uploaded document
- allowed suffixes:
  - `.docx`
  - `.doc`

### Output page sections

The preview page should show these sections:

1. **Basic counts**
   - body paragraph count
   - body table count
   - header count
   - footer count

2. **标题候选**
   - a flat list of candidate paragraph texts
   - each item includes:
     - text preview
     - original style name when available
   - candidates are presented only as preview candidates, not final semantic labels

3. **页眉页脚摘要**
   - header variants seen:
     - default
     - first_page
     - even_page
   - footer variants seen:
     - default
     - first_page
     - even_page
   - section index coverage for each parsed header/footer block

4. **表格摘要**
   - total table count
   - for each table:
     - row count
     - first row text preview

5. **样式分布**
   - most common paragraph styles in body paragraphs

### JSON export

Write:

- `document_structure_summary.json`

The JSON should contain at least:

- `input_name`
- `working_input_name`
- `paragraph_count`
- `table_count`
- `header_count`
- `footer_count`
- `title_candidates`
- `headers`
- `footers`
- `tables`
- `style_distribution`

## Candidate Title Rules

This feature should not run document classification or infer formal title levels.

Instead, the preview layer may present **candidate titles** using a narrow rule:

- body paragraphs only
- non-empty paragraphs only
- preview-labeled candidates selected from:
  - paragraphs with a non-empty style name that is not the dominant body style, or
  - paragraphs whose text shape strongly resembles common heading forms already used elsewhere in the project

The UI must label them as:

- `标题候选`

It must not label them as:

- `一级标题`
- `二级标题`
- `正式标题层级`

## UI Changes

### Upload page

Add a second action beside normalization:

- `解析论文结构`

This action should require only:

- `document_file`

It must not require a rule-pack zip.

### New result page

Add one new template:

- `webapp/templates/structure_preview.html`

Sections:

- page title
- job id
- structure counts
- title candidate list
- header/footer summary
- table summary
- style distribution
- download link for JSON
- back link to upload page

## Routes

### New route

- `POST /parse-structure`

Behavior:

- save uploaded document into a per-job directory
- convert via `prepare_phase1_input`
- parse via `parse_docx`
- build summary
- write JSON
- render preview page

### New download kind

Extend:

- `GET /jobs/{job_id}/download/{kind}`

with:

- `kind = structure_json`

## Filesystem Layout

Reuse the existing per-job layout:

```text
webapp/data/jobs/<job_id>/
  uploads/
  outputs/
  rules/
```

For structure-preview jobs:

- `uploads/` contains the original document
- `outputs/` contains `document_structure_summary.json`
- `rules/` remains unused

## Error Handling

Explicit user-facing failures only:

- unsupported input suffix
- `.doc` conversion failure
- parse failure

Error messages must remain plain and specific. The feature must not silently degrade into partial preview.

## Testing Strategy

### Service tests

- parse a sample `.docx` and verify summary counts
- verify JSON export file exists and contains expected keys

### Route tests

- `GET /` still works
- `POST /parse-structure` with sample `.docx` returns preview page
- bad document input returns structured error
- `GET /jobs/{job_id}/download/structure_json` returns the JSON file

## Delivery Boundaries

This feature is complete when:

1. user can upload a document without a rule pack
2. user can inspect a structure preview page
3. user can download `document_structure_summary.json`
4. tests cover the new route and service flow

This feature is not complete until it does all four of those things.
