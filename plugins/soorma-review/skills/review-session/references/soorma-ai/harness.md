<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# The soorma harness (soorma-ccw)

soorma-ccw *(access-required)* holds the harness that runs a generator and a reviewer as a pair,
with the human's gates in an application. Its v1 is built as an AI-DLC initiative there
(`aidlc-docs/harness/agent-harness-v1/`). Details below are pinned at soorma-ccw `d442095`;
before relying on one, read the file at the repository's current main.

## What the harness reads from a review

The harness's router reads the markers this skill writes ([../markers.md](../markers.md)): its
requirement FR-24, and the dependency rows DEP-1 to DEP-6, in
`aidlc-docs/harness/agent-harness-v1/inception/requirements/requirements.md`.

- **The parser** (`harness/src/router/facts.ts`; `harness/references/router-policy.md` §2)
  counts a marker at a line's start, after optional spaces and `>`, outside code fences, matched
  case-sensitively. It also tolerates a whole-line `**` or `__` wrap, a list marker before
  `STOP`, and a note after the verdict's value. It reads `VERDICT:`, `STOP <n>:` and
  `CONCERN:` from the reviewer's report and block, the report's first, and `HUMAN DECISION:`
  from the block only. The skill's form is stricter than all of this, so the parser finds every
  marker the skill writes. Because the parser strips `>`, a marker quoted at a line's start
  counts as the reviewer's.
- **The block and the close-out** (`INSTRUCTION BLOCK:`, `CLOSE-OUT:`) are read by the reply
  splitter, `harness/src/pairs/split-reply.ts`, once it adopts them (its seam is BR-U6-SP-4). At
  `d442095` it takes the last fenced block as the block, and recognises no close-out. The
  skill's form keeps that rule true: the block is the last fence, with nothing after it. A
  close-out has no fence, so the splitter queues it as "no block", an empty draft for the human.
- **The meaning of `STOP <n>:`.** At `d442095`, DEP-3 describes it as "each stop in a block",
  and policy §2 weighs it as part of a block's plan, while policy §7 (trial pairs) treats any
  open STOP as the human's. The skill uses it only for the human's decisions before the block
  goes, as §7 reads it; check the current files for the harness's wording.
- **Merge and tag confirmations** (DEP-5; the binding in FR-14): a confirmed structured
  question that carries the exact command in the fixed form
  ([../markers.md](../markers.md#confirming-a-merge-or-a-tag)) grants that command once. A merge
  or tag with no matching grant is held, and confirmed at the command. The harness's grant code
  isn't among the files pinned here: check it against the form before relying on the binding.
- **The harness's own lines.** In an autonomous trial a block the router releases starts with
  two lines beginning `TRIAL AUTO-RELEASE:`, and the trial's opening prompt asks the reviewer
  for a `TRIAL GOAL MET:` line. Those are the harness's, not this skill's. Anchor on your block's
  own first line, never on the release lines (SKILL.md step 2).

## Blocks for work in soorma-ccw

These add to the generic clauses in [../block-clauses.md](../block-clauses.md), and are the
project's own:

- **The gate**: the repository's root check, with its package install logged before it runs,
  plus the harness's own check on the Node version the repository pins, run as one tracked
  background task. The root lock file shows no diff afterwards.
- **Licences**: new files under `harness/` and `scripts/` carry the FSL-1.1-ALv2 header.
  `ccw-lib` stays UNLICENSED, and any change to its code, its manifest or the root lock file is
  a stop.
- **Other repositories**: a soorma-ccw session edits nothing in assets, soorma-dev, soorma-prd,
  soorma-aidlc or the memory folder, and reads no soorma-dev checkout or plugin cache.
