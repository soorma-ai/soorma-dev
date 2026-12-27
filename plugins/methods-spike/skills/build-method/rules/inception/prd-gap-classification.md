<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->
<!-- The build method's rules derive in part from awslabs/aidlc-workflows (MIT-0): see the plugin's README, Third-party material. -->

# PRD Gap Classification (CONDITIONAL — From PRD Intake On, and for Any Contract-Backed Question)

**Assume the role** of an engineer who has found something the specification did
not settle.

## Purpose

{{build-method-name}} reads an approved PRD, at intake, in a later Inception stage, or while building a
unit, and finds the PRD
underdetermined something it needs a decision on. The PRD is by then approved,
tagged, and merged. Without this stage there is **nowhere for that discovery to go**
— so it gets resolved silently, by guess, inside code generation.

Most build-time questions are correctly {{build-method-name}}'s own and **must not** flow back.
This stage exists to tell the two apart.

A repository may also build against **another repository's contract**, pinned at a
tag. A question that contract does not settle is a **contract-backed question**. Its
answer belongs to the contract's owner, not to a PRD, so it has its own route and
statuses (Step 1, *Contract-backed*).

## When This Fires

From **PRD Intake** on, at any Inception or Construction stage, wherever a question
arises that no PRD the initiative draws on answers. The spine loads this rule when PRD
Intake completes. Most commonly:

- PRD Intake, Step 5.6, classifying the slice brief's *questions to watch* and
  anything else intake finds — **before any unit exists**
<!-- soorma:begin id=gap-stages-evidence kind=history -->
- Requirements Analysis, User Stories, Workflow Planning, Application Design and Units
  Generation, which read the PRDs closely — also **before any unit exists**. M1 raised
  GAP-INT-005 at Requirements Analysis and GAP-INT-007 at User Stories
<!-- soorma:end id=gap-stages-evidence -->
- Functional Design, when a domain rule has no specified behaviour
- The **L1 Domain Coverage Gate**, when an applicable L1 requirement sourced from
  a PRD cannot be covered and is marked `Missing`
- Code Generation, when an interface or constraint is underdetermined
- Build and Test, when a conformance assertion has no specified expected value

**Specification gaps apply only when `## PRD Intake` exists in `{{build-state-file}}`.**
Without an approved PRD there is no external specification to raise one against —
decide it, record it in the unit's design artifacts, and move on.

**Contract-backed questions apply whether or not `## PRD Intake` exists.** The
consumed contract is the external specification. The spine loads this rule when such
a question arises, at any stage (*Build-Time Discoveries Have a Return Path*).

---

## Step 1: Classify the Question (MANDATORY before resolving it)

Every build-time question is exactly one of these. Classify before deciding
anything — a technology question resolved as a specification gap stalls the build
for no reason, and a specification gap resolved as a technology choice silently
overwrites a decision the product team owns.

### Technology — decide it, record it, move on

The PRD deliberately excludes all technology selection. These are **yours**:

- framework, language, library, or datastore choice
- schema physical design, indexing, partitioning
- deployment topology, runtime configuration, scaling mechanics
- internal module structure, naming, code organisation
- test framework and test structure
- error handling mechanics where the PRD specifies only the observable outcome

**Action**: decide it. Record the decision and its rationale in the unit's design
artifacts, or, at intake, in the coverage map. Do **not** raise it against the PRD.
Continue the stage.

### Specification — raise it, block on it

These belong to whoever owns the PRD:

- an entity, relationship, or constraint the PRD implies but never states
- **giving meaning to a term the PRD uses but does not define — even when only one
  reading seems constructible**
- two PRD sections that cannot both be satisfied
- an authority, isolation, or governance rule with an unspecified case
- a contract or interface **the PRD defines** whose shape changes what consumers must
  build against
- a packaging or ownership assignment that is wrong or missing
- any invariant that cannot be satisfied as specified

**Action**: raise it (Step 2). **Block the stage.** Do not invent the answer.

