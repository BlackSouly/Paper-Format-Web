# Candidate Field Editing Design

## Goal

Extend the school-spec candidate preview flow so a user can manually complete:

- `candidate_property`
- `candidate_value`

and then export a draft rule pack whose CSV rows are built from those completed fields.

This feature does **not** turn the preview page into a full rule editor.

## Scope

### In scope

- Local Windows web app only
- Inline editing for `candidate_property`
- Inline editing for `candidate_value`
- Persist edited candidate data inside the current job
- Export a draft rule pack using the edited values
- Keep the current keep/discard selection flow

### Out of scope

- Editing `target_domain`
- Editing `target_object`
- Reclassifying candidates between rule domains
- Free-form creation of new candidates
- Automatic property inference
- Automatic value completion

## Why This Feature

The current flow already supports:

1. upload school-spec `.docx`
2. extract candidate rules
3. review grouped candidates
4. keep or discard candidates
5. export a draft rule pack

But many candidates still have empty executable fields:

- `candidate_property`
- `candidate_value`

So they are counted as `skipped` during export. The highest-value next step is to let the user complete only those two fields.

## Chosen Interaction Model

Use **inline completion of executable fields only**:

- each candidate remains in its extracted domain
- each candidate keeps its extracted target object
- the user may fill or update:
  - `candidate_property`
  - `candidate_value`

Everything else remains read-only.

## Why Not Edit Domain Or Object

Do **not** allow editing:

- `target_domain`
- `target_object`

Reasons:

- keeps the page focused on completion rather than reclassification
- avoids turning the UI into a general rule editor
- preserves the current extraction boundary
- reduces the chance of users creating contradictory candidate data

## User Flow

1. User uploads a school-spec `.docx`
2. App extracts candidates and groups them by rule domain
3. User checks candidates to keep
4. User fills `candidate_property` and `candidate_value` for selected candidates as needed
5. User clicks `生成草案规则包`
6. Backend persists the edited candidate summary for the job
7. Backend exports a draft rule pack zip using the edited summary
8. User downloads the draft rule pack

## Data Model

Each candidate continues to store:

- `candidate_id`
- `target_domain`
- `target_domain_label`
- `target_object`
- `selected`
- `candidate_property`
- `candidate_value`
- source metadata
- notes

No new editable classification fields are introduced.

## Persistence Policy

The edited candidate data must be written back to the job-local candidate summary file:

- `rule_candidate_summary.json`

This ensures:

- export uses the latest confirmed values
- repeated export attempts in the same job see the updated fields
- the downloaded JSON reflects the edited state

## UI Design

### Candidate preview page changes

For each candidate row:

- keep the selection checkbox
- show read-only extraction metadata
- add editable text inputs for:
  - `candidate_property`
  - `candidate_value`

### Read-only fields

Remain read-only:

- `target_domain`
- `target_object`
- source paragraph text
- source style
- matched keywords

### Export guidance

The page must clearly say:

- only checked candidates are considered for export
- only candidates with completed property and value are written as executable rows
- incomplete checked candidates still count toward `skipped`

## Backend Responsibilities

### Existing route to extend

- `POST /jobs/{job_id}/export-rulepack`

This route will now also receive edited candidate field values from the form.

### Backend behavior

When exporting:

1. load the job candidate summary
2. apply submitted edits to matching candidate ids
3. persist the updated summary JSON
4. export the draft rule pack from the updated summary
5. render updated counts and download link

## Form Contract

The export form must submit:

- selected candidate ids
- edited values keyed by candidate id for:
  - property
  - value

The backend must update only candidates present in the current summary.

## Export Policy

The current conservative export policy remains unchanged:

- selected + complete -> written into CSV
- selected + incomplete -> skipped
- unselected -> ignored

The zip still contains the six CSV files.

## Error Handling

Explicit failures only:

- job not found
- candidate summary missing
- no candidates selected
- export failure

Do not auto-fix malformed candidate edits.

## Testing Strategy

### Service tests

- candidate extraction still defaults `selected = false`
- edited property and value can be persisted into the job summary

### Route tests

- candidate preview page renders editable property/value inputs
- export route applies submitted edits before export
- edited complete candidates become executable rows
- incomplete selected candidates remain skipped

## Delivery Boundary

This feature is complete when:

1. candidate preview page supports editing property and value
2. domain and object remain read-only
3. edited values persist into `rule_candidate_summary.json`
4. export uses the edited values
5. tests cover edit + export flow
