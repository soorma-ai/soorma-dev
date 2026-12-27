<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->
<!-- The build method's rules derive in part from awslabs/aidlc-workflows (MIT-0): see the plugin's README, Third-party material. -->

<!-- soorma:begin id=invariants-extension kind=architecture -->
# soorma Platform Invariants

## Overview

The soorma.ai platform invariants are enforceable at PRD time, but several are
violated most easily **in code** — by a query, a cache key, an SDK convenience,
or a module landing in the wrong repository. This extension carries those
invariants from the approved PRD into Construction and enforces them the way the
security baseline enforces its rules: as blocking constraints with recorded
evidence.

**Enforcement**: at each applicable stage, the model MUST verify compliance before
presenting the stage completion message.

### This file does not define the invariants

The canonical statements live in `soorma-prd` at
`references/platform/invariants.md`. **Read them from there, pinned to the same
tag as the PRD** — the `Built against` value under that PRD's entry in
`## PRD Intake` in `{{build-state-file}}`:

```
git -C {soorma-prd root} show {tag}:references/platform/invariants.md
```

Pinning matters. The invariants and the PRD are approved together; reading
today's invariant text against last month's PRD can apply a rule the PRD was never
checked against.

**With several PRDs**, read the invariants at each PRD's tag. If the text differs
between those tags, the PRDs were checked against different invariants: **halt and
ask** which text applies, and record the answer in the Extension Configuration row.
When re-intake moves a PRD to a new tag, that row is updated to the new tags
(`inception/prd-intake.md`, Step 9.6).

What this file adds is the part `soorma-prd` cannot supply: **how each invariant
fails in code, and what evidence proves it does not.** It does not restate the
invariants. If the two ever appear to disagree, the canonical statement wins and
the disagreement is a defect in this file.

**If `soorma-prd` is not in the workspace**: ask the user for its location. Do not
proceed from memory of the invariant text.

### An invariant this file does not know

The canonical set may grow. If the pinned `invariants.md` contains an invariant
with no section below, treat it as **review-only**: record it in the coverage
matrix with a reviewer's assessment rather than a code-level check, and flag in
the stage completion message that this extension has no code-level check for it.
Never silently skip it.

---

## Blocking Finding Behavior

A **blocking invariant finding** means:
1. The finding MUST be listed in the stage completion message under an "Invariant
   Findings" section with the invariant code and what violates it
2. The stage MUST NOT present the "Continue to Next Stage" option until all
   blocking findings are resolved
3. The model MUST present only the "Request Changes" option with a clear
   explanation of what needs to change
4. The finding MUST be logged in `{INITIATIVE_ROOT}/audit.md` with the invariant
   code, description, and stage context

### Violation vs. specification gap

These are different and are resolved differently:

- **Violation** — the PRD is clear and the code does not satisfy it. A code
  defect. Fix the code.
- **Cannot be satisfied as specified** — satisfying the invariant as the PRD states
  it is impossible or contradicts another PRD requirement. That is a
  **specification gap**. Route it through
  [prd-gap-classification.md](../../inception/prd-gap-classification.md). Do not
  weaken the invariant locally to make the build pass.

---

## Applicability

**Inherited from the approved PRD, never re-decided here.** A `plane` PRD carries
an invariant compliance table (Addressed / Gap / N/A per invariant, with evidence).

**With several `plane` PRDs**, a unit inherits from the tables of the PRDs whose
requirements it builds. An invariant is applicable if any of those tables marks it
Addressed or Gap. It is N/A only if every one of them marks it N/A; record each
PRD's rationale.

| PRD table says | This extension |
|---|---|
| Addressed | Applicable. Enforce the code-level check |
| N/A, with rationale | Not applicable. Record the PRD's rationale verbatim; not a finding |
| Gap | Applicable, **and already known to be open**. Enforce what can be enforced; carry the PRD's gap into the unit's coverage matrix so it is not rediscovered as a surprise |

A unit may find that an applicable invariant does not touch it (a pure
control-plane unit has no request-path cache key for I1 to scope). Mark that
**N/A for this unit** with a one-line reason. That is not the same as the PRD
declaring it N/A for the initiative, and must not be recorded as such.

**Without a PRD**: set scope at Requirements Analysis instead — which invariants
apply, and a written rationale for each marked N/A. An invariant marked N/A with no
rationale is a blocking finding.

---

## Per-Invariant Code-Level Checks

Each invariant lists the stages it is checked at, what violates it in code, and
the evidence that proves compliance.

### I1 — Isolation

**Checked at**: Functional Design, Code Generation, Build and Test