<!-- soorma:begin id=gap-undefined-term-evidence kind=history -->
**An undefined term is not an interpretation.** M1's first intake read FR-016's
*grantable set*, a term the PRD never defines, as *grantable = held*. It called this
"an interpretation rather than an invention", classified it as technology, and
flagged that it would be specification if the product team meant otherwise. The user
reclassified it. Later analysis found at least two other readings, so even "only one
reading is constructible" was false. Labelling a question an *interpretation* gives
a specification question a technology-shaped name. Record the reading you would
choose as an **option** in the gap entry, never as the decision.
<!-- soorma:end id=gap-undefined-term-evidence -->

### Contract-backed — raise it with the contract's owner, block on it

A **contract-backed question** is one that a contract this repository consumes,
owned by another repository and pinned at a tag, does not settle:

- what a message, field, status or error means in a case the contract does not state
- a behaviour of the owner's side that the consumer must build against
- two parts of the contract that cannot both be satisfied

It is **not a specification gap**, and it is **not raised against the PRD
repository**, even when the contract implements a PRD. Whether a PRD settles it is
the owner's call, under the owner's own rules.

**Action**: raise it (Step 2) and route it to the contract's owning repository
(Step 3, *A Contract-Backed Question*). **Block the stage.** Do not invent the
answer: the owner's side already behaves one way, and a guess that differs breaks at
the boundary.

<!-- soorma:begin id=gap-contract-example kind=history -->
*Example*: `soorma-sdk`'s GAP-CAC-001 asked whether renewing an agent token leaves
the earlier one valid. `soorma-core`'s wire contract @ `contract-v0.1.0` did not say.
It was raised against `soorma-core`, which answered it in the contract at
`contract-v0.1.0+core.2`.
<!-- soorma:end id=gap-contract-example -->

### The test when it is genuinely unclear

> **Would two competent engineers, given this PRD, be free to answer differently
> without either being wrong?**
>
> - **Yes** → Technology. Decide it.
> - **No — one answer is required but the PRD does not say which** → Specification.
> - **Unsure** → treat as Specification and raise it. Ask the user before blocking
>   on it if the cost of blocking is high.

**If you find yourself writing "if the product team meant otherwise, this is
specification", that is the signal: classify it as specification.** The test is easy
to pass once you have already settled on one reading. The caveat shows you were
unsure.

**When one answer is required, who owns it decides the class.** If the answer is the
behaviour of a contract this repository consumes, the question is contract-backed.
Otherwise it is specification. A repository that owns the contract it builds against
raises its own questions against the PRD, as specification.

Asymmetry is deliberate: a technology question wrongly raised costs a
conversation. A specification gap wrongly decided silently overwrites a settled
decision, and is discovered much later.

---

## Step 2: Raise a Specification Gap or a Contract-Backed Question

Where the entry goes depends on when the gap is found:

| Found | ID | File |
|---|---|---|
| In Inception, before Units Generation assigns units | `GAP-INT-{nnn}` | `{INITIATIVE_ROOT}/inception/prd-intake/specification-gaps.md` |
| In a unit | `GAP-{unit-abbrev}-{nnn}` | `{INITIATIVE_ROOT}/construction/{unit-name}/prd-gaps/specification-gaps.md` |

A gap's ID and file depend on whether units exist yet, not on which stage found it. The
entry's **Stage** field records where it was found, such as `PRD Intake` or
`User Stories`.

A contract-backed question goes in the same file and register, under the same ID
scheme. The file records what the build discovered that planning missed, whoever owns
the answer. In this rule, *gap* covers both kinds unless a sentence names one.

Create or append to the file:

<!-- soorma:in-fence id=gap-entry-owner kind=architecture text="the PRD or plane that owns the answer" -->
```markdown
## GAP-{id}: {one-line summary}

**Raised**: {ISO timestamp via `date -u +"%Y-%m-%dT%H:%M:%SZ"`}
**Stage**: {stage where it surfaced}
**Raised against**: {key} — {repo}/{path} @ `{tag}` *(from `## PRD Intake` in {{build-state-file}})*
**PRD section**: {key} §{n}, {key} FR-{n} *(or "no section addresses this")*
**Owner**: {the PRD or plane that owns the answer}
**Unit**: {unit-name | (pre-unit), until Units Generation assigns it}
**Issue**: {URL, once raised}
**Resolved by**: — *(later: {key} @ `{tag}` §{n})*

