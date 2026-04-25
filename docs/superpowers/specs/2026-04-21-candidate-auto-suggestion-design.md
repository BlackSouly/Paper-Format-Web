# Candidate Auto-Suggestion Design

## Goal

Extend the school-spec candidate workflow so the system can automatically suggest:

- `candidate_property`
- `candidate_value`

for extracted candidates when the mapping from specification language to rule fields is explicit and deterministic.

This feature is an **auto-suggestion layer**, not automatic final rule generation.

## Scope

### In scope

- Local Windows web app only
- Auto-suggest `candidate_property`
- Auto-suggest `candidate_value`
- Only for deterministic terminology mappings
- Show the suggestions in the existing candidate preview page
- Let the user review, keep, edit, or replace the suggested values

### Out of scope

- Automatic editing of `target_domain`
- Automatic editing of `target_object`
- Automatic reclassification between rule domains
- Heuristic inference from vague wording
- Full natural-language rule synthesis
- Automatic finalization without user confirmation

## Why This Feature

The current workflow already supports:

1. extract candidates from a school-spec `.docx`
2. group them by rule domain
3. manually fill `candidate_property` and `candidate_value`
4. export a draft rule pack

The remaining manual work is repetitive when the wording is explicit. For many candidates, the specification text already contains clear terminology such as:

- “宋体”
- “黑体”
- “小四”
- “三号”
- “居中”
- “加粗”
- “上边距 2.54cm”

These cases should be auto-suggested so the user only needs to confirm them.

## Design Principle

Only suggest values when the mapping is explicit and general.

The system must not:

- guess from weak wording
- infer hidden intent from layout impressions
- decide object category from vague context
- silently fill missing fields with defaults

If the wording does not map cleanly to a known field/value pair, leave the candidate incomplete.

## Chosen Suggestion Model

Use a **deterministic terminology mapping layer**.

For each candidate:

1. inspect the extracted source text
2. match known explicit phrases
3. produce suggested field/value pairs only when the match is unambiguous

The user still reviews and can edit the result.

## Suggestion Coverage In Phase 1

### 1. Font family suggestions

Examples:

- `宋体 -> font_name = SimSun`
- `黑体 -> font_name = SimHei`
- `楷体 -> font_name = KaiTi`
- `仿宋 -> font_name = FangSong`
- `Times New Roman -> font_name = Times New Roman`

### 2. Font size suggestions

Examples:

- `小四 -> font_size = 12pt`
- `三号 -> font_size = 16pt`
- `四号 -> font_size = 14pt`
- `五号 -> font_size = 10.5pt`

### 3. Alignment and emphasis suggestions

Examples:

- `居中 -> alignment = center`
- `左对齐 -> alignment = left`
- `右对齐 -> alignment = right`
- `加粗 -> bold = true`

### 4. Common paragraph formatting suggestions

Examples:

- `首行缩进2字符 -> first_line_indent = 0.74cm`
- `1.5倍行距 -> line_spacing = 18pt`

### 5. Common document margin suggestions

Examples:

- `上边距 2.54cm -> page_margin_top = 2.54cm`
- `下边距 2.54cm -> page_margin_bottom = 2.54cm`
- `左边距 3.18cm -> page_margin_left = 3.18cm`
- `右边距 3.18cm -> page_margin_right = 3.18cm`

## Multi-Property Lines

Some lines contain multiple explicit requirements, for example:

`正文采用宋体小四，首行缩进2字符，1.5倍行距`

Phase 1 must remain conservative:

- the candidate extraction layer may still expose multiple candidates from the same paragraph
- the auto-suggestion layer should fill whatever explicit field/value pair is already represented by that candidate
- it must not invent extra candidate rows beyond the existing extracted candidate structure

## Data Model Additions

Each candidate should continue to keep:

- `candidate_property`
- `candidate_value`

Add lightweight suggestion metadata:

- `suggested_property`
- `suggested_value`
- `suggestion_source`
- `suggestion_confidence_label`

### Phase 1 confidence label

Use a fixed explicit label for this feature, such as:

- `确定性建议`

No probabilistic or fuzzy scoring is needed.

## UI Design

### Candidate preview page behavior

For each candidate:

- show the current editable `candidate_property`
- show the current editable `candidate_value`
- if a deterministic suggestion exists, prefill those fields
- show a note that the value is an auto-suggestion, not a final rule

### User control

The user may:

- keep the suggestion
- edit the suggestion
- clear it

The user remains the final confirmation step.

## Persistence Policy

Suggested values should be written into the job-local candidate summary:

- `rule_candidate_summary.json`

This allows:

- page refresh persistence
- later editing
- consistent export behavior

## Export Policy

The export rule does not change:

- selected + complete -> export
- selected + incomplete -> skipped
- unselected -> ignore

The only difference is that some fields may now be prefilled by deterministic suggestion.

## Backend Responsibilities

### New suggestion layer

Introduce a candidate auto-suggestion component that:

- receives candidate data
- applies deterministic terminology mapping
- returns updated candidate fields and suggestion metadata

### Invocation point

Run this layer immediately after candidate extraction and before rendering the preview page.

## Error Handling

No fallback guessing.

If no deterministic mapping is found:

- leave the candidate editable but incomplete
- do not synthesize a suggestion

## Testing Strategy

### Service tests

- explicit terminology produces the expected property/value suggestion
- non-matching text produces no suggestion
- margin suggestions map to document-level properties

### Route tests

- suggested fields appear prefilled in the candidate preview page
- exported draft rule pack uses accepted suggestions
- users can override a suggested field before export

## Delivery Boundary

This feature is complete when:

1. explicit terminology can prefill `candidate_property` and `candidate_value`
2. suggestions are limited to deterministic mappings
3. `target_domain` and `target_object` remain unchanged
4. users can still edit or clear suggested values
5. export uses the final confirmed values
6. tests cover suggestion + preview + export behavior
