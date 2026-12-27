<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->
<!-- The build method's rules derive in part from awslabs/aidlc-workflows (MIT-0): see the plugin's README, Third-party material. -->

# Reverse Engineering

**Purpose**: Establish the as-built context of an existing codebase: what exists, at which
commit, and where each statement about it came from. Later stages then neither re-derive
what an earlier initiative recorded nor rely on what has changed since

**Execute when**: Brownfield project detected (existing code found in workspace)

**Skip when**: Greenfield project (no existing code), or this initiative's own artifacts are
current (see *Existing Artifacts*), or Workspace Detection recorded it as not needed (scope
read in full)

## Existing Artifacts

When `{INITIATIVE_ROOT}/inception/reverse-engineering/` already holds artifacts, never rerun
the stage from scratch. Diff the code outside `{{build-docs-folder}}/` from the commit they describe
(*Analyzed at*, under `## Reverse Engineering Status` in `{{build-state-file}}`) to the current
commit. Leave out commits this initiative's own Code Generation made: its design artifacts
already describe them.

- **Empty diff**: skip. Load the artifacts, and record the mode `Skipped: current at {commit}`
- **Otherwise**: refresh. Run Step 0.3 over that diff, with this initiative's artifacts as the
  baseline, and record the mode `Refreshed: {old commit} → {new commit}`

Artifacts with no *Analyzed at*, made before this rule, describe the parent of the commit that
first added them
(`git log --diff-filter=A --format=%H -- {INITIATIVE_ROOT}/inception/reverse-engineering/ | tail -1`,
then its parent). Never use the commit that last changed them: it can be later than the code they describe, and the diff
from it would miss the changes in between.

## Step 0: Choose the Mode

Propose one mode with its evidence. The completion message (Step 11) presents it; the
user's approval confirms it or picks another.

| Mode | When | Produces |
|---|---|---|
| **Full** | No complete whole-repository source in this repository (Step 0.1), or the user asks for it | Steps 1 to 9 |
| **Baseline and delta** | At least one complete earlier initiative in this repository covers the whole repository (Step 0.1) | `baseline.md` (Steps 0.1 to 0.4) |

Prefer **Baseline and delta** when it applies.

**Not needed: scope read in full** is decided earlier, at Workspace Detection
([workspace-detection.md](workspace-detection.md), Step 3a), and this stage does not run.

### 0.1 Find the Sources

Fix the **base commit**: the commit this initiative's working branch starts from, after a
fetch. Where work is committed on a branch such as `dev` and reaches the default branch by
PR, that is `origin/dev`. The working branch must contain the default branch
(`git merge-base --is-ancestor origin/{default branch} {base}`); if it does not, stop and
say so. Read every source artifact at the base commit (`git show {base}:{path}`), so that
amendments made in place after a source completed, and close-out records not yet on the
default branch, are included.

A **source** is another initiative root in this repository (`{{build-docs-folder}}/*/*/`) that is
complete: its `{{build-state-file}}` at the base commit says so, **or** the code host shows the
last PR its records name as merged
(`gh pr view {n} --repo {owner}/{repo} --json state,mergeCommit`).
Make the code-host check before excluding any initiative as in progress, and record, for every initiative, where the answer came from. On the default
branch, the newest finished initiative normally still reads "PR open", because its close-out
rides with the next PR. An initiative in progress by both tests is not a source: its
artifacts describe a design not yet built. Initiatives in other repositories are not sources
either. What another repository provides reaches this one through its contract.

A source's **scope** is the **whole repository** if it built the repository from empty
(greenfield) or its Reverse Engineering covered the repository. Otherwise its scope is what
its own records say it changed.

For each source, find **covered to**, the commit its artifacts are known to describe: the
merge commit of its last code PR.

1. Read it from `{{build-state-file}}` (*Current Stage*, or `## Merge`)
2. If the record names the PR but no merge commit, ask the code host
   (`gh pr view {n} --repo {owner}/{repo} --json state,mergeCommit`), and record that the
   commit came from there
3. Otherwise, ask the user

Verify it with `git merge-base --is-ancestor {covered-to} {base}`. Never take *covered to*
from the last commit that touched the initiative root: a close-out commit can ride with a
later PR that carries unrelated code.

### 0.2 What Is Reused

Only committed artifacts are inputs: the Team and Internal classes in
[../common/artifact-durability.md](../common/artifact-durability.md). Reference them in
place, at the base commit. Never copy them into this initiative, since a copy drifts from
its source.

