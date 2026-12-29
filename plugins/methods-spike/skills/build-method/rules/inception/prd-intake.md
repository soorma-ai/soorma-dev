<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->
<!-- The build method's rules derive in part from awslabs/aidlc-workflows (MIT-0): see the plugin's README, Third-party material. -->

# PRD Intake (CONDITIONAL — Inception)

**Assume the role** of an engineer receiving an approved specification from a
product team.

## Purpose

An approved PRD carries decisions that are expensive or impossible to re-derive
correctly from code. Without an intake path, Inception re-derives requirements
from the user's request and may re-derive them **differently** — silently
diverging from a specification the product team has already settled and signed off.

This stage treats each PRD as **authoritative input rather than subject matter**, and
records which Inception stages the PRDs satisfy so they are not redundantly re-run.

A build usually draws on **several** PRDs, each at its own approved tag, and starts
from a **slice brief** that names them. Intake loads every PRD the brief lists and
scopes itself to what the brief assigns to this repository.

## What a PRD Is and Is Not

A PRD states the **target**. It is identical whether the system is being built from
scratch or refactored from what exists.

A PRD deliberately contains **no technology selection**. Framework, language,
datastore, deployment topology, and library choices are {{build-method-name}}'s to make. This
boundary matters: it is what lets [prd-gap-classification.md](prd-gap-classification.md)
decide which build-time questions flow back to the PRD and which do not.

## What a Slice Brief Is and Is Not

A slice brief is the entry point for one milestone. It names the developer-visible
outcome and its *done when* checks, the PRDs the slice **draws on** at their tags, which
of their requirements land in this slice, and, per repository, what that repository
builds, owns, consumes, and proves.

A brief **specifies nothing**. It decides delivery scope only: *which* requirements
land first, never *what* they say. Where a brief appears to conflict with a PRD, the
PRD wins and the conflict is a defect in the brief.

**{{build-method-name}} never edits a brief.** Its status is moved by a human.
{{build-method-name}} reads it, reports it, and at Build and Test reports which of this
repository's *Proves* items pass so the human can move it.

One slice that lands in several repositories runs as **one initiative per
repository**, each started from the same brief.

## The Contract Defines Both (MANDATORY)

The hand-off contract, `contract/contract.md` in the copy, says where PRDs and briefs
are, which fields they have, what each field may hold, and how a line of a header is
read. This file doesn't repeat it. Workspace Detection reads it in full. If this session
hasn't, or was compacted since, read it now, before Step 1.

- **A required field that is missing**: halt, name the field, and ask
- **An optional field that is missing**: infer it as the contract says. Ask at once about
  a value that changes the work: a PRD's `Kind`, or a brief's `Status`. List every other
  inferred value, such as *none*, in the Step 7 message. The user confirms those by
  approving it

---

## Step 1: Detect the Entry Point (ALWAYS, during Workspace Detection)

PRDs and briefs normally live in a **different repository** from the application
code. In a multi-root workspace, scan every workspace root — not just
`{TARGET_REPO_ROOT}`.

### 1.1 Find it

1. **If the user referenced a slice brief or a PRD**, that reference wins over
   discovery
2. Otherwise search each workspace root for slice briefs and PRDs, in the places that
   the contract gives. A file is a brief only if its `Kind` says so
3. **If briefs are found and the user named none**: list those whose status is not
   `Done` and ask which applies, or whether this build starts from a single PRD
   instead. Never guess
4. **If no brief applies**: the entry point is a single PRD. If more than one PRD is
   found, list them and ask which applies. Never guess. A single PRD is handled as a
   slice of one PRD with no milestone — every step below still applies, minus the
   brief-specific parts
5. **If nothing is found**: skip this stage entirely. Record
   `PRD Intake: Not applicable — no PRD found` in `{{build-state-file}}` and proceed with
   normal Requirements Analysis. This is the common case and is not an error

### 1.2 Pin and read the brief

A brief is not tagged. Pin it to a commit so every later read sees the same scope,
and so a later change to it can be detected (Step 9).

1. Read the brief **as merged to the PRD repository's default branch**, never a
   working branch, which may be mid-revision:
   ```
   git -C {prd-repo} fetch origin
   git -C {prd-repo} log -1 --format=%H origin/main -- {brief-path}
   git -C {prd-repo} show {sha}:{brief-path}
   ```
2. Record the SHA. All reads of the brief in this initiative use it
3. Read `Status` from the header, and act on it:
   - `Draft`, or no such field: **warn and ask** (below). The scope has not been reviewed
   - `Done`: **halt and ask.** The slice has already been delivered
   - any other status that the contract gives a brief: proceed. A status that it doesn't
     give: halt and ask

A brief's status is **not** an approval gate — the PRDs carry approval. A Draft
brief is a warning about scope, not a block on specification:

```markdown
**⚠️ Slice brief is not Ready**

Brief: `{path}` @ `{sha}`
Status: `{status or "not declared"}`

The brief's scope has not been reviewed. Building from it now means its scope may
change under the build; a later change triggers re-intake.

**How would you like to proceed?**

A) Proceed with the brief as it stands
B) Wait — the brief's scope should be reviewed and moved to Ready first

[Answer]:
```

Log the answer in `audit.md` and record it beside the brief in `{{build-state-file}}`.

### 1.3 Scope to the target repository

1. Find the target repository's column in the brief's *Repositories and sessions*
   section. **If it has none**: halt and ask. The brief assigns this repository
   nothing, and a session builds only what its column assigns
2. From that column, record:
   - **Builds** — what this repository builds
   - **Requirements** — the PRD requirements it implements, by key-qualified ID (1.5)
   - **Owns** — contracts other repositories consume from this one
   - **Consumes** — contracts it consumes from others, each with its pin
   - **Proves** — the *done when* items this repository demonstrates
   - **Initiative docs** — if given, this sets `INITIATIVE_ROOT` (see
     [workspace-detection.md](workspace-detection.md), Step 0.2)
<!-- soorma:begin id=intake-unit-shapes kind=architecture -->
   - **Unit shapes** — the shapes this assignment implies
     ([units-generation.md](units-generation.md), 2.5.1): plane face from *Builds*
     naming a plane's face operations, contract from *Owns*, harness from *Builds*
     naming a client-side surface, ordinary otherwise. List each with the text it comes
     from. The brief names no shape, so this is a reading, not a quotation: **confirm
     it with the user**
<!-- soorma:end id=intake-unit-shapes -->
3. From the rest of the brief, record what bears on those requirements: their rows
   in the *In* and *Out* scope tables, the *decide at intake* items assigned to this
   repository, the *questions to watch*, the slice's rules, and the order in which
   sessions run
4. **Everything else in the brief is context, not scope**
5. **Consumed contracts**: if a contract this repository consumes has not yet been
   published at a version it can pin (the brief's order rule says the owner's
   session runs first), record that and ask the user before going past Requirements
   Analysis
6. **A conflict between the brief and a PRD** is a defect in the brief. The PRD
   wins. Report it to the user; do not edit the brief

### 1.4 Record the milestone

1. Read `Milestone` from the brief's header. Its value ends where the line's note begins
2. If the PRD repository has a build sequence, where the contract says, check the
   milestone against it. The milestone's entry is the one whose heading has that value,
   alone or before " — ". Its link to a slice brief points at this brief, and the PRD
   tags it names match the brief's *Draws on*. With no build sequence, record that
3. **On a mismatch**: report it and ask which governs. Record the answer. Do not
   resolve it silently
4. Record the milestone in `{{build-state-file}}` under `## Project Information`. With no
   brief, record `none (no slice brief)`

### 1.5 PRD keys and qualified IDs

PRDs number their requirements independently — two PRDs can each have an FR-001.
Every PRD therefore gets a **key**:

- from the `Key` column of the brief's *Draws on* table
- otherwise, and always when there is no brief, the PRD's initiative name

**Every PRD-scoped ID {{build-method-name}} writes is qualified by its key**: requirements
(`{key} FR-n`), sections (`{key} §n`), open questions (`{key} OQ-n`), and risks
(`{key} R-n`). This applies even with a single PRD, so a second can be added later
without making earlier artifacts ambiguous. IDs that are global across PRDs stay
unqualified. The contract names them.

---

## Step 2: Resolve Approval State and Version — Each PRD (BLOCKING)

**A PRD that has not been approved is not an input.** Building against a draft
mid-revision is the failure this step prevents, and it is easy to do accidentally
when the file exists on a branch.

Run 2.1–2.4 for **every** PRD the entry point lists. Then run 2.5 across them.

### 2.1 Read the approval state

Read the PRD header — **at the brief's tag** when the entry point is a brief
(`git show {tag}:{path-to-prd}`). Look for its `Status`.

- `Approved`: proceed to 2.2
- Any other value, or no such field: **HALT** — see 2.4. Do not infer approval from the
  file's existence

### 2.2 Resolve the approved version

The input is **the approved version**, not the file at `HEAD`. A file on a branch
may be mid-revision even when its header still says `Approved`.

**When the entry point is a brief**, the brief's *Draws on* table gives the tag. **If it
gives none for a PRD: HALT**, name the PRD, and ask. Never look for a tag yourself, and
never read the default branch in its place. Otherwise verify the tag:

1. The tag is in the form that the contract gives, with this PRD's initiative in it. A tag
   in any other form isn't an approved version's, even if it exists
2. The tag exists: `git tag -l {tag}`
3. The `Version` in the PRD **at that tag** matches the version in the tag name
4. The `Kind` at that tag matches the brief's Kind column (if the PRD declares
   none, Step 3 infers it)

