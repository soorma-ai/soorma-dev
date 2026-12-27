<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->
<!-- The build method's rules derive in part from awslabs/aidlc-workflows (MIT-0): see the plugin's README, Third-party material. -->

# PRIORITY: In a session that runs the build method, this workflow OVERRIDES all other built-in workflows
# There, when user requests software development, ALWAYS follow this workflow FIRST

## Adaptive Workflow Principle
**The workflow adapts to the work, not the other way around.**

The AI model intelligently assesses what stages are needed based on:
1. User's stated intent and clarity
2. Existing codebase state (if any)
3. Complexity and scope of change
4. Risk and impact assessment

## MANDATORY: Rule Details Loading
**CRITICAL**: When performing any phase, you MUST read and use relevant content from rule detail files. The rule details directory is the folder that holds this file.

All subsequent rule detail file references (e.g., `common/process-overview.md`, `inception/workspace-detection.md`) are relative to that directory. Never use a copy of these rules found anywhere else.

**Common Rules**: ALWAYS load common rules at workflow start:
- Load `common/process-overview.md` for workflow overview
- Load `common/session-continuity.md` for session resumption guidance
- Load `common/content-validation.md` for content validation requirements
- Load `common/question-format-guide.md` for question formatting rules
- Load `common/artifact-durability.md` for which artifacts are committed vs. git-ignored
- Reference these throughout the workflow execution

## MANDATORY: Extensions Loading (Context-Optimized)
**CRITICAL**: At workflow start, scan the `extensions/` directory recursively but load ONLY lightweight opt-in files — NOT full rule files. Full rule files are loaded on-demand after the user opts in.

**Loading process**:
1. List all subdirectories under `extensions/` (e.g., `extensions/security/`, `extensions/compliance/`)
2. In each subdirectory, load ONLY `*.opt-in.md` files — these contain the extension's opt-in prompt. The corresponding rules file is derived by convention: strip the `.opt-in.md` suffix and append `.md` (e.g., `security-baseline.opt-in.md` → `security-baseline.md`)
3. Do NOT load full rule files (e.g., `security-baseline.md`) at this stage

**Deferred Rule Loading**:
- During Requirements Analysis, opt-in prompts from the loaded `*.opt-in.md` files are presented to the user
- When the user opts IN for an extension, load the corresponding rules file (derived by naming convention) at that point
- When the user opts OUT, the full rules file is never loaded — saving context
- Extensions without a matching `*.opt-in.md` file are always enforced — load their rule files immediately at workflow start

**Enforcement** (applies only to loaded/enabled extensions):
- Extension rules are hard constraints, not optional guidance
- At each stage, the model intelligently evaluates which extension rules are applicable based on the stage's purpose, the artifacts being produced, and the context of the work — enforce only those rules that are relevant
- Rules that are not applicable to the current stage should be marked as N/A in the compliance summary (this is not a blocking finding)
- Non-compliance with any applicable enabled extension rule is a **blocking finding** — do NOT present stage completion until resolved
- When presenting stage completion, include a summary of extension rule compliance (compliant/non-compliant/N/A per rule, with brief rationale for N/A determinations). An extension may define finer outcomes, and then its own apply: the security baseline reports per clause and adds *N/A for the milestone, carried* for hosted-only clauses in a `local-only` milestone

**Conditional Enforcement**: Extensions may be conditionally enabled/disabled. See `inception/requirements-analysis.md` for the opt-in mechanism. Before enforcing any extension at ANY stage, check its `Enabled` status in `{INITIATIVE_ROOT}/{{build-state-file}}` under `## Extension Configuration`. Skip disabled extensions and log the skip in audit.md. Default to enforced if no configuration exists. 

## MANDATORY: Content Validation
**CRITICAL**: Before creating ANY file, you MUST validate content according to `common/content-validation.md` rules:
- Validate Mermaid diagram syntax
- Validate ASCII art diagrams (see `common/ascii-diagram-standards.md`)
- Escape special characters properly
- Provide text alternatives for complex visual content
- Test content parsing compatibility
- Check text posted to GitHub (PR descriptions, comments, commit messages) for closing keywords (see *Closing Keywords in Text Posted to GitHub*)

## MANDATORY: Question File Format
**CRITICAL**: When asking questions at any phase, you MUST follow question format guidelines.

**See `common/question-format-guide.md` for complete question formatting rules including**:
- Multiple choice format (A, B, C, D, E options)
- [Answer]: tag usage
- Answer validation and ambiguity resolution
<!-- soorma:begin id=workflow-question-status kind=convention -->
- **Question status** — `Awaiting Answer` blocks a gate; `Deferred` with a reason and a target does not. Same semantics as `soorma-prd`
<!-- soorma:end id=workflow-question-status -->
- **MANDATORY**: every answer is logged in `audit.md` keyed by question ID. Question files are git-ignored, so this is the only durable record of the decision
- **MANDATORY**: every `Deferred` question is registered in `{{build-state-file}}` until discharged

## MANDATORY: Custom Welcome Message
**CRITICAL**: When starting ANY software development request, you MUST display the welcome message.

