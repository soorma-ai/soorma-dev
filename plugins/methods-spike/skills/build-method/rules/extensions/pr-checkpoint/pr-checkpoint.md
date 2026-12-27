<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->
<!-- The build method's rules derive in part from awslabs/aidlc-workflows (MIT-0): see the plugin's README, Third-party material. -->

# PR Checkpoint Extension Rules

## Overview

When enabled, this extension adds team collaboration review gates at three points in the {{build-method-name}} workflow:

1. **Inception PR Gate** — fires after all Inception stages complete (and after tickets are generated if the `tickets` extension is also enabled). Blocks Construction from starting until the team reviews and approves via a PR.
2. **Construction Design PR Gate** — fires per unit of work, after all applicable design stages complete and before Code Generation begins. One gate per unit.
3. **Code PR** — fires per unit of work, after Code Generation's last commit group is pushed and green, and before Code Generation's completion message. The unit is not complete until every check on its code PR passes.

**Output files** (generated at checkpoint time, not at extension load time):
- `{INITIATIVE_ROOT}/inception/working/pr-checkpoint-instructions.md` (Inception gate)
- `{INITIATIVE_ROOT}/construction/working/{unit-name}-design-pr-checkpoint-instructions.md` (per unit)
- `{INITIATIVE_ROOT}/construction/working/{unit-name}-code-pr-instructions.md` (per unit, only when the session cannot open the code PR itself; see §5A)

**Enforcement**: All rules in this file are hard constraints. Non-compliance is a blocking finding.

**Closing keywords**: every PR description, comment and commit message this extension writes is checked under [content-validation.md](../../common/content-validation.md), *Closing Keywords in Text Posted to GitHub*. The check lives in the common rules because it applies whether or not this extension is enabled.

---

## Section 1: Trigger Conditions and Ordering

### Inception PR Gate
Execute **only when ALL of the following are true**:
- `pr-checkpoint` extension is listed as `Enabled` in `{INITIATIVE_ROOT}/{{build-state-file}}` under `## Extension Configuration`
- All applicable Inception stages are complete (Workspace Detection, Reverse Engineering if applicable, Requirements Analysis, Workflow Planning, Application Design if applicable, Units Generation)
- If the `tickets` extension (or legacy `jira-tickets`) is also `Enabled`: `## Tickets` in `{{build-state-file}}` records `Status: Complete`, or `Skipped` with a reason. Check that section, never a file path: the tickets may be issues on a tracker, with no file (see `tickets.md` Section 7, including its legacy read rule)
- The Inception PR gate has not already been approved (no `APPROVED` entry in `## PR Checkpoint State` in `{{build-state-file}}`)

**Ordering**: Inception PR gate fires AFTER `tickets` generation (if enabled) and BEFORE any Construction stage.

### Construction Design PR Gate (per unit)
Execute **only when ALL of the following are true**:
- `pr-checkpoint` extension is `Enabled`
- All applicable design stages for the unit are complete (Functional Design minimum; plus NFR Requirements, NFR Design, Infrastructure Design if executed for this unit)
- Code Generation for this unit has NOT yet begun
- The design gate for this unit has not already been approved (no `APPROVED` entry for `PENDING_DESIGN_PR_APPROVAL:{unit-name}` in `{{build-state-file}}`)

### Code PR (per unit)
Execute **only when ALL of the following are true**:
- `pr-checkpoint` extension is `Enabled`
- Code Generation Part 2 for the unit has finished its last commit group, and that group is pushed with its CI run green (`code-generation.md` Step 12a)
- Code Generation's completion message for the unit has NOT yet been presented

**Ordering**: the Code PR fires inside Code Generation, before its completion message. It is not a separate next stage: after Code Generation, the next stage is still the next unit, or Build and Test.

---

## Section 2: Git Prerequisite Check

Before generating any checkpoint instructions, verify a git repository exists.

