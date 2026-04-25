# School Spec DOCX Rule Candidate Extraction Design

## Goal

Add a local Windows web feature that accepts one school formatting-specification `.docx` file and extracts a preview of candidate rules, grouped according to the six-rule-pack model already used by the project.

This first version does **not** generate a final rule pack automatically and does **not** run normalization directly from extracted candidates.

## Scope

### In scope

- Local Windows web app only
- Upload one school specification `.docx`
- Parse the `.docx` structure
- Extract candidate rule statements from the spec document
- Group candidates by the six CSV domains:
  - `document_rules`
  - `paragraph_rules`
  - `numbering_rules`
  - `table_rules`
  - `special_object_rules`
  - `report_schema`
- Render a browser preview page
- Export one machine-readable candidate JSON

### Out of scope

- PDF input
- Automatic final rule-pack generation
- Automatic normalization execution from extracted candidates
- Heuristic guessing from incomplete or ambiguous prose
- Batch processing
- Cloud deployment

## Why This Feature

The current system already supports:

1. uploading a thesis document
2. uploading a rule-pack zip
3. normalization
4. document structure preview

What is still missing is a structured bridge from a school's natural-language formatting guide to the existing six-CSV rule model.

This feature provides that bridge in a controlled way:

- extract candidate rules
- show them grouped and reviewable
- keep the final decision with the user

## Input Boundary

Phase 1 accepts only school-specification `.docx` inputs.

Rationale:

- `.docx` is structurally more stable than PDF
- the project already has a faithful DOCX parsing path
- restricting the input keeps the extraction layer aligned with the “no heuristic bandages” rule

If the user uploads anything else, the system must reject it explicitly.

## Recommended Approaches

### Option A: Candidate extraction only

Upload the school-spec `.docx`, extract candidate rules, group them by domain, display them, and export them as JSON.

Pros:

- safest phase-1 scope
- preserves explicit human review
- avoids pretending ambiguous prose is already executable

Cons:

- still requires a later confirmation/export step

### Option B: Candidate extraction plus draft rule-pack export

Generate a zip containing draft CSVs immediately after extraction.

Pros:

- closer to the eventual workflow

Cons:

- higher risk of users mistaking draft candidates for final rules

### Option C: Candidate extraction plus direct normalization

Not recommended for phase 1 because it collapses review and execution into one step and would overclaim confidence in natural-language interpretation.

## Chosen Design

Use **Option A**:

- accept one school-spec `.docx`
- extract candidate rules
- group them by six rule domains
- display them as candidate-only output
- export one JSON summary

No executable rule pack is created in this phase.

## User Flow

### Flow A: Extract rule candidates from school spec

1. User opens the local web app
2. User uploads one school formatting-specification `.docx`
3. User clicks `提取候选规则`
4. Backend:
   - validates the suffix
   - parses the `.docx`
   - extracts candidate rule statements
   - groups them by rule domain
   - writes one JSON summary
5. Browser shows a candidate preview page
6. User can download the JSON summary

### Flow B: Invalid input

1. User uploads a non-`.docx` file
2. Backend rejects it explicitly
3. UI shows a structured error page

## Extraction Principles

This feature must remain strict and review-oriented.

Therefore the extraction layer should:

- prefer explicit formatting statements that can be localized to concrete objects
- preserve original evidence text from the spec
- mark ambiguous statements as candidates, not decisions
- avoid silently inventing missing target properties

The feature must not:

- auto-fill missing values
- infer unstated font sizes
- merge vague prose into executable rows
- synthesize final CSV rows without keeping traceable evidence

## Candidate Data Model

Each extracted candidate should contain at least:

- `candidate_id`
- `target_domain`
- `target_object`
- `candidate_property`
- `candidate_value`
- `source_text`
- `source_section`
- `confidence_label`
- `notes`

### Domain mapping

Candidates are grouped under:

- `document_rules`
- `paragraph_rules`
- `numbering_rules`
- `table_rules`
- `special_object_rules`
- `report_schema`

For phase 1, `report_schema` will usually be empty or carry a note that it remains manually maintained.

## Extraction Strategy

### 1. Parse the school-spec `.docx`

Use the existing DOCX parser path where helpful, but the extractor may also need direct paragraph iteration to preserve source paragraph order and text.

### 2. Detect explicit formatting statements

Examples of extractable statements:

- page margins
- paper size
- page-number wording
- title font/size/alignment
- body font/size/line spacing
- table font/size/alignment

### 3. Map each statement into one candidate domain

Examples:

- “正文宋体小四” -> `paragraph_rules`
- “页边距上 2.54cm” -> `document_rules`
- “一级标题使用……” -> `paragraph_rules`
- “表格文字五号宋体” -> `table_rules`

### 4. Preserve evidence

Every candidate must retain:

- the original source sentence or paragraph snippet
- where it came from in the spec document

## UI Design

### Upload page addition

Add a third action:

- `提取候选规则`

This action should require:

- one uploaded school-spec `.docx`

It must not require:

- a thesis document
- a rule-pack zip

### Candidate preview page

Add a new page:

- top-level explanation that these are candidate rules only
- grouped sections for each domain
- each section lists extracted candidates
- each candidate shows:
  - proposed property/value
  - source evidence
  - section/source hint
  - confidence label
- download link for JSON summary

## Routes

### New route

- `POST /extract-rule-candidates`

Behavior:

- save uploaded spec document
- validate `.docx` suffix
- parse and extract candidates
- write JSON summary
- render candidate preview page

### New download kind

Extend the existing download route with:

- `rule_candidates_json`

## New Service Layer

Add one new service module:

- `webapp/services/spec_rule_candidates.py`

Responsibilities:

- validate `.docx` input
- parse the school spec document
- extract candidate rule records
- group candidates by domain
- write `rule_candidate_summary.json`

## Filesystem Layout

Reuse the existing per-job directory layout:

```text
webapp/data/jobs/<job_id>/
  uploads/
  outputs/
  rules/
```

For candidate-extraction jobs:

- `uploads/` stores the uploaded spec `.docx`
- `outputs/` stores `rule_candidate_summary.json`
- `rules/` remains unused

## Error Handling

Explicit user-facing failures only:

- non-`.docx` input
- unreadable or malformed `.docx`
- extraction failure

No fallback extraction paths and no silent degradation.

## JSON Export

Write:

- `rule_candidate_summary.json`

Top-level keys should include at least:

- `input_name`
- `candidate_count`
- `document_rules`
- `paragraph_rules`
- `numbering_rules`
- `table_rules`
- `special_object_rules`
- `report_schema`

## Testing Strategy

### Service tests

- valid school-spec `.docx` -> grouped candidate summary
- invalid suffix -> explicit error
- JSON export exists and has expected top-level keys

### Route tests

- upload `.docx` and get candidate preview page
- upload non-`.docx` and get structured error
- download `rule_candidate_summary.json`

## Delivery Boundary

This feature is complete when:

1. a user can upload one school-spec `.docx`
2. the app extracts and previews grouped candidate rules
3. the app exports `rule_candidate_summary.json`
4. the UI clearly states that the results are candidates, not final executable rules
5. tests cover service and route flow