Any mismatch means the brief is defective, and the PRD wins: **HALT**, report what
differs, and ask the user how to proceed. Do not correct the brief.

**When the entry point is a single PRD**, resolve the tag from its header:

1. Read `Version` from the header
2. Put the initiative and that version into the tag's pattern, which the contract gives,
   and look for the tag: `git tag -l "{tag}"`
3. **If the tag exists**: this is the version to build against. Read the PRD content
   **at that tag**, not at `HEAD` — `git show {tag}:{path-to-prd}`
4. **If no tag exists**: fall back to the merge commit of the review named in the note of
   the `Status` field (e.g. `via PR #4`). Ask the code host for it, with the capability
   *a change request's state and merge commit*. A brief has no such fallback
5. **If neither resolves**: HALT. Report that the PRD claims approval but the
   approved version cannot be identified, and ask the user to confirm which commit
   or tag to build against. Do not default to `HEAD`

Record each PRD's resolved tag and commit SHA. Every downstream stage cites the tag
of the PRD it is working from, and
[prd-gap-classification.md](prd-gap-classification.md) needs it to raise a gap
against the right PRD and version.

### 2.3 Load the review discussion

The reasoning behind late changes to a PRD frequently lives **only** in the pull
request review, not in the artifact. Every approved version of a PRD has its own
review PR, so a PRD at v1.3 has been reviewed four times.

<!-- soorma:begin id=intake-review-prs kind=convention -->
**Find the PRs from the tags, not from the header.** The `Status` field's
`via PR #n` names the PR that first approved the PRD, and an amendment leaves
`Status` alone. `platform-foundations` at v1.3 still names PR #4, which would miss
#5, #19 and #21. A version tag is on its merge commit, so each tag leads to its PR. List
the tags, and take each one's commit:

```
git -C {prd-repo} tag -l "{the tag's pattern, with * for the version}" --sort=v:refname
git -C {prd-repo} rev-list -n1 {tag}
```

Then find its PR with the capability *the change request that brought in a commit*.

- **Full intake**: read the PR for every tag of this PRD, by that pattern, up to and
  including the one built against
- **Delta intake** (Step 9.3): read the PRs for the tags after the old one, up to and
  including the new one
<!-- soorma:end id=intake-review-prs -->

Then read each one's discussion, with the capability *a change request's review comments*
(one PR may approve several PRDs; read it once).

Read it for constraints, rejected alternatives, and caveats that never made it into
the PRD body. Summarize anything that changes how the specification should be
implemented into the coverage map (Step 5). If the PR is unavailable, note it as a
known gap rather than silently skipping it.

### 2.4 Halt behavior

Present this and stop. Do NOT proceed to Requirements Analysis.

```markdown
**⛔ PRD is not an approved input**

Found: `{key}` — `{path}`
Status: `{status or "not declared"}`

A PRD that has not passed its own approval gate cannot be used as an
authoritative input — its decisions are still subject to change.

**How would you like to proceed?**

A) Wait — the PRD needs to complete its approval process first
B) Proceed without the PRD, deriving requirements from my request as normal
   (the PRD will be ignored entirely, including any decisions already settled in it)
C) I have the approved version elsewhere — let me point you at a tag or commit

[Answer]:
```

### 2.5 Cross-PRD checks

Run these when the entry point lists more than one PRD, or a PRD's header names an
upstream PRD. They report and ask; neither halts. Record each result in the coverage
map, and each answer in `audit.md` and beside the PRD in `{{build-state-file}}`.

**Upstream consistency.** A PRD may name one or more upstream PRDs, each at a tag
(`Upstream PRDs`). Check each one. If the brief draws on that upstream PRD at a different
tag, the two were approved against different versions of each other. That is often
harmless — an additive amendment to the upstream PRD does not require re-tagging the
downstream one — but it is not {{build-method-name}}'s to judge:

```markdown
**⚠️ PRD versions disagree**

`{key}` was approved against `{upstream key}` @ `{declared tag}`.
The brief draws on `{upstream key}` @ `{brief tag}`.

**How would you like to proceed?**

A) Proceed — build against the brief's tags; the difference is accepted
B) Wait — the PRDs need reconciling in {prd-repo} first

[Answer]:
```

**Newer approved tag.** If the PRD repository has a newer tag of a PRD, by the contract's
pattern, than the brief cites, report it and ask. **Never upgrade silently.** A PR that
amends a PRD re-cites the briefs that use it, so a brief citing an older tag is stale, or
the newer version is deliberately not part of this slice. Options: build against the
brief's tag, or wait for the brief to be re-cited.

---

## Step 3: Determine Each PRD's Kind

Different kinds of PRD imply different unit decompositions and different NFR
profiles. Do not assume one shape.

1. Read `Kind` from the PRD header if present. The contract lists the kinds
2. **If absent**, infer from structure and **confirm with the user before relying
   on it** — never proceed on an unconfirmed inference:

