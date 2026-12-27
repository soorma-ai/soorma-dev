<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->
<!-- The build method's rules derive in part from awslabs/aidlc-workflows (MIT-0): see the plugin's README, Third-party material. -->

# QA Test Cases Extension Rules

## Overview

The `qa-test-cases` extension generates structured test case specifications from units of work and functional requirements. It operates in two passes across the {{build-method-name}} lifecycle — an inception pass and a per-unit construction pass — giving QA teams a stable foundation early while accommodating spec evolution during development.

**Enforcement**: All rules in this file are hard constraints. Non-compliance is a blocking finding.

---

## Section 1 — Inception-Phase Rules

### 1.1 Overview

At the end of the Inception phase, the extension generates acceptance-level test case specifications for every unit of work. Output is two files per unit under `{INITIATIVE_ROOT}/inception/test-cases/{unit-name}/`. These specs are stable enough for QA teams to begin writing test scripts and automation frameworks before construction starts.

---

### 1.2 Trigger Conditions

Execute inception-phase test spec generation **only when ALL of the following are true**:

1. `qa-test-cases` is listed as `Enabled: Yes` in `{INITIATIVE_ROOT}/{{build-state-file}}` under `## Extension Configuration`
2. `{INITIATIVE_ROOT}/inception/requirements/requirements.md` exists and is non-empty
3. `{INITIATIVE_ROOT}/inception/application-design/unit-of-work.md` exists and contains at least one unit of work
4. If the `tickets` extension (or legacy `jira-tickets`) is also `Enabled`: `## Tickets` in `{INITIATIVE_ROOT}/{{build-state-file}}` records `Status: Complete`, or `Skipped` with a reason. Check that section, never a file path: the tickets may be issues on a tracker, with no file (see `tickets.md` Section 7, including its legacy read rule)
5. Inception-phase test specs have NOT already been generated (idempotency — do not regenerate if output files already exist under `{INITIATIVE_ROOT}/inception/test-cases/`)

If condition 2 or 3 is not met, halt and inform the user of the missing artifact. Do NOT generate partial output.

**Ordering**: Inception test spec generation fires AFTER `tickets` (if enabled) and BEFORE the `pr-checkpoint` Inception PR gate (if enabled). It is a **distinct announced step** with its own standalone completion message — never silently bundled into another step.

---

### 1.3 Opt-In and Scope

**Opt-in structure**: The opt-in question presents the decision and scope choice as a single block. The scope sub-item is conditional — it only applies when the user opts in. Scope MUST NOT be a separate standalone question.

**Scope preference storage**: The scope is stored in `{INITIATIVE_ROOT}/{{build-state-file}}` under `## Extension Configuration` in the `Notes` column of the `qa-test-cases` row:

- Format: `Opted in — scope: {scope-value}`
- Valid values: `happy-path` | `happy-path-negative` | `comprehensive`
- If opted in without specifying scope: default to `comprehensive`
- If opted out: `Notes` = `Opted out`; no scope value stored

**Scope definitions**:

| Scope | Coverage |
|-------|----------|
| `happy-path` | One scenario per applicable FR covering the primary success path only |
| `happy-path-negative` | Above + invalid input, missing required data, unauthorized access scenarios |
| `comprehensive` | Above + edge cases and boundary conditions derived from FR constraints |

**Scope uniformity**: The scope preference applies uniformly to ALL units of work. The AI MUST NOT apply a different scope to individual units based on perceived complexity.

---

### 1.4 Source Artifacts

Test cases MUST be derived ONLY from:

1. Unit of work descriptions in `{INITIATIVE_ROOT}/inception/application-design/unit-of-work.md`
2. Functional requirements in `{INITIATIVE_ROOT}/inception/requirements/requirements.md`

The following MUST NEVER be used as input regardless of whether they exist:

- User stories (`{INITIATIVE_ROOT}/inception/user-stories/`)
- Tickets from the `tickets` extension, in whatever target `## Tickets` records
- Any artifact not explicitly listed above

---

### 1.5 Generation Flow

For each unit of work, execute in this order:

