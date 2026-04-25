# Draft CSV Direct Download Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add direct download links for the six generated draft CSV files on the candidate preview page after a successful draft export.

**Architecture:** Reuse the existing draft export flow and current per-job `rules/` directory. Extend job artifact registration and the existing download route keys so the UI can link directly to the generated CSV files without creating a second export path.

**Tech Stack:** Python, FastAPI, Jinja2, pytest

---

## File Structure

### Existing files to reuse

- Modify: `C:\Users\admin\Desktop\JJBand\webapp\app.py`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\templates\rule_candidate_preview.html`
- Modify: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_routes.py`
- Modify: `C:\Users\admin\Desktop\JJBand\README.md`
- Modify: `C:\Users\admin\Desktop\JJBand\docs\网页项目使用说明.md`

### Existing files to keep unchanged in behavior

- Reuse: `C:\Users\admin\Desktop\JJBand\webapp\services\candidate_rulepack_export.py`

## Task 1: Register Draft CSV Artifacts In The Export Route

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\app.py`
- Modify: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_routes.py`

- [ ] After a successful draft export, save six new artifact entries into `JOB_RESULTS[job_id]`
- [ ] Point those entries to the CSV files already written in the job `rules/` directory
- [ ] Keep using the existing `/jobs/{job_id}/download/{kind}` route
- [ ] Add route tests for direct CSV downloads

## Task 2: Show CSV Links On The Candidate Preview Page

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\templates\rule_candidate_preview.html`
- Modify: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_routes.py`

- [ ] Show six CSV links only when `export_result` exists
- [ ] Keep the ZIP download link
- [ ] Do not show CSV links before export succeeds
- [ ] Add assertions for the rendered links in route tests

## Task 3: Update Docs And Run Verification

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\README.md`
- Modify: `C:\Users\admin\Desktop\JJBand\docs\网页项目使用说明.md`

- [ ] Document that successful draft export now exposes ZIP + six direct CSV downloads
- [ ] Run focused route tests
- [ ] Run full test suite

## Delivery Boundary

This feature is complete when:

1. successful draft export shows six CSV download links on the same page
2. the links download the generated CSV files from the current job
3. no duplicate export flow is introduced
4. tests pass