| Use | Artifacts in the source root |
|---|---|
| **Baseline**: describes what exists | `inception/reverse-engineering/` (if it holds a `baseline.md`, follow that to its own sources); `inception/application-design/`; for each unit, `functional-design/`, `nfr-requirements/`, `nfr-design/`, `infrastructure-design/` and `code/`, except coverage matrices; in `construction/build-and-test/`, `build-instructions.md` and every `*-test-instructions.md`; and any shared file directly under `construction/` |
| **Context**: read, not adopted | `requirements/`, `user-stories/`, `prd-intake/`, gap files, `test-cases/`, coverage matrices, every other file in `construction/build-and-test/` (such as `build-and-test-summary.md` and handovers), and the open obligations in `{{build-state-file}}` (deferred questions, open gaps, open obligations). Adopting any of them into this initiative's scope is a Requirements Analysis decision |
| **Trail**: read on demand | `audit.md`, to settle why a recorded decision was made |

A source whose committed records are only `{{build-state-file}}` and `audit.md` has no Baseline
artifacts. Read both as context: they explain its changes, which Step 0.3 re-derives.

### 0.3 Scope the Delta

The **anchor** is the latest *covered to* among whole-repository sources. List the
first-parent history from the anchor to the base commit
(`git log --first-parent {anchor}..{base}`), and attribute each commit.

**Attribution**: a merge belongs to the source that records it as its own: a line in its
records saying that its PR merged as that SHA, or its `## Merge` section. If no source does,
look up the merge's PR on the code host, qualified by repository
(`gh pr list --repo {owner}/{repo} --state merged --search {sha} --json number`), and
attribute the merge to the source whose records name that PR as its own. A bare `#N` that a
record uses for another repository's issue or PR does not count, and a SHA mentioned only in
passing attributes nothing. Record, for each attributed merge, which of the two ways found
it. This test decides *covered* below.

A merge a source owns that comes **after its *covered to*** still belongs to that source for
the record, but counts as belonging to no source for *covered*: the source's artifacts are
not known to describe it.

- **Covered**: the commit belongs to a later source, at or before that source's *covered
  to*, **and** that source's Baseline artifacts (Step 0.2) describe it. A file the commit
  changed is covered only if one of those artifacts mentions it: names its path, or names a
  directory above it. Any other file the commit changed counts as uncovered
- **Uncovered**: anything else, such as dependency updates, documentation, work done outside
  {{build-method-name}}, or the PR of a source whose committed records are only `{{build-state-file}}` and
  `audit.md`. Such a source covers nothing: its records are read as context to explain the
  change, and the commit's files are re-derived

The **delta** is the files outside `{{build-docs-folder}}/` that uncovered commits changed. Reverse
engineer only those. For each, record what changed and which baseline statement it
supersedes, by artifact path and section, verified against the code at the base commit. A
file that no baseline artifact describes, such as a contributor document, gets one line.
Steps 1 to 9's headings are the checklist for what a change can affect. Their files are not
written.

When the Baseline artifacts of two or more sources describe the same file, no source holds by
rule. Where they state different things about it and the difference bears on this
initiative, check the code at the base commit and record what it shows under *Corrections*.

Also list every source artifact that changed after its *covered to*
(`git log {covered-to}..{base} -- {source root}`), with the commit and the initiative that
amended it.

### 0.4 Record the Baseline

Create `{INITIATIVE_ROOT}/inception/reverse-engineering/baseline.md`:

```markdown
# As-Built Baseline

**Base commit**: `{sha}` ({default branch}, fetched {timestamp})
**Anchor**: `{source root}` @ `{covered-to}`

## Sources

| Source | Scope | Covered to | Found from | Reused | Amended after covered-to |
|---|---|---|---|---|---|
| `{{build-docs-folder}}/{area}/{feature}/` | {whole repository, or what it changed} | `{sha}` | {{{build-state-file}}, code host (PR #{n}), or user} | Baseline: {paths or globs}. Context: {paths} | {path}: `{sha}`, by {initiative}; or none |

## Delta

| Commit | PR | Attributed to | Files changed outside `{{build-docs-folder}}/` |
|---|---|---|---|

## Delta Analysis

### {file or area}
- **Change**: {what changed}
- **Supersedes**: {source artifact path}, {section}: {statement}. Now: {what the code shows}
- **Verified against**: {file}:{line} at the base commit

## Carried as Context

Open obligations in the sources, listed and not adopted: {ID}: {summary} ({source}).

## Corrections

Statements in a source artifact that the code at the base commit contradicts, added by this
stage (where two sources state different things about a file, Step 0.3) or by any later
stage: {artifact}, {section}: {what the code shows} ({stage}, {date}).
```

## As-Built Context

Later stages load the **as-built context**. What it holds depends on the mode recorded under
`## Reverse Engineering Status` in `{{build-state-file}}`:

| Mode | Load |
|---|---|
| Full, Refreshed, or Skipped | Every artifact in `inception/reverse-engineering/` |
| Not needed: scope read in full | The files listed under `## Reverse Engineering Status`, re-read at the current commit |
| Baseline and delta | `inception/reverse-engineering/baseline.md`; the sources' baseline artifacts it lists, at its base commit; then its *Delta Analysis* and *Corrections*, which supersede the sources where they differ |