**Step 1 — Derive unit abbreviation**
- Generate short uppercase abbreviation from the unit name: take initials of hyphen-separated words and uppercase them
- Example: `qa-test-cases-inception` → Q-T-C-I → `QTCI`
- The abbreviation MUST be unique across all units in the initiative. If a collision occurs, append a digit to disambiguate (e.g., `QTCI` and `QTCI2`)

**Step 2 — Identify applicable FRs**
- Cross-reference unit responsibilities (from `unit-of-work.md`) against FRs in `requirements.md`
- Determine which FRs this unit implements

**Step 3 — Determine test case set**
Apply scope from `{{build-state-file}}`:
- `happy-path`: one scenario per applicable FR — primary success path only
- `happy-path-negative`: above + invalid input, missing required data, unauthorized access
- `comprehensive`: above + edge cases and boundary conditions from FR constraints

**Step 4 — For each test case, populate the canonical TestCase model**:
- Assign stable ID (see 1.6)
- Write title (short descriptive action phrase)
- Write context (prose: why this scenario matters, what behaviour it validates, which FR it covers)
- List preconditions explicitly
- Write numbered test steps (unambiguous; actor + action + target)
- Write expected result (clear, observable outcome)
- Assign priority (High / Medium / Low based on FR criticality)
- Record backward traceability (unit name + FR reference)
- Record forward traceability (construction artifact directory path — see 1.9)
- Note technical references (relative file paths to background artifacts — referenced, not duplicated)

**Step 5 — Write output files** (in this order):
1. `test-specs-narrative.md` — canonical source (generated first)
2. `test-case-index.md` — summary index

**Step 6 — Announce completion** with a standalone completion message listing all generated files before handing off to the next step.

---

### 1.6 Test Case ID Format

- **Format**: `TC-{unit-abbreviation}-{zero-padded-number}` (e.g., `TC-QTCI-001`)
- **Numbering**: Sequential starting at `001`, zero-padded to 3 digits
- **Abbreviation mapping**: MUST be documented in the `test-case-index.md` header (e.g., `Unit abbreviation: QTCI = qa-test-cases-inception`)
- **Stability**: IDs are permanent once assigned at inception. They MUST NOT change during construction enrichment (Section 2)

---

### 1.7 Output File Structure

Each unit of work produces exactly **two files**:

| File | Role | Audience |
|------|------|----------|
| `test-specs-narrative.md` | **Canonical source** — executable-complete test specs | Human readers, AI agents, format translation |
| `test-case-index.md` | Navigation aid + abbreviation mapping | All QA reviewers |

**Output path**: `{INITIATIVE_ROOT}/inception/test-cases/{unit-name}/`

`test-specs-narrative.md` MUST be generated first — it is the authoritative source. No other output files may be generated for the inception pass.

**Why narrative only**: the narrative file is required to be executable-complete (see 1.8), which makes every other format a mechanical projection of it. Generating and then maintaining those projections costs review surface and creates three files that can drift from each other, for no information gain. A team that needs Gherkin for Cucumber or a table for TestRail can derive it from the narrative on demand — and that derivation is cheap precisely because the narrative is complete. Do NOT generate Gherkin or tabular files as part of this stage.

---

### 1.8 Narrative File Requirements (`test-specs-narrative.md`)

Each entry in the narrative file MUST be **executable-complete**: a QA engineer can understand and execute the test case using only this file.

Per test case, the narrative MUST include:
- **Test Case ID** as a section heading (e.g., `### TC-QTCI-001 — {title}`)
- **Context paragraph**: why this scenario matters, what behaviour it validates, which FR it covers
- **Scenario description**: who does what, under what conditions — plain prose
- **Numbered steps walkthrough**: plain English — no DSL syntax
- **Expected outcome**: clear prose statement of the expected result
- **Scope tag** and **Priority**
- **Backward traceability**: `Source: {unit_name} / {fr_reference}`
- **Forward traceability**: `Construction artifacts: {INITIATIVE_ROOT}/construction/{unit-name}/`
- **Technical references** (when applicable): relative file paths to background artifacts (e.g., `construction/{unit-name}/functional-design/`) — NEVER duplicate the content inline

