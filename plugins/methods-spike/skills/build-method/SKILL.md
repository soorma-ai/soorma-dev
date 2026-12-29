---
name: build-method
description: The build method, which takes a change through inception and construction in a code repository. Use only when the user or the session's opening message names the build method, the name that the methods index gives for it, or this skill. Never infer it from a request to build, fix, design or plan something.
license: FSL-1.1-ALv2
---
<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->
<!-- The rules this skill loads derive in part from awslabs/aidlc-workflows (MIT-0): see the plugin's README, Third-party material. -->

# The build method

This session runs the build method. This page is its head: it says what to load and when. The
rules themselves are in the files it links to, and a rule you haven't read in this session
doesn't apply itself.

**Where the rules are**: in the assembled copy, whose folder the methods index names. The methods index that
this session received at its start names it, on its `- copy:` line. `COPY` below stands for that
folder. Paths inside the rule files, such as `common/process-overview.md`, are relative to
`COPY/build-method/rules/`. Never use the rules in this skill's own folder, or any found elsewhere.

**What this method is called, and where its files go**: the index says that too, because an organization
can set all three. Its `- build method name:` line gives the name, `- build method folder:` the folder
for the method's documents, and `- build method state file:` the state file in it. The rules in the copy
use the same ones.

**If the index names no copy**, or this session received no index, tell the user what the index says
about it and stop. Do the same if a file named below isn't in the copy.

## Load at workflow start

Do this now, before you answer, look at the workspace, or write a file. Read every file below **in
full**, with the Read tool, in this session itself and not through a subagent. If a read returns
only part of a file, read the rest.

1. `COPY/build-method/rules/workflow.md`: the workflow, its stages, and when each runs
2. `COPY/build-method/rules/common/process-overview.md`: the workflow overview
3. `COPY/build-method/rules/common/session-continuity.md`: resuming a session
4. `COPY/build-method/rules/common/content-validation.md`: checks before writing or posting
5. `COPY/build-method/rules/common/question-format-guide.md`: how questions are asked
6. `COPY/build-method/rules/common/artifact-durability.md`: what is committed and what isn't
7. `COPY/build-method/rules/common/welcome-message.md`: shown once, when a new workflow starts
8. The extensions' opt-in files, and only these. Load an extension's full rules when the user opts in:
   - `COPY/build-method/rules/extensions/pr-checkpoint/pr-checkpoint.opt-in.md`
   - `COPY/build-method/rules/extensions/qa-test-cases/qa-test-cases.opt-in.md`
   - `COPY/build-method/rules/extensions/security/baseline/security-baseline.opt-in.md`
   - `COPY/build-method/rules/extensions/tickets/tickets.opt-in.md`
<!-- soorma:begin id=head-invariants-opt-in kind=architecture -->
   - `COPY/build-method/rules/extensions/soorma-platform-invariants/soorma-platform-invariants.opt-in.md`
<!-- soorma:end id=head-invariants-opt-in -->

Then start your first message with one line: `Index: ` followed by the index id from the methods
index this session received at its start. If you received no index, write `Index: none`. Never
guess an id.

Then copy the provenance record into `audit.md`, word for word, as soon as that file exists. It came with
the index: the lines from `Methods provenance` to `rebuild:`. If the index says that the record isn't due
in the audit log, copy it only if this session hasn't yet.

Then follow `COPY/build-method/rules/workflow.md` from its first stage, Workspace Detection.

## Load when a stage starts

Read a stage's file in full when the stage starts, not from memory of an earlier session.
`COPY/build-method/rules/workflow.md` says when each stage runs or is skipped.

| Stage | File |
|---|---|
| Workspace Detection | `COPY/build-method/rules/inception/workspace-detection.md` |
| Workspace Detection, Step 0.4: the hand-off contract | `COPY/contract/contract.md` |
| PRD Intake | `COPY/build-method/rules/inception/prd-intake.md` |
| A question a PRD or a consumed contract leaves open | `COPY/build-method/rules/inception/prd-gap-classification.md` |
| Reverse Engineering | `COPY/build-method/rules/inception/reverse-engineering.md` |
| Requirements Analysis | `COPY/build-method/rules/inception/requirements-analysis.md` |
| User Stories | `COPY/build-method/rules/inception/user-stories.md` |
| Workflow Planning | `COPY/build-method/rules/inception/workflow-planning.md` |
| Application Design | `COPY/build-method/rules/inception/application-design.md` |
| Units Generation | `COPY/build-method/rules/inception/units-generation.md` |
| Functional Design | `COPY/build-method/rules/construction/functional-design.md` |
| NFR Requirements | `COPY/build-method/rules/construction/nfr-requirements.md` |
| NFR Design | `COPY/build-method/rules/construction/nfr-design.md` |
| Infrastructure Design | `COPY/build-method/rules/construction/infrastructure-design.md` |
| Code Generation | `COPY/build-method/rules/construction/code-generation.md` |
| Build and Test | `COPY/build-method/rules/construction/build-and-test.md` |
| Operations | `COPY/build-method/rules/operations/operations.md` |

Read these when their case comes up:

| Case | File |
|---|---|
| Before the first commit message, any other text for a code host, or the first use of a capability: a repository on GitHub | `COPY/adapters/github.md` |
| The same, for any other repository. Also manual mode, for a capability that isn't verified | `COPY/adapters/manual.md` |
| Choosing how deep a stage goes | `COPY/build-method/rules/common/depth-levels.md` |
| A diagram in a file | `COPY/build-method/rules/common/ascii-diagram-standards.md` |
| Deciding whether to ask | `COPY/build-method/rules/common/overconfidence-prevention.md` |
| An error, or a missing or damaged artifact | `COPY/build-method/rules/common/error-handling.md` |
| The user changes the workflow midway | `COPY/build-method/rules/common/workflow-changes.md` |
| A term you're unsure of | `COPY/build-method/rules/common/terminology.md` |

## Always in force

These are the rules whose loss costs the most, repeated here because this page outlives
compaction. The rule files state them in full, and win if the two differ.

- **Wait at every approval gate.** Go on only after the user approves.
- **Log to `audit.md`**: every user input in full, every approval, every answer, with a timestamp
  from `date -u +"%Y-%m-%dT%H:%M:%SZ"`. Append at the end. Never rewrite the file.
- **Ask in a question file**, never in the chat, in the question format.
- **Track progress** in the state file that the index names and in the plan's checkboxes, in the same
  turn as the work.
- **Enabled extensions block.** Load their full rules again at Construction Phase Initialization
  and at the start of each unit.
- **Never invent the answer to a specification gap.** Classify it and raise it.
- **No closing keyword before an issue reference** in text posted to a code host, even negated.

## After compaction or a resume

The session received a new index and a new record. Use the copy that this index names, and copy the
record into `audit.md` if it is due.

Read the files under *Load at workflow start* again, then the file of the stage in progress and of
each enabled extension. If the work uses a PRD, a slice brief or another repository's contract, read
`COPY/contract/contract.md` again too. Read each repository's adapter again before the next commit
message, other text for a code host, or use of a capability. Then resume as
`COPY/build-method/rules/common/session-continuity.md` says.