**Check**: Run `git rev-parse --is-inside-work-tree` (or check for `.git/` directory at workspace root).

**If git repository is NOT found**:
1. Inform the developer: "The PR Checkpoint extension requires a git repository. No git repository was detected in this workspace."
2. Ask: "Would you like to initialize a git repository now with `git init`? Or skip this checkpoint and continue without a PR review gate?"
3. If developer initializes git: re-run the prerequisite check and proceed
4. If developer declines: record `SKIPPED_GIT_PENDING` status in `{{build-state-file}}` under `## PR Checkpoint State` and continue to the next stage without blocking
5. Do NOT block the workflow permanently if the developer chooses to skip

**If git repository IS found**: proceed to Section 3.

---

## Section 3: Branch Detection and Confirmation

At every checkpoint (both Inception and Construction Design), the PR branch must be confirmed by the developer — never assumed.

**Step 1 — Detect current branch**:
Run `git branch --show-current`. 

**Step 2 — Present to developer**:
- If a branch name is returned (non-empty): present it as the default — *"Your current branch is `{branch}`. Use this branch for the PR, or provide a different branch name."*
- If result is empty (detached HEAD or unborn branch): suggest a convention-based name:
  - Inception gate: `aidlc/{functional_area}/{feature}/inception`
  - Construction Design gate: `aidlc/{functional_area}/{feature}/construction/{unit-name}`

**Step 3 — Block until explicit confirmation**:
Do NOT proceed with any branch name until the developer explicitly confirms or provides a different name. A non-response is not confirmation.

**Step 4 — Record confirmed branch** in the `CheckpointState` entry for this checkpoint.

---

## Section 3A: Closing Keywords

Defined in [content-validation.md](../../common/content-validation.md), *Closing Keywords in Text Posted to GitHub*: check every PR description, comment and commit message before posting it, on the text as is and with its line breaks joined, and show `closingIssuesReferences` before any gate. The sections below cite it where this extension writes or presents a PR. §4.3's rule against platform tooling covers the instruction files, not this check.

---

## Section 4: Inception PR Gate

### 4.1 Validate Always-Expected Artifacts

Before generating instructions, verify the following files exist and are non-empty. If any are missing, **halt with a blocking error** listing the absent files — do NOT generate partial PR instructions:

- `{INITIATIVE_ROOT}/inception/requirements/requirements.md`
- `{INITIATIVE_ROOT}/inception/application-design/unit-of-work.md`
- `{INITIATIVE_ROOT}/inception/application-design/unit-of-work-story-map.md`

### 4.2 Build Inception PR Description

The PR description must include the following sections. All artifact references must use **backtick-quoted repo-root-relative paths** (not markdown hyperlinks — relative links do not work in PR descriptions):

**Section: Initiative Summary**
- 1–2 paragraphs summarizing the initiative purpose, scope, and business value
- Derived from `requirements.md` intent analysis and `unit-of-work.md`

**Section: Key Requirements**
- Bullet list of key Functional Requirements (FR-1, FR-2, FR-3, etc.) with one-line summaries
- Bullet list of key Non-Functional Requirements with one-line summaries

**Section: Scrum Master / Engineering Manager Review**
- Unit of Work: `` `{resolved-path}/inception/application-design/unit-of-work.md` ``
- Story Map: `` `{resolved-path}/inception/application-design/unit-of-work-story-map.md` ``
- Tickets *(include only if `## Tickets` in `{{build-state-file}}` records `Status: Complete`)*: for a markdown target, the file's path as `` `{resolved-path}/...` ``; for a tracker, the initiative ticket's reference and each unit ticket's reference, one line per unit

**Section: Engineering Team Review**
- Requirements: `` `{resolved-path}/inception/requirements/requirements.md` ``
- Application Design artifacts: one line per file found in `{INITIATIVE_ROOT}/inception/application-design/`, formatted as `` `{resolved-path}/inception/application-design/{filename}` ``

