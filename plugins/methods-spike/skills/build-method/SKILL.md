---
name: build-method
description: The build method, also called AI-DLC, which takes a change through inception and construction in a code repository. Use only when the user or the session's opening message names the build method, AI-DLC or this skill. Never infer it from a request to build, fix, design or plan something.
license: FSL-1.1-ALv2
---
<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->
<!-- The rules this skill loads derive in part from awslabs/aidlc-workflows (MIT-0): see the plugin's README, Third-party material. -->

# The build method

This session runs the build method. This page is its head: it says what to load and when. The
rules themselves are in the files it links to, and a rule you haven't read in this session
doesn't apply itself.

**Where the rules are**: `${CLAUDE_SKILL_DIR}/rules/`. Links here are relative to this skill's
folder. Paths inside the rule files, such as `common/process-overview.md`, are relative to
`rules/`. Never use a copy of these rules found anywhere else.

## Load at workflow start

Do this now, before you answer, look at the workspace, or write a file. Read every file below **in
full**, with the Read tool, in this session itself and not through a subagent. If a read returns
only part of a file, read the rest.

1. [rules/workflow.md](rules/workflow.md): the workflow, its stages, and when each runs
2. [rules/common/process-overview.md](rules/common/process-overview.md): the workflow overview
3. [rules/common/session-continuity.md](rules/common/session-continuity.md): resuming a session
4. [rules/common/content-validation.md](rules/common/content-validation.md): checks before writing or posting
5. [rules/common/question-format-guide.md](rules/common/question-format-guide.md): how questions are asked
6. [rules/common/artifact-durability.md](rules/common/artifact-durability.md): what is committed and what isn't
7. [rules/common/welcome-message.md](rules/common/welcome-message.md): shown once, when a new workflow starts
8. The extensions' opt-in files, and only these. Load an extension's full rules when the user opts in:
   - [rules/extensions/pr-checkpoint/pr-checkpoint.opt-in.md](rules/extensions/pr-checkpoint/pr-checkpoint.opt-in.md)
   - [rules/extensions/qa-test-cases/qa-test-cases.opt-in.md](rules/extensions/qa-test-cases/qa-test-cases.opt-in.md)
   - [rules/extensions/security/baseline/security-baseline.opt-in.md](rules/extensions/security/baseline/security-baseline.opt-in.md)
   - [rules/extensions/tickets/tickets.opt-in.md](rules/extensions/tickets/tickets.opt-in.md)
<!-- soorma:begin id=head-invariants-opt-in kind=architecture -->
   - [rules/extensions/soorma-platform-invariants/soorma-platform-invariants.opt-in.md](rules/extensions/soorma-platform-invariants/soorma-platform-invariants.opt-in.md)
<!-- soorma:end id=head-invariants-opt-in -->

Then start your first message with one line: `Index: ` followed by the index id from the methods
index this session received at its start. If you received no index, write `Index: none`. Never
guess an id.

Then follow `rules/workflow.md` from its first stage, Workspace Detection.

## Load when a stage starts

Read a stage's file in full when the stage starts, not from memory of an earlier session.
`rules/workflow.md` says when each stage runs or is skipped.

| Stage | File |
|---|---|
| Workspace Detection | [rules/inception/workspace-detection.md](rules/inception/workspace-detection.md) |
| PRD Intake | [rules/inception/prd-intake.md](rules/inception/prd-intake.md) |
| A question a PRD or a consumed contract leaves open | [rules/inception/prd-gap-classification.md](rules/inception/prd-gap-classification.md) |
| Reverse Engineering | [rules/inception/reverse-engineering.md](rules/inception/reverse-engineering.md) |
| Requirements Analysis | [rules/inception/requirements-analysis.md](rules/inception/requirements-analysis.md) |
| User Stories | [rules/inception/user-stories.md](rules/inception/user-stories.md) |
| Workflow Planning | [rules/inception/workflow-planning.md](rules/inception/workflow-planning.md) |
| Application Design | [rules/inception/application-design.md](rules/inception/application-design.md) |
| Units Generation | [rules/inception/units-generation.md](rules/inception/units-generation.md) |
| Functional Design | [rules/construction/functional-design.md](rules/construction/functional-design.md) |
| NFR Requirements | [rules/construction/nfr-requirements.md](rules/construction/nfr-requirements.md) |
| NFR Design | [rules/construction/nfr-design.md](rules/construction/nfr-design.md) |
| Infrastructure Design | [rules/construction/infrastructure-design.md](rules/construction/infrastructure-design.md) |
| Code Generation | [rules/construction/code-generation.md](rules/construction/code-generation.md) |
| Build and Test | [rules/construction/build-and-test.md](rules/construction/build-and-test.md) |
| Operations | [rules/operations/operations.md](rules/operations/operations.md) |

Read these when their case comes up:

| Case | File |
|---|---|
| Choosing how deep a stage goes | [rules/common/depth-levels.md](rules/common/depth-levels.md) |
| A diagram in a file | [rules/common/ascii-diagram-standards.md](rules/common/ascii-diagram-standards.md) |
| Deciding whether to ask | [rules/common/overconfidence-prevention.md](rules/common/overconfidence-prevention.md) |
| An error, or a missing or damaged artifact | [rules/common/error-handling.md](rules/common/error-handling.md) |
| The user changes the workflow midway | [rules/common/workflow-changes.md](rules/common/workflow-changes.md) |
| A term you're unsure of | [rules/common/terminology.md](rules/common/terminology.md) |

## Always in force

These are the rules whose loss costs the most, repeated here because this page outlives
compaction. The rule files state them in full, and win if the two differ.

- **Wait at every approval gate.** Go on only after the user approves.
- **Log to `audit.md`**: every user input in full, every approval, every answer, with a timestamp
  from `date -u +"%Y-%m-%dT%H:%M:%SZ"`. Append at the end. Never rewrite the file.
- **Ask in a question file**, never in the chat, in the question format.
- **Track progress** in `aidlc-state.md` and the plan's checkboxes, in the same turn as the work.
- **Enabled extensions block.** Load their full rules again at Construction Phase Initialization
  and at the start of each unit.
- **Never invent the answer to a specification gap.** Classify it and raise it.
- **No closing keyword before an issue reference** in text posted to a code host, even negated.

## After compaction or a resume

Read the files under *Load at workflow start* again, then the file of the stage in progress and of
each enabled extension. Then resume as `rules/common/session-continuity.md` says.
