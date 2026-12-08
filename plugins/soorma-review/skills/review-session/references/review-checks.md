<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# Review checks for design and code stages

The hazards are about how the review itself goes wrong. These checks are about the generator's
work: each found a real defect that the generator's own tests and reasoning had passed. Run the
ones that apply to the stage you are reviewing (SKILL.md step 3). A defect one finds is a
problem in your report, sorted as fix now or record for later (SKILL.md step 4).

Project-specific incidents behind these checks, where a project records them, are in its
reference folder.

## Contents

1. [Deferred scope has a seam](#1-deferred-scope-has-a-seam)
2. [Guard tests: narrow only the needle that collides](#2-guard-tests-narrow-only-the-needle-that-collides)
3. [Ask for edge tests](#3-ask-for-edge-tests)
4. [Path rules on case-insensitive file systems](#4-path-rules-on-case-insensitive-file-systems)
5. [State changes against the lifecycle table](#5-state-changes-against-the-lifecycle-table)
6. ["Denies everything", through the evaluation order](#6-denies-everything-through-the-evaluation-order)
7. [A check's pass criteria against its success path](#7-a-checks-pass-criteria-against-its-success-path)
8. [An optional dependency that guards a step](#8-an-optional-dependency-that-guards-a-step)
9. [A prediction under measurement](#9-a-prediction-under-measurement)
10. [A declared event is emitted](#10-a-declared-event-is-emitted)

## 1. Deferred scope has a seam

**Check:** in a design, a plan, a specification or a brief, list the scope it defers ("out",
"later", "only X for now"), and find for each item a named seam where it will plug in: an
interface, a profile or strategy, a data field not tied to one provider.

**Why:** without a seam, adding the deferred scope later is rework of what was built, not new
work behind an existing interface. Keep only the milestone's variant behind the seam; build none
of the deferred ones. Prefer data shapes that won't need migrating (`{ host, id }`, not a
provider-named field), and fail closed for anything no seam covers yet.

**Evidence:** a design deferred other code hosts but had its gates match one host's commands,
hosts and sign-in directly; adding a second host would have meant reworking the classifier, the
push rules and the data model. A host-profile seam was added before the code was built on.

## 2. Guard tests: narrow only the needle that collides

**Check:** when a guard test (one that scans code or text for forbidden forms) gives a false
positive, narrow it only at the needle that collides, and have the test prove that every needle
still catches sample forms of what it guards against.

**Why:** a narrowing that rewrites the whole pattern silently drops forms nobody was looking at,
and the test still passes.

**Evidence:** a narrowing the reviewer proposed for a guard test dropped the code-shaped forms
it had caught (argument arrays, environment keys); it was redone at the one colliding needle,
with sample forms for each.

## 3. Ask for edge tests

**Check:** for code that enforces a rule, ask for tests at its edges: a different working
directory, a nested configuration, an unusual but valid input.

**Why:** the happy path is what the generator tested; a defect that fails open sits at an edge.

**Evidence:** a review-requested test, running a git check from a subfolder, found two defects,
one failing open (a configuration read that skipped included files).

## 4. Path rules on case-insensitive file systems

**Check:** where a rule protects or matches paths by name, check the letter case. On a
case-insensitive file system (macOS's default), `.GIT/hooks/x` writes into `.git/`. Some path
functions keep the case as typed; others return the true case (in Node, `realpathSync` versus
`realpathSync.native`).

**Why:** a case-sensitive comparison lets the other spelling through, and that fails open.

**Evidence:** protected paths compared case-sensitively let `.GIT/hooks/…` through; a scratch
trial proved it in one command. A second comparison, of a pair's folders, failed open the same
way.

## 5. State changes against the lifecycle table

**Check:** for each new move of an entity's status, check it from every state the entity can be
in when the move fires, against the store's table of allowed moves.

**Why:** a refused move throws, and the step it was guarding is left undone, often failing open.

**Evidence:** a new pause on a sign-in mismatch was refused when the pair was already paused at
its usage limit, so nothing was held; the resume after it also dropped the limit's block.

## 6. "Denies everything", through the evaluation order

**Check:** when a design says something "denies everything" or "nothing can run", trace one call
of each kind through every path it can take, in the order the system evaluates them: hooks,
deny rules, allow rules, the permission mode, and only then the callback that was meant to deny.

**Why:** a denier consulted last never sees calls that an earlier step already allowed.

**Evidence:** a "deny-all" permission callback was consulted only for calls that would
otherwise ask; default-allowed tools, the user's allow rules and hook-allowed calls never reached
it. The design was changed to give those sessions no tools and explicit deny rules, with the
callback as a backstop.

## 7. A check's pass criteria against its success path

**Check:** before approving a check that runs a real mechanism, run its verdict on the expected
success path, including what the mechanism under test itself emits.

**Why:** a criterion such as "no tool ran" fails a working run when the mechanism delivers its
result through a tool, and a test that stubs the mechanism doesn't show it.

**Evidence:** a check passed only if no tool ran, but the structured output it was checking
arrives through a tool call; a working run would have read as failed. Its own test had listed
that tool only at start-up, not in the event stream.

## 8. An optional dependency that guards a step

**Check:** grep for guards of the form `if (deps.x && !(await deps.x(...)))` on any check a
design rule requires, and ask for the dependency to be required, or for the step to fail closed
when it is missing.

**Why:** a caller that doesn't wire the dependency skips the check entirely, and nothing says so.

**Evidence:** a send's sign-in check was optional in this way, so a caller without it sent with
no check, while an optional recorder beside it failed closed. The check was made required, and a
silent optional logger with it.

## 9. A prediction under measurement

**Check:** when a design labels items to predict something (what a human will do, say) and an
experiment measures that prediction, check that the label can vary on the items the measure
counts. Keep hard rules (actions reserved to the human) apart from the prediction.

**Why:** "fail closed" by labelling everything the cautious way buys no safety when nothing acts
on the label yet, and leaves the measure unable to show anything.

**Evidence:** a router policy draft labelled every reviewer block as needing the human, because
every block has a decision line, so the shadow measure would have shown no discrimination. The
policy was changed to predict the human's action, with the reserved gate kinds fixed apart.

## 10. A declared event is emitted

**Check:** when a design depends on an event, grep for the place that emits it, not its type or
its entry in an allowlist. For state the event signals, list every code path that changes that
state, and the event each sends; where several components handle the event, read each.

**Why:** an event can be declared, typed and allowlisted and still never sent, and every test
that stubs the sender passes.

**Evidence:** a "send ended" event was declared and allowlisted, with no emit anywhere in the
source, so the interface's working state could never end; a mapping of events to readers had
accepted it because every allowlisted event had a row.