<!-- soorma:begin id=intake-kind-signals kind=architecture -->
| Signals in the PRD | Inferred kind |
|---|---|
| Plane specifications (data plane / control plane), placement and seams, packaging or edition assignments, platform invariants | `plane` |
| A tenant's agentic system built **on** the platform; agent roles, tool surfaces, tenant-side contracts | `tenant-agentic-system` |
| Neither matches | `generic` — treat as ordinary requirements input; Steps 5–7 still apply, F3 plane-face units do not |
<!-- soorma:end id=intake-kind-signals -->

<!-- soorma:begin id=intake-kind-effects kind=architecture -->
3. Record each PRD's kind in `{{build-state-file}}`. Downstream stages key on it:
   - any PRD of kind `plane` → the platform invariants extension is offered at
     Requirements Analysis
   - the unit shape at Units Generation follows **what this repository builds** (1.3,
     *Unit shapes*), not the kind. A plane face needs a PRD of kind `plane`, but a
     `plane` PRD does not make every unit a plane face. A unit that would build
     requirements from PRDs of different kinds is flagged to the user there
   - `tenant-agentic-system` → neither applies; units follow ordinary decomposition
<!-- soorma:end id=intake-kind-effects -->

The contract's list is **open**. A kind that isn't in it is not an error — record it, treat
the PRD as ordinary requirements input, and note that its stage mapping is undefined.

---

## Step 4: Register Each PRD as an L1 Domain Source (MANDATORY)

The L1 Domain Coverage Gate loads domain model requirements from the as-built
context (reverse-engineering docs, or the design artifacts a baseline reuses),
requirements data model sections, and vertical-slice artifacts. **An approved PRD is a fourth and more authoritative source.**

For each PRD, identify the sections that carry L1 domain content — entities,
relationships, cardinality and uniqueness constraints, lifecycle and status rules.
<!-- soorma:begin id=intake-plane-l1-sources kind=architecture -->
For a `plane` PRD these are typically:

- platform-owned record definitions
- the tenant-facing contract appendix
- tenancy and isolation specifications (scoping constraints on every entity)
<!-- soorma:end id=intake-plane-l1-sources -->

When the entry point is a brief, register only the sections bearing on this
repository's requirements. Record the key-qualified section references under that
PRD's entry in `{{build-state-file}}` (Step 8), so the per-unit L1 Domain Coverage Gate
picks them up without rediscovering them.

**These are constraints, not suggestions.** An L1 requirement sourced from an
approved PRD that a unit cannot cover is a **specification gap**, not an
implementation choice — route it through
[prd-gap-classification.md](prd-gap-classification.md). Do not quietly widen,
narrow, or reinterpret it.

---

## Step 5: Build the Stage Coverage Map

For each Inception stage, decide what the PRDs together already settle. Create
`{INITIATIVE_ROOT}/inception/prd-intake/prd-coverage-map.md`:

<!-- soorma:in-fence id=intake-map-invariant kind=architecture text="(I11)" -->
```markdown
# PRD Coverage Map

**Entry point**: {slice brief | PRD}
**Slice brief**: {repo}/{path} @ `{commit SHA}` (Status: {status}) *(omit if no brief)*
**Milestone**: {milestone | none (no slice brief)}
**Scope**: `{target repo}` column of *Repositories and sessions* *(omit if no brief)*
**Intake run**: {n} — {ISO timestamp via `date -u +"%Y-%m-%dT%H:%M:%SZ"`}

> The PRDs state the **target**. The slice brief decides only **delivery scope**.
> Where they appear to conflict, the PRD wins.

## PRDs

| Key | PRD | Version | Built against | Commit | Kind | Status verified | Review PR |
|---|---|---|---|---|---|---|---|

## Cross-PRD Checks

| Check | Result | Decision |
|---|---|---|
| Upstream consistency, per PRD and each upstream it names | Consistent / Differs: {detail} | {answer, if asked} |
| Newer approved tag than the brief cites | None / {key}: `{tag}` | {answer, if asked} |
| Milestone against the build sequence | Matches / {mismatch} / No build sequence | {answer, if asked} |

## Slice Scope for This Repository

*(From the brief's column for this repository. Omit if no brief.)*

| | |
|---|---|
| **Builds** | |
| **Requirements** | {key} FR-n, … |
| **Owns** | |
| **Consumes** | {contract} @ {pin, or "not yet published"} |
| **Proves** | *done when* {n}, … |
| **Unit shapes** | {shape}: {the Builds or Owns text it comes from}, … |

| In scope for this repository | Out of scope (absent, not simplified) |
|---|---|

| Decide at intake | Decided in |
|---|---|

## Stage Coverage

| Inception Stage | Coverage | Source | Still Needed |
|---|---|---|---|
| Requirements Analysis | Satisfied / Partial / Not addressed | {key} §n | {what remains} |
| User Stories | ... | ... | ... |
| Application Design | ... | ... | ... |
| Units Generation | ... | ... | ... |

## L1 Domain Sources

| Source | Content | Applies To |
|---|---|---|

## Decisions Inherited (DO NOT re-derive)

| Decision | Source | Why it must not be re-derived |
|---|---|---|

## Handed to {{build-method-name}}

Decisions the PRDs explicitly leave to technical design, each with the constraints
the PRD still places on it.

| Item | Source | Constraint the answer must satisfy | Decided in |
|---|---|---|---|
| Technology selection | — (I11) | Excluded from PRDs by design | per unit |

## Deferred Questions Imported

| ID | Question | Deferred To |
|---|---|---|

## Open Risks (owned elsewhere — context, not {{build-method-name}}'s to resolve)

| ID | Risk | Class | Owner | If the build touches it |
|---|---|---|---|---|

## From PR Review (not in the PRD body)

| PR | PRDs | Point | Effect |
|---|---|---|---|

## Build-Time Questions Classified at Intake

*(Step 5.6.)*

| Ref | Question | Brief's watch item | Outcome | Owner | Blocks | Routing |
|---|---|---|---|---|---|---|
```

