<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->
<!-- The build method's rules derive in part from awslabs/aidlc-workflows (MIT-0): see the plugin's README, Third-party material. -->

# Artifact Durability

Every artifact {{build-method-name}} writes falls into one of three durability classes. The class
decides whether the artifact is committed to git, and therefore whether it appears
in a PR changeset.

This file is the **single source of truth** for that boundary. Staging sites
(`pr-checkpoint`, manual commits) do not restate it — they stage the whole
initiative root and let `.gitignore` do the filtering.

---

## The Three Classes

| Class | Committed | Who Reads It | Lifetime |
|-------|-----------|--------------|----------|
| **Team** | Yes | The whole team, in PR review | Outlives the initiative |
| **Internal** | Yes | The AI model, across sessions | Outlives the session |
| **Session** | **No** | The developer driving the current session | Dies when its output artifact exists |

A **Session** artifact is scaffolding: it carries questions, checkboxes, or a delta
whose entire value is consumed the moment the artifact it produces has been written.
Committing it adds review surface that carries no decision, and it goes stale
immediately — a reviewer reading a plan checkbox learns nothing the resulting
artifact does not already state.

---

## Session Artifacts (git-ignored)

| Path | Produced By | Consumed Into |
|------|-------------|---------------|
| `{INITIATIVE_ROOT}/working/` (all files) | every planning stage | the stage's own output artifact |
| `{INITIATIVE_ROOT}/{phase-name}-questions.md` | any stage asking questions | the stage's output artifact + `audit.md` |
| `.../requirements/requirement-verification-questions.md` | Requirements Analysis | `requirements.md` + `audit.md` |
| `.../test-cases/{unit-name}/enrichment-delta.md` | QA Test Cases (construction pass) | `test-specs-narrative.md` |
| `.../reverse-engineering/reverse-engineering-timestamp.md` | Reverse Engineering (Full mode) | marker only |

### Answers are not lost — two rules make that true

Git-ignoring a questions file drops the **file**, so the decisions in it must
already be somewhere durable. Logging the user's chat input is **not** enough:
users answer inside the file and usually tell the chat only "done".

1. **Answers** — [question-format-guide.md](question-format-guide.md) requires
   every answer to be logged in the committed `audit.md`, keyed by file and question
   ID, with the chosen option's meaning and any `Other` text verbatim
2. **Deferrals** — a `Deferred` question is an open obligation, not a decision. It is
   registered under `## Deferred Questions` in the committed `{{build-state-file}}`, and
   stays there until it is discharged

Both rules are what make ignoring the questions files safe. Neither is optional.

### Mid-stage handoff

A second developer picking up an initiative **mid-stage** will not have the
in-flight plan or answered questions. This is accepted: handoffs happen at PR
gates, which sit on stage boundaries where session artifacts are already consumed.

**Escape hatch**: to hand off mid-stage, force-add the specific file —
`git add -f {INITIATIVE_ROOT}/working/execution-plan.md`. Once tracked, a file
stays tracked until `git rm --cached` removes it.

---

## Team and Internal Artifacts (committed)

Everything not listed as Session above. Notably including:

- `{{build-state-file}}` — stage-level progress; the committed record of what ran
- `audit.md` — the full decision trail
- `requirements/requirements.md`, `user-stories/`, `application-design/`
- `{unit}/functional-design/` **including `l1-coverage-matrix.md`** — read across
  Functional Design, Code Generation, and Build and Test; durable traceability
- `{unit}/nfr-requirements/`, `{unit}/nfr-design/`, `{unit}/infrastructure-design/`
- `inception/reverse-engineering/` (except the timestamp marker), including `baseline.md`, the
  record of which earlier initiatives' artifacts were reused, at which commits, and the diff since
- `inception/test-cases/{unit-name}/test-specs-narrative.md` and `test-case-index.md`
- `inception/prd-intake/prd-coverage-map.md` — the slice brief and this repository's
  scope, which stages the PRDs satisfied, the approved tag of each PRD the initiative
  was built against, and how each build-time question was classified at intake