**Violates it in code**:
- a query, index, or filter over tenant state that does not constrain on environment
- a cache key, topic or subject name, queue name, object key, or identifier
  constructed without environment scope
- an administrative or "convenience" read spanning environments
- environment stored as a descriptive label rather than enforced as a boundary

**Evidence required**:
- every persistence and messaging access path is listed with where its environment
  constraint is applied
- a test demonstrating that a principal in environment A cannot read, write, or
  receive anything belonging to environment B — for each access path, not one
  representative one

### I2 — Perimeter enforcement

**Checked at**: Code Generation, Build and Test

**Violates it in code**:
- the platform accepting an envelope, claim, or field **because the SDK built it**,
  without independently validating it at the Gateway or Event plane
- any authorization, validation, or rate decision that exists only in harness/SDK
  code
- a perimeter check that is skipped for traffic identified as "from our SDK"

**Evidence required**:
- per operation: the perimeter component that enforces it, independent of the SDK
- a test that calls the platform **directly, bypassing the SDK**, with a malformed,
  forged, or over-scoped request, and is rejected
- check **cumulatively** across the harness surface, not only per unit: an SDK
  helper that is harmless in one unit can become relied-upon across three

### I3 — Portable credential

**Checked at**: Code Generation, Build and Test

**Violates it in code**:
- an authorization or identity decision that reads an IP address or range, a VPC or
  subnet, a hostname, a cluster or node identity, a pod or service-account name, or
  a deployment label
- trusting a caller because it is "inside" a network boundary
- deriving agent identity from where code runs rather than from a presented
  credential

**Evidence required**:
- identity resolution code paths listed, showing each takes a presented credential
  as its only identity input
- a test in which the same credential presented from a different network origin
  resolves to the same identity, and a request with no credential from a "trusted"
  origin is rejected

### I4 — Attribution recoverable

**Checked at**: Functional Design, Code Generation, Build and Test

**Violates it in code**:
- writing a governed record without **scope**, **actor** (including the chain
  across hops), and **origin**
- collapsing two of the three into one field — the known failure is a shape with
  the right number of columns that conflates scope with delegation
- a retention or pruning path that can remove what sponsorship resolution depends on

**Evidence required**:
- for each governed record type: where scope, actor, chain, and origin are written
- a test reconstructing scope, actor, and origin **from the record alone**, at zero
  hops and across a multi-hop chain

### I5 — Monotonic authority

**Checked at**: Functional Design, Code Generation, Build and Test

**Violates it in code**:
- computing effective authority from the agent's own permissions alone, rather than
  intersecting across the whole actor chain
- any path by which invoking another agent yields broader authority than the caller
  held
- re-broadening that is requested at runtime or over the wire rather than evaluated
  against a registration-time declaration
- origin being rewritten, dropped, or defaulted as a request crosses a hop
- modelling autonomous action as acting on behalf of an admin

**Evidence required**:
- the single place effective authority is computed, and a demonstration that no
  other code path computes it
- a test in which a low-authority agent invokes a high-authority one and the
  resulting action is limited to the low authority
- a test that origin is unchanged after N hops

### I6 — Two faces

**Checked at**: Units Generation (unit shapes, Step 2.5 of
[units-generation.md](../../inception/units-generation.md)), Code Generation

**Violates it in code**:
- one API surface, endpoint, or handler serving both data-plane (agent,
  request-path) and control-plane (human, out-of-band) operations
- one NFR configuration — timeouts, retries, consistency, scaling — applied to both
  faces

**Evidence required**:
- every unit implementing a face's operations is a plane face, citing one PRD NFR
  profile; contract and harness units have no face and say so
- data-plane and control-plane operations are reachable through separate surfaces

### I7 — Contract compatibility

**Checked at**: Code Generation, Build and Test

**Violates it in code**:
- a published event schema, wire type, or client-facing API with no version
- a change to a published contract with no compatibility test
- server behaviour that assumes every deployed SDK has upgraded — tenants host
  their own compute, so a deployed SDK cannot be force-upgraded

**Evidence required**:
- every published contract listed with its version and compatibility policy
- a test exercising the previous published client or schema version against the
  new implementation

### I8 — Packaging rule

**Checked at**: Code Generation, Build and Test

**This one has no natural code reviewer.** Nothing about the code looks wrong; the
defect is *where it lives*. It is a packaging consequence held by the PRD's
decision rule, not by the licence — and a core assignment is irreversible whatever
the licence, because tenants build against it.

**Violates it in code**:
- code implementing a capability the PRD assigns to **commercial** landing in
  `soorma-core`
