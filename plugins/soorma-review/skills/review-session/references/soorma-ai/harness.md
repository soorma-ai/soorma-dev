<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# The soorma harness (soorma-ccw)

soorma-ccw *(access-required)* holds ccw-lib, the Claude Code session library at its root, and
the harness under `harness/`, which runs a generator and a reviewer as a pair, with the human's
gates in an application. The harness is built as AI-DLC initiatives under `aidlc-docs/harness/`
(v1 in `agent-harness-v1/`). Details below are pinned at soorma-ccw `ac80b60`; before relying on
one, read the file at the repository's current main.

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
  splitter, `harness/src/pairs/split-reply.ts`, once it adopts them (its seam is BR-U6-SP-4).
  At `ac80b60` it still takes the last fenced block of the reviewer's final message as the
  block, recognises no close-out, and leaves a reply unsplit when a `HUMAN DECISION:` line
  follows the last fence. The skill's form keeps that rule true: the block is the last fence,
  with nothing after it. A close-out has no fence, so the splitter queues it as "no block", an
  empty draft for the human. Because only the final message is read, a report written before a
  merge or a side answer is lost unless the last message repeats it (SKILL.md steps 5 and 7).
- **The meaning of `STOP <n>:`.** DEP-3 (amended 2026-12-09, as published) and policy §2 read
  it as the skill does: a decision the human makes before the block goes. Policy §7 (trial
  pairs) makes any open STOP or CONCERN `needs-human`.
- **Merge and tag confirmations** (DEP-5; BR-U3-GR-1; `harness/src/gates/index.ts`,
  `dep5MergeForm`, `dep5TagForm` and `grantFromQuestion`): a confirmed structured question in
  the fixed form ([../markers.md](../markers.md#confirming-a-merge-or-a-tag)) grants its
  command once. The parser requires, exactly:
  - the reviewer's main thread asked it, as the call's only question, not multi-select;
  - `CONFIRM MERGE:`, `HEAD:`, `CHECKLIST:` and `COMMAND:` once each, in that order, with
    `COMMAND:` the last line;
  - every CHECKLIST item reading `<n> pass`, with an optional note in parentheses;
  - the COMMAND `gh pr merge <n> --repo <owner/repo> --merge --match-head-commit <full SHA>`,
    naming the PR, repository and SHA of the lines above it;
  - the answer `Merge #<n>`, or a label starting `Merge #<n> `;
  - for a tag, `CONFIRM TAG:`, `TARGET:`, the fixed CHECKLIST text and the two COMMAND lines
    last, answered `Tag <tag>` or a label starting with it. Only the push is granted, and only
    while `origin` is CONFIRM TAG's repository and the local tag peels to TARGET.

  Any departure (a prefix on the command, a reworded CHECKLIST, a line after COMMAND) makes no
  grant: the merge or tag is then held, and confirmed at the command a second time.
- **Background commands.** The harness's gate rewrites a background Bash call to the
  foreground, with its timeout capped at 600 000 ms (`harness/src/gates/classify.ts`), so a
  block's foreground clause matches what the harness enforces.
- **The harness's own lines.** In an autonomous trial a block the router releases starts with
  lines beginning `TRIAL AUTO-RELEASE:`, which the router adds (`harness/src/shared/trial.ts`;
  `harness/references/trial-rules.ts`), and the trial's rules ask the reviewer for a
  `TRIAL GOAL MET:` line. Those are the harness's, not this skill's: never write the release
  lines into your block, and anchor on your block's own first line, never on them (SKILL.md
  step 2). The generator records a router-released block as the release lines direct.

## Blocks for work in soorma-ccw

These add to the generic clauses in [../block-clauses.md](../block-clauses.md), and are the
project's own:

- **The gate**: the repository's root check (`npm run check`, which also builds and checks the
  harness), with its package install logged before it runs, plus the harness's own check on the
  Node version CI pins. Each runs in the foreground, split into steps that fit the command
  timeout. The root lock file shows no diff afterwards.
- **Licences**: new files under `harness/` and `scripts/` carry the FSL-1.1-ALv2 header. ccw-lib,
  the root package (`@soorma-ai/ccw-lib`), is Apache-2.0 at `ac80b60`, and its files carry an
  Apache-2.0 header. A change to ccw-lib's public interface, its manifest or the root lock file
  is a stop unless the block foresees it. This clause once read "ccw-lib stays UNLICENSED"; an
  approved initiative changed that, and a clause carried past such a decision forces a stop by
  design (block-clauses.md, *Opening the block*).
- **Other repositories**: a soorma-ccw session edits nothing in assets, soorma-dev, soorma-prd,
  soorma-aidlc or the memory folder, and reads no soorma-dev checkout or plugin cache.