Resolve all `{INITIATIVE_ROOT}` tokens to actual repo-root-relative paths before writing.

Check the description under [content-validation.md](../../common/content-validation.md), *Closing Keywords in Text Posted to GitHub* before writing it into the instruction file.

### 4.3 Build Instruction Steps

Generate numbered steps. Git commands must be wrapped in code blocks. Non-git steps (e.g., opening a PR on the git host) must be described as clear logical instructions — do NOT use `gh` CLI or any platform-specific tooling:

```
1. Stage inception artifacts:
   git add {INITIATIVE_ROOT}/

2. Commit:
   git commit -m "feat: inception phase complete for {functional_area}/{feature}"

3. Push branch:
   git push -u origin {confirmed_branch}

4. Open a pull request on your git host from `{confirmed_branch}` targeting `main` (or your default branch).
   Use the PR Title and PR Description provided below.

5. Before merging, check that the PR closes no issue: its *Development* section on the
   git host lists none, unless the PR is meant to close it.

6. Share the PR with your team:
   - Scrum master / EM: review initiative scope, unit-of-work, story map, and tickets (if generated)
   - Engineering team: review requirements and application design artifacts
```

### 4.4 Write Inception PR Instructions File

Write to `{INITIATIVE_ROOT}/inception/working/pr-checkpoint-instructions.md`.

File structure:
1. **Context header**: Initiative name, checkpoint type ("Inception PR Gate"), branch name, date generated
2. **Numbered git steps** (Section 4.3)
3. **PR Title**: backtick-quoted copy-ready text — e.g., `` `feat(inception): {functional_area}/{feature} — inception phase complete` ``
4. **PR Description**: full backtick-quoted markdown block (Section 4.2 content)
5. **Loop-back note** (final line): *"Once your PR has been reviewed and approved by your team, return to your AI IDE and confirm approval to continue the {{build-method-name}} workflow."*

### 4.5 Persist Inception PR State

Write to `{{build-state-file}}` under `## PR Checkpoint State`:

```markdown
### Inception PR Gate
- **Status**: PENDING
- **Branch**: {confirmed_branch}
- **Instructions**: {INITIATIVE_ROOT}/inception/working/pr-checkpoint-instructions.md
- **Created**: {ISO8601 timestamp}
- **Approved**: —
```

### 4.6 Present Inception PR Blocking Message

Present the following blocking message. Do NOT proceed to Construction until the developer confirms:

```markdown
> **📋 <u>**REVIEW REQUIRED:**</u>**
> Inception PR instructions are ready at:
> `{INITIATIVE_ROOT}/inception/working/pr-checkpoint-instructions.md`
>
> Follow the steps, get your team's review and approval, then return here to confirm.

> **🚀 <u>**WHAT'S NEXT?**</u>**
>
> **You may:**
>
> 🔧 **Request Changes** — Ask for adjustments to the PR instructions or description
> ✅ **Confirm PR Approved** — Confirm your team has reviewed and approved
```

### 4.7 On Confirmation

When the developer confirms PR approved:
1. Ask for the PR's link. When the host's CLI is available, show its `closingIssuesReferences` under [content-validation.md](../../common/content-validation.md), *Closing Keywords in Text Posted to GitHub*. A non-empty result blocks the confirmation
2. Update `{{build-state-file}}` `## PR Checkpoint State` Inception entry:
   - `Status`: `APPROVED`
   - `Approved`: `{ISO8601 timestamp}`
3. **Ask the developer which unit of work to start** — do NOT automatically begin Construction:

   ```
   Inception PR approved. Construction phase is now unlocked.

   The following units of work are available (from unit-of-work.md):
   {list each unit name and one-line description}

   Which unit would you like to start first?
   ```

4. Wait for the developer to name a unit, then proceed to Construction Phase Initialization followed by Unit Initialization for the chosen unit.

