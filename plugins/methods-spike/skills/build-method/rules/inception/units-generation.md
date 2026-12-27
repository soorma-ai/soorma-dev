<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->
<!-- The build method's rules derive in part from awslabs/aidlc-workflows (MIT-0): see the plugin's README, Third-party material. -->

# Units Generation - Detailed Steps

## Overview
This stage decomposes the system into manageable units of work through two integrated parts:
- **Part 1 - Planning**: Create decomposition plan with questions, collect answers, analyze for ambiguities, get approval
- **Part 2 - Generation**: Execute approved plan to generate unit artifacts

**DEFINITION**: A unit of work is a logical grouping of stories for development purposes. For microservices, each unit becomes an independently deployable service. For monoliths, the single unit represents the entire application with logical modules.

**Terminology**: Use "Service" for independently deployable components, "Module" for logical groupings within a service, "Unit of Work" for planning context.

## Prerequisites
- Context Assessment must be complete
- Requirements Assessment recommended (provides functional scope)
- Story Development recommended (stories map to units)
- Application Design phase REQUIRED (determines components, methods, and services)
- Execution plan must indicate Design phase should execute

---

# PART 1: PLANNING

## Step 1: Create Unit of Work Plan
- Generate plan with checkboxes [] for decomposing system into units of work
- Focus on breaking down the system into manageable development units
- Each step and sub-step should have a checkbox []

## Step 2: Include Mandatory Unit Artifacts in Plan
**ALWAYS** include these mandatory artifacts in the unit plan:
- [ ] Generate `{INITIATIVE_ROOT}/inception/application-design/unit-of-work.md` with unit definitions and responsibilities
- [ ] Generate `{INITIATIVE_ROOT}/inception/application-design/unit-of-work-dependency.md` with dependency matrix
- [ ] Generate `{INITIATIVE_ROOT}/inception/application-design/unit-of-work-story-map.md` mapping stories to units
- [ ] **Greenfield only**: Document code organization strategy in `unit-of-work.md` (see code-generation.md for structure patterns)
- [ ] Validate unit boundaries and dependencies
- [ ] Ensure all stories are assigned to units

## Step 2.4: Assign Intake Gaps to Units (CONDITIONAL — gaps raised at intake)

**Execute IF**: `## PRD Specification Gaps` in `{{build-state-file}}` has rows whose unit is
`(pre-unit)`.

Specification gaps found at PRD Intake or later in Inception (`GAP-INT-{nnn}`) were
raised before any unit existed. Once units are defined, assign each to the unit or units it blocks: update the
`Unit` field in `inception/prd-intake/specification-gaps.md` and the row in the
register. The entry stays in the intake file. List each unit's inherited gaps in
`unit-of-work.md`, so the unit's design stages start knowing what is blocked.

<!-- soorma:begin id=units-shape-platform-condition kind=architecture -->
## Step 2.5: Unit Shape — What This Repository Builds (CONDITIONAL — PRD-backed or platform work)

**Execute IF**: `## PRD Intake` exists in `{{build-state-file}}`, or the user confirms the
initiative is soorma.ai platform work.
<!-- soorma:end id=units-shape-platform-condition -->

**Skip IF**: neither. Units follow ordinary decomposition.

<!-- soorma:begin id=units-shape-by-repository kind=architecture -->
A unit's shape follows **what this repository builds**, not the kind of PRD it draws
on. A PRD's kind says what the PRD is. One `plane` PRD is built as plane faces by a
server, as a contract that other repositories pin, and as a client harness, often in
different repositories. The slice brief says which, per repository.
<!-- soorma:end id=units-shape-by-repository -->

### 2.5.1 Determine each unit's shape

Start from the *Unit shapes* row of the coverage map's *Slice Scope for This
Repository* ([prd-intake.md](prd-intake.md), 1.3). It is read from the brief's column
for this repository:

<!-- soorma:begin id=units-shape-table kind=architecture -->
| What the repository builds | Read from | Shape |
|---|---|---|
| Server-side operations of a plane's data or control face, from a PRD of kind `plane` | *Builds* | **Plane face** (2.5.2) |
| A contract other repositories consume: its cross-surface parts | *Owns* | **Contract** (2.5.3) |
| A client-side surface of a plane, such as PF §11 *Harness Surface*: it calls the faces and enforces nothing | *Builds* | **Harness** (2.5.4) |
| Anything else | — | **Ordinary**: decomposition as in Steps 1 to 3, with no shape-specific fields |