**How to Display Welcome Message**:
1. Load the welcome message from `common/welcome-message.md` (in the resolved rule details directory)
2. Display the complete message to the user
3. This should only be done ONCE at the start of a new workflow
4. Do NOT load this file in subsequent interactions to save context space

# Adaptive Software Development Workflow

---

# INCEPTION PHASE

**Purpose**: Planning, requirements gathering, and architectural decisions

**Focus**: Determine WHAT to build and WHY

**Stages in INCEPTION PHASE**:
- Workspace Detection (ALWAYS)
- PRD Intake (CONDITIONAL - only when a slice brief or PRD exists)
- Reverse Engineering (CONDITIONAL - Brownfield only)
- Requirements Analysis (ALWAYS - Adaptive depth)
- User Stories (CONDITIONAL)
- Workflow Planning (ALWAYS)
- Application Design (CONDITIONAL)
- Units Generation (CONDITIONAL)

---

## Workspace Detection (ALWAYS EXECUTE)

1. **MANDATORY**: Log initial user request in audit.md with complete raw input
2. Load all steps from `inception/workspace-detection.md`
3. Execute workspace detection:
   - Check for existing {{build-state-file}} (resume if found)
   - Scan workspace for existing code
   - Determine if brownfield or greenfield
   - Check for existing reverse engineering artifacts in this initiative, and whether they are current
4. Determine next phase: Reverse Engineering (if brownfield, unless this initiative's own artifacts are current) OR Requirements Analysis (greenfield; this initiative's own artifacts are current; or not needed because the scope is read in full, recorded)
5. **MANDATORY**: Log findings in audit.md
6. Present completion message to user (see workspace-detection.md for message formats)
7. Automatically proceed to next phase

## PRD Intake (CONDITIONAL - Only When a Slice Brief or PRD Exists)

**Execute IF**: Workspace Detection found a slice brief or a PRD in any workspace root.

**Skip IF**: Neither found. This is the common case and is not an error.

An approved PRD carries decisions that are expensive or impossible to re-derive
correctly from code. Without this stage, Inception re-derives them from the user's
request and may re-derive them **differently**.

A build usually starts from a **slice brief**: a non-normative entry point naming the
milestone, the PRDs the slice draws on at their tags, and what each repository
builds, owns, consumes, and proves. A slice spanning several repositories runs as
one initiative per repository, each started from the same brief. **{{build-method-name}} never
edits a brief.**

**Execution**:
1. **MANDATORY**: Log any user input during this stage in audit.md
2. Load all steps from `inception/prd-intake.md`. The form of PRDs and briefs is in the
   hand-off contract, `contract/contract.md` in the copy, which Workspace Detection read
3. Resolve the entry point - a slice brief, or a single PRD. Pin the brief to its
   commit on the PRD repository's `main`. Its status can mean a warning or a halt: ask
   before proceeding
4. With a brief: scope intake to the brief's section for the target repository, and
   record the milestone. The rest of the brief is context, not scope
5. **BLOCKING**, for **each** PRD the brief lists: verify approval state. A PRD whose
   status is not `Approved` is NOT an input - halt and ask the user how to proceed
6. **BLOCKING**, for each PRD: resolve the approved version to a tag or merge commit,
   each PRD at its own tag. Never build against `HEAD` - a file on a branch may be
   mid-revision even when its header still says `Approved`
7. Run the cross-PRD checks (upstream consistency, newer tags). They report and ask;
   they do not halt
8. Load the PR review discussion - reasoning for late changes frequently lives only
   there and nowhere in the artifact
9. Determine each PRD's kind; confirm with the user if it is inferred rather than
   declared
<!-- soorma:begin id=workflow-l1-id-example kind=history -->
10. Register each PRD's domain sections as L1 domain sources (see L1 Domain Coverage
    Gate) - an approved PRD is the most authoritative L1 source available. Qualify
    every PRD-scoped ID by the PRD's key (`PF FR-016`)
<!-- soorma:end id=workflow-l1-id-example -->
11. Build the stage coverage map. If brownfield, the retrofit divergence assessment (Step 6) runs after Reverse Engineering, which presents it
12. Classify build-time questions at intake - the brief's questions to watch and any
    others found - via `inception/prd-gap-classification.md`, before Requirements
    Analysis
13. **Wait for Explicit Approval**: DO NOT PROCEED until user confirms
14. **MANDATORY**: Log user's response in audit.md with complete raw input
<!-- soorma:begin id=workflow-gap-finding kind=history -->
15. **Load `inception/prd-gap-classification.md`** and keep it active for every later
    stage, Inception and Construction. A gap found after intake and before Units
    Generation is a `GAP-INT` gap, in the intake gap file, with **Stage** recording where
    it was found (F35). Log the load in audit.md
<!-- soorma:end id=workflow-gap-finding -->

**Downstream effect**: stages marked `Satisfied` in the coverage map are NOT re-run.
Their content is carried forward and cited. Stages marked `Partial` are seeded with
the PRDs' content and fill only genuine gaps.

**Re-intake**: when a gap is resolved by a new tag, or the brief is re-cited, the
initiative re-runs intake against the new tags (Step 9 of `inception/prd-intake.md`),
which also converts an initiative recorded against a single PRD to the multi-PRD
format.

