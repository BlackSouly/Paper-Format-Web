# Candidate Field Editing Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let a user manually complete `candidate_property` and `candidate_value` on the candidate preview page, persist those edits into the job-local candidate summary, and export a draft rule pack using the edited values.

**Architecture:** Extend the existing candidate preview + export flow with inline field editing, job-local candidate summary persistence, and export-time application of the submitted edits. Keep `target_domain` and `target_object` read-only so the page remains a completion UI rather than a full rule editor.

**Tech Stack:** Python, FastAPI, Jinja2, JSON, pytest

---

## File Structure

### Existing files to reuse

- Modify: `C:\Users\admin\Desktop\JJBand\webapp\app.py`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\templates\rule_candidate_preview.html`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\services\candidate_rulepack_export.py`
- Modify: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_routes.py`
- Modify: `C:\Users\admin\Desktop\JJBand\tests\test_candidate_rulepack_export_service.py`
- Modify: `C:\Users\admin\Desktop\JJBand\README.md`
- Modify: `C:\Users\admin\Desktop\JJBand\docs\网页项目使用说明.md`

### Existing files to keep unchanged in behavior

- Reuse without classification changes: `C:\Users\admin\Desktop\JJBand\webapp\services\spec_rule_candidates.py`

## Task 1: Add Route-Level Candidate Field Editing And Persistence

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\app.py`
- Modify: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_routes.py`

- [ ] **Step 1: Write or update route tests for edited field submission**

Cover:

- preview page submits edited `candidate_property`
- preview page submits edited `candidate_value`
- export route persists edits into `rule_candidate_summary.json`
- export route uses edited values when generating the draft rule pack

Suggested assertions:

- after posting to `/jobs/{job_id}/export-rulepack`, the JSON download contains edited values
- export summary reflects executable rows when the edited values are complete

- [ ] **Step 2: Run the focused route tests to confirm the missing behavior**

Run:

```powershell
pytest tests/test_webapp_routes.py -q
```

- [ ] **Step 3: Extend the export route form contract**

In `webapp/app.py`:

- parse per-candidate edited property/value inputs from the POST body
- load `rule_candidate_summary.json`
- update matching candidates in memory
- persist the updated JSON back to disk before export

Rules:

- update only candidates present in the current summary
- do not modify `target_domain`
- do not modify `target_object`
- do not auto-complete missing values

- [ ] **Step 4: Re-run route tests**

Run:

```powershell
pytest tests/test_webapp_routes.py -q
```

Expected:

```text
all route tests pass
```

## Task 2: Add Editable Inputs To The Candidate Preview Page

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\templates\rule_candidate_preview.html`
- Modify: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_routes.py`

- [ ] **Step 1: Add editable inputs for executable fields**

For each candidate row, add:

- one text input for `candidate_property`
- one text input for `candidate_value`

Naming should be stable and keyed by candidate id, for example:

- `candidate_property__CAND-001`
- `candidate_value__CAND-001`

- [ ] **Step 2: Keep classification fields read-only**

Continue showing but not editing:

- `target_domain`
- `target_object`
- source metadata

- [ ] **Step 3: Add clear guidance next to the form**

State explicitly:

- only checked candidates are considered
- only checked + complete candidates are exported as executable rows
- incomplete checked rows are counted as `skipped`

- [ ] **Step 4: Verify template behavior through route tests**

Check the rendered HTML contains:

- editable property input
- editable value input
- read-only target domain/object display

## Task 3: Make The Export Service Work From Persisted Edited Data

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\services\candidate_rulepack_export.py`
- Modify: `C:\Users\admin\Desktop\JJBand\tests\test_candidate_rulepack_export_service.py`

- [ ] **Step 1: Add service-level tests for edited candidate rows**

Cover:

- selected candidate with newly edited property/value exports successfully
- selected candidate with missing property/value remains skipped
- service still writes all six CSV files

- [ ] **Step 2: Confirm current service behavior**

Run:

```powershell
pytest tests/test_candidate_rulepack_export_service.py -q
```

- [ ] **Step 3: Keep export logic conservative**

Ensure the service still follows:

- selected + complete -> export
- selected + incomplete -> skipped
- unselected -> ignore

No heuristics, no default filling.

- [ ] **Step 4: Re-run service tests**

Run:

```powershell
pytest tests/test_candidate_rulepack_export_service.py -q
```

## Task 4: Update Docs And Run Final Verification

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\README.md`
- Modify: `C:\Users\admin\Desktop\JJBand\docs\网页项目使用说明.md`

- [ ] **Step 1: Update README**

Document:

- candidate preview now supports property/value editing
- domain/object remain read-only
- edited values are persisted to `rule_candidate_summary.json`
- export only writes complete selected candidates

- [ ] **Step 2: Update web app usage guide**

Add the new user flow:

1. upload school-spec `.docx`
2. review candidates
3. fill property/value
4. select candidates
5. export draft rule pack

- [ ] **Step 3: Run final verification**

Run:

```powershell
pytest tests -q
```

Expected:

```text
all tests pass
```

## Delivery Boundary

This feature is complete when:

1. candidate preview page supports editing `candidate_property` and `candidate_value`
2. `target_domain` and `target_object` remain read-only
3. edited values persist into `rule_candidate_summary.json`
4. export uses the edited values
5. docs are updated
6. full test suite passes