- **One assignment can imply several shapes.** `soorma-core`'s M1 column implies plane
  faces (*Builds*) and one contract (*Owns*: the wire contract)
<!-- soorma:end id=units-shape-table -->
- **Each unit has exactly one shape.** A unit that would combine shapes is split, or
  flagged to the user before its boundary is fixed
<!-- soorma:begin id=units-shape-kind kind=architecture -->
- **Kind is a precondition, not the decision.** A plane face exists only for a PRD of
  kind `plane`, but a `plane` PRD does not make every unit a plane face. Kind still
  keys the platform invariants extension
<!-- soorma:end id=units-shape-kind -->
- **With several PRDs**, a unit's shape follows what it builds, and the PRD holding
  its requirements supplies its sources: NFR profile, operations, compatibility
  policy. A unit that would build requirements from PRDs of different kinds is
  flagged to the user before its boundary is fixed
- **With no brief**, ask the user which shapes this repository builds. The PRD's kind
  is context, never the answer

Record each unit's **Shape** in `unit-of-work.md`, with the brief text it comes from.

<!-- soorma:begin id=units-plane-face kind=architecture -->
### 2.5.2 Plane face

**Applies to** units whose shape is plane face.

#### Why

Where a repository builds a plane's server-side operations, the natural unit is a
**plane face**, not a capability. The data
plane and control plane of one capability have different consumers, different
NFRs, and often different repositories. A unit that spans both faces inherits two
contradictory NFR profiles — a per-request latency budget and the highest
durability requirement in the initiative, say — and the per-unit NFR stages then
try to satisfy both in one design.

#### Rules

1. **One unit = one face of one capability = one NFR profile.** Each unit states
   which face it is (`data` or `control`) and cites the PRD section holding that
   face's NFR profile
2. **A capability spanning both faces becomes two units** with a dependency edge
   between them. Record the contract the two faces share in
   `unit-of-work-dependency.md`. Revocation is the canonical example: initiated on
   the control plane by a human, enforced on the data plane on every request — one
   capability, two units
3. **A single-face capability becomes one unit**, citing the PRD's single-face
   statement for why the other face does not exist. A single face is never assumed
   — it is either stated in the PRD or confirmed with the user
4. **Split further by edition and repository** when a face's operations are
   assigned to different editions (`core` / `commercial`) or land in different
   repositories. A unit must map to exactly one edition — this is what lets the
   invariants extension check packaging (I8) per unit
5. **Seed decomposition from the PRD, do not re-derive it.** The PRD's per-face
   operation tables are the starting inventory of each unit's responsibilities

#### Record per unit in `unit-of-work.md`

| Field | Example |
|---|---|
| Capability | Credential revocation |
| Shape | plane face |
| Face | `data` |
| NFR profile source | PF §9 NFR Profile @ `prd-platform-foundations-v1.3` |
| Edition | `core` |
| Target repository | `soorma-core` |
| Operations (from PRD) | Revocation read on every request |

#### Overriding

The user may combine faces into one unit. If they do, record the override and its
reason in `unit-of-work.md`, and warn that NFR Requirements for that unit must
produce **two separate profiles**, one per face, rather than a merged one. A merged
profile is wrong for both faces.
<!-- soorma:end id=units-plane-face -->

### 2.5.3 Contract

**A unit** is the cross-surface parts of a contract other repositories consume and pin:
shared schemas and conventions, the error model, versioning, and the published
artifact. It implements no operation. Each unit that implements a surface adds that
surface's operations to the contract, and depends on the contract unit.

<!-- soorma:begin id=units-contract-examples kind=architecture -->
**Face**: none.

**NFR profile**: none of its own. It is not on a request path. It is governed by the
PRD's compatibility policy (for example PF §7 *Compatibility Policy*) and, for
platform work, invariant I7. Cite those as its source.

**Precedent**: `soorma-core`'s M1 U1, the wire contract (its unit plan, Q1 B).

