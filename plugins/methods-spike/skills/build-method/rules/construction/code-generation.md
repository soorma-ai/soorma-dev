<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->
<!-- The build method's rules derive in part from awslabs/aidlc-workflows (MIT-0): see the plugin's README, Third-party material. -->

# Code Generation - Detailed Steps

## Overview
This stage generates code for each unit of work through two integrated parts:
- **Part 1 - Planning**: Create detailed code generation plan with explicit steps
- **Part 2 - Generation**: Execute approved plan to generate code, tests, and artifacts

**Note**: For brownfield projects, "generate" means modify existing files when appropriate, not create duplicates.

## Prerequisites
- Unit Design Generation must be complete for the unit
- NFR Implementation (if executed) must be complete for the unit
- All unit design artifacts must be available
- Unit is ready for code generation

---

# PART 1: PLANNING

## Step 1: Analyze Unit Context
- [ ] Read unit design artifacts from Unit Design Generation
- [ ] Read unit story map to understand assigned stories
- [ ] Identify unit dependencies and interfaces
- [ ] Validate unit is ready for code generation
- [ ] Read `{INITIATIVE_ROOT}/construction/{unit-name}/functional-design/l1-coverage-matrix.md` when present
- [ ] Validate no unresolved `Missing` rows exist in L1 coverage before planning or generation