<!-- soorma:begin id=intake-source-example kind=history -->
Every `Source` value is key-qualified (`PF §7a`, `ID FR-004`), so a row says which
PRD it comes from without a separate column.
<!-- soorma:end id=intake-source-example -->

**Coverage values**:
- **Satisfied** — the stage's output is fully determined by the PRDs. Do not re-run
  it; carry the PRDs' content forward and cite the sections
- **Partial** — run the stage, but seed it with the PRDs' content and only fill
  genuine gaps. Never contradict what a PRD settles
- **Not addressed** — run the stage normally

**A "Satisfied" mark is a commitment.** It means the PRDs' decisions are carried
forward verbatim. If executing a later stage reveals they were not actually
sufficient, that is a specification gap — see
[prd-gap-classification.md](prd-gap-classification.md).

---

## Step 5.5: Import What Each PRD Hands Over (MANDATORY)

A PRD hands work across the boundary in three forms. Each must land somewhere
durable in this initiative — otherwise it stays in the PRD repository, where nobody
building looks.

Do this for each PRD, reading everything **at that PRD's `Built against` tag**, never
at `HEAD`. With a brief, import only what bears on this repository's scope; record
the rest as context.

### 1. Open questions deferred to engineering

Scan the PRD's open questions lists, in every file that the contract names. For each
question:

- **`Deferred`, to engineering** under the name that the contract gives: **import it.** Add
  it to `## Deferred Questions` in `{{build-state-file}}` with its PRD ID qualified by key
  (`{key} OQ-n`), deferred to the stage or unit that must answer it
- **`Deferred`, to anything else**, such as a later layer or another initiative: not
  {{build-method-name}}'s. Record it in the coverage map as context only
- **`Awaiting Answer`**: **anomaly — halt and ask.** An unanswered question blocks the PRD's
  own approval gate, so an approved PRD should contain none. Do not answer it yourself
- **`Answered`**: nothing to import. It is settled, and the PRD carries the decision
- **Any other status**, or none: **halt and ask.** The contract doesn't give it, so the
  question may still be open

These statuses mean the same as in `common/question-format-guide.md`, deliberately. A
question imported here behaves exactly like one {{build-method-name}} deferred itself.

### 2. Decisions left to technical design

Search the PRD body for values and choices it defers — phrases like *"fixed in
technical design"*, *"value set in technical design"*, or an NFR stated as a class
with no number. For each, add a row to **Handed to {{build-method-name}}** in the coverage map with
the constraints the PRD still imposes.

<!-- soorma:begin id=intake-technical-design-example kind=history -->
Example from `platform-foundations` v1.1 §9 (`PF §9`): the **revocation propagation
bound** is handed over, but must be *finite, published, platform-set, and not
tenant-configurable* — and it is simultaneously the revocation window and the cache
TTL. Whoever picks the number must satisfy all of that. That is why the constraint is
recorded with the item, not just the item.
<!-- soorma:end id=intake-technical-design-example -->

Assign each row to the stage that will decide it — usually NFR Requirements for the
unit that owns it. That stage must record the decision and show it satisfies the
constraints.

### 3. Open risks owned by other PRDs

Read the PRD's open questions and risks section. Every risk still `Open` goes into
**Open Risks** in the coverage map, with its key-qualified ID, owner and class
preserved.

These are **not {{build-method-name}}'s to resolve** — they belong to another PRD. They are recorded
because a build can collide with one. If a unit's work depends on an open risk
resolving one way, that is a specification gap: route it through
[prd-gap-classification.md](prd-gap-classification.md), citing the risk ID. Never
assume it resolves favorably. A risk discharged by another PRD this slice draws on
is recorded as discharged, citing that PRD.

