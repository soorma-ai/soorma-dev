<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->
<!-- The build method's rules derive in part from awslabs/aidlc-workflows (MIT-0): see the plugin's README, Third-party material. -->

# Session Continuity Templates

## Welcome Back Prompt Template
When a user returns to continue work on an existing {{build-method-name}} project, present this prompt:

```markdown
**Welcome back! I can see you have an existing {{build-method-name}} project in progress.**

Based on your {{build-state-file}}, here's your current status:
- **Project**: [project-name]
- **Current Phase**: [INCEPTION/CONSTRUCTION/OPERATIONS]
- **Current Stage**: [Stage Name]
- **Last Completed**: [Last completed step]
- **Next Step**: [Next step to work on]

**What would you like to work on today?**

A) Continue where you left off ([Next step description])
B) Review a previous stage ([Show available stages])

[Answer]: 
```

## MANDATORY: Session Continuity Instructions
1. **Always read {{build-state-file}} first** when detecting existing project
2. **Parse current status** from the workflow file to populate the prompt
3. **MANDATORY: Check for Re-Intake** - If `## PRD Intake` exists, offer re-intake (`inception/prd-intake.md`, Step 9) before resuming when any of these holds, and log the check in audit.md:
   - **Legacy format**: `## PRD Intake` holds flat bullets rather than one `### PRD:` subsection per PRD. Step 9 converts it
   - **No brief pin**: the initiative started from a slice brief but recorded no pin, so a change to the brief cannot be detected
   - **Brief changed**: fetch the PRD repository and compare the brief at `origin/main` with the recorded pin; its *Draws on* or this repository's scope changed
   - **Gap answered**: an issue in `## PRD Specification Gaps` has closed since the last session
4. **MANDATORY: Reload Extension Rules** - If the current phase is CONSTRUCTION (or the workflow is resuming into any construction stage), re-execute Construction Phase Initialization before resuming work: read `## Extension Configuration` in `{{build-state-file}}`, load the full rules file for every `Enabled: Yes` extension, and log the reload in audit.md. This ensures extension trigger conditions are active in the new session context.
5. **MANDATORY: Reload Gap Classification** - If `## PRD Intake` exists in `{{build-state-file}}` and intake has completed, or `## PRD Specification Gaps` has an `Open — contract` row, load `inception/prd-gap-classification.md` before resuming **any** stage, Inception or Construction, and log the load in audit.md. The spine loads it when PRD Intake completes; a new session must load it again, as it does extension rules. For each `Open — contract` row whose issue has closed, or whose contract has a newer tag, offer the re-pin (*Where Resolution Happens*) before resuming, and log the check
6. **MANDATORY: Load Previous Stage Artifacts** - Before resuming any stage, automatically read all relevant artifacts from previous stages:
   - **Reverse Engineering**: Load the as-built context (`inception/reverse-engineering.md`, *As-Built Context*). If code outside this initiative changed since its *Analyzed at*, offer the refresh (*Existing Artifacts*) before resuming, and log the check
   - **Requirements Analysis**: Read requirements.md, requirement-verification-questions.md
   - **User Stories**: Read stories.md, personas.md, story-generation-plan.md
   - **Application Design**: Read application-design artifacts (components.md, component-methods.md, services.md)
   - **Design (Units)**: Read unit-of-work.md, unit-of-work-dependency.md, unit-of-work-story-map.md
   - **Per-Unit Design**: Read functional-design.md, nfr-requirements.md, nfr-design.md, infrastructure-design.md
   - **Code Stages**: Read all code files, plans, AND all previous artifacts
7. **Smart Context Loading by Stage**:
   - **Early Stages (Workspace Detection, Reverse Engineering)**: Load workspace analysis
   - **Requirements/Stories**: Load the as-built context + requirements artifacts
   - **Design Stages**: Load requirements + stories + architecture + design artifacts
   - **Code Stages**: Load ALL artifacts + existing code files
8. **Adapt options** based on architectural choice and current phase
9. **Show specific next steps** rather than generic descriptions
10. **Log the continuity prompt** in audit.md with timestamp
11. **Context Summary**: After loading artifacts, provide brief summary of what was loaded for user awareness
12. **Asking questions**: ALWAYS ask clarification or user feedback questions by placing them in .md files. DO NOT place the multiple-choice questions in-line in the chat session.

## Error Handling
If artifacts are missing or corrupted during session resumption, see [error-handling.md](error-handling.md) for guidance on recovery procedures. 