- `inception/prd-intake/specification-gaps.md` — specification gaps found in Inception,
  at intake or a later stage, before Units Generation assigned units. Durable for the
  same reason as the per-unit gap file below
- `inception/prd-intake/divergence-assessment.md` — target vs. as-built reconciliation
<!-- soorma:begin id=durability-invariant-matrix kind=architecture -->
- `construction/{unit}/functional-design/invariant-coverage-matrix.md` and
  `construction/build-and-test/invariant-conformance-test-instructions.md`
  *(soorma-platform-invariants extension)* — same lifecycle as the L1 matrix
<!-- soorma:end id=durability-invariant-matrix -->
- `construction/{unit}/prd-gaps/specification-gaps.md` — what the build discovered
  that planning missed. Durable by definition: it is the record of a gap in an
  approved specification
- `build-and-test/`
- `application-design/unit-of-work-dependency.md` — drives unit sequencing
- `inception/tickets/tickets.md` *(tickets extension, markdown target)* — the initiative
  and unit tickets. A tracker target writes no file; its references are recorded under
  `## Tickets` in `{{build-state-file}}`. Older initiatives keep
  `inception/jira-tickets/jira-tickets.md`, which is the same class

### Plan-level checkbox discipline still applies

Checkbox tracking inside a plan remains mandatory during the session. It is simply
no longer *proof in the diff*: `{{build-state-file}}` carries the committed stage-level
record of what executed, and the durable artifacts carry the result.

---

## MANDATORY: Classifying a New Artifact

When any stage or extension introduces a new artifact, you MUST classify it:

1. **Ask**: once the artifact this produces exists, does anyone ever read this
   again? If no → **Session**.
2. **If Session**: write it under `{INITIATIVE_ROOT}/working/`, or register its
   filename pattern in the Session table above **and** in the `.gitignore`
   template below. Prefer `working/` — it needs no new pattern.
3. **If Team or Internal**: write it under its stage directory and add it to the
   committed list above and to `docs/artifacts-overview.md`.

An unclassified artifact is a defect. An artifact that is Session but lands outside
`working/` without a registered pattern will silently enter the PR changeset.

---

## The `.gitignore` Template

Workspace Detection writes this to `{TARGET_REPO_ROOT}/{{build-docs-folder}}/.gitignore` when
it creates an initiative root. **Create only if absent** — never clobber an
existing file, since a team may have added entries of their own.

It is scoped inside `{{build-docs-folder}}/` so it can never collide with the project's own
ignore rules.

<!-- soorma:in-fence id=durability-gitignore-source kind=convention text="See soorma-aidlc" -->
```gitignore
# {{build-method-name}} session artifacts — scaffolding consumed into durable artifacts.
# See soorma-aidlc .aidlc-rule-details/common/artifact-durability.md
# Decisions recorded in these files survive in the committed audit.md.

# All planning scaffolding: execution plans, per-stage and per-unit design
# plans, PR checkpoint instructions.
working/

# Question files — answers are preserved verbatim in audit.md.
*-questions.md
requirement-verification-questions.md

# Per-pass change log, consumed into test-specs-narrative.md.
enrichment-delta.md

# Marker file only.
reverse-engineering-timestamp.md
```

### Migrating an existing initiative

`.gitignore` does not untrack files that are already tracked. For an initiative
that predates this rule, untrack them once:

```bash
git rm -r --cached {{build-docs-folder}}/**/working/ 2>/dev/null
git rm --cached {{build-docs-folder}}/**/*-questions.md 2>/dev/null
git rm --cached {{build-docs-folder}}/**/requirement-verification-questions.md 2>/dev/null
git rm --cached {{build-docs-folder}}/**/enrichment-delta.md 2>/dev/null
git rm --cached {{build-docs-folder}}/**/reverse-engineering-timestamp.md 2>/dev/null
```

The files stay on disk; only the tracking is removed.
