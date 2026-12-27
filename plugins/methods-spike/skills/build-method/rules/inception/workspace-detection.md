<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->
<!-- The build method's rules derive in part from awslabs/aidlc-workflows (MIT-0): see the plugin's README, Third-party material. -->

# Workspace Detection

**Purpose**: Determine workspace state and check for existing {{build-method-name}} projects

## Step 0: Resolve Initiative Root (ALWAYS EXECUTE FIRST)

**CRITICAL**: Before any file operations, determine `INITIATIVE_ROOT` — the scoped directory for all {{build-method-name}} artifacts for this initiative.

### Step 0.1: Identify the Target Repo Root

<!-- soorma:begin id=workspace-tooling-repo kind=convention -->
**CRITICAL — Multi-Root Workspace Rule**: When running in a multi-root workspace (multiple repo folders open side-by-side), you MUST determine which repo the application code lives in. The `soorma-aidlc` repo is the {{build-method-name}} **tooling repo** — it MUST NEVER be used as the target repo for initiatives whose application code lives elsewhere.

**Resolution**:
1. Scan all workspace folders for application code (source files, build configs)
2. Identify `{TARGET_REPO_ROOT}` — the **absolute path** to the root of the repo that contains the application code being changed
   - **If the code is inside the `soorma-aidlc` repo itself** (e.g., working on the {{build-method-name}} tooling): `{TARGET_REPO_ROOT}` = the `soorma-aidlc` repo root
   - **If the code is in a different repo** (e.g., `ehr-backend`, `my-service`, etc.): `{TARGET_REPO_ROOT}` = that other repo's root — NEVER the `soorma-aidlc` root
3. **NEVER place {{build-method-name}} artifacts in the `soorma-aidlc` repo when the target application code lives in a different repo.** The `soorma-aidlc` tooling repo only holds its own `{{build-docs-folder}}/` for initiatives about the {{build-method-name}} tooling itself.
<!-- soorma:end id=workspace-tooling-repo -->

### Step 0.2: Resolve INITIATIVE_ROOT

**If the build starts from a slice brief** whose column for the target repository
names `Initiative docs`, that path is `INITIATIVE_ROOT`: skip the inference below. Read
the brief as [prd-intake.md](prd-intake.md), Step 1.2 describes. Sessions in other
repositories start from the same brief, and it is the one place their initiative
paths are agreed.

Otherwise:

1. Infer `{functional_area}` from the broad functional domain or feature area being worked on (e.g., `migration`, `platform`, `frontend-redesign`, `auth`). This groups related initiatives over time and is reusable across services and projects.
2. Infer `{feature}` from the specific capability or enhancement being built (e.g., `messaging`, `user-identity`, `dashboard`)
3. Set: `INITIATIVE_ROOT = {TARGET_REPO_ROOT}/{{build-docs-folder}}/{functional_area}/{feature}/`
   - **Examples (single-repo workspace)**:
     - `{{build-docs-folder}}/migration/messaging/`
     - `{{build-docs-folder}}/platform/api-gateway/`
     - `{{build-docs-folder}}/auth/user-identity/`
   - **Examples (multi-root workspace, target = ehr-backend repo)**:
     - `{ehr-backend repo root}/{{build-docs-folder}}/eda/kafka-events/`
     - `{ehr-backend repo root}/{{build-docs-folder}}/platform/user-identity/`
4. Confirm with the user if inference is ambiguous before proceeding

**Catchall Rule (Option A safety net)**: All references in this file and **all other rule detail files** that use a path starting with `{{build-docs-folder}}/` for artifact creation or reading **MUST be interpreted as `{TARGET_REPO_ROOT}/{{build-docs-folder}}/...`** i.e. inside the target repo. The only exception is the literal string `{{build-docs-folder}}/` when used to describe the broad documentation root convention (e.g., "application code must never go into {{build-docs-folder}}/").

### Step 0.3: Ensure the {{build-method-name}} `.gitignore` Exists (MANDATORY)

Transient session artifacts must never reach a PR changeset. Enforce this once,
at the documentation root, rather than at every staging site.