- a commercial capability present in `soorma-core` but **disabled** — a flag, a
  stub, a crippled path. Distributed source cannot enforce a limit, whatever the
  licence
- a numeric cap in `soorma-core` standing in for a governance boundary
- narrowing a core API the PRD assigns to core
- a capability landing in `soorma-core` that the PRD does **not** assign at all —
  an unassigned capability is not implicitly core. Where the split is uncertain,
  hold it out of core

**Evidence required**:
- a packaging table for the unit: every capability implemented → the PRD's edition
  assignment → the repository it landed in. Any mismatch, or any capability with no
  assignment, is a blocking finding
- confirmation that no commercial capability exists in `soorma-core` in any form,
  enabled or not

An unassigned capability is also a **specification gap**: the PRD owns the
packaging decision. Raise it — do not assign it yourself.

### I9 — Mechanism, not instance

**Checked at**: Code Generation

**Violates it in code**:
- platform code that hardcodes a tenant's event schemas, business operations,
  workflow definitions, or identifiers
- platform code that inspects or classifies the **contents** of tenant memory
  records rather than governing who may read, write, and approve them

**Evidence required**:
- no tenant-specific schema, name, or constant outside clearly labelled test
  fixtures

### I10 — Runtime-later

**Checked at**: Code Generation

**Violates it in code**:
- depending on workload attestation or code-identity verification
- assuming in-process enforcement — any check that only holds if the agent runs
  platform-supplied code
- namespacing or scoping keyed on deployment topology (who deployed, where, how)
  rather than on the tenancy hierarchy
- a seam implementation, behind an interface core ships, that claims code identity

**Evidence required**:
- statement per unit that nothing in it depends on a managed runtime, with the
  specific places that would have been tempted to

### I11 — No technology selection

**Checked at**: none — **N/A in Construction by design**

This invariant constrains the **PRD**, which must name no technology. Construction
is precisely where technology is selected; making those choices here is correct,
not a violation. Record it as N/A in every matrix with this rationale.

It still has one consequence for Construction: it is why a technology question
that arises mid-build is {{build-method-name}}'s to decide rather than a specification gap. See
[prd-gap-classification.md](../../inception/prd-gap-classification.md).

---

## Artifacts

### Invariant coverage matrix (per unit)

Create at Functional Design, update at Code Generation, verify at Build and Test:
`{INITIATIVE_ROOT}/construction/{unit-name}/functional-design/invariant-coverage-matrix.md`

```markdown
# Invariant Coverage Matrix — {unit-name}

**Invariants source**: soorma-prd `references/platform/invariants.md` @ {tag}
**PRD compliance table**: {key} §{n} @ {tag} *(one per PRD the unit builds from)*

| Code | PRD Status | Applies to Unit | Code-Level Risk in This Unit | Implementation Target | Verification Target | Status |
|---|---|---|---|---|---|---|
| I1 | Addressed | Yes | {specific access paths} | {module/query/key builder} | {test} | Covered |
| I11 | Addressed | N/A | — | — | — | N/A — Construction is where technology is selected |
```

**Status values**: `Covered` / `N/A` (with reason) / `Missing` / `Implemented` /
`Verified`. `Missing` is blocking at Functional Design and Code Generation.
Anything not `Verified` or `N/A` is blocking at Build and Test.

This matrix deliberately mirrors `l1-coverage-matrix.md`: the same row lifecycle,
the same blocking rule, read by the same three stages.

### Invariant conformance tests (initiative)

At Build and Test, create
`{INITIATIVE_ROOT}/construction/build-and-test/invariant-conformance-test-instructions.md`:
- enumerate every applicable row from every unit's invariant coverage matrix
- the exact test or check proving each, with its evidence path
- the I8 packaging table across **all** units, checked as a set — an assignment can
  be correct per unit and wrong in aggregate
- pass / fail per row

Both artifacts are Team-class and committed.

---

## Enforcement Integration

- **Requirements Analysis**: record the invariant scope — inherited from the PRD's
  compliance table, or set with rationale if there is no PRD
- **Units Generation**: check I6 through the unit shapes
- **Functional Design**: create the invariant coverage matrix; `Missing` rows block
- **Code Generation**: implement and mark rows `Implemented`; include an "Invariant
  Compliance" section in the completion message listing each invariant as
  compliant, non-compliant, or N/A
- **Build and Test**: produce the conformance instructions; the stage cannot be
  complete while any applicable row is failing or unverified
- **Every approval gate**: the compliance summary lists every invariant — none is
  omitted, including N/A ones
<!-- soorma:end id=invariants-extension -->
