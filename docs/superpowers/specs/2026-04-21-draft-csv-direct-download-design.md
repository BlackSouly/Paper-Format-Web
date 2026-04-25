# Draft CSV Direct Download Design

## Goal

After a user successfully generates a draft rule pack from the candidate preview page, the same page should also expose direct download links for the six generated CSV files.

## Scope

### In scope

- Local Windows web app only
- Reuse the existing draft rule-pack export flow
- Show six direct CSV download links after a successful export
- Reuse the current per-job exported CSV files

### Out of scope

- New intermediate page
- Duplicate CSV generation
- Alternative export formats
- Download links before export succeeds

## Chosen UX

Keep the interaction on the existing candidate preview page.

After the user clicks `生成草案规则包` and the export succeeds, the download area should show:

- `下载草案规则包 ZIP`
- `下载 document_rules.csv`
- `下载 paragraph_rules.csv`
- `下载 numbering_rules.csv`
- `下载 table_rules.csv`
- `下载 special_object_rules.csv`
- `下载 report_schema.csv`

## Why This Design

This keeps the workflow minimal:

1. extract candidates
2. review and edit
3. export draft rule pack
4. immediately download either the zip or any individual CSV

It avoids:

- extra navigation
- duplicate export state
- separate CSV packaging logic

## Data And File Policy

The six CSV links must point to the exact CSV files written during the successful draft export.

No second set of files should be created.

The per-job `rules/` directory remains the source of truth for these CSV files.

## Route Design

Reuse the current download route pattern:

- `GET /jobs/{job_id}/download/{kind}`

Add six new `kind` values:

- `draft_document_rules_csv`
- `draft_paragraph_rules_csv`
- `draft_numbering_rules_csv`
- `draft_table_rules_csv`
- `draft_special_object_rules_csv`
- `draft_report_schema_csv`

These should resolve to the CSV files in the current job's `rules/` directory.

## Rendering Rules

Before export succeeds:

- show only the candidate JSON download link

After export succeeds:

- show the draft zip download link
- show all six CSV download links

## Error Handling

Explicit failures only:

- job not found
- export not yet generated
- referenced CSV missing on disk

Do not regenerate files during download.

## Testing Strategy

### Route tests

- after a successful export, the response page contains the six CSV links
- each link is downloadable
- each CSV returns 200 and the expected filename

## Delivery Boundary

This feature is complete when:

1. the candidate preview page shows six CSV links after successful export
2. the links reuse the already-generated CSV files
3. each CSV downloads through the existing job download mechanism
4. tests cover the page and downloads