1. Check whether `{TARGET_REPO_ROOT}/{{build-docs-folder}}/.gitignore` exists
2. **If it does not exist**: create it using the template in
   [../common/artifact-durability.md](../common/artifact-durability.md)
3. **If it already exists**: leave it alone. Do NOT clobber or rewrite it — the
   team may have added entries of their own. Only report, in the completion
   message, any Session-class pattern from the template that is missing.
4. Log the outcome (`created` / `already present` / `patterns missing`) in `audit.md`

This file is scoped inside `{{build-docs-folder}}/` so it can never collide with the target
repo's own ignore rules, and it applies to every initiative under that root — not
just this one.

**Already-tracked files**: `.gitignore` does not untrack files already in git. If
this initiative predates the rule, follow the migration steps in
[../common/artifact-durability.md](../common/artifact-durability.md).

### Step 0.4: Detect a Slice Brief or PRD (ALWAYS EXECUTE)

An approved PRD is authoritative input, not subject matter. Detect it before
Requirements Analysis so its settled decisions are not re-derived — and possibly
re-derived differently. A build usually starts from a **slice brief**, which names
the milestone, the PRDs it draws on at their tags, and what each repository builds.

Briefs and PRDs normally live in a **different repository** from the application
code. Scan **every workspace root**, not just `{TARGET_REPO_ROOT}`:

<!-- soorma:begin id=workspace-brief-search kind=convention -->
1. Search each root for slice briefs (`backlog/*.md` with `**Kind**: Slice brief`)
   and PRDs (`aiprd-docs/{initiative}/requirements/prd.md`), plus any path the user
   named explicitly (an explicit reference wins over discovery). See
   [prd-intake.md](prd-intake.md), Step 1.1, for choosing between them
<!-- soorma:end id=workspace-brief-search -->
2. **If none found**: record `PRD Intake: Not applicable — no PRD found` in
   `{{build-state-file}}` and continue normally. This is the common case, not an error
3. **If found**: execute [prd-intake.md](prd-intake.md) in full before Requirements
   Analysis. Its Step 2 is blocking — a PRD that is not `Approved` is not an input
4. Log the outcome in `audit.md`

## Step 1: Check for Existing {{build-method-name}} Project

Check if `{INITIATIVE_ROOT}/{{build-state-file}}` exists:
- **If exists**: Resume from last phase (load context from previous phases)
- **If not exists**: Continue with new project assessment

## Step 2: Scan Workspace for Existing Code

**Determine if workspace has existing code:**
- Scan workspace for source code files (.java, .py, .js, .ts, .jsx, .tsx, .kt, .kts, .scala, .groovy, .go, .rs, .rb, .php, .c, .h, .cpp, .hpp, .cc, .cs, .fs, etc.)
- Check for build files (pom.xml, package.json, build.gradle, etc.)
- Look for project structure indicators
- Identify workspace root directory (NOT {{build-docs-folder}}/)

**Record findings:**
```markdown
## Workspace State
- **Existing Code**: [Yes/No]
- **Programming Languages**: [List if found]
- **Build System**: [Maven/Gradle/npm/etc. if found]
- **Project Structure**: [Monolith/Microservices/Library/Empty]
- **Workspace Root**: [Relative path from repo root, e.g. ". (repo root: my-repo)" — NEVER use absolute/machine-specific paths]
```

**CRITICAL - Path Rule**: All paths recorded in {{build-state-file}} MUST be relative to the repository root (e.g., `.`, `apps/my-service`). Never record absolute machine-specific paths (e.g., `<home>/projects/...`). This ensures portability across developer machines and CI environments.

## Step 3: Determine Next Phase

**IF workspace is empty (no existing code)**:
- Set flag: `brownfield = false`
- Next phase: Requirements Analysis

**IF workspace has existing code**:
- Set flag: `brownfield = true`
- **IF `{INITIATIVE_ROOT}/inception/reverse-engineering/` holds artifacts**: apply
  [reverse-engineering.md](reverse-engineering.md), *Existing Artifacts*. Skip to
  Requirements Analysis if they are current; otherwise next phase is Reverse Engineering, to
  refresh them
