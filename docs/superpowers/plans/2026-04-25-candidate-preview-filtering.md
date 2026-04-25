# Candidate Preview Filtering Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add client-side filters to the candidate preview page so users can quickly focus on selected, incomplete, or auto-suggested candidates without changing export semantics or candidate summary data.

**Architecture:** Keep filtering entirely in the rendered candidate preview page. The server continues to render the same candidate data, but the template exposes filter-friendly attributes and a small browser script applies visibility rules in-place. Domain cards stay rendered; empty-state messaging is handled in-page.

**Tech Stack:** FastAPI, Jinja2 templates, plain HTML/CSS/JavaScript, pytest

---

## File Structure

- Modify: `C:\Users\admin\Desktop\JJBand\webapp\templates\rule_candidate_preview.html`
  - Add filter UI
  - Add candidate/domain data attributes
  - Add minimal browser-side filtering script
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\static\app.css`
  - Add filter bar and empty-state styling
- Modify: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_routes.py`
  - Verify filter controls render and candidate markup exposes filtering attributes
- Optional modify: `C:\Users\admin\Desktop\JJBand\README.md`
  - Mention the new candidate preview filters only if implementation adds visible user-facing behavior worth documenting
- Optional modify: `C:\Users\admin\Desktop\JJBand\docs\网页项目使用说明.md`
  - Mention the filter controls only if implementation changes user workflow materially

The core backend route in `webapp/app.py` should remain unchanged unless a tiny template context helper is absolutely necessary.

---

### Task 1: Add Failing Route-Level Assertions For Filter UI

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_routes.py`
- Test: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_routes.py`

- [ ] **Step 1: Add a failing test that expects the filter controls in candidate preview HTML**

Add or extend a route test so that the rendered candidate preview page must include:

```python
assert 'name="filter_selected_only"' in html
assert 'name="filter_incomplete_only"' in html
assert 'name="filter_suggested_only"' in html
```

Also assert the page contains a predictable empty-state marker:

```python
assert "当前筛选条件下无候选" in html
```

- [ ] **Step 2: Run the targeted route test to verify it fails**

Run:

```powershell
pytest tests/test_webapp_routes.py -q
```

Expected: FAIL because the current candidate preview template does not yet render the filter controls or empty-state marker.

- [ ] **Step 3: Commit the failing test change**

```powershell
git add tests/test_webapp_routes.py
git commit -m "test: cover candidate preview filter controls"
```

---

### Task 2: Render Filter Controls And Filtering Metadata

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\templates\rule_candidate_preview.html`
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\static\app.css`
- Test: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_routes.py`

- [ ] **Step 1: Add filter controls to the candidate preview template**

Render a compact filter bar inside the candidate section, above the domain cards. Use stable checkbox names/ids:

```html
<section class="candidate-filters">
  <label class="filter-toggle">
    <input type="checkbox" id="filter_selected_only" name="filter_selected_only" />
    <span>只看已勾选</span>
  </label>
  <label class="filter-toggle">
    <input type="checkbox" id="filter_incomplete_only" name="filter_incomplete_only" />
    <span>只看未补全</span>
  </label>
  <label class="filter-toggle">
    <input type="checkbox" id="filter_suggested_only" name="filter_suggested_only" />
    <span>只看有自动建议</span>
  </label>
</section>
```

- [ ] **Step 2: Add domain and candidate data attributes**

Each domain card should expose a stable marker:

```html
<article class="summary-card candidate-domain-card" data-domain-name="{{ domain_name }}">
```

Each candidate item should expose filterable state:

```html
<li
  class="candidate-item"
  data-candidate-item="true"
  data-selected="{{ 'true' if candidate.selected or candidate.candidate_id in selected_candidate_ids else 'false' }}"
  data-has-suggestion="{{ 'true' if candidate.suggested_property or candidate.suggested_value else 'false' }}"