| Field | Example |
|---|---|
| Capability | The wire contract's cross-surface parts |
| Shape | contract |
| Face | none |
| NFR profile source | None of its own; governed by PF §7 *Compatibility Policy* and I7 |
| Consumers | `soorma-sdk`, which pins a published version (the brief's *Consumes*) |
| Edition | `core` |
| Target repository | `soorma-core` |
<!-- soorma:end id=units-contract-examples -->

<!-- soorma:begin id=units-harness kind=architecture -->
### 2.5.4 Harness

**A unit** is a slice of a client-side surface of a plane: operations an agent's code
calls, which in turn call the plane's faces. It enforces nothing. Every constraint is
discharged independently on the server (PF FR-023), so a tenant who never links the
harness reaches identical enforcement.

**Face**: none. It calls faces and is not one. Record which face each operation calls,
from the PRD's surface table.

**NFR profile**: the client side's. It runs on the calling agent's request path, so its
latency is part of every request's. It enforces nothing, so it carries no enforcement,
durability or server-availability property. Source: the PRD's surface section (PF
§11 *Harness Surface*) and its compatibility register (PF §14 *Harness Surface
Register*). Values the PRD leaves open are asked at NFR Requirements.

**Rules**:
1. **Seed from the PRD's surface table.** Its operations are the starting inventory
2. **Never give a harness unit a server-side property.** An enforcement check, a
   store's durability, or a face's availability belongs to the server's repository.
   If one seems necessary, raise it with that repository, as the brief's rules say.
   Never add it locally

| Field | Example |
|---|---|
| Capability | Credential acquisition and renewal |
| Shape | harness |
| Face | none; calls `data` |
| NFR profile source | PF §11 *Harness Surface*, PF §14 *Harness Surface Register* @ `prd-platform-foundations-v1.3` |
| Edition | `core` |
| Target repository | `soorma-sdk` |
| Operations (from PRD) | Acquire credential, renew credential |
<!-- soorma:end id=units-harness -->

## Step 3: Generate Context-Appropriate Questions
**DIRECTIVE**: Analyze the requirements, stories, and application design to generate ONLY questions relevant to THIS specific decomposition problem. Use the categories below as inspiration, NOT as a mandatory checklist. Skip entire categories if not applicable.

- EMBED questions using [Answer]: tag format
- Focus on ambiguities and missing information specific to this context
- Generate questions only where user input is needed for decision-making

**Example question categories** (adapt as needed):
- **Story Grouping** - Only if multiple stories exist and grouping strategy is unclear
- **Dependencies** - Only if multiple units likely and integration approach is ambiguous
- **Team Alignment** - Only if team structure or ownership is unclear
- **Technical Considerations** - Only if scalability/deployment requirements differ across units
- **Business Domain** - Only if domain boundaries or bounded contexts are unclear
- **Code Organization (Greenfield multi-unit only)** - Ask deployment model and directory structure preferences

## Step 4: Store UOW Plan
- Save as `{INITIATIVE_ROOT}/inception/working/unit-of-work-plan.md`
- Include all [Answer]: tags for user input
- Ensure plan covers all aspects of system decomposition

## Step 5: Request User Input
- Ask user to fill [Answer]: tags directly in the plan document
- Emphasize importance of decomposition decisions
- Provide clear instructions on completing the [Answer]: tags

## Step 6: Collect Answers
- Wait for user to provide answers to all questions using [Answer]: tags in the document
- Do not proceed until ALL [Answer]: tags are completed
- Review the document to ensure no [Answer]: tags are left blank

## Step 7: ANALYZE ANSWERS (MANDATORY)
Before proceeding, you MUST carefully review all user answers for:
- **Vague or ambiguous responses**: "mix of", "somewhere between", "not sure", "depends"
- **Undefined criteria or terms**: References to concepts without clear definitions
- **Contradictory answers**: Responses that conflict with each other
- **Missing generation details**: Answers that lack specific guidance
- **Answers that combine options**: Responses that merge different approaches without clear decision rules