---

### 1.9 Test Case Index Requirements (`test-case-index.md`)

The index file MUST contain:

1. **Header note** with abbreviation mapping: `Unit abbreviation: {ABBREV} = {unit-name}`
2. A summary table with **exactly these five columns** (no additions):

| Test Case ID | Title | Source | Scope | Priority |
|---|---|---|---|---|

No Format column (redundant — file name conveys format). No Status column (belongs in QA test management tooling).

---

### 1.10 Traceability Requirements

**Backward traceability** (required on every test case in both files):
- Unit of work name (as defined in `unit-of-work.md`)
- Specific FR reference from `requirements.md` (e.g., `FR-1`)

**Forward traceability** (required on every test case in both files):
- Format: `{INITIATIVE_ROOT}/construction/{unit-name}/`
- Written at inception time even though the directory does not yet exist
- Path is convention-based and stable — derived from the fixed unit name

---

### 1.11 Prohibited Outputs

The extension MUST NEVER generate:
- Executable or runnable files (e.g., `.feature` files for direct runner execution)
- Test method skeletons or stub code in any programming language
- Gherkin, tabular, or any other format projection of the narrative specs — the
  narrative file is executable-complete, so projections are derived on demand by
  whoever needs them, not maintained here
- Any file beyond the two specified markdown output files per unit

---

## Section 2 — Construction-Phase Rules

### 2.1 Overview

Once per unit of work during the Construction phase, the extension enriches the inception-phase test specs in-place using all available construction design and NFR artifacts. Both inception spec files are updated directly; only `enrichment-delta.md` is a new artifact, and it lives alongside the spec files it describes.

---

### 2.2 Extension Activation Gate

The extension MUST NOT perform construction enrichment for any unit unless `qa-test-cases` status is `Yes` (Enabled) in `{INITIATIVE_ROOT}/{{build-state-file}} ## Extension Configuration`. If disabled, all construction-phase enrichment steps are silently skipped without error.

---

### 2.3 Inception Specs Existence Gate (Blocking)

Enrichment MUST NOT proceed if EITHER of the inception test spec files is missing for the target unit:

- `{INITIATIVE_ROOT}/inception/test-cases/{unit-name}/test-specs-narrative.md`
- `{INITIATIVE_ROOT}/inception/test-cases/{unit-name}/test-case-index.md`

**If missing**: HALT with a blocking error. Do NOT generate partial output. Instruct the user to re-run the `qa-test-cases` inception stage for the initiative before returning to the construction phase.

---

### 2.4 Idempotency

If `{INITIATIVE_ROOT}/inception/test-cases/{unit-name}/enrichment-delta.md` already exists, skip enrichment for that unit silently. Do NOT overwrite or re-update inception files a second time.

---

### 2.5 Construction Enrichment Sources

Enrichment MUST source from ALL available construction artifact directories for the unit:

- `{INITIATIVE_ROOT}/construction/{unit-name}/functional-design/` — **required**; if absent, halt with a blocking error
- `{INITIATIVE_ROOT}/construction/{unit-name}/nfr-requirements/` — read if present; skip if absent
- `{INITIATIVE_ROOT}/construction/{unit-name}/nfr-design/` — read if present; skip if absent
- `{INITIATIVE_ROOT}/construction/{unit-name}/infrastructure-design/` — read if present; skip if absent

This list covers every design-stage directory the construction loop can produce. NFR
Requirements matters most when NFR Design is skipped, because nothing then carries it
forward: its verification targets are test cases too.

The following MUST NEVER be used as enrichment sources regardless of whether they exist:

- User stories
- Tickets from the `tickets` extension
- Inception requirements (`requirements.md`)
- Inception unit-of-work descriptions (`unit-of-work.md`)

---

### 2.6 Enrichment Workflow Ordering

