# Candidate Auto-Suggestion Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Automatically prefill deterministic `candidate_property` and `candidate_value` suggestions for extracted school-spec candidates, while keeping the user in control of final confirmation and export.

**Architecture:** Add a deterministic suggestion layer after candidate extraction, persist suggestion metadata into the candidate summary, render suggested values in the candidate preview page, and keep the existing edit + export flow unchanged except that it now starts with prefilled executable fields when explicit terminology is present.

**Tech Stack:** Python, FastAPI, Jinja2, JSON, pytest

---

## File Structure

### Existing files to reuse

- Modify: `C:\Users\admin\Desktop\JJBand\webapp\services\spec_rule_candidates.py`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\app.py`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\templates\rule_candidate_preview.html`
- Modify: `C:\Users\admin\Desktop\JJBand\tests\test_spec_rule_candidates_service.py`
- Modify: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_routes.py`
- Modify: `C:\Users\admin\Desktop\JJBand\README.md`
- Modify: `C:\Users\admin\Desktop\JJBand\docs\网页项目使用说明.md`

### New files

- Create: `C:\Users\admin\Desktop\JJBand\webapp\services\candidate_auto_suggestions.py`
- Create: `C:\Users\admin\Desktop\JJBand\tests\test_candidate_auto_suggestions_service.py`

## Task 1: Build The Deterministic Suggestion Service

**Files:**
- Create: `C:\Users\admin\Desktop\JJBand\webapp\services\candidate_auto_suggestions.py`
- Create: `C:\Users\admin\Desktop\JJBand\tests\test_candidate_auto_suggestions_service.py`

- [ ] **Step 1: Write service tests for deterministic mappings**

Cover:

- font family suggestions
- font size suggestions
- alignment suggestions
- bold suggestion
- first-line indent suggestion
- line spacing suggestion
- page margin suggestions
- non-matching text produces no suggestion

- [ ] **Step 2: Run the focused service tests to confirm missing behavior**

Run:

```powershell
pytest tests/test_candidate_auto_suggestions_service.py -q
```

- [ ] **Step 3: Implement the deterministic suggestion service**

Responsibilities:

- inspect candidate `source_text`
- use explicit terminology mapping only
- fill:
  - `suggested_property`
  - `suggested_value`
  - `suggestion_source`
  - `suggestion_confidence_label`
- when `candidate_property` / `candidate_value` are empty, prefill them from the deterministic suggestion
- never overwrite user-filled values

- [ ] **Step 4: Re-run service tests**

Run:

```powershell
pytest tests/test_candidate_auto_suggestions_service.py -q
```

## Task 2: Integrate Suggestions Into Candidate Extraction

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\services\spec_rule_candidates.py`
- Modify: `C:\Users\admin\Desktop\JJBand\tests\test_spec_rule_candidates_service.py`

- [ ] **Step 1: Add suggestion metadata to extracted candidates**

Each candidate should carry:

- `suggested_property`
- `suggested_value`
- `suggestion_source`
- `suggestion_confidence_label`

- [ ] **Step 2: Apply deterministic suggestions immediately after extraction**

This happens before the preview page is rendered and before `rule_candidate_summary.json` is written.

- [ ] **Step 3: Keep boundaries strict**

- do not modify `target_domain`
- do not modify `target_object`
- do not invent extra candidate rows
- do not fill values when no deterministic mapping exists

- [ ] **Step 4: Re-run extraction tests**

Run:

```powershell
pytest tests/test_spec_rule_candidates_service.py -q
```

## Task 3: Show Suggestions In The Candidate Preview And Preserve Editability

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\templates\rule_candidate_preview.html`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\app.py`
- Modify: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_routes.py`

- [ ] **Step 1: Render prefilled property/value fields from suggested values**

The existing editable inputs should display the prefilled values when the current candidate fields are already populated by suggestion.

- [ ] **Step 2: Show lightweight suggestion metadata**

Display:

- that the field is an auto-suggestion
- the deterministic suggestion label, e.g. `确定性建议`

- [ ] **Step 3: Preserve manual override**

The user must still be able to:

- edit the suggested values
- clear them

The export route must continue using the final current field values.

- [ ] **Step 4: Re-run route tests**

Run:

```powershell
pytest tests/test_webapp_routes.py -q
```

## Task 4: Update Docs And Run Final Verification

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\README.md`
- Modify: `C:\Users\admin\Desktop\JJBand\docs\网页项目使用说明.md`

- [ ] **Step 1: Update README**

Document:

- deterministic candidate auto-suggestions
- supported suggestion categories
- user still confirms the final values

- [ ] **Step 2: Update web usage guide**

Add the updated workflow:

1. upload school-spec `.docx`
2. extract candidates
3. system prefills deterministic suggestions
4. user confirms or edits
5. export draft rule pack

- [ ] **Step 3: Run final verification**

Run:

```powershell
pytest tests -q
```

## Delivery Boundary

This feature is complete when:

1. deterministic terminology can prefill candidate fields
2. suggestion metadata is visible in the preview page
3. users can still override suggestions
4. export uses the final confirmed values
5. docs are updated
6. full test suite passes