---

## Step 5.6: Classify Build-Time Questions at Intake (MANDATORY)

<!-- soorma:begin id=intake-classify-evidence kind=history -->
Some questions can be answered before Requirements Analysis, and should be: a gap
found now costs a conversation, and one found in code generation costs rework. The
brief usually lists some as *questions to watch*, and building the coverage map
surfaces others. M1's first intake found five specification gaps this way, one of
them not on the brief's list.
<!-- soorma:end id=intake-classify-evidence -->

**Inputs**:
- the brief's *questions to watch*
- any question found while building Steps 4–5.5 that this repository's scope needs
  answered and no PRD settles
- walking each *Proves* item through the in-scope requirements — for each step, the
  requirement that specifies it and what that requirement presupposes — is the
  cheapest way to find the rest

**Each question gets exactly one outcome**:

| Outcome | Meaning | Action |
|---|---|---|
| **Answered by a PRD** | Read closely, a PRD this slice draws on settles it | Cite the key-qualified section. Not a gap. Recorded so the reasoning stays visible |
| **Technology** | Two competent engineers could answer differently without either being wrong | Record the decision, its rationale, and any constraint a PRD still places on it. Confirmed at Requirements Analysis |
| **Specification** | One answer is required and no PRD gives it | Classify and route by [prd-gap-classification.md](prd-gap-classification.md), as an intake gap |
| **Erratum** | A PRD is internally inconsistent, but its normative content is unambiguous and the build is unaffected | Report it on the PRD repository, with the capability *file an issue* and without a gap's label. It rides that PRD's next amendment |

Apply the classification test in
[prd-gap-classification.md](prd-gap-classification.md), Step 1, including its
explicit cases. **Unsure → specification.**

Record every question in the coverage map's *Build-Time Questions Classified at
Intake* section: the summary table, then a short entry per non-gap giving the
reasoning. The full entry for each specification gap lives in
`inception/prd-intake/specification-gaps.md`; the coverage map links to it.

*Decide at intake* items are delivery decisions, made at Requirements Analysis, not
questions to classify. If deciding one turns out to need an answer no PRD gives, that
question is classified here.

---

## Step 6: Retrofit Assessment (CONDITIONAL — brownfield with an approved PRD)

**Execute IF**: an approved PRD exists **and** the initiative is brownfield.

**When**: after Reverse Engineering, whichever mode it ran in, and before Requirements
Analysis. Intake runs before Reverse Engineering, so its approval (Step 7) covers Steps 1 to
5. Reverse Engineering's completion message presents this assessment, and its approval
covers it. When Workspace Detection recorded Reverse Engineering as not needed, run this
step right after it; the next existing approval point presents it.

<!-- soorma:begin id=intake-retrofit-platform kind=architecture -->
This is the *"approved target PRD + existing implementation → migration plan"* path.
Reverse Engineering establishes what exists; nothing else reconciles it against an
authoritative external target, and for platform work the divergence is expected to
be **large**.

**Do not assume the existing implementation satisfies any part of the PRDs.** Verify
each claim against the code. For platform initiatives specifically, assume no
current service implements the governance model unless the code proves otherwise.
A reused artifact (Baseline and delta) says what an earlier initiative designed, for
its own scope and PRD tags. It is not evidence of the code: verify each As-Built
State against the code at the base commit, and record a contradiction under
*Corrections* in `baseline.md` as well.
<!-- soorma:end id=intake-retrofit-platform -->

Create `{INITIATIVE_ROOT}/inception/prd-intake/divergence-assessment.md`:

<!-- soorma:in-fence id=intake-divergence-tenants kind=architecture text="anything tenants build against" -->
```markdown
# Divergence Assessment

**Target**: {key} @ {tag}, … (one entry per PRD)
**As-built source**: {the as-built context (reverse-engineering.md, *As-Built Context*): {INITIATIVE_ROOT}/inception/reverse-engineering/ | baseline.md @ {base commit}, sources {root @ covered-to, …} | the files read in full @ {base commit}}

| PRD Requirement | Source | As-Built State | Divergence | Migration Implication |
|---|---|---|---|---|

**Divergence values**: `Conformant` / `Partial` / `Absent` / `Contradictory`

## Contradictory Findings

Cases where the existing implementation does something a PRD forbids. These are
the expensive ones — they imply removal or replacement, not addition.

## Migration Sequence

Ordered steps from as-built to target, with dependencies between them.

## Irreversibility Warnings

Changes that cannot be undone once shipped — packaging assignments, published
contracts, anything tenants build against.
```

Feed the migration sequence into Units Generation. Discovering divergence during
code generation instead of planning is the failure this step prevents.

---

## Step 7: Present for Approval (BLOCKING)