A reused artifact says what an earlier initiative designed and recorded, as of its
covered-to commit. It is a claim, not evidence. Where it bears on a decision, verify it
against the code, and record any contradiction under *Corrections* in `baseline.md`. Never
edit another initiative's artifacts.

Steps 1 to 9 run in **Full** mode only.

## Step 1: Multi-Package Discovery

### 1.1 Scan Workspace
- All packages (not just mentioned ones)
- Package relationships via config files
- Package types: Application, CDK/Infrastructure, Models, Clients, Tests

### 1.2 Understand the Business Context
- The core business that the system is implementing overall
- The business overview of every package
- List of Business Transactions that are implemented in the system

### 1.3 Infrastructure Discovery
- CDK packages (package.json with CDK dependencies)
- Terraform (.tf files)
- CloudFormation (.yaml/.json templates)
- Deployment scripts

### 1.4 Build System Discovery
- Build systems: Brazil, Maven, Gradle, npm
- Config files for build-system declarations
- Build dependencies between packages

### 1.5 Service Architecture Discovery
- Lambda functions (handlers, triggers)
- Container services (Docker/ECS configs)
- API definitions (Smithy models, OpenAPI specs)
- Data stores (DynamoDB, S3, etc.)

### 1.6 Code Quality Analysis
- Programming languages and frameworks
- Test coverage indicators
- Linting configurations
- CI/CD pipelines

## Step 1: Generate Business Overview Documentation

Create `{INITIATIVE_ROOT}/inception/reverse-engineering/business-overview.md`:

```markdown
# Business Overview

## Business Context Diagram
[Mermaid diagram showing the Business Context]

## Business Description
- **Business Description**: [Overall Business description of what the system does]
- **Business Transactions**: [List of Business Transactions that the system implements and their descriptions]
- **Business Dictionary**: [Business dictionary terms that the system follows and their meaning]

## Component Level Business Descriptions
### [Package/Component Name]
- **Purpose**: [What it does from the business perspective]
- **Responsibilities**: [Key responsibilities]
```

## Step 2: Generate Architecture Documentation

Create `{INITIATIVE_ROOT}/inception/reverse-engineering/architecture.md`:

```markdown
# System Architecture

## System Overview
[High-level description of the system]

## Architecture Diagram
[Mermaid diagram showing all packages, services, data stores, relationships]

## Component Descriptions
### [Package/Component Name]
- **Purpose**: [What it does]
- **Responsibilities**: [Key responsibilities]
- **Dependencies**: [What it depends on]
- **Type**: [Application/Infrastructure/Model/Client/Test]

## Data Flow
[Mermaid sequence diagram of key workflows]

## Integration Points
- **External APIs**: [List with purposes]
- **Databases**: [List with purposes]
- **Third-party Services**: [List with purposes]

## Infrastructure Components
- **CDK Stacks**: [List with purposes]
- **Deployment Model**: [Description]
- **Networking**: [VPC, subnets, security groups]
```

## Step 3: Generate Code Structure Documentation

Create `{INITIATIVE_ROOT}/inception/reverse-engineering/code-structure.md`:

```markdown
# Code Structure

## Build System
- **Type**: [Maven/Gradle/npm/Brazil]
- **Configuration**: [Key build files and settings]

## Key Classes/Modules
[Mermaid class diagram or module hierarchy]

### Existing Files Inventory
[List all source files with their purposes - these are candidates for modification in brownfield projects]

**Example format**:
- `[path/to/file]` - [Purpose/responsibility]

## Design Patterns
### [Pattern Name]
- **Location**: [Where used]
- **Purpose**: [Why used]
- **Implementation**: [How implemented]

## Critical Dependencies
### [Dependency Name]
- **Version**: [Version number]
- **Usage**: [How and where used]
- **Purpose**: [Why needed]
```

## Step 4: Generate API Documentation

Create `{INITIATIVE_ROOT}/inception/reverse-engineering/api-documentation.md`:

```markdown
# API Documentation

## REST APIs
### [Endpoint Name]
- **Method**: [GET/POST/PUT/DELETE]
- **Path**: [/api/path]
- **Purpose**: [What it does]
- **Request**: [Request format]
- **Response**: [Response format]

## Internal APIs
### [Interface/Class Name]
- **Methods**: [List with signatures]
- **Parameters**: [Parameter descriptions]
- **Return Types**: [Return type descriptions]

## Data Models
### [Model Name]
- **Fields**: [Field descriptions]
- **Relationships**: [Related models]
- **Validation**: [Validation rules]
```

## Step 5: Generate Component Inventory