**Rationale**: In multi-unit initiatives the developer may not always start units in the order listed, may want to hand off different units to different team members, or may simply need a moment to switch context. Never assume which unit comes first.

---

## Section 5: Construction Design PR Gate (Per Unit)

### 5.1 Validate Always-Expected Artifacts

Before generating instructions, verify the following exist and are non-empty. Halt with blocking error if absent:

- `{INITIATIVE_ROOT}/construction/{unit-name}/functional-design/` directory containing at least one `.md` file

### 5.2 Collect Conditional Artifacts

For each optional design stage, check whether artifacts exist:

| Stage | Path to check | If absent |
|-------|--------------|-----------|
| NFR Requirements | `{INITIATIVE_ROOT}/construction/{unit-name}/nfr-requirements/` | Mark N/A |
| NFR Design | `{INITIATIVE_ROOT}/construction/{unit-name}/nfr-design/` | Mark N/A |
| Infrastructure Design | `{INITIATIVE_ROOT}/construction/{unit-name}/infrastructure-design/` | Mark N/A |

### 5.3 Build Construction Design PR Description

**Section: Unit Summary**
- Unit name and 1-paragraph summary of the design scope for this unit
- Derived from `unit-of-work.md` unit description and functional design artifacts

**Section: Design Artifacts — {unit-name}**

Always include all four design stage entries. Use N/A when a stage was not executed (for consistency across PRs):

- Functional Design: `` `{resolved-path}/construction/{unit-name}/functional-design/{artifact}.md` `` (one line per file)
- NFR Requirements: `` `{resolved-path}/construction/{unit-name}/nfr-requirements/...` `` OR `N/A — not applicable for this unit`
- NFR Design: `` `{resolved-path}/construction/{unit-name}/nfr-design/...` `` OR `N/A — not applicable for this unit`
- Infrastructure Design: `` `{resolved-path}/construction/{unit-name}/infrastructure-design/...` `` OR `N/A — not applicable for this unit`

Check the description under [content-validation.md](../../common/content-validation.md), *Closing Keywords in Text Posted to GitHub* before writing it into the instruction file.

### 5.4 Build Instruction Steps

```
1. Stage all initiative artifacts (design artifacts, state, audit, plans, and any updated inception artifacts):
   git add {INITIATIVE_ROOT}/

2. Commit:
   git commit -m "feat: construction design complete for {unit-name} ({functional_area}/{feature})"

3. Push branch:
   git push -u origin {confirmed_branch}

4. Open a pull request on your git host from `{confirmed_branch}` targeting `main` (or your default branch).
   Use the PR Title and PR Description provided below.

5. Before merging, check that the PR closes no issue: its *Development* section on the
   git host lists none, unless the PR is meant to close it.

6. Share the PR with your engineering team for design review before code generation begins.
```

**Why `git add {INITIATIVE_ROOT}/` and not just the unit folder**: By the time the Construction Design gate fires, several files outside the unit folder will have changed — `{{build-state-file}}` (checkpoint state), `audit.md` (audit log), and potentially inception artifacts updated during construction (e.g. enriched test case specs). Staging the full initiative root ensures all related changes are committed together and nothing is left behind as unstaged noise.

**Transient files are excluded automatically**: `{{build-docs-folder}}/.gitignore` excludes `working/` and the other session artifacts listed in [artifact-durability.md](../../common/artifact-durability.md), so `git add {INITIATIVE_ROOT}/` stages only durable artifacts. This is why the command stays a whole-directory add rather than an explicit file list — ignored paths are skipped silently, and the durable/transient boundary lives in one place instead of being restated at every staging site. The PR instructions file this stage writes is itself transient and will not appear in the changeset.

### 5.5 Write Construction Design PR Instructions File

Write to `{INITIATIVE_ROOT}/construction/working/{unit-name}-design-pr-checkpoint-instructions.md`.