```markdown
**PRD intake complete.**

- **Entry point**: {slice brief `{path}` @ `{sha}` ({status}) | PRD}
- **Milestone**: {milestone | none}
- **Scope**: {this repository's column | the whole PRD}
- **PRDs**: {key} @ `{tag}` ({kind}), …
- **Cross-PRD checks**: {all consistent | {n} differences, each answered}
- **Stages satisfied by the PRDs**: {list}
- **Stages still to run**: {list}
- **Handed over**: {n} deferred questions, {n} technical-design decisions, {n} open risks recorded
- **Classified at intake**: {n} answered by a PRD, {n} technology, {n} specification gaps, {n} errata
- **L1 domain sources registered**: {count} sections
- **Inferred, because the field was missing**: {field} of {brief | key}: {value}, … | none
- **Divergence assessment**: after Reverse Engineering *(brownfield only; Step 6)*

Artifacts:
- `{INITIATIVE_ROOT}/inception/prd-intake/prd-coverage-map.md`
- `{INITIATIVE_ROOT}/inception/prd-intake/specification-gaps.md` *(if any gap was raised)*
- `{INITIATIVE_ROOT}/inception/prd-intake/divergence-assessment.md` *(brownfield: written after Reverse Engineering)*

**How would you like to proceed?**

A) Request Changes — the coverage map or divergence assessment needs revision
B) Continue to Next Stage

[Answer]:
```

Do not proceed until the user explicitly approves. Log the response in `audit.md`
with the complete raw input.

---

## Step 8: Record State

Add to `## Project Information` in `{INITIATIVE_ROOT}/{{build-state-file}}`:

```markdown
- **Milestone**: {milestone, from the slice brief | none (no slice brief)}
```

And add:

```markdown
## PRD Intake

- **Entry point**: {slice brief | PRD}
- **Slice brief**: {repo}/{path} @ `{commit SHA}` (Status: {status}{; Draft accepted, see audit {timestamp}})
- **Scope**: `{target repo}` column of *Repositories and sessions*
- **Coverage map**: inception/prd-intake/prd-coverage-map.md
- **Specification gaps**: inception/prd-intake/specification-gaps.md *(if any gap was raised at intake)*
- **Stages satisfied**: {list, across all PRDs together}
- **Intake approval**: {timestamp, audit reference}

### PRD: {key} — {initiative}

- **PRD**: {repo}/{path}
- **Version**: {version}
- **Built against**: `{tag}` (commit `{sha}`)
- **Kind**: {kind} ({declared | inferred, confirmed by the user})
- **Status verified**: Approved ({source})
- **Upstream check**: {none declared | for each: declares {key} @ `{tag}`: consistent | declares {key} @ `{tag}`, brief draws on `{tag}`: accepted, see audit {timestamp}}
- **L1 sources**: {key} §n, …

### Intake History

| Run | Date | Trigger | PRDs @ tags | Brief @ |
|---|---|---|---|---|
| 1 | {date} | Initiative start | {key} @ `{tag}`, … | `{sha}` |
```

Repeat the `### PRD:` subsection once per PRD. A single-PRD initiative has one.

Every later stage reads this. A stage working on a requirement reads **the PRD that
owns it, at that PRD's `Built against` tag**.
[prd-gap-classification.md](prd-gap-classification.md) cites that PRD and tag
whenever a build-time discovery is raised against it.

---

## Step 9: Re-Intake Against New Tags (CONDITIONAL)

<!-- soorma:begin id=intake-reintake-plane kind=architecture -->
A raised gap is resolved on the PRD side by a new tag — an amended PRD, or the PRD of
the plane that owns the answer — and the PR that creates it re-cites the briefs. The
build side of that loop is re-intake. Without it, a resolved gap stays blocked and
the initiative keeps building against the version that had the gap.
<!-- soorma:end id=intake-reintake-plane -->

**Execute IF** any of:
- the brief at `origin/main` differs from the recorded pin, and its *Draws on* or
  this repository's scope changed (checked on resume — see
  `common/session-continuity.md`)
- a gap's issue was closed, or a comment on it links an answer (the capability *an issue's
  state* and the capability *an issue's comments*)
- the user asks

### 9.1 Convert legacy state

An initiative recorded before multi-PRD intake has flat bullets under
`## PRD Intake`. Convert them first, losing nothing:

1. Move the bullets into one `### PRD: {key}` subsection, unchanged — still at the
   old tag. The key is the one the brief now gives that PRD
2. Add `### Intake History` with row 1 built from what was recorded: date, PRD and
   tag, and the brief's pin, or `not recorded` if none was
3. Add `- **Milestone**:` to `## Project Information` if absent
4. Add to `## PRD Intake`:
   `- **ID note**: unqualified PRD IDs in artifacts dated before run {n} refer to {key}`.
   Do not rewrite those artifacts wholesale; qualify the IDs in any artifact as it is next edited