### What the build needs
{The specific decision required, and what is blocked without it.}

### What the PRD says
{Quote it, or state plainly that nothing addresses this.}

### Why this is specification, not technology
{Against the Step 1 test: what makes one answer required rather than free?}

### Options considered
{If there are viable readings, state them and their consequences. This is the most
useful part for whoever resolves it — it converts an open question into a decision.
The reading you would choose is one option here, not the answer.}

### Blocked
{Stage and unit that cannot complete — at intake, the *done when* items and the
requirements it blocks.}

**Status**: {see below}
```

<!-- soorma:begin id=gap-raised-against kind=architecture -->
**Raised against** is the PRD whose requirement the build cannot satisfy, at the tag
the build read it. It is fixed when the gap is raised and never changes, even if the
answer later comes from another PRD. When no PRD addresses the question at all, it
is raised against the PRD whose requirement presupposes the answer (M1's GAP-INT-001
cited PF §7a, which assigns human principals elsewhere), and **Owner** names the
plane that owns it.
<!-- soorma:end id=gap-raised-against -->

**For a contract-backed question**, five parts of the entry read differently:

| Field | Becomes |
|---|---|
| **Raised against** | The contract: ``{owning-repo}/{contract-path} @ `{contract-tag}` ``. Fixed when raised, as for a PRD |
| **PRD section** | **Contract section**: the file and section that should settle it, or "no section addresses this" |
| **Owner** | The contract's owning repository |
| **What the PRD says** | **What the contract says** |
| **Why this is specification, not technology** | **Why this is contract-backed, not technology** |

**Status values**:

<!-- soorma:begin id=gap-status-awaiting-plane kind=architecture -->
| Status | Meaning |
|---|---|
| `Open` | Raised; the owning PRD exists and has not yet answered |
| `Awaiting PRD: {plane}` | Raised; the answer belongs to a plane with no approved PRD yet. Linked to the issue. Nothing on the build side can move it: it is resolved when that plane's PRD is approved |
| `Open — contract` | A contract-backed question, raised against the contract's owning repository and not yet answered by a contract revision. It stays `Open — contract` while the owner raises a gap of its own against a PRD |
| `Resolved — PRD amended` | The PRD it was raised against was amended to answer it. `Resolved by` cites the tag and section |
| `Resolved — answered elsewhere` | Another PRD answers it. `Resolved by` cites that PRD, tag and section |
| `Resolved — contract amended` | The owner revised the contract to answer it, and this repository re-pinned at that tag. `Resolved by` cites the contract tag, file and section |
| `Resolved — clarified, no PRD change` | The user decided it under option B; the build diverges from the PRD of record |
| `Reclassified as technology` | Decided under option C, with the rationale recorded |
<!-- soorma:end id=gap-status-awaiting-plane -->

A gap worked around under option D keeps its `Open`, `Awaiting PRD` or
`Open — contract` status. The
entry records what was left unbuilt or how it was worked around.

`specification-gaps.md` is a **Team artifact** — it is committed. It is the record
of what the build discovered that planning missed.

**At Units Generation**, each `GAP-INT` gap, whichever Inception stage raised it, is assigned to the unit or units it blocks:
update its `Unit` field and its row in the register. The entry stays in the intake
file.

---

## Step 3: Route It

A specification gap is raised **against the PRD's owning repository**, citing the PRD
and version it was built against. A contract-backed question has its own route: see
*A Contract-Backed Question* below. For a specification gap, present:

```markdown
**⛔ Specification gap — {unit-name | intake} blocked**

**GAP-{id}**: {summary}

{key} at `{tag}` does not settle this, and it is not {{build-method-name}}'s to decide:
{one-line reason}. Owner: {owner}.

Recorded: `{path to specification-gaps.md}`

**How would you like to proceed?**