Same structure as Section 4.4 (context header, numbered steps, PR Title, PR Description, loop-back note).

### 5.6 Persist Construction Design PR State

Write to `{{build-state-file}}` under `## PR Checkpoint State`:

```markdown
### Construction Design PR Gate — {unit-name}
- **Status**: PENDING
- **Branch**: {confirmed_branch}
- **Instructions**: {INITIATIVE_ROOT}/construction/working/{unit-name}-design-pr-checkpoint-instructions.md
- **Created**: {ISO8601 timestamp}
- **Approved**: —
```

### 5.7 Present Construction Design PR Blocking Message

```markdown
> **📋 <u>**REVIEW REQUIRED:**</u>**
> Construction design PR instructions for unit `{unit-name}` are ready at:
> `{INITIATIVE_ROOT}/construction/working/{unit-name}-design-pr-checkpoint-instructions.md`
>
> Follow the steps, get your team's design review and approval, then return here to confirm.

> **🚀 <u>**WHAT'S NEXT?**</u>**
>
> **You may:**
>
> 🔧 **Request Changes** — Ask for adjustments to the PR instructions or description
> ✅ **Confirm PR Approved** — Confirm your team has reviewed and approved; proceed to Code Generation for `{unit-name}`
```

### 5.8 On Confirmation

When the developer confirms PR approved:
1. Ask for the PR's link. When the host's CLI is available, show its `closingIssuesReferences` under [content-validation.md](../../common/content-validation.md), *Closing Keywords in Text Posted to GitHub*. A non-empty result blocks the confirmation
2. Update `{{build-state-file}}` `## PR Checkpoint State` entry for this unit:
   - `Status`: `APPROVED`
   - `Approved`: `{ISO8601 timestamp}`
3. Proceed to Code Generation for `{unit-name}`

---

## Section 5A: Code PR (Per Unit)

### 5A.1 Open the Code PR
- Confirm the branch with the developer (Section 3)
- Open the unit's code PR from the confirmed branch to the default branch. When the host's CLI is available and authenticated (for example `gh pr create`), the session opens it. Otherwise, write `{INITIATIVE_ROOT}/construction/working/{unit-name}-code-pr-instructions.md` in Section 4.4's structure, and ask the developer to open the PR and give its link
- The PR description lists the unit, its commit groups with their commits, and the changes to earlier units' tests (`code-generation.md`, *Changes to an Earlier Unit's Tests*). Check it, and every commit message the PR carries, under [content-validation.md](../../common/content-validation.md), *Closing Keywords in Text Posted to GitHub* before opening the PR, and pass the description with `--body-file`

Section 4.3's rule against platform tooling applies to the instruction files of the Inception and Construction Design gates. The Code PR may use the host's CLI, because Code Generation cannot complete without the check results.

### 5A.2 Leave It Unmerged
Merging is the developer's. The session never merges the code PR.

### 5A.3 Wait for Its Checks
- Wait for every check on the PR: with the host's CLI (for example `gh pr checks --watch`) when available, otherwise by asking the developer for the results
- A red check is fixed, pushed, and waited for again, under `code-generation.md` Step 12a's rules: a CI-infrastructure failure may be rerun once its cause is recorded; any other red check is fixed, never rerun until it passes
- When every check is green, show `closingIssuesReferences` under [content-validation.md](../../common/content-validation.md), *Closing Keywords in Text Posted to GitHub*. Code Generation then presents its completion message, with the PR link, the check results and `closingIssuesReferences`

### 5A.4 Persist Code PR State

Write to `{{build-state-file}}` under `## PR Checkpoint State`:

```markdown
### Code PR — {unit-name}
- **Status**: OPEN
- **Branch**: {confirmed_branch}
- **PR**: {link}
- **Head**: {commit}
- **Checks**: {pending | green | red: which}
- **Merged**: —
```

