<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->
<!-- The build method's rules derive in part from awslabs/aidlc-workflows (MIT-0): see the plugin's README, Third-party material. -->

# NFR Requirements

## Prerequisites
- Functional Design must be complete for the unit
- Unit functional design artifacts must be available
- Execution plan must indicate NFR Requirements stage should execute

## Overview
Determine non-functional requirements for the unit and make tech stack choices.

## Steps to Execute

### Step 1: Analyze Functional Design
- Read functional design artifacts from `{INITIATIVE_ROOT}/construction/{unit-name}/functional-design/`
- Understand business logic complexity and requirements

### Step 1.5: Seed From the Unit's Shape (CONDITIONAL)

**Execute IF**: the unit records a shape (`inception/units-generation.md`, Step 2.5).

<!-- soorma:begin id=nfr-seed-plane-face kind=architecture -->
**Plane face**, citing a PRD NFR profile:

- Load that profile from the PRD that holds it, **at that PRD's `Built against` tag**
  under `## PRD Intake`
- Treat it as **Partial coverage**: its properties are settled and carried forward
  verbatim with the PRD section cited. Ask only about what it leaves open —
  typically numeric values, which a PRD deliberately defers to technical design
- **Never add a property that belongs to the other face.** A control-plane unit
  does not get a per-request latency target; a data-plane unit does not get
  read-your-writes consistency for human operators. If one seems necessary, the
  unit is probably mis-shaped — go back to Units Generation
<!-- soorma:end id=nfr-seed-plane-face -->

**Contract**: no performance profile of its own. Carry the cited compatibility policy
forward verbatim as its NFRs, and ask only about versioning and publication mechanics
the PRD leaves open.

<!-- soorma:begin id=nfr-seed-harness kind=architecture -->
**Harness**: seed from the cited surface section and compatibility register. Its latency
is a share of the calling request's. **Never add a server-side property** (enforcement,
durability, a face's availability): if one seems necessary, the work belongs to the
server's repository, and is raised there.
<!-- soorma:end id=nfr-seed-harness -->

**Every shape**:

- A property the PRD states that cannot be met as written is a specification gap —
  see `inception/prd-gap-classification.md`

### Step 2: Create NFR Requirements Plan
- Generate plan with checkboxes [] for NFR assessment
- Focus on scalability, performance, availability, security
- Each step should have a checkbox []

### Step 3: Generate Context-Appropriate Questions
**DIRECTIVE**: Thoroughly analyze the functional design to identify ALL areas where NFR clarification would improve system quality and architecture decisions. Be proactive in asking questions to ensure comprehensive NFR coverage.

**CRITICAL**: Default to asking questions when there is ANY ambiguity or missing detail that could affect system quality. It's better to ask too many questions than to make incorrect NFR assumptions.

- EMBED questions using [Answer]: tag format
- Focus on ANY ambiguities, missing information, or areas needing clarification
- Generate questions wherever user input would improve NFR and tech stack decisions
- **When in doubt, ask the question** - overconfidence leads to poor system quality

**Question categories to evaluate** (consider ALL categories):
- **Scalability Requirements** - Ask about expected load, growth patterns, scaling triggers, and capacity planning
- **Performance Requirements** - Ask about response times, throughput, latency, and performance benchmarks
- **Availability Requirements** - Ask about uptime expectations, disaster recovery, failover, and business continuity
- **Security Requirements** - Ask about data protection, compliance, authentication, authorization, and threat models
- **Tech Stack Selection** - Ask about technology preferences, constraints, existing systems, and integration requirements
- **Reliability Requirements** - Ask about error handling, fault tolerance, monitoring, and alerting needs
- **Maintainability Requirements** - Ask about code quality, documentation, testing, and operational requirements
- **Usability Requirements** - Ask about user experience, accessibility, and interface requirements

### Step 4: Store Plan
- Save as `{INITIATIVE_ROOT}/construction/working/{unit-name}-nfr-requirements-plan.md`
- Include all [Answer]: tags for user input

### Step 5: Collect and Analyze Answers
- Wait for user to complete all [Answer]: tags
- **MANDATORY**: Carefully review ALL responses for vague or ambiguous answers
- **CRITICAL**: Add follow-up questions for ANY unclear responses - do not proceed with ambiguity
- Look for responses like "depends", "maybe", "not sure", "mix of", "somewhere between", "standard", "typical"
- Create clarification questions file if ANY ambiguities are detected
- **Do not proceed until ALL ambiguities are resolved**

### Step 6: Generate NFR Requirements Artifacts
- Create `{INITIATIVE_ROOT}/construction/{unit-name}/nfr-requirements/nfr-requirements.md`
- Create `{INITIATIVE_ROOT}/construction/{unit-name}/nfr-requirements/tech-stack-decisions.md`

### Step 7: Present Completion Message
- Present completion message in this structure:
     1. **Completion Announcement** (mandatory): Always start with this:

```markdown
# 📊 NFR Requirements Complete - [unit-name]
```

     2. **AI Summary** (optional): Provide structured bullet-point summary of NFR requirements
        - Format: "NFR requirements assessment has identified [description]:"
        - List key scalability, performance, availability requirements (bullet points)
        - List security and compliance requirements identified
        - Mention tech stack decisions and rationale
        - DO NOT include workflow instructions ("please review", "let me know", "proceed to next phase", "before we proceed")
        - Keep factual and content-focused
     3. **Formatted Workflow Message** (mandatory): Always end with this exact format:

```markdown
> **📋 <u>**REVIEW REQUIRED:**</u>**  
> Please examine the NFR requirements at: `{INITIATIVE_ROOT}/construction/[unit-name]/nfr-requirements/`



> **🚀 <u>**WHAT'S NEXT?**</u>**
>
> **You may:**
>
> 🔧 **Request Changes** - Ask for modifications to the NFR requirements based on your review  
> ✅ **Continue to Next Stage** - Approve NFR requirements and proceed to **[next-stage-name]**

---
```

**`[next-stage-name]`**: resolve it as the spine's *Resolving `[next-stage-name]`* says: from the stage list in `{{build-state-file}}` and the enabled extensions' ordering rules. Never fixed text.

### Step 8: Wait for Explicit Approval
- Do not proceed until the user explicitly approves the NFR requirements
- Approval must be clear and unambiguous
- If user requests changes, update the requirements and repeat the approval process

### Step 9: Record Approval and Update Progress
- Log approval in audit.md with timestamp
- Record the user's approval response with timestamp
- Mark NFR Requirements stage complete in {{build-state-file}}