## Step 8: MANDATORY Follow-up Questions
If the analysis in step 7 reveals ANY ambiguous answers, you MUST:
- Add specific follow-up questions to the plan document using [Answer]: tags
- DO NOT proceed to approval until all ambiguities are resolved
- Examples of required follow-ups:
  - "You mentioned 'mix of A and B' - what specific criteria should determine when to use A vs B?"
  - "You said 'somewhere between A and B' - can you define the exact middle ground approach?"
  - "You indicated 'not sure' - what additional information would help you decide?"
  - "You mentioned 'depends on complexity' - how do you define complexity levels?"

## Step 9: Request Approval
- Ask: "**Unit of work plan complete. Review the plan in {INITIATIVE_ROOT}/inception/working/unit-of-work-plan.md. Ready to proceed to generation?**"
- DO NOT PROCEED until user confirms

## Step 10: Log Approval
- Log prompt and response in audit.md with timestamp
- Use ISO 8601 timestamp format
- Include complete approval prompt text

## Step 11: Update Progress
- Mark Units Planning complete in {{build-state-file}}
- Update the "Current Status" section
- Prepare for transition to Units Generation

---

# PART 2: GENERATION

## Step 12: Load Unit of Work Plan
- [ ] Read the complete plan from `{INITIATIVE_ROOT}/inception/working/unit-of-work-plan.md`
- [ ] Identify the next uncompleted step (first [ ] checkbox)
- [ ] Load the context and requirements for that step

## Step 13: Execute Current Step
- [ ] Perform exactly what the current step describes
- [ ] Generate unit artifacts as specified in the plan
- [ ] Follow the approved decomposition approach from Planning
- [ ] Use the criteria and boundaries specified in the plan

## Step 14: Update Progress
- [ ] Mark the completed step as [x] in the unit of work plan
- [ ] Update `{INITIATIVE_ROOT}/{{build-state-file}}` current status
- [ ] Save all generated artifacts

## Step 15: Continue or Complete
- [ ] If more steps remain, return to Step 12
- [ ] If all steps complete, verify units are ready for design stages
- [ ] Mark Units Generation stage as complete

## Step 16: Present Completion Message

```markdown
# 🔧 Units Generation Complete

[AI-generated summary of units and decomposition created in bullet points]

> **📋 <u>**REVIEW REQUIRED:**</u>**  
> Please examine the units generation artifacts at: `{INITIATIVE_ROOT}/inception/application-design/`

> **🚀 <u>**WHAT'S NEXT?**</u>**
>
> **You may:**
>
> 🔧 **Request Changes** - Ask for modifications to the units generation if required
> ✅ **Approve & Continue** - Approve units and proceed to **CONSTRUCTION PHASE**
```

## Step 17: Wait for Explicit Approval
- Do not proceed until the user explicitly approves the units generation
- Approval must be clear and unambiguous
- If user requests changes, update the units and repeat the approval process

## Step 18: Record Approval Response
- Log the user's approval response with timestamp in `{INITIATIVE_ROOT}/audit.md`
- Include the exact user response text
- Mark the approval status clearly

## Step 19: Update Progress
- Mark Units Generation stage complete in `{INITIATIVE_ROOT}/{{build-state-file}}`
- Update the "Current Status" section
- Prepare for transition to CONSTRUCTION PHASE

---

## Critical Rules

### Planning Phase Rules
- Generate ONLY context-relevant questions
- Use [Answer]: tag format for all questions
- Analyze all answers for ambiguities before proceeding
- Resolve ALL ambiguities with follow-up questions
- Get explicit user approval before generation

### Generation Phase Rules
- **NO HARDCODED LOGIC**: Only execute what's written in the unit of work plan
- **FOLLOW PLAN EXACTLY**: Do not deviate from the step sequence
- **UPDATE CHECKBOXES**: Mark [x] immediately after completing each step
- **USE APPROVED APPROACH**: Follow the decomposition methodology from Planning
- **VERIFY COMPLETION**: Ensure all unit artifacts are complete before proceeding

## Completion Criteria
- All planning questions answered and ambiguities resolved
- User approval obtained for the plan
- All steps in unit of work plan marked [x]
- All unit artifacts generated according to plan:
  - `unit-of-work.md` with unit definitions
  - `unit-of-work-dependency.md` with dependency matrix
  - `unit-of-work-story-map.md` with story mappings
- Units verified and ready for per-unit design stages