`CHECKS_GREEN` is recorded when every check passes. `MERGED` is recorded only when the developer confirms it or the host shows the PR merged, never assumed.

---

## Section 6: Session Resumption — Pending State Detection

On any new AI session start, after loading `{{build-state-file}}`, check `## PR Checkpoint State` for any entry with `Status: PENDING`, and for any Code PR entry with `Status: OPEN` or `CHECKS_GREEN`.

**If one or more PENDING entries are found**:

1. **Surface immediately** before any other work:
   ```
   ⚠️ There is a pending PR approval from a previous session:
   Type:         {Inception PR Gate | Construction Design PR Gate — {unit-name} | Code PR — {unit-name}}
   Branch:       {branch}
   Instructions: {instructions_path}
   Generated:    {created_at}
   ```

2. **Check git for merge evidence**:
   Run `git branch --merged main` (replace `main` with the detected default branch if different).
   - If `{branch}` appears in the merged list: inform the developer — *"Branch `{branch}` appears to have been merged into the default branch. This may indicate the PR was already approved."*
   - If not found in merged list: inform the developer — *"Branch `{branch}` does not appear to be merged yet."*

3. **Require explicit confirmation** — do NOT auto-approve based on git evidence alone:
   - *"Please confirm: has this PR been reviewed and approved by your team?"*
   - Options: "Yes, approved" or "Not yet — I'll complete the PR process and confirm later"

4. **On confirmation**:
   - Update the `## PR Checkpoint State` entry: `Status: APPROVED`, `Approved: {ISO8601 timestamp}`
   - Resume from the blocked stage (Construction phase for Inception gate, or Code Generation for the unit)
   - For a Code PR: an `OPEN` entry resumes the wait for its checks (§5A.3); a `CHECKS_GREEN` entry is recorded `MERGED` only on the developer's confirmation or the host showing it merged

5. **If multiple PENDING entries**: surface and resolve each in order — Inception gate first, then Construction Design gates in unit dependency order.

**Prohibited**: Auto-clearing any PENDING state without explicit developer confirmation, even when git merge evidence is present.

---

## Section 7: {{build-state-file}} PR Checkpoint State Schema

All checkpoint state entries are written under the `## PR Checkpoint State` section of `{{build-state-file}}`.

### Inception Gate Entry Format
```markdown
### Inception PR Gate
- **Status**: PENDING | APPROVED | SKIPPED_GIT_PENDING
- **Branch**: {branch name}
- **Instructions**: {path to pr-checkpoint-instructions.md}
- **Created**: {ISO8601 timestamp}
- **Approved**: {ISO8601 timestamp} | —
```

### Construction Design Gate Entry Format
```markdown
### Construction Design PR Gate — {unit-name}
- **Status**: PENDING | APPROVED | SKIPPED_GIT_PENDING
- **Branch**: {branch name}
- **Instructions**: {path to {unit-name}-design-pr-checkpoint-instructions.md}
- **Created**: {ISO8601 timestamp}
- **Approved**: {ISO8601 timestamp} | —
```

### Code PR Entry Format
```markdown
### Code PR — {unit-name}
- **Status**: OPEN | CHECKS_GREEN | MERGED
- **Branch**: {branch name}
- **PR**: {link}
- **Head**: {commit}
- **Checks**: {pending | green | red: which}
- **Merged**: {ISO8601 timestamp} | —
```

### Status Values

| Status | Meaning |
|--------|---------|
| `PENDING` | PR instructions generated; awaiting developer confirmation |
| `APPROVED` | Developer confirmed PR reviewed and approved by team |
| `SKIPPED_GIT_PENDING` | No git repository found; developer chose not to initialize; checkpoint skipped |
| `OPEN` | Code PR opened; its checks are not yet all green |
| `CHECKS_GREEN` | Every check on the code PR passed; Code Generation may present its completion message |
| `MERGED` | The developer confirmed the code PR merged, or the host shows it merged |