A) Raise against the PRD repository — I'll open an issue on {prd-repo} citing
   {key} @ `{tag}`, with the gap and the options considered
B) Resolve it here — you supply the decision; I record it as an inherited
   decision and continue (the PRD stays as-is and will diverge from what we build)
C) Reclassify as technology — I decide it, record the rationale, and continue
D) Work around it — I continue on everything not blocked by this gap and leave
   this part unbuilt

[Answer]:
```

<!-- soorma:begin id=gap-route-spec-gap-label kind=convention -->
**On A**:
1. **Check for an existing issue first.** Another session building from the same
   brief may already have raised it:
   `gh issue list --repo {prd-repo} --label spec-gap --state open`. If an open issue
   covers this gap, add the entry to it as a comment instead of opening another. A
   later gap from the same initiative against the same PRD may also be added to an
   open issue
2. **Commit the gap entry**, so the issue can link to it at a fixed commit. Check the
   commit message under `common/content-validation.md`, *Closing Keywords in Text
   Posted to GitHub*
3. Open the issue with
   `gh issue create --repo {prd-repo} --label spec-gap`, titled
   `Specification gap from build: {summary} ({GAP ids})`. The body states the PRD key,
   path and tag it is raised against, contains the gap entry verbatim, and links its
   context **by permalink, pinned to the commit that raised it** —
   `https://github.com/{owner}/{repo}/blob/{sha}/{path}#{anchor}`. **Never link by
   branch**: a branch link shows a newer state than the issue describes once the file
   changes
4. Record the issue URL in the gap entry and the register. Set the status to `Open`,
   or `Awaiting PRD: {plane}` if the owner has no approved PRD
<!-- soorma:end id=gap-route-spec-gap-label -->

**On B**: record the user's decision in the gap entry as
`Resolved — clarified, no PRD change`, **and** note in the unit's design artifacts
that this point now diverges from the PRD of record. The divergence is real and
must be visible — it is not a silent local decision.

**On D**: keep the gap's status, record precisely what was left unbuilt, and carry it
into the Build and Test summary. Never report a unit complete with an unresolved gap
blocking part of it.

<!-- soorma:begin id=gap-reroute-example kind=history -->
**If the PRD side re-routes a gap** — decides it belongs to another PRD, as part of
M1's GAP-INT-005 moved to the Identity plane's issue — update `Owner` and `Issue`.
`Raised against` stays as it was.
<!-- soorma:end id=gap-reroute-example -->

### A Contract-Backed Question

It is raised **against the contract's owning repository**, citing the contract tag,
file and section. Present:

```markdown
**⛔ Contract-backed question — {unit-name | intake} blocked**

**GAP-{id}**: {summary}

{owning-repo}'s contract at `{contract-tag}` ({file}, {section}) does not settle
this, and it is not this repository's to decide: {one-line reason}.

Recorded: `{path to specification-gaps.md}`

**How would you like to proceed?**

A) Raise against the contract's owner — I'll open an issue on {owning-repo} citing
   `{contract-tag}`, {file} and {section}, with the question and the options considered
C) Reclassify as technology — I decide it, record the rationale, and continue
D) Work around it — I continue on everything not blocked by this question and leave
   this part unbuilt

[Answer]:
```

There is no option B. Deciding it here would diverge from a contract another
repository implements, and the divergence would show at the boundary, not in this
repository's tests.

**On A**:
1. **Check for an existing issue** on {owning-repo} that covers this question. If one
   is open, add the entry to it as a comment instead of opening another
2. **Commit the entry**, so the issue can link to it at a fixed commit. Check the
   commit message under `common/content-validation.md`, *Closing Keywords in Text
   Posted to GitHub*
<!-- soorma:begin id=gap-contract-no-label kind=convention -->
3. Open the issue on {owning-repo}, titled
   `Contract question from {this-repo}: {summary} ({GAP ids})`, without the
   `spec-gap` label: it is not a specification gap. The body states the contract's
   path, tag, file and section, contains the entry verbatim, and links its context by
   permalink pinned to the commit that raised it, as for a specification gap