- **IF the change is confined to files that can be read in full now**: Reverse Engineering
  is not needed. Read every one of them, record it as Step 3a says, and skip to Requirements
  Analysis
- **Otherwise**: next phase is Reverse Engineering. List the other initiative roots under
  `{{build-docs-folder}}/` with a committed `{{build-state-file}}` at the base commit, with what each
  records about its completion. Reverse Engineering's Step 0.1 tests which are complete
  and chooses the mode

### Step 3a: Reverse Engineering Not Needed: Scope Read in Full

Record under `## Reverse Engineering Status` in `{{build-state-file}}`:

- **Mode**: Not needed: scope read in full
- **Analyzed at**: {base commit, as [reverse-engineering.md](reverse-engineering.md), Step 0.1 defines it}
- **Files**: every path read in full. A directory counts only if every file in it was read
- **Reason**: why nothing outside these files bears on the change

This adds no stop. The completion message (Step 5) states it, and the initiative's next
existing approval point, normally Requirements Analysis's, confirms it. If the user rejects
it there, run Reverse Engineering before going on.

The listed files are the initiative's as-built context. If a later stage needs a file that
isn't on the list, read it in full and add it, with the stage that needed it. If the scope
stops fitting a full read, stop and propose Reverse Engineering.

## Step 4: Create Initial State File

Create `{INITIATIVE_ROOT}/{{build-state-file}}`:

<!-- soorma:in-fence id=workspace-milestone-example kind=history text="M1 — Walking skeleton" -->
```markdown
# {{build-method-name}} State Tracking

## Project Information
- **Project Type**: [Greenfield/Brownfield]
- **Start Date**: [ISO timestamp]
- **Current Stage**: INCEPTION - Workspace Detection
- **Milestone**: [From the slice brief, e.g. "M1 — Walking skeleton", or "none (no slice brief)"]

## Workspace State
- **Existing Code**: [Yes/No]
- **Reverse Engineering Needed**: [Yes: mode chosen at Reverse Engineering Step 0 | No: greenfield | No: own artifacts current | No: scope read in full (see ## Reverse Engineering Status)]
- **Earlier initiatives**: [root (complete @ sha | in progress), … | none]
- **Workspace Root**: [Relative path from repo root, e.g. ". (repo root: my-repo)" — NEVER use absolute/machine-specific paths]

## Code Location Rules
- **Application Code**: . (repo root — NEVER in {{build-docs-folder}}/)
- **Documentation**: {INITIATIVE_ROOT}/ only
- **Structure patterns**: See code-generation.md Critical Rules
- **Path Convention**: All paths are relative to repo root — never use absolute/machine-specific paths

## Stage Progress
[Will be populated as workflow progresses]
```

## Step 5: Present Completion Message

**For Brownfield Projects:**
```markdown
# 🔍 Workspace Detection Complete

Workspace analysis findings:
• **Project Type**: Brownfield project
• [AI-generated summary of workspace findings in bullet points]
• **Next Step**: Proceeding to **Reverse Engineering**, which proposes its mode: a full analysis, or a baseline from earlier initiatives' artifacts plus the diff since
```

**For Brownfield Projects, Reverse Engineering not needed (Step 3a):**
```markdown
# 🔍 Workspace Detection Complete

Workspace analysis findings:
• **Project Type**: Brownfield project
• [AI-generated summary of workspace findings in bullet points]
• **Reverse Engineering**: not needed, scope read in full: {n} files at `{base commit}`. {reason}. Confirmed at the next approval point
• **Next Step**: Proceeding to **Requirements Analysis**...
```

**For Greenfield Projects:**
```markdown
# 🔍 Workspace Detection Complete

Workspace analysis findings:
• **Project Type**: Greenfield project
• **Next Step**: Proceeding to **Requirements Analysis**...
```

## Step 6: Automatically Proceed

- **No user approval required** - this is informational only
- Automatically proceed to next phase:
  - **Brownfield**: Reverse Engineering, unless this initiative's own artifacts are current or the scope was read in full (then Requirements Analysis)
  - **Greenfield**: Requirements Analysis