## Step 2: Create Detailed Unit Code Generation Plan
<!-- base:begin id=code-plan-steps mode=default -->
- [ ] Read workspace root and project type from `{INITIATIVE_ROOT}/{{build-state-file}}`
- [ ] Determine code location (see Critical Rules for structure patterns)
- [ ] **Brownfield only**: Find the existing files to modify from the as-built context (Full: reverse engineering code-structure.md; Baseline and delta: the sources' code summaries and the delta; Not needed: the files read in full)
- [ ] Document exact paths (never {{build-docs-folder}}/)
- [ ] Create explicit steps for unit generation:
  - Project Structure Setup (greenfield only)
  - Business Logic Generation
  - Business Logic Unit Testing
  - Business Logic Summary
  - API Layer Generation
  - API Layer Unit Testing
  - API Layer Summary
  - Repository Layer Generation
  - Repository Layer Unit Testing
  - Repository Layer Summary
  - Frontend Components Generation (if applicable)
  - Frontend Components Unit Testing (if applicable)
  - Frontend Components Summary (if applicable)
  - Database Migration Scripts (if data models exist)
  - Documentation Generation (API docs, README updates)
  - Deployment Artifacts Generation
  - L1 Domain Coverage Implementation (entity/relationship/constraint rows)
  - L1 Domain Coverage Verification Tests (unit/integration assertions per row)
- [ ] Number each step sequentially
- [ ] Include story mapping references
- [ ] Add checkboxes [ ] for each step
- [ ] Group the steps into **commit groups**. For each group, name its **pre-commit gate**:
  - the repository's static checks and its full test suite
  - an image build for every deployable whose dependencies the group touches
  - when the group changes a deployable's runtime, a run of it: the repository's smoke test, or the nearest equivalent
- [ ] When this unit changes an earlier unit's code, tests, test helpers or scripts: list each foreseen change to an earlier unit's assertion with its class, and run the refusal sweep (see *Changes to an Earlier Unit's Tests*)
<!-- base:end id=code-plan-steps -->

## Step 3: Include Unit Generation Context
- [ ] For this unit, include:
  - Stories implemented by this unit
  - Dependencies on other units/services
  - Expected interfaces and contracts
  - Database entities owned by this unit
  - Service boundaries and responsibilities
  - Applicable L1 coverage rows with implementation and test targets

## Step 4: Create Unit Plan Document
- [ ] Save complete plan as `{INITIATIVE_ROOT}/construction/working/{unit-name}-code-generation-plan.md`
- [ ] Include step numbering (Step 1, Step 2, etc.)
- [ ] Include unit context and dependencies
- [ ] Include story traceability
- [ ] Ensure plan is executable step-by-step
- [ ] Emphasize that this plan is the single source of truth for Code Generation

## Step 5: Summarize Unit Plan
- [ ] Provide summary of the unit code generation plan to the user
- [ ] Highlight unit generation approach
- [ ] Explain step sequence and story coverage
- [ ] Note total number of steps and estimated scope

## Step 6: Log Approval Prompt
- [ ] Before asking for approval, log the prompt with timestamp in `{INITIATIVE_ROOT}/audit.md`
- [ ] Include reference to the complete unit code generation plan
- [ ] Use ISO 8601 timestamp format

## Step 7: Wait for Explicit Approval
- [ ] Do not proceed until the user explicitly approves the unit code generation plan
- [ ] Approval must cover the entire plan and generation sequence
- [ ] If user requests changes, update the plan and repeat approval process

## Step 8: Record Approval Response
- [ ] Log the user's approval response with timestamp in `{INITIATIVE_ROOT}/audit.md`
- [ ] Include the exact user response text
- [ ] Mark the approval status clearly

## Step 9: Update Progress
- [ ] Mark Code Planning complete in `{{build-state-file}}`
- [ ] Update the "Current Status" section
- [ ] Prepare for transition to Code Generation

---

# PART 2: GENERATION

## Step 10: Load Unit Code Generation Plan
- [ ] Read the complete plan from `{INITIATIVE_ROOT}/construction/working/{unit-name}-code-generation-plan.md`
- [ ] Identify the next uncompleted step (first [ ] checkbox)
- [ ] Load the context for that step (unit, dependencies, stories)

## Step 11: Execute Current Step
- [ ] Verify target directory from plan (never {{build-docs-folder}}/)
- [ ] **Brownfield only**: Check if target file exists
- [ ] Generate exactly what the current step describes:
  - **If file exists**: Modify it in-place (never create `ClassName_modified.java`, `ClassName_new.java`, etc.)
  - **If file doesn't exist**: Create new file
- [ ] Write to correct locations:
  - **Application Code**: Workspace root per project structure
  - **Documentation**: `{INITIATIVE_ROOT}/construction/{unit-name}/code/` (markdown only)
  - **Build/Config Files**: Workspace root
- [ ] Follow unit story requirements
- [ ] Respect dependencies and interfaces
- [ ] Before making a class 3 change to an earlier unit's test, stop for the user (see *Changes to an Earlier Unit's Tests*). Before a group's gate, run the refusal sweep again if the group adds a refusal the plan did not foresee

## Step 12: Update Progress
- [ ] Mark the completed step as [x] in the unit code generation plan
- [ ] Mark associated unit stories as [x] when their generation is finished
- [ ] Update `{INITIATIVE_ROOT}/{{build-state-file}}` current status
- [ ] **Brownfield only**: Verify no duplicate files created (e.g., no `ClassName_modified.java` alongside `ClassName.java`)
- [ ] Update L1 coverage status rows to `Implemented` and `Verified` as each mapped row is completed
- [ ] Save all generated artifacts

## Step 12a: Gate, Commit, Push (per commit group)
- [ ] When a commit group's steps are done, run its pre-commit gate (Step 2)
- [ ] Commit only when the gate passes
- [ ] Check the commit message before committing, under `common/content-validation.md`, *Closing Keywords in Text Posted to GitHub*: no closing keyword before an issue reference, negated or not, or across a line break. Refer to an issue as *for #N*
- [ ] Push, and wait for the push's CI run when the repository has CI. Read it with the host's CLI when one is available and authenticated (for example `gh run watch`); otherwise ask the developer for the result
- [ ] A red run is fixed before the next group starts, never worked around or left to a later group. A fix the plan did not foresee is added to the plan as a step before it is made, and recorded
- [ ] A red run caused by the CI infrastructure rather than the change, such as a runner, network or registry failure, may be rerun once its cause is recorded per *Recording Runs* in `build-and-test.md`. Any other red run is fixed, never rerun until it passes
- [ ] The gate's own runs follow *Recording Runs* in `build-and-test.md`: a failed gate run is recorded with its cause, setup steps' exit codes are checked, and their output is never discarded

## Step 13: Continue or Complete Generation
- [ ] If more steps remain, return to Step 10
- [ ] If every commit group is pushed and its CI run is green: when `pr-checkpoint` is enabled, run its Code PR step (`pr-checkpoint.md` §5A); then present the completion message
- [ ] Present the completion message only when every check is green: on the code PR when `pr-checkpoint` is enabled, otherwise on the unit's last push. Without CI, report each group's gate results instead

## Step 14: Present Completion Message
- Present completion message in this structure:
     1. **Completion Announcement** (mandatory): Always start with this:

```markdown
# 💻 Code Generation Complete - [unit-name]
```

     2. **AI Summary** (optional): Provide structured bullet-point summary
        - **Brownfield**: Distinguish modified vs created files (e.g., "• Modified: `src/services/user-service.ts`", "• Created: `src/services/auth-service.ts`")
        - **Greenfield**: List created files with paths (e.g., "• Created: `src/services/user-service.ts`")
        - List tests, documentation, deployment artifacts with paths
        - Keep factual, no workflow instructions
     3. **Gate and Checks** (mandatory): every commit group with its commit and its CI run's result, then the code PR's link, every check's result and its `closingIssuesReferences` (`common/content-validation.md`, *Closing Keywords in Text Posted to GitHub*) (without `pr-checkpoint`, the last push's run; without CI, each group's gate results). Every failed run is listed with its cause (*Recording Runs*). This message is presented only when every check is green
     4. **Changes to Earlier Units' Tests** (mandatory): every change made to an earlier unit's assertion, as a before/after diff with its class and the design item or decision behind it, or "None" (see *Changes to an Earlier Unit's Tests*)
     5. **Formatted Workflow Message** (mandatory): Always end with this exact format:

```markdown
> **📋 <u>**REVIEW REQUIRED:**</u>**  
> Please examine the generated code at:
> - **Application Code**: `[actual-workspace-path]`
> - **Documentation**: `{INITIATIVE_ROOT}/construction/[unit-name]/code/`



> **🚀 <u>**WHAT'S NEXT?**</u>**
>
> **You may:**
>
> 🔧 **Request Changes** - Ask for modifications to the generated code based on your review  
> ✅ **Continue to Next Stage** - Approve code generation and proceed to **[next-stage-name]**

---
```

**`[next-stage-name]`**: "the next unit, `{unit-name}`", or "Build and Test" only when no unit remains, resolved from the stage list in `{{build-state-file}}` (see the spine's *Resolving `[next-stage-name]`*). Where more than one unit could be next, name each.

## Step 15: Wait for Explicit Approval
- Do not proceed until the user explicitly approves the generated code
- Approval must be clear and unambiguous
- If user requests changes, update the code and repeat the approval process

## Step 16: Record Approval and Update Progress
- Log approval in audit.md with timestamp
- Record the user's approval response with timestamp
- Mark Code Generation stage as complete for this unit in {{build-state-file}}

---

## Critical Rules

### Code Location Rules
- **Application code**: Workspace root only (NEVER {{build-docs-folder}}/)
- **Documentation**: {INITIATIVE_ROOT}/ only (markdown summaries)
- **Read workspace root** from {{build-state-file}} before generating code

**Structure patterns by project type**:
- **Brownfield**: Use existing structure (e.g., `src/main/java/`, `lib/`, `pkg/`)
- **Greenfield single unit**: `src/`, `tests/`, `config/` in workspace root
- **Greenfield multi-unit (microservices)**: `{unit-name}/src/`, `{unit-name}/tests/`
- **Greenfield multi-unit (monolith)**: `src/{unit-name}/`, `tests/{unit-name}/`

### Brownfield File Modification Rules
- Check if file exists before generating
- If exists: Modify in-place (never create copies like `ClassName_modified.java`)
- If doesn't exist: Create new file
- Verify no duplicate files after generation (Step 12)

### Planning Phase Rules
- Create explicit, numbered steps for all generation activities
- Include story traceability in the plan
- Document unit context and dependencies
- Get explicit user approval before generation

### Generation Phase Rules
- **NO HARDCODED LOGIC**: Only execute what's written in the unit plan
- **FOLLOW PLAN EXACTLY**: Do not deviate from the step sequence. A fix for a red run, or an approved change the plan did not foresee, is added to the plan as a step before it is made, so the plan stays the single source of truth
- **UPDATE CHECKBOXES**: Mark [x] immediately after completing each step
- **STORY TRACEABILITY**: Mark unit stories [x] when functionality is implemented
- **RESPECT DEPENDENCIES**: Only implement when unit dependencies are satisfied
- **L1 COVERAGE IS BLOCKING**: Any applicable L1 row marked `Missing` or `Unverified` blocks stage completion

### Changes to an Earlier Unit's Tests

Applies when this unit changes code, tests, test helpers or scripts that an earlier
unit wrote. A changed assertion is exactly where a security property is lost without
anyone noticing. Every change to an earlier unit's assertion is in exactly one class:

| Class | What qualifies | Handling |
|---|---|---|
| 1. Required by the approved design, with items added | The approved design adds items to what the assertion expects, and nothing is removed or reworded. Example: an item the design adds to an exact-set check | Proceed, and record it |
| 2. Strictly stronger | The assertion checks more, and every existing check is unchanged. Example: a negative check scanning more sources or more values | Proceed, and record it |
| 3. Anything else | A value removed, relaxed or replaced, **even when the design requires it**. A change to a test helper that an earlier unit's assertions depend on, unless it is shown to behave as before | **Stop for the user** before making it |

A design reason alone does not make a change class 1. If the approved design replaces
an expected value, the change is class 3.

**Refusal sweep.** When this unit adds a new reason a record, request or value is
refused, list every earlier unit's refusal test that asserts only an error type or a
rejection, with no constraint name, code or message, and give the cause it is refused
for after the change. Each must still have exactly one cause. A test refused for two
reasons would keep passing if the check it names were removed, so it no longer proves
that check. Change it so it has one cause again. That change is class 3. Sweep in
Part 1 for the refusals the plan foresees, and again before a commit group's gate if
Part 2 adds one the plan did not.

**Record.** The plan lists every foreseen change with its class. The completion
message lists every change made, as a before/after diff with its class and the design
item or decision behind it, or states that no earlier unit's test changed.

### Automation Friendly Code Rules
When generating UI code (web, mobile, desktop), ensure elements are automation-friendly:
- Add `data-testid` attributes to interactive elements (buttons, inputs, links, forms)
- Use consistent naming: `{component}-{element-role}` (e.g., `login-form-submit-button`, `user-list-search-input`)
- Avoid dynamic or auto-generated IDs that change between renders
- Keep `data-testid` values stable across code changes (only change when element purpose changes)

## Completion Criteria
- Complete unit code generation plan created and approved
- All steps in unit code generation plan marked [x]
- All unit stories implemented according to plan
- All code and tests generated, and every commit group's gate passed, with its CI run green. Build and Test runs everything again, across units
- Every check green on the code PR (`pr-checkpoint` enabled) or on the unit's last push
- Deployment artifacts generated
- All applicable L1 coverage rows implemented with mapped tests
- Complete unit ready for build and verification
