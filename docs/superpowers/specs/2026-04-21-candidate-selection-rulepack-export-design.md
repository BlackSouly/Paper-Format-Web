# Candidate Selection Rule-Pack Export Design

## Goal

Extend the school-specification `.docx` candidate preview flow so a user can keep or discard extracted candidates and export a draft rule pack containing only the selected candidates.

This feature still does **not** create a final authoritative rule pack automatically. It creates a user-confirmed draft rule pack from selected candidates.

## Scope

### In scope

- Local Windows web app only
- Reuse existing school-spec `.docx` candidate extraction
- Let the user keep or discard extracted candidates
- Export a draft rule-pack zip built only from kept candidates
- Preserve the existing `rule_candidate_summary.json`

### Out of scope

- Free-form in-browser rule editing
- Automatic completion of missing values
- Automatic generation of unconfirmed rules
- Immediate normalization from the draft without user choice
- PDF support

## Why This Feature

The current candidate extraction flow stops at preview:

1. upload school-spec `.docx`
2. extract candidate rules
3. preview grouped candidates
4. download candidate JSON

That is useful, but still leaves the user without an actual draft rule pack that can be tested in the rest of the system.

This feature adds the smallest safe next step:

- user explicitly confirms which candidates to keep
- system exports only those kept candidates as a draft rule pack

## Chosen Interaction Model

Use **keep/discard only** for phase 1:

- each candidate can be kept or discarded
- no inline editing of candidate fields yet

Rationale:

- keeps the workflow simple
- avoids prematurely building a full rule editor
- preserves the review-first boundary

## Output Rule-Pack Policy

The exported draft rule pack must contain **only selected candidates**.

It must not:

- invent missing rows
- insert placeholder values for unselected candidates
- auto-fill empty candidate properties

This keeps the export faithful to explicit user confirmation.

## User Flow

1. User uploads a school-spec `.docx`
2. App extracts candidate rules and shows grouped preview
3. User checks which candidates to keep
4. User clicks `生成草案规则包`
5. Backend writes:
   - updated candidate selection JSON
   - draft rule-pack zip containing only selected candidates
6. User downloads the draft rule pack

## Safety Boundary

The UI must clearly state:

- this is a draft rule pack
- only selected candidates are exported
- missing or incomplete rule fields are not auto-completed
- the result may still need manual refinement before use

## Data Model

Extend each candidate with:

- `selected` (default `true` or `false`, see below)

### Default selection

For phase 1, default to:

- `selected = false`

Rationale:

- safer review posture
- forces explicit user selection
- avoids implying that extraction confidence is enough to auto-keep

## Backend Responsibilities

### Existing service reused

- `webapp/services/spec_rule_candidates.py`

### New service

- `webapp/services/candidate_rulepack_export.py`

Responsibilities:

- accept selected candidate ids
- filter candidate summary
- convert selected candidates into draft CSV files
- package them into a zip

## Draft CSV Policy

The exported zip should preserve the six-file structure:

- `document_rules.csv`
- `paragraph_rules.csv`
- `numbering_rules.csv`
- `table_rules.csv`
- `special_object_rules.csv`
- `report_schema.csv`

But only selected candidates are written into the applicable files.

For phase 1:

- files may contain only headers if no candidate for that domain was selected
- `report_schema.csv` may remain template-based or empty-header-only, but this must be explicit

## Candidate-to-CSV Conversion Rule

Phase 1 conversion remains conservative:

- only candidates with both `candidate_property` and `candidate_value` populated can become executable rows
- candidates without executable fields stay in the candidate summary but are not written as executable CSV rows
- the export summary must report how many selected candidates were skipped due to incompleteness

This avoids pretending vague candidates are already rules.

## UI Design

### Candidate preview page changes

Each candidate row gets:

- one checkbox
- candidate metadata
- source text
- explanatory note

Add one action block:

- `生成草案规则包`

### Result feedback

After export, the page should show:

- how many candidates were selected
- how many were exported as executable rows
- how many were skipped because fields are incomplete
- download link for the draft rule-pack zip

## Routes

### New route

- `POST /jobs/{job_id}/export-rulepack`

Form payload:

- selected candidate ids

Behavior:

- load the candidate summary for the job
- filter selected candidates
- generate draft CSV files
- zip them
- render updated preview/result state

### New download kind

- `draft_rulepack_zip`

## Filesystem Layout

Reuse the existing per-job layout:

```text
webapp/data/jobs/<job_id>/
  uploads/
  outputs/
  rules/
```

For this feature:

- candidate JSON remains in `outputs/`
- generated draft CSV files may be staged in `rules/`
- generated draft zip is written into `outputs/`

## Error Handling

Explicit failures only:

- no selected candidates
- candidate summary missing for the job
- draft zip generation failure

No fallback export.

## Testing Strategy

### Service tests

- selected candidates convert into expected domain CSV rows
- incomplete selected candidates are counted but skipped
- zip contains all six CSV files

### Route tests

- submit selection and get export result page
- download draft zip
- export with no selections returns explicit error

## Delivery Boundary

This feature is complete when:

1. candidate preview page supports keep/discard selection
2. selected candidates can be exported into a draft rule-pack zip
3. export reports selected/exported/skipped counts
4. draft zip contains the six expected CSV files
5. tests cover service and route flow