- Enrichment executes **AFTER** all applicable design stages are complete for the target unit: **Functional Design** (required), **NFR Requirements** *(if executed)*, **NFR Design** *(if executed)*, **Infrastructure Design** *(if executed)*
- Enrichment executes **BEFORE** the `pr-checkpoint` Construction Design Gate for that unit (if `pr-checkpoint` is Enabled) — enriched specs are included in the design PR review
- Enrichment executes **BEFORE** Code Generation for that unit
- If Functional Design was skipped for a unit: enrichment is also skipped for that unit — this is not an error; log as "skipped: Functional Design not executed for this unit"
- Enrichment is a **distinct announced step** — never silently bundled into Functional Design or Code Generation

---

### 2.7 Canonical Source

`test-specs-narrative.md` (inception) is both the authoritative base and the file updated in-place. It is the only test spec format this extension maintains.

---

### 2.8 Output Artifacts

Construction enrichment MUST update both inception files in-place and produce exactly one new file:

**Files updated in-place** under `{INITIATIVE_ROOT}/inception/test-cases/{unit-name}/`:

| File | Update |
|------|--------|
| `test-specs-narrative.md` | Apply all enrichments; append newly-added TCs |
| `test-case-index.md` | Add rows for newly-added TCs; update Priority if changed |

**New file created** under `{INITIATIVE_ROOT}/inception/test-cases/{unit-name}/`:

| File | Role |
|------|------|
| `enrichment-delta.md` | Semantic change log — explains why each change was made |

All five files live in the same inception directory. No enriched-copy files (`*-enriched.md`) are produced. No other new files may be created.

---

### 2.9 Test Case ID Stability

Existing TC IDs from inception MUST be preserved unchanged in all updated output files. Enrichment MUST NOT renumber, reorder, or reassign existing IDs under any circumstance.

---

### 2.10 New Test Case IDs

If construction artifacts reveal scenarios not covered at inception, new test cases MAY be added. New TCs MUST:

- Continue the existing ID series for the unit (`TC-{abbrev}-{N+1}` where N is the last inception ID number)
- Be listed in `enrichment-delta.md` under `## Added Test Cases`
- Receive a convention-based forward traceability link: `{INITIATIVE_ROOT}/construction/{unit-name}/code/`

---

### 2.11 Forward Traceability

- **Existing TCs**: Forward traceability links set at inception MUST NOT be updated during enrichment — they remain as authored at inception
- **Newly-added TCs**: MUST receive a convention-based forward link: `{INITIATIVE_ROOT}/construction/{unit-name}/code/`

---

### 2.12 Enrichment Delta Requirements

`enrichment-delta.md` MUST be a semantic change log structured as follows:

```markdown
# Enrichment Delta — {unit-name}

## Modified Test Cases
| TC ID | Change Summary | Reason | Source Artifact | Finding Reference |
|-------|---------------|--------|-----------------|-------------------|

## Added Test Cases
| TC ID | Title | Reason | Source Artifact | Finding Reference |
|-------|-------|--------|-----------------|-------------------|

## Removed Test Cases
(none — or list entries with rationale if any TCs are removed)
```

Rules:
- For each **MODIFIED** TC: TC ID, one-line change summary (what changed), one-line reason (why it was needed), source artifact (relative path), finding reference (e.g., `business-rules.md BR-4`)
- For each **ADDED** TC: TC ID, title, reason for addition, source artifact, finding reference
- For each **REMOVED** TC (rare): TC ID, title, reason for removal, source artifact, finding reference
- Unchanged TCs MUST NOT be listed
- If there are no changes: state "No changes — inception specs are complete for this unit"

---

### 2.13 Prohibited Outputs

Construction enrichment MUST NOT produce:

- Any new file other than `enrichment-delta.md` under `{INITIATIVE_ROOT}/inception/test-cases/{unit-name}/`
- Any file under `{INITIATIVE_ROOT}/construction/{unit-name}/test-cases/`
- Enriched-copy files (`*-enriched.md`) of any kind
- Modifications to any inception file outside of `{INITIATIVE_ROOT}/inception/test-cases/{unit-name}/`
- Duplicate of the extension rules file (`qa-test-cases.md`)