Create `{INITIATIVE_ROOT}/inception/reverse-engineering/component-inventory.md`:

```markdown
# Component Inventory

## Application Packages
- [Package name] - [Purpose]

## Infrastructure Packages
- [Package name] - [CDK/Terraform] - [Purpose]

## Shared Packages
- [Package name] - [Models/Utilities/Clients] - [Purpose]

## Test Packages
- [Package name] - [Integration/Load/Unit] - [Purpose]

## Total Count
- **Total Packages**: [Number]
- **Application**: [Number]
- **Infrastructure**: [Number]
- **Shared**: [Number]
- **Test**: [Number]
```

## Step 6: Generate Technology Stack Documentation

Create `{INITIATIVE_ROOT}/inception/reverse-engineering/technology-stack.md`:

```markdown
# Technology Stack

## Programming Languages
- [Language] - [Version] - [Usage]

## Frameworks
- [Framework] - [Version] - [Purpose]

## Infrastructure
- [Service] - [Purpose]

## Build Tools
- [Tool] - [Version] - [Purpose]

## Testing Tools
- [Tool] - [Version] - [Purpose]
```

## Step 7: Generate Dependencies Documentation

Create `{INITIATIVE_ROOT}/inception/reverse-engineering/dependencies.md`:

```markdown
# Dependencies

## Internal Dependencies
[Mermaid diagram showing package dependencies]

### [Package A] depends on [Package B]
- **Type**: [Compile/Runtime/Test]
- **Reason**: [Why dependency exists]

## External Dependencies
### [Dependency Name]
- **Version**: [Version]
- **Purpose**: [Why used]
- **License**: [License type]
```

## Step 8: Generate Code Quality Assessment

Create `{INITIATIVE_ROOT}/inception/reverse-engineering/code-quality-assessment.md`:

```markdown
# Code Quality Assessment

## Test Coverage
- **Overall**: [Percentage or Good/Fair/Poor/None]
- **Unit Tests**: [Status]
- **Integration Tests**: [Status]

## Code Quality Indicators
- **Linting**: [Configured/Not configured]
- **Code Style**: [Consistent/Inconsistent]
- **Documentation**: [Good/Fair/Poor]

## Technical Debt
- [Issue description and location]

## Patterns and Anti-patterns
- **Good Patterns**: [List]
- **Anti-patterns**: [List with locations]
```

## Step 9: Create Timestamp File

Create `{INITIATIVE_ROOT}/inception/reverse-engineering/reverse-engineering-timestamp.md`:

```markdown
# Reverse Engineering Metadata

**Analysis Date**: [ISO timestamp]
**Analyzer**: {{build-method-name}}
**Workspace**: [Workspace path]
**Total Files Analyzed**: [Number]

## Artifacts Generated
- [x] architecture.md
- [x] code-structure.md
- [x] api-documentation.md
- [x] component-inventory.md
- [x] technology-stack.md
- [x] dependencies.md
- [x] code-quality-assessment.md
```

## Step 10: Update State Tracking

Update `{INITIATIVE_ROOT}/{{build-state-file}}`:

```markdown
## Reverse Engineering Status
- **Mode**: {Full | Baseline and delta | Not needed: scope read in full | Skipped: current at {sha} | Refreshed: {sha} → {sha}}
- **Analyzed at**: {the commit the artifacts describe: the base commit, Step 0.1}
- **Sources**: {source root @ covered-to, …} *(Baseline and delta only)*
- **Artifacts Location**: {INITIATIVE_ROOT}/inception/reverse-engineering/
- **Completed**: {timestamp}
```

## Step 11: Present Completion Message to User

```markdown
# 🔍 Reverse Engineering Complete

[AI-generated summary of key findings from analysis in the form of bullet points]

- **Mode**: {mode}, {why}
- **Sources**: {source @ covered-to, …} *(Baseline and delta)*
- **Delta**: {n} uncovered commits, {n} files; {n} source statements superseded *(Baseline and delta)*
- **Divergence findings**: {n} ({n} contradictory), in `inception/prd-intake/divergence-assessment.md` *(with an approved PRD; `prd-intake.md` Step 6)*

> **📋 <u>**REVIEW REQUIRED:**</u>**  
> Please examine the reverse engineering artifacts at: `{INITIATIVE_ROOT}/inception/reverse-engineering/`

> **🚀 <u>**WHAT'S NEXT?**</u>**
>
> **You may:**
>
> 🔧 **Request Changes** - Ask for modifications to the reverse engineering analysis if required
> ✅ **Approve & Continue** - Approve analysis and proceed to **Requirements Analysis**
```

## Step 12: Wait for User Approval

- **MANDATORY**: Do not proceed until user explicitly approves
- **MANDATORY**: Log user's response in audit.md with complete raw input