<!-- soorma:end id=gap-contract-no-label -->
4. Record the issue URL in the entry and the register. Set the status to
   `Open — contract`

**The owner classifies it under its own rules**, in its own initiative, by Step 1:
**technology**, answered in a contract revision at a new tag; or **specification**,
which the owner raises against the PRD as its own gap, and answers in a contract
revision once the PRD settles it. Either way the answer reaches this repository as a
contract tag. Until then the entry stays `Open — contract`. If the owner raises a gap
of its own, add it to **Issue**.

**On C**: set `Reclassified as technology`, with the rationale. **On D**: as for a
specification gap.

---

## Step 4: Batch Into the State File

Maintain a register in `{INITIATIVE_ROOT}/{{build-state-file}}`, so gaps cannot be
forgotten between sessions:

<!-- soorma:in-fence id=gap-register-contract-example kind=history text="soorma-core#34" -->
<!-- soorma:in-fence id=gap-register-prd-example kind=history text="soorma-prd#12" -->
```markdown
## PRD Specification Gaps

| ID | Unit | Summary | Status | Raised Against | Resolved By | Issue |
|---|---|---|---|---|---|---|
| GAP-INT-001 | (pre-unit) | {summary} | Awaiting PRD: Identity | PF @ `prd-platform-foundations-v1.1` | — | soorma-prd#12 |
| GAP-CAC-001 | U1 | {summary} | Open — contract | soorma-core/contract/ @ `contract-v0.1.0` | — | soorma-core#34 |
```

Every gap appears here, contract-backed questions included, and resolved ones too. The
heading stays `## PRD Specification Gaps`, which existing initiatives and session
continuity read. At Build and Test, report `Open`, `Awaiting PRD` and `Open — contract`
entries as **separate counts**. An `Open` gap waits on an existing PRD's amendment; an
`Awaiting PRD` gap waits on a PRD that does not exist yet; an `Open — contract`
question waits on another repository's contract revision. Each is a different kind of
wait and a different conversation. An initiative with any of them is not complete,
whatever the tests say, unless each records what was deliberately left unbuilt.

---

## Where Resolution Happens

### A Specification Gap: in the PRD Repository

<!-- soorma:begin id=gap-resolution-source kind=convention -->
How a raised gap is resolved is defined in `soorma-prd`'s spine,
`.github/copilot-instructions.md`, *Amendments to Approved Artifacts* →
*Specification gaps raised by a build*. In outline: the issue stays open until a PR
resolves it, either by amending the owning PRD (a new version and tag) or, for a
plane with no PRD, by the PRD that plane later gets. That PR re-cites the slice
briefs.
<!-- soorma:end id=gap-resolution-source -->

The build side's half is **re-intake** — [prd-intake.md](prd-intake.md), Step 9 —
which reads the new tags, confirms each answer actually covers what the build needs,
and sets `Resolved by`. Do not treat a raised gap as resolved until re-intake has
confirmed it, or the user resolves it under option B or C.

### A Contract-Backed Question: in the Contract's Owning Repository

The owner answers it in a contract revision, at a new tag. The build side's half is
**re-pinning** at that tag, as re-intake is for a PRD:

1. Read the section the owner cites **at the new tag**, and confirm it answers *What
   the build needs*. A closed issue is not enough
2. Move the pin to the new tag, wherever this repository records it (a vendored copy,
   a lock file, the initiative's pin record)
3. Set `Resolved — contract amended`, with `Resolved by` citing the tag, file and
   section
4. Take out any work-around (option D), and build what the contract now states, as
   re-intake does for a PRD ([prd-intake.md](prd-intake.md), 9.4)

`Raised against` never changes. Do not treat the question as resolved until the
re-pin has confirmed it, or the user resolves it under option C.

<!-- soorma:begin id=gap-repin-example kind=history -->
Re-pinning is this repository's change. It is made in the initiative that raised the
question or, once that is complete, in a small initiative for the re-pin, as
`soorma-sdk`'s `harness/contract-core2` re-pinned at `contract-v0.1.0+core.2` and
resolved GAP-CAC-001.
<!-- soorma:end id=gap-repin-example -->