## Reverse Engineering (CONDITIONAL - Brownfield Only)

**Execute IF**:
- Existing codebase detected, and this initiative holds no current reverse engineering artifacts

**Skip IF**:
- Greenfield project
- This initiative's own artifacts are current: no code outside `{{build-docs-folder}}/` changed since the commit they describe. If code changed, refresh them from the diff. Never rerun the stage from scratch
- Workspace Detection recorded it as not needed: scope read in full

**Mode** (`inception/reverse-engineering.md`, Step 0), proposed by the stage and confirmed at its approval:
- **Full**: analyze the codebase
- **Baseline and delta**: start from earlier initiatives' committed artifacts in this repository, each pinned at the commit it describes; reverse engineer only the diff since; record where each artifact came from in `baseline.md`
- **Not needed: scope read in full**: decided at Workspace Detection, not here. The change is confined to files read in full; their list, the base commit and the reason are recorded in `{{build-state-file}}`, and the initiative's next existing approval point confirms it. No stop is added, and the listed files are the as-built context

**Execution**:
1. **MANDATORY**: Log start of reverse engineering in audit.md
2. Load all steps from `inception/reverse-engineering.md`
3. Execute reverse engineering in the chosen mode (Full analyzes the codebase as follows; Baseline and delta reuses earlier initiatives' artifacts and analyzes only the diff, see `inception/reverse-engineering.md` Step 0):
   - Analyze all packages and components
   - Generate a business overview of the whole system covering the business transactions
   - Generate architecture documentation
   - Generate code structure documentation
   - Generate API documentation
   - Generate component inventory
   - Generate Interaction Diagrams depicting how business transactions are implemented across components
   - Generate technology stack documentation
   - Generate dependencies documentation

4. **Wait for Explicit Approval**: Present detailed completion message, including the mode (see reverse-engineering.md for message format) - DO NOT PROCEED until user confirms
5. **MANDATORY**: Log user's response in audit.md with complete raw input

## Requirements Analysis (ALWAYS EXECUTE - Adaptive Depth)

**Always executes** but depth varies based on request clarity and complexity:
- **Minimal**: Simple, clear request - just document intent analysis
- **Standard**: Normal complexity - gather functional and non-functional requirements
- **Comprehensive**: Complex, high-risk - detailed requirements with traceability

**Execution**:
1. **MANDATORY**: Log any user input during this phase in audit.md
2. Load all steps from `inception/requirements-analysis.md`
3. Execute requirements analysis:
   - Load the as-built context (if brownfield; see `inception/reverse-engineering.md`, *As-Built Context*)
   - Analyze user request (intent analysis)
   - Determine requirements depth needed
   - Assess current requirements
   - Ask clarifying questions (if needed)
   - Generate requirements document
4. Execute at appropriate depth (minimal/standard/comprehensive)
5. **Wait for Explicit Approval**: Follow approval format from requirements-analysis.md detailed steps - DO NOT PROCEED until user confirms
6. **MANDATORY**: Log user's response in audit.md with complete raw input

## User Stories (CONDITIONAL)

**INTELLIGENT ASSESSMENT**: Use multi-factor analysis to determine if user stories add value:

**ALWAYS Execute IF** (High Priority Indicators):
- New user-facing features or functionality
- Changes affecting user workflows or interactions
- Multiple user types or personas involved
- Complex business requirements with acceptance criteria needs
- Cross-functional team collaboration required
- Customer-facing API or service changes
- New product capabilities or enhancements

**LIKELY Execute IF** (Medium Priority - Assess Complexity):
- Modifications to existing user-facing features
- Backend changes that indirectly affect user experience
- Integration work that impacts user workflows
- Performance improvements with user-visible benefits
- Security enhancements affecting user interactions
- Data model changes affecting user data or reports

**COMPLEXITY-BASED ASSESSMENT**: For medium priority cases, execute user stories if:
- Request involves multiple components or services
- Changes span multiple user touchpoints
- Business logic is complex or has multiple scenarios
- Requirements have ambiguity that stories could clarify
- Implementation affects multiple user journeys
- Change has significant business impact or risk

**SKIP ONLY IF** (Low Priority - Simple Cases):
- Pure internal refactoring with zero user impact
- Simple bug fixes with clear, isolated scope
- Infrastructure changes with no user-facing effects
- Technical debt cleanup with no functional changes
- Developer tooling or build process improvements
- Documentation-only updates

**ASSESSMENT CRITERIA**: When in doubt, favor inclusion of user stories for:
- Requests with business stakeholder involvement
- Changes requiring user acceptance testing
- Features with multiple implementation approaches
- Work that benefits from shared team understanding
- Projects where requirements clarity is valuable

**ASSESSMENT PROCESS**: 
1. Analyze request complexity and scope
2. Identify user impact (direct or indirect)
3. Evaluate business context and stakeholder needs
4. Consider team collaboration benefits
5. Default to inclusion for borderline cases

**Note**: If Requirements Analysis executed, Stories can reference and build upon those requirements.

**User Stories has two parts within one stage**:
1. **Part 1 - Planning**: Create story plan with questions, collect answers, analyze for ambiguities, get approval
2. **Part 2 - Generation**: Execute approved plan to generate stories and personas

**Execution**:
1. **MANDATORY**: Log any user input during this phase in audit.md
2. Load all steps from `inception/user-stories.md`
3. **MANDATORY**: Perform intelligent assessment (Step 1 in user-stories.md) to validate user stories are needed
4. Load the as-built context (if brownfield; see `inception/reverse-engineering.md`, *As-Built Context*)
5. If Requirements exist, reference them when creating stories
6. Execute at appropriate depth (minimal/standard/comprehensive)
7. **PART 1 - Planning**: Create story plan with questions, wait for user answers, analyze for ambiguities, get approval
8. **PART 2 - Generation**: Execute approved plan to generate stories and personas
9. **Wait for Explicit Approval**: Follow approval format from user-stories.md detailed steps - DO NOT PROCEED until user confirms
10. **MANDATORY**: Log user's response in audit.md with complete raw input

## Workflow Planning (ALWAYS EXECUTE)

1. **MANDATORY**: Log any user input during this phase in audit.md
2. Load all steps from `inception/workflow-planning.md`
3. **MANDATORY**: Load content validation rules from `common/content-validation.md`
4. Load all prior context:
   - As-built context (if brownfield)
   - Intent analysis
   - Requirements (if executed)
   - User stories (if executed)
5. Execute workflow planning:
   - Determine which phases to execute
   - Determine depth level for each phase
   - Create multi-package change sequence (if brownfield)
   - Generate workflow visualization (VALIDATE Mermaid syntax before writing)
6. **MANDATORY**: Validate all content before file creation per content-validation.md rules
7. **Wait for Explicit Approval**: Present recommendations using language from workflow-planning.md Step 9, emphasizing user control to override recommendations - DO NOT PROCEED until user confirms
8. **MANDATORY**: Log user's response in audit.md with complete raw input

## Application Design (CONDITIONAL)

**Execute IF**:
- New components or services needed
- Component methods and business rules need definition
- Service layer design required
- Component dependencies need clarification

**Skip IF**:
- Changes within existing component boundaries
- No new components or methods
- Pure implementation changes

**Execution**:
1. **MANDATORY**: Log any user input during this phase in audit.md
2. Load all steps from `inception/application-design.md`
3. Load the as-built context (if brownfield; see `inception/reverse-engineering.md`, *As-Built Context*)
4. Execute at appropriate depth (minimal/standard/comprehensive)
5. **Wait for Explicit Approval**: Present detailed completion message (see application-design.md for message format) - DO NOT PROCEED until user confirms
6. **MANDATORY**: Log user's response in audit.md with complete raw input

## Units Generation (CONDITIONAL)

**Execute IF**:
- System needs decomposition into multiple units of work
- Multiple services or modules required
- Complex system requiring structured breakdown

**Skip IF**:
- Single simple unit
- No decomposition needed
- Straightforward single-component implementation

<!-- soorma:begin id=workflow-unit-shapes kind=architecture -->
**Platform and PRD-backed work**: the unit shape follows **what this repository builds**, as the slice brief's assignment for it states: a **plane face** (one face of one capability, carrying exactly one NFR profile; a capability spanning both faces becomes two units), a **contract** (cross-surface parts other repositories consume; no face), a **harness** (a client-side surface; no face; a client-side NFR profile), or **ordinary**. A PRD's kind does not decide it: a `plane` PRD is built as faces in one repository and as a harness in another. See Step 2.5 of `inception/units-generation.md`. A unit spanning both faces inherits two contradictory NFR profiles (F45).
<!-- soorma:end id=workflow-unit-shapes -->

**Execution**:
1. **MANDATORY**: Log any user input during this phase in audit.md
2. Load all steps from `inception/units-generation.md`
3. Load the as-built context (if brownfield; see `inception/reverse-engineering.md`, *As-Built Context*)
4. Execute at appropriate depth (minimal/standard/comprehensive)
5. **Wait for Explicit Approval**: Present detailed completion message (see units-generation.md for message format) - DO NOT PROCEED until user confirms
6. **MANDATORY**: Log user's response in audit.md with complete raw input

---

# 🟢 CONSTRUCTION PHASE

**Purpose**: Detailed design, NFR implementation, and code generation

**Focus**: Determine HOW to build it

**Stages in CONSTRUCTION PHASE**:
- Construction Phase Initialization (ALWAYS - once at phase start)
- Per-Unit Loop (executes for each unit):
  - Unit Initialization (ALWAYS, per-unit) — reload extension rules for current session context
  - PRD Gap Classification (CONDITIONAL, fires on demand whenever a PRD-backed or contract-backed question arises)
  - Functional Design (CONDITIONAL, per-unit)
  - NFR Requirements (CONDITIONAL, per-unit)
  - NFR Design (CONDITIONAL, per-unit)
  - Infrastructure Design (CONDITIONAL, per-unit)
  - Code Generation (ALWAYS, per-unit)
- Build and Test (ALWAYS - after all units complete)

**Note**: Each unit is completed fully (design + code) before moving to the next unit.

---

## Construction Phase Initialization (ALWAYS EXECUTE)

**Purpose**: Load full rule files for all enabled extensions before any per-unit work begins. This mirrors the inception-phase extension loading pattern — rules are loaded once at phase start so each extension's own trigger conditions control exactly when and how they fire within the construction phase.

**Execute once, before the first unit begins.**

1. Read `{INITIATIVE_ROOT}/{{build-state-file}}` and find all extensions under `## Extension Configuration` where `Enabled` = `Yes`
2. For each enabled extension, load its full rules file (same naming convention used at opt-in time: strip `.opt-in.md`, append `.md`)
3. **MANDATORY**: Log in audit.md: "Construction Phase Initialization: loaded extension rules for [{list of enabled extensions}]"
4. From this point forward, treat all loaded extension rules as active constraints — at each construction stage, evaluate whether the extension's trigger conditions are satisfied and execute accordingly, exactly as with inception-phase extensions
5. If no extensions are enabled, log "Construction Phase Initialization: no extensions enabled" and proceed immediately
6. **If `## PRD Intake` exists in `{INITIATIVE_ROOT}/{{build-state-file}}`**: load `inception/prd-gap-classification.md`, if PRD Intake's step 15 has not already loaded it in this session, and treat it as active for every construction stage. A build-time question the PRD underdetermines must be classified before it is resolved - deciding a specification gap silently overwrites a decision the product team owns. Log the load in audit.md. Whether or not `## PRD Intake` exists, load it when a question arises that a contract this repository consumes leaves open (a contract-backed question), or when `## PRD Specification Gaps` has an `Open — contract` row

**Resuming a session already in Construction phase**: If session resumption (via `common/session-continuity.md`) places the workflow inside an in-progress construction stage, perform this initialization step before resuming that stage — extension rules must be in context before any construction work continues.

**Note**: Unit Initialization (first step of every per-unit loop iteration) also reloads extension rules. This is intentional — construction spans multiple sessions and each new session has a fresh context window. Construction Phase Initialization handles the single-session case; Unit Initialization is the per-session safety net that makes extension enforcement reliable regardless of session boundaries.

---

## Per-Unit Loop (Executes for Each Unit)

**For each unit of work, execute the following stages in sequence:**

<!-- soorma:begin id=workflow-next-stage-finding kind=history -->
**Resolving `[next-stage-name]`**: every construction completion message names the
stage that actually runs next. Resolve it from the stage list in `{{build-state-file}}` and
the ordering rules of every enabled extension (`qa-test-cases.md` §2.6,
`pr-checkpoint.md` §1). After a unit's last design stage, the next stage is QA
enrichment if `qa-test-cases` is enabled, otherwise the Construction Design PR gate if
`pr-checkpoint` is enabled, otherwise Code Generation. After Code Generation, it is
"the next unit, `{unit-name}`", or "Build and Test" only when no unit remains. Where
more than one unit could be next, name each. The code PR (`pr-checkpoint.md` §5A) runs
inside Code Generation, before its completion message, and is never the next stage (F41)
<!-- soorma:end id=workflow-next-stage-finding -->

### L1 Domain Coverage Gate (MANDATORY, per-unit)

**Purpose**: Ensure any available L1 domain data model requirements are explicitly carried into construction success criteria before design or code generation proceeds.

**Execute at the start of every unit, after Unit Initialization and before Functional Design/Code Generation work:**

1. Load L1 domain model source artifacts from this initiative (for example: the as-built context's data model docs, requirements data model sections, or vertical-slice L1 artifacts when present)
   - **If `## PRD Intake` exists in `{{build-state-file}}`**: the PRD sections registered there are L1 sources, and are the **most authoritative** available - they outrank re-derived content. Load each PRD at its own recorded `Built against` tag
2. Identify all L1 entities, relationships, cardinality/uniqueness constraints, and lifecycle/status constraints applicable to this unit
3. Require explicit traceability in unit construction artifacts (functional design and code generation plan) from each applicable L1 requirement to:
   - implementation target (module/query/migration/component)
   - verification target (unit/integration/build-and-test assertion)
4. **Blocking rule**: Do not present stage completion for Functional Design, Code Generation, or Build and Test if any applicable L1 requirement is missing explicit coverage or marked unresolved
5. **If a `Missing` row originates from an approved PRD**: it is a specification gap, not an implementation choice. Do NOT invent the answer to clear the block - classify and route it via `inception/prd-gap-classification.md`
6. Log the L1 coverage assessment result in audit.md (covered / non-applicable / missing)

### Unit Initialization (ALWAYS, per-unit)

**Purpose**: Ensure extension rules are loaded in the current session context before any stage for this unit begins. Construction commonly spans multiple sessions; each new session has a fresh context window, so rules loaded in a previous session are not available. This step guarantees extensions are active regardless of whether this is a fresh session, a resumed session, or the second (or later) unit in a single session.

**Execute at the start of every unit, without exception:**

1. Read `{INITIATIVE_ROOT}/{{build-state-file}}` — find all extensions under `## Extension Configuration` where `Enabled` = `Yes`
2. For each enabled extension, load its full rules file (strip `.opt-in.md`, append `.md` — same convention as opt-in time)
3. **MANDATORY**: Log in audit.md: "Unit Initialization: loaded extension rules for [{list}] (unit: {unit-name})"
4. If no extensions are enabled, log "Unit Initialization: no extensions enabled (unit: {unit-name})" and proceed immediately
5. From this point, treat all loaded extension rules as active — their own trigger conditions determine when they fire within this unit

### Functional Design (CONDITIONAL, per-unit)

**Execute IF**:
- New data models or schemas
- Complex business logic
- Business rules need detailed design

**Skip IF**:
- Simple logic changes
- No new business logic

**Execution**:
1. **MANDATORY**: Log any user input during this stage in audit.md
2. Load all steps from `construction/functional-design.md`
3. Execute functional design for this unit
4. **MANDATORY**: Present standardized 2-option completion message as defined in functional-design.md - DO NOT use emergent 3-option behavior
5. **Wait for Explicit Approval**: User must choose between "Request Changes" or "Continue to Next Stage" - DO NOT PROCEED until user confirms
6. **MANDATORY**: Log user's response in audit.md with complete raw input

### NFR Requirements (CONDITIONAL, per-unit)

**Execute IF**:
- Performance requirements exist
- Security considerations needed
- Scalability concerns present
- Tech stack selection required

**Skip IF**:
- No NFR requirements
- Tech stack already determined

**Execution**:
1. **MANDATORY**: Log any user input during this stage in audit.md
2. Load all steps from `construction/nfr-requirements.md`
3. Execute NFR assessment for this unit
4. **MANDATORY**: Present standardized 2-option completion message as defined in nfr-requirements.md - DO NOT use emergent behavior
5. **Wait for Explicit Approval**: User must choose between "Request Changes" or "Continue to Next Stage" - DO NOT PROCEED until user confirms
6. **MANDATORY**: Log user's response in audit.md with complete raw input

### NFR Design (CONDITIONAL, per-unit)

**Execute IF**:
- NFR Requirements was executed
- NFR patterns need to be incorporated

**Skip IF**:
- No NFR requirements
- NFR Requirements Assessment was skipped

**Execution**:
1. **MANDATORY**: Log any user input during this stage in audit.md
2. Load all steps from `construction/nfr-design.md`
3. Execute NFR design for this unit
4. **MANDATORY**: Present standardized 2-option completion message as defined in nfr-design.md - DO NOT use emergent behavior
5. **Wait for Explicit Approval**: User must choose between "Request Changes" or "Continue to Next Stage" - DO NOT PROCEED until user confirms
6. **MANDATORY**: Log user's response in audit.md with complete raw input

### Infrastructure Design (CONDITIONAL, per-unit)

**Execute IF**:
- Infrastructure services need mapping
- Deployment architecture required
- Cloud resources need specification

**Skip IF**:
- No infrastructure changes
- Infrastructure already defined

**Execution**:
1. **MANDATORY**: Log any user input during this stage in audit.md
2. Load all steps from `construction/infrastructure-design.md`
3. Execute infrastructure design for this unit
4. **MANDATORY**: Present standardized 2-option completion message as defined in infrastructure-design.md - DO NOT use emergent behavior
5. **Wait for Explicit Approval**: User must choose between "Request Changes" or "Continue to Next Stage" - DO NOT PROCEED until user confirms
6. **MANDATORY**: Log user's response in audit.md with complete raw input

### Code Generation (ALWAYS EXECUTE, per-unit)

**Always executes for each unit**

**Code Generation has two parts within one stage**:
1. **Part 1 - Planning**: Create detailed code generation plan with explicit steps
2. **Part 2 - Generation**: Execute approved plan to generate code, tests, and artifacts

**Execution**:
1. **MANDATORY**: Log any user input during this stage in audit.md
2. Load all steps from `construction/code-generation.md`
3. **PART 1 - Planning**: Create code generation plan with checkboxes, get user approval
4. **PART 2 - Generation**: Execute approved plan to generate code for this unit
5. **MANDATORY**: Present standardized 2-option completion message as defined in code-generation.md - DO NOT use emergent behavior
6. **Wait for Explicit Approval**: User must choose between "Request Changes" or "Continue to Next Stage" - DO NOT PROCEED until user confirms
7. **MANDATORY**: Log user's response in audit.md with complete raw input

---

## Build and Test (ALWAYS EXECUTE)

1. **MANDATORY**: Log any user input during this phase in audit.md
2. Load all steps from `construction/build-and-test.md`
3. Generate comprehensive build and test instructions:
   - Build instructions for all units
   - Unit test execution instructions
   - Integration test instructions (test interactions between units)
   - Performance test instructions (if applicable)
   - Additional test instructions as needed (contract tests, security tests, e2e tests)
4. Create instruction files in build-and-test/ subdirectory: build-instructions.md, unit-test-instructions.md, integration-test-instructions.md, performance-test-instructions.md, build-and-test-summary.md
5. Report open obligations: every gap that is neither resolved nor reclassified, with a separate count for each status, and, if the entry point is a slice brief, which of this repository's *Proves* items pass. {{build-method-name}} never edits the brief; the report is what lets a human move it to `Done`
6. **Wait for Explicit Approval**: Ask: "**Build and test instructions complete. Ready to proceed to Operations stage?**" - DO NOT PROCEED until user confirms
7. **MANDATORY**: Log user's response in audit.md with complete raw input

---

# 🟡 OPERATIONS PHASE

**Purpose**: Placeholder for future deployment and monitoring workflows

**Focus**: How to DEPLOY and RUN it (future expansion)

**Stages in OPERATIONS PHASE**:
- Operations (PLACEHOLDER)

---

## Operations (PLACEHOLDER)

**Status**: This stage is currently a placeholder for future expansion.

The Operations stage will eventually include:
- Deployment planning and execution
- Monitoring and observability setup
- Incident response procedures
- Maintenance and support workflows
- Production readiness checklists

**Current State**: All build and test activities are handled in the CONSTRUCTION phase.

## Key Principles

- **Adaptive Execution**: Only execute stages that add value
- **Transparent Planning**: Always show execution plan before starting
- **User Control**: User can request stage inclusion/exclusion
- **Progress Tracking**: Update {{build-state-file}} with executed and skipped stages
- **Complete Audit Trail**: Log ALL user inputs and AI responses in audit.md with timestamps
  - **CRITICAL**: Capture user's COMPLETE RAW INPUT exactly as provided
  - **CRITICAL**: Never summarize or paraphrase user input in audit log
  - **CRITICAL**: Log every interaction, not just approvals
- **PRD as Authoritative Input**: An approved PRD states the target and is never re-derived. It is keyed on its approved *version* (a tag or merge commit) and its declared *kind*, not on the file at HEAD. A build may draw on several PRDs, each at its own tag. A PRD contains no technology selection by design - that boundary is what separates a build-time question {{build-method-name}} must answer itself from a specification gap it must raise. See `inception/prd-intake.md`
- **A Slice Brief Is the Entry Point, Not a Specification**: A brief names the milestone, the PRDs a slice draws on at their tags, and what each repository builds. It decides delivery scope only; where it conflicts with a PRD, the PRD wins. A session builds only what the brief assigns to its repository, and {{build-method-name}} never edits the brief. See `inception/prd-intake.md`
- **Build-Time Discoveries Have a Return Path**: A question the PRDs underdetermine is classified as *technology* (decide it, record it, continue) or *specification* (raise it against the PRD's repository citing the PRD and tag, and block). Resolving a specification gap silently overwrites a decision the product team owns. The answer comes back as a new tag, and re-intake picks it up. A question a consumed contract leaves open is neither: it is *contract-backed*, raised against the contract's owning repository citing the contract tag, file and section. The owner classifies it under its own rules, the answer comes back as a contract tag, and the build re-pins at it. This applies with or without a PRD: when a contract-backed question arises at any stage, Inception included, load `inception/prd-gap-classification.md` if it is not loaded, and log the load in audit.md. See `inception/prd-gap-classification.md`
- **Closing Keywords**: GitHub closes an issue when a PR description, or a commit message that reaches the default branch, puts a closing keyword (`close`, `fix`, `resolve` and their forms) before its reference, even negated, even across a line break. Check every PR description, comment and commit message before posting it, write *for #N*, and before any PR gate or stop show that `closingIssuesReferences` is empty. See `common/content-validation.md`, *Closing Keywords in Text Posted to GitHub*, which applies whether or not the `pr-checkpoint` extension is enabled
- **Artifact Durability**: Every artifact is Team, Internal, or Session. Session artifacts (`working/`, question files, `enrichment-delta.md`) are git-ignored — they are scaffolding consumed into durable artifacts, and committing them adds PR review surface carrying no decision. Answers survive in `audit.md`. See `common/artifact-durability.md`
- **Quality Focus**: Complex changes get full treatment, simple changes stay efficient
- **L1 Semantic Integrity**: Construction success requires explicit coverage of applicable L1 domain model requirements (entities, relationships, constraints) in design, implementation, and verification artifacts
- **Content Validation**: Always validate content before file creation per content-validation.md rules
- **NO EMERGENT BEHAVIOR**: Construction phases MUST use standardized 2-option completion messages as defined in their respective rule files. DO NOT create 3-option menus or other emergent navigation patterns.

## MANDATORY: Plan-Level Checkbox Enforcement

### MANDATORY RULES FOR PLAN EXECUTION
1. **NEVER complete any work without updating plan checkboxes**
2. **IMMEDIATELY after completing ANY step described in a plan file, mark that step [x]**
3. **This must happen in the SAME interaction where the work is completed**
4. **NO EXCEPTIONS**: Every plan step completion MUST be tracked with checkbox updates

### Two-Level Checkbox Tracking System
- **Plan-Level**: Track detailed execution progress within each stage
- **Stage-Level**: Track overall workflow progress in {{build-state-file}}
- **Update immediately**: All progress updates in SAME interaction where work is completed

## Prompts Logging Requirements
- **MANDATORY**: Log EVERY user input (prompts, questions, responses) with timestamp in audit.md
- **MANDATORY**: Capture user's COMPLETE RAW INPUT exactly as provided (never summarize)
- **MANDATORY**: Log every approval prompt with timestamp before asking the user
- **MANDATORY**: Record every user response with timestamp after receiving it
- **CRITICAL**: ALWAYS append new entries to the **bottom** of audit.md — never insert entries in the middle or at the top. The audit log is a chronological record; newest entries MUST be last.
- **CRITICAL**: ALWAYS append changes to EDIT audit.md file, NEVER use tools and commands that completely overwrite its contents
- **CRITICAL**: Using file writing tools and commands that overwrite contents of the entire audit.md and cause duplication
- **CRITICAL**: Timestamps MUST reflect the actual current time — run `date -u +"%Y-%m-%dT%H:%M:%SZ"` in a terminal to obtain the real UTC timestamp before writing each audit entry. NEVER fabricate, guess, or hardcode timestamps.
- Include stage context for each entry

### Audit Log Format:
```markdown
## [Stage Name or Interaction Type]
**Timestamp**: [ISO timestamp obtained via `date -u +"%Y-%m-%dT%H:%M:%SZ"`]
**User Input**: "[Complete raw user input - never summarized]"
**AI Response**: "[AI's response or action taken]"
**Context**: [Stage, action, or decision made]

---
```

### Correct Tool Usage for audit.md

✅ CORRECT:

1. Run `date -u +"%Y-%m-%dT%H:%M:%SZ"` in terminal to get actual current timestamp
2. Append the new entry to the **bottom** of audit.md (after all existing entries)

❌ WRONG:

1. Read the audit.md file
2. Completely overwrite the audit.md with the contents of what you read, plus the new changes you want to add to it
3. Insert new entries in the middle of the file or at the top
4. Fabricate a timestamp (e.g., `2026-03-18T12:00:00Z`) without running the `date` command

## Directory Structure

```text
<TARGET_REPO_ROOT>/                 # ⚠️ APPLICATION CODE HERE (root of the repo being changed)
├── [project-specific structure]    # Varies by project (see code-generation.md)
│
├── {{build-docs-folder}}/                     # 📄 DOCUMENTATION ROOT (always inside TARGET_REPO_ROOT)
│   └── {functional_area}/          # Broad domain (e.g. migration, platform, auth)
│       └── {feature}/              # = {INITIATIVE_ROOT} — scoped to this initiative
│           ├── inception/          # 🔵 INCEPTION PHASE
│           │   ├── working/        # 🚫 GIT-IGNORED — transient session artifacts
│           │   ├── reverse-engineering/    # Brownfield only
│           │   ├── requirements/
│           │   ├── user-stories/
│           │   └── application-design/
│           ├── construction/       # 🟢 CONSTRUCTION PHASE
│           │   ├── working/        # 🚫 GIT-IGNORED — transient session artifacts
│           │   ├── {unit-name}/
│           │   │   ├── functional-design/
│           │   │   ├── nfr-requirements/
│           │   │   ├── nfr-design/
│           │   │   ├── infrastructure-design/
│           │   │   └── code/       # Markdown summaries only
│           │   └── build-and-test/
│           ├── operations/         # 🟡 OPERATIONS PHASE (placeholder)
│           ├── {{build-state-file}}
│           └── audit.md
│
└── {{build-docs-folder}}/.gitignore           # Excludes working/ + session artifacts (repo-wide)
```

**Naming convention**: `{{build-docs-folder}}/{functional_area}/{feature}/` — always relative to `{TARGET_REPO_ROOT}`
- `{functional_area}`: broad domain or migration area grouping related initiatives over time (e.g. `migration`, `platform`, `auth`, `frontend-redesign`). Not tied to a single service — cross-service and cross-project initiatives fit naturally.
- `{feature}`: specific capability being built (e.g. `messaging`, `user-identity`, `dashboard`)
- **Examples**: `{{build-docs-folder}}/migration/messaging/`, `{{build-docs-folder}}/platform/user-identity/`, `{{build-docs-folder}}/frontend-redesign/dashboard/`
- Multiple features for the same functional area live as siblings: `{{build-docs-folder}}/migration/messaging/`, `{{build-docs-folder}}/migration/identity/`


**CRITICAL RULE**:
- Application code: `{TARGET_REPO_ROOT}` (NEVER in {{build-docs-folder}}/)
- Documentation: `{INITIATIVE_ROOT}/` only (= `{TARGET_REPO_ROOT}/{{build-docs-folder}}/{functional_area}/{feature}/`)
- `{INITIATIVE_ROOT}` is resolved during Workspace Detection — see `inception/workspace-detection.md`
- Project structure: See code-generation.md for patterns by project type

<!-- soorma:begin id=workflow-tooling-repo kind=convention -->
**CRITICAL — Multi-Root Workspace Rule**:
- `{TARGET_REPO_ROOT}` is the root of the repo that **contains the application code being changed** — NOT necessarily the `soorma-aidlc` repo root
- When working in a multi-root workspace where `soorma-aidlc` is one folder alongside application repos (e.g., `ehr-backend`), **all {{build-method-name}} artifacts for the application work go into that application repo** (`ehr-backend/{{build-docs-folder}}/...`), NEVER into `soorma-aidlc/{{build-docs-folder}}/`
- The `soorma-aidlc` repo's `{{build-docs-folder}}/` is reserved **exclusively** for initiatives whose application code lives inside `soorma-aidlc` itself (i.e., improvements to the {{build-method-name}} tooling)
<!-- soorma:end id=workflow-tooling-repo -->