>
```

Add a domain-level empty-state element:

```html
<p class="candidate-empty-state" data-domain-empty-state hidden>当前筛选条件下无候选</p>
```

Also expose candidate field inputs with stable selectors:

```html
<input ... data-candidate-property-input="true" />
<input ... data-candidate-value-input="true" />
```

- [ ] **Step 3: Add minimal CSS for the filter bar and empty state**

Add styling in `app.css` for:

```css
.candidate-filters { ... }
.filter-toggle { ... }
.candidate-empty-state { ... }
.candidate-item.is-hidden { display: none; }
```

Keep the styling visually consistent with the existing page.

- [ ] **Step 4: Run the targeted route test to verify it passes**

Run:

```powershell
pytest tests/test_webapp_routes.py -q
```

Expected: PASS for the new HTML contract assertions.

- [ ] **Step 5: Commit the rendering/styling change**

```powershell
git add webapp/templates/rule_candidate_preview.html webapp/static/app.css tests/test_webapp_routes.py
git commit -m "feat: render candidate preview filter controls"
```

---

### Task 3: Add In-Browser Filtering Logic

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\webapp\templates\rule_candidate_preview.html`
- Test: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_routes.py`

- [ ] **Step 1: Add a small browser-side script to compute visibility**

At the bottom of the template, add a script that:

1. finds the three filter checkboxes
2. finds all candidate items
3. for each candidate, recomputes:
   - checked state from the checkbox inside the candidate item
   - completeness from current property/value input values
   - suggestion state from `data-has-suggestion`
4. toggles `is-hidden` class based on active filters
5. updates each domain card’s empty-state visibility

The core predicate should be equivalent to:

```javascript
const matchesSelected = !selectedOnly || isSelected;
const matchesIncomplete = !incompleteOnly || isIncomplete;
const matchesSuggested = !suggestedOnly || hasSuggestion;
const isVisible = matchesSelected && matchesIncomplete && matchesSuggested;
```

- [ ] **Step 2: Bind filtering to checkbox changes and text input edits**

Hook the filter refresh function to:

```javascript
filterCheckbox.addEventListener("change", applyFilters);
propertyInput.addEventListener("input", applyFilters);
valueInput.addEventListener("input", applyFilters);
selectionCheckbox.addEventListener("change", applyFilters);
```

Run `applyFilters()` once on page load.

- [ ] **Step 3: Add route-level assertions for the script hooks**

Extend the route test so the HTML must include stable markers used by the script:

```python
assert 'data-candidate-item="true"' in html
assert 'data-domain-empty-state' in html
assert 'data-candidate-property-input="true"' in html
assert 'data-candidate-value-input="true"' in html
```

- [ ] **Step 4: Run the targeted route test**

Run:

```powershell
pytest tests/test_webapp_routes.py -q
```

Expected: PASS, confirming the filtering hooks render correctly.

- [ ] **Step 5: Commit the filtering logic**

```powershell
git add webapp/templates/rule_candidate_preview.html tests/test_webapp_routes.py
git commit -m "feat: add in-browser candidate preview filtering"
```

---

### Task 4: Verify No Regression In Candidate Export Flow

**Files:**
- Test: `C:\Users\admin\Desktop\JJBand\tests\test_webapp_routes.py`
- Test: `C:\Users\admin\Desktop\JJBand\tests\test_candidate_rulepack_export_service.py`

- [ ] **Step 1: Run the candidate-related test subset**

Run:

```powershell
pytest tests/test_candidate_rulepack_export_service.py tests/test_spec_rule_candidates_service.py tests/test_webapp_routes.py -q
```

Expected: PASS, confirming that filter UI changes did not alter export semantics or candidate summary behavior.

- [ ] **Step 2: Commit if any regression test adjustments were needed**

If you needed to adjust tests:

```powershell
git add tests/test_candidate_rulepack_export_service.py tests/test_spec_rule_candidates_service.py tests/test_webapp_routes.py
git commit -m "test: confirm candidate filtering does not affect export"
```

If no changes were needed, skip the commit.

---

### Task 5: Update User-Facing Documentation If Needed

**Files:**
- Modify: `C:\Users\admin\Desktop\JJBand\README.md`
- Modify: `C:\Users\admin\Desktop\JJBand\docs\网页项目使用说明.md`

- [ ] **Step 1: Add a brief note about the candidate preview filters**

If the filter UI is sufficiently user-visible, add a short section describing:

```markdown
- 只看已勾选
- 只看未补全
- 只看有自动建议
```

Keep it short and only document actual shipped behavior.

- [ ] **Step 2: Run a quick content check**

Open the edited files and verify:

- the new description matches the implemented behavior
- no mention of unsupported features such as search or collapse

- [ ] **Step 3: Commit the docs change**

```powershell
git add README.md docs/网页项目使用说明.md
git commit -m "docs: describe candidate preview filters"
```

---

### Task 6: Run Full Verification

**Files:**
- Test: `C:\Users\admin\Desktop\JJBand\tests`

- [ ] **Step 1: Run the full test suite**

Run:

```powershell
pytest tests -q
```

Expected: PASS for the entire suite.

- [ ] **Step 2: Manually sanity-check the candidate preview page if the local web app is running**

Verify in the browser that:

- checking `只看已勾选` hides unchecked candidates
- checking `只看未补全` responds to input edits immediately
- checking `只看有自动建议` keeps only suggested candidates visible
- domain cards remain visible and show `当前筛选条件下无候选` when appropriate
- exporting still works as before

- [ ] **Step 3: Record the final state**

Run:

```powershell
git status --short
```

Expected: only the intended files are modified.

---

## Self-Review

### Spec coverage

Covered requirements:
- three in-browser filters
- combined filtering
- stable domain grouping
- empty-state message for filtered-out domains
- no backend/export semantic changes
- regression coverage and full test verification

No uncovered spec requirement remains.

### Placeholder scan

No `TODO`, `TBD`, or vague “handle appropriately” instructions remain. Each task names exact files, expected markup, commands, and outcomes.

### Type consistency

The plan consistently uses:
- `filter_selected_only`
- `filter_incomplete_only`
- `filter_suggested_only`
- `data-candidate-item`
- `data-domain-empty-state`
- `data-candidate-property-input`
- `data-candidate-value-input`

These names are stable across implementation and tests.

---

Plan complete and saved to `docs/superpowers/plans/2026-04-25-candidate-preview-filtering.md`. Two execution options:

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

**Which approach?**
