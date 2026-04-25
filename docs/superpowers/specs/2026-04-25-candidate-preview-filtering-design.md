# Candidate Preview Filtering Design

## Goal

Improve the usability of the web candidate preview page by adding lightweight, in-browser filters that help users focus on actionable rule candidates without changing the underlying candidate summary, export semantics, or rule generation boundaries.

## Scope

This design applies only to the candidate preview page rendered by:

- `webapp/templates/rule_candidate_preview.html`
- `webapp/app.py`

and its associated styling/tests.

It does **not** change:

- candidate extraction
- auto-suggestion generation
- candidate editing semantics
- draft rulepack export semantics
- `rule_candidate_summary.json`
- CSV generation

## User Problem

The candidate preview page is now functionally complete, but when a school-spec `.docx` yields many candidates, the page becomes hard to work through efficiently. Users usually need to focus on a much smaller subset:

- candidates they have already selected
- candidates that are still incomplete
- candidates that already have deterministic auto-suggestions

Without filtering, users must manually scan long grouped lists, which slows down review and increases the chance of missing incomplete but selected items.

## Proposed Solution

Add a small “candidate filters” control area near the top of the candidate section with three independent toggle filters:

- `selected_only`
- `incomplete_only`
- `suggested_only`

Filtering happens entirely in the browser after the page is rendered.

### Filter meanings

#### `selected_only`

Show only candidates whose checkbox is currently checked.

This reflects the **current browser state**, not only the original server-rendered state.

#### `incomplete_only`

Show only candidates where either:

- `candidate_property` is blank after trimming
- `candidate_value` is blank after trimming

This must also reflect current browser edits in the text inputs.

#### `suggested_only`

Show only candidates that contain deterministic auto-suggestion metadata, specifically candidates with non-empty suggestion fields already rendered by the server.

The filter should rely on rendered candidate data attributes rather than recomputing business logic in the browser.

## Interaction Model

### Location

The filter controls should appear at the top of the “candidate groups” section, above the grouped domain cards and below the sticky export action bar.

### Behavior

- Filters are optional and all start unchecked.
- Filters can be combined.
- Filtering updates instantly in the browser without page reload.
- Filtering must not reset:
  - checkbox state
  - edited property/value inputs
  - export button behavior

### Domain card behavior

Grouped domain cards remain visible even if all candidates inside them are filtered out.

When a domain has no visible candidates under the current filter combination, show an inline empty-state message such as:

- `当前筛选条件下无候选`

This keeps the page structure stable and preserves the user’s understanding of domain grouping.

## Data/Rendering Strategy

Filtering should be implemented using server-rendered attributes and a small client-side script.

Each candidate item should expose enough information for the browser to evaluate filters without new API calls. The rendered DOM should include stable data attributes for:

- selected state
- completeness state
- suggestion presence

Completeness should be recalculated on input changes so that editing the property/value fields immediately updates filter visibility.

## Non-Goals

This iteration explicitly does **not** include:

- keyword search
- per-domain collapse/expand
- persisted filter state across refreshes
- server-side filtering
- changes to export payload structure
- changes to candidate summary schema

These may be added later as separate, smaller follow-up features.

## Error Handling

No new server-side error states are introduced.

Client-side filtering must degrade predictably only within the page:

- if script loads successfully, filters apply instantly
- if no filters are active, all candidates remain visible

This feature must not affect existing export or download flows.

## Testing Strategy

Add focused regression coverage for:

1. candidate preview page rendering of filter controls
2. rendered candidate items containing the data needed for filtering
3. existing export flow remaining unchanged

If practical within the current test stack, add a narrow frontend behavior test for the browser-side visibility logic; otherwise, keep tests scoped to server-rendered HTML contracts and preserve a small JS implementation.

## Acceptance Criteria

The feature is complete when:

1. The candidate preview page displays three filters:
   - selected only
   - incomplete only
   - suggested only
2. Toggling filters updates candidate visibility immediately without reload.
3. Edited inputs and checked boxes remain intact while filters are changed.
4. Domain cards remain visible, and empty cards show a clear empty-state message.
5. Export behavior and generated outputs remain unchanged.
6. Existing tests and new filtering tests pass.