<!-- soorma:begin id=intake-legacy-gaps kind=history -->
5. Convert `## PRD Specification Gaps` to the register format in
   [prd-gap-classification.md](prd-gap-classification.md), Step 4: add the
   `Resolved By` column, and write `Raised Against` as ``{key} @ `{tag}` ``. Any legacy
   `Open` gap whose owning plane has no approved PRD becomes
   `Awaiting PRD: {plane}`, in the register and in its gap entry, keeping any
   work-around note. For `soorma-core`'s M1 initiative, GAP-INT-003 becomes
   `Awaiting PRD: Event`, still worked around in M1. This is a status correction, not a
   resolution: 9.4 then re-assesses every gap at the new tags
<!-- soorma:end id=intake-legacy-gaps -->

Old tags are never deleted. Intake History and each gap's `Raised against` keep them.

### 9.2 Re-read the brief

Re-run Steps 1.2–1.5 at the brief's new pin, including the status check.

- **If the run being migrated recorded no brief pin**: treat the brief's scope for
  this repository as **entirely new**. There is no recorded baseline to diff
  against, so a delta would silently assume the old scope matched
- **Otherwise**: diff this repository's column, its scope rows, and its *decide at
  intake* items between the two pins. Only what changed is new scope
- If *Builds* or *Owns* changed, re-read *Unit shapes* (1.3). If units already exist,
  re-check each one's shape and report any unit whose shape changed

### 9.3 Re-intake each PRD

| Case | Action |
|---|---|
| A PRD new to the initiative | Full intake: Steps 2–5.6 |
| A PRD at a new tag | Delta intake: Step 2 at the new tag, including the review PRs for each tag after the old one (Step 2.3); read the Amendment sections added between the tags and `git diff {old-tag} {new-tag} -- {the initiative's folder, by the contract}`; re-assess only the coverage-map rows they touch, and re-run Step 5.5 for anything new |
| A PRD at an unchanged tag | Nothing |
| A PRD no longer in *Draws on* | Remove its rows from scope. Its subsection moves to Intake History; gaps raised against it are kept |

Then re-run the cross-PRD checks (Step 2.5) across all PRDs.

### 9.4 Re-assess every gap not yet resolved

For each gap in `## PRD Specification Gaps` that is neither resolved nor reclassified,
and isn't a contract-backed question (that waits on a contract tag, not a PRD tag, and is
resolved by re-pinning: see
[prd-gap-classification.md](prd-gap-classification.md), *Where Resolution Happens*):

1. Read the section claimed to answer it — an issue comment usually links it — **at
   a tag this slice now draws on**. A closed issue is not enough: confirm the section
   answers *What the build needs*
2. **Answered**: set the status, and fill in `Resolved by` with the key, tag and
   section:
   - `Resolved — PRD amended` — the answer is in the PRD the gap was raised against
   - `Resolved — answered elsewhere` — the answer is in another PRD
3. **Answered by a PRD this slice does not draw on**: report it. The build cannot rely
   on that PRD until the brief draws on it. Leave the status unchanged
4. **Not answered**: leave the status unchanged, and say what is still missing, with the
   capability *comment on an issue*
5. **A gap that was worked around** (option D): its resolution changes requirements.
   The work-around comes out and the requirement is built as the PRD now states. Carry
   it into 9.6
6. `Raised against` never changes. New gaps continue the numbering; IDs are never
   reused

### 9.5 Move intake gaps to their file

<!-- soorma:begin id=intake-moved-gaps kind=history -->
If the run being migrated recorded intake gaps anywhere other than
`inception/prd-intake/specification-gaps.md` (M1's first intake put them in the
coverage map), move the entries there **verbatim**. Commit, then comment on each
**still-open** issue with a permalink to the entry's new location, pinned to that
commit.
<!-- soorma:end id=intake-moved-gaps -->

### 9.6 Update what cites a tag, and re-open what changed

<!-- soorma:begin id=intake-invariants-row kind=architecture -->
1. **Extension Configuration**: update every row that cites a PRD tag to the new tags
   — the platform invariants row in particular, whose invariants are read at each
   PRD's tag. Re-run the extension's tag check across the new tags
<!-- soorma:end id=intake-invariants-row -->
2. **Re-open approved stages only as far as the change reaches.** Mark each in Stage
   Progress as `Re-opened by re-intake (run {n})`, and re-run it per
   `common/workflow-changes.md`, *Restarting Previous Stage*, scoped to:
   - requirements citing sections that changed
   - requirements blocked by, or worked around for, a gap now resolved
   - scope that is new from 9.2, including *decide at intake* items newly assigned
   Each later approved stage re-checks only what the re-opened stage changed

### 9.7 Record and present

Add an Intake History row: run number, date, trigger, PRDs at their tags, brief pin.
Update the coverage map and each `### PRD:` subsection. Present the Step 7 message
with three additions: **gaps resolved** (by ID, with `Resolved by`), **scope added**,
and **stages re-opened**. Wait for explicit approval, and log it in `audit.md`.
