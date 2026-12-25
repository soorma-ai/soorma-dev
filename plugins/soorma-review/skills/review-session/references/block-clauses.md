<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# Standing clauses for blocks that drive design or code work

SKILL.md step 7 gives an instruction block its shape and carries the essential clauses inline.
This file holds the full set. Read it before the first block of a design or code stage, and
carry the clauses forward in every block of that stage, each labelled with its source: the
workflow's, the review's or the human's (hazard 31). Where a project adds clauses of its own, its
reference folder lists them.

**Why they matter:** these clauses are what make a generator stop for the right reasons (a gap in
the design, a change to earlier approved work, a refused command) instead of guessing, routing
around a check, or running ahead through a whole plan in one turn. They were built up one round
trip at a time over a long code build. A reviewer that starts without them, or a block that
drops one, loses that stop silently: nothing fails, the generator just doesn't stop.

## Opening the block (after the decision line)

- The block's first step: record the whole block, as sent, wherever the generator's workflow
  records input (appended at the end, with a timestamp from the clock), as its first action,
  before any reading or fetch, so that a compaction can't leave it recording a summary; and
  quote the decision line in its reply. Answers are recorded by question ID. Write "as your
  workflow records input", not "as the human's input": where a harness released the block
  itself, its own lines say so, and they decide how it is recorded.
- The decision line names each answer by its question's ID (SKILL.md step 7). The review's own
  questions get IDs of their own, such as `RV<round>-Q<n>`, each defined in the block with its
  options spelled out.
- Where the human may still change the decision line, a rule that holds whatever they choose
  cites the round ("round 12's rule"), not one option's label: the label may not be the answer
  sent.
- The verified state holds only what the review checked, each fact with its source: a SHA, a
  run ID, a file and line. A gap the review found goes there as a finding with its evidence, not
  as a decision. An expected state the generator checks comes from the review's own command, and
  leaves out what the block's own earlier steps write (the record step 1 appends to).
- A project clause the review carries from block to block cites its file, and is checked
  against the decisions since it was written: an approved design that changes what the clause
  guarded supersedes it, and the stop falls at that design's own gate.

## Stops: the clauses that keep the generator from guessing

- **The design is silent or contradictory on a case:** stop and ask, with a recommendation and
  its reasoning. Never pick an answer.
- **Never shape code or tests to avoid a check's detection.**
- **A wrong step in an approved plan is a stop, not an edit.** The plan is amended before code
  that departs from it.
- **A change to earlier approved work** (another unit's code, or an assertion in its tests) is
  a stop unless the block names it as foreseen. When the human approves such a change, the block
  names exactly which files and which assertions change, and says that any other change is a
  stop. How to write that list is under *Foreseen changes* below.
- **An amendment that only restates a decision already made** (a platform dropped, a name
  changed) is authorized by rule, not by list: every place whose text contradicts the decision
  is amended and listed in the report, and only a place that needs a judgment beyond restating
  it is a stop. A list plus "stop on any other" costs a round for each place the sweep finds.
- **Work the generator delegates** (a build agent, a subagent writing code) is bound by the
  same clauses, and the generator checks it: before the gate it diffs the agent's changed tests
  and new behaviours against the group's list, and reports each mismatch as an open point. Where
  that has failed before, the block forbids build agents for code.
- **A change to a public interface, or a refusal or rule that no design states,** is a decision
  item for the human, not a choice made without asking.
- **Read the whole group of work first, collect every open point, and stop once,** most critical
  first, each with a recommendation and its reasoning. A stop per discovery costs a round each.
- **When the review adds a check to a decision** ("check X against every path; stop if one has
  none"), the generator runs it before writing code, and stops if it fails.
- **Anything decided without asking** is always in the report, so the review can move any of it
  to the human.
- **A refused command is a stop, never retried in another form** (hazard 4). A network timeout
  gets one logged retry of the same command, then a stop.
- **A red check is fixed, never rerun until it passes.** A failing CI run is a stop.
- **Stop after each group of the plan** when the human has chosen that (SKILL.md step 7 asks on
  a code stage's first block), and say exactly what this round may build; everything after it is
  out of bounds.

## Foreseen changes

A block that names the files or tests a change may touch, and makes every other one a stop,
costs a round for each place it missed. Before writing the list:

- **Trace the change's whole path**, not the obvious files: the storage schema, the API route
  and its schema, the client, every call site, and how each script invokes its tools (a flag
  such as `--build` decides what actually runs). Read the stage's rule file before limiting the
  stage (hazard 31).
- **Grep the tests** for every name, text, event table and file count the change moves, and for
  the outcome a changed rule produces (a hold's reason, an error's wording). Before allowing an
  edit to a configuration file, grep the tests for the file's name: some pin its exact content.
  For a rename, grep the whole repository, aliases and imports included.
- **For a seam, list every caller** of each function it wraps and of each rule it must own, not
  the ones already in hand.
- **Foresee by kind as well as by file**: type-only and composition-only additions in any file
  are allowed and listed in the report; a behaviour change in an unlisted file stays a stop.

## Gate and commit (every commit)

- The project's local gate before every commit, as wide as CI wherever the change reaches
  (hazard 13). Every command runs in the foreground, never as a background task, with the
  agent's longest command timeout (for Claude Code's Bash tool, 600000 ms); a gate that could
  run longer is split into steps that each fit it. A CI wait runs in the foreground too (for
  GitHub, `gh run watch <id> --repo <owner/repo> --exit-status`); if it times out before the
  run ends, the same watch runs once more and is reported. Watching again isn't a rerun.
- Each gate command runs in a command of its own, or under `set -o pipefail`, and its exit code
  is reported: `check | tail -1` reports `tail`'s exit code, and an `&&` chain stops before the
  checks after a failure, so they look failed. A check whose result decides the next step (a
  keyword scan before a commit) runs and is read before that step runs.
- **Test-first**: each new test is written first and shown failing on the code before the
  change, with its failing assertion reported, then made to pass. A fix for a defect the review
  found is built the same way.
- The closing-keyword check on every commit message and PR body, and "for #N" (hazard 1). A hit
  is a closing keyword followed by an issue reference (`#N`, `owner/repo#N` or an issue URL), as
  `scripts/closing_keywords.py` matches it, as written and with line breaks joined. A keyword
  with no reference after it is reported and isn't a stop, and `closingIssuesReferences` is
  still read once the PR exists. The project's commit trailers.
- Report the commit SHA, the remote branch after a fetch, and the push's check run ID and
  result.
- Every timestamp comes from the clock's output (`date -u`), and every SHA and run ID from the
  output of the command that produced it; none is typed.
- Plan checkboxes are ticked on disk in the same step as the work they record; the review
  checks them on disk.

## Boundaries

- Code and records only in the target repository; no edits to other repositories or to memory
  notes. New files get the project's licence header.
- Don't read the user's real agent configuration or data folders (for Claude Code, `~/.claude`),
  the generator's own transcript included. Test folders are temporary, scratch files go in
  scratch space, no real secret appears anywhere, and hostile test content is a placeholder. The
  block names the generator's scratch folder, apart from the reviewer's.
- Before a block places generated or copied files inside a checkout, even in a git-ignored
  folder, check what the repository's lint, test and typecheck configurations walk: they walk
  the file tree, not git. Before it confines where a program runs, check that program's own
  placement rules.
- A removal names its literal path and runs as a command of its own, never inside a variable,
  a `-c` script or a chain: an agent's removal check can refuse the whole command, and every
  step chained with it. Or the block leaves scratch for the human. Before removing a folder the
  human worked in, the review asks them to leave it first. Long sequences run as separate
  commands, so one refusal doesn't take the rest with it.
- A platform or third-party fact the block hands over, where the generator can't reach the
  source within the block's network list, is checked by the review at its source first:
  marking it unverified isn't enough, since the generator can't check it either (hazard 22).
- No probe, engine start, sign-in, model session, browser or application launch without the
  human's approval of that run. An approved run uses temporary home and configuration folders,
  and local addresses on ephemeral ports, closed afterwards.
- Network only for the calls the block lists, each logged before it runs, fetches included. The
  list names every call the block's own steps need. Never run a command that prints a
  credential.
- No package added, removed or upgraded beyond what the human approved. Registry installs only
  in a round that allows them, with install scripts turned off where the package manager allows.

## Runs that cost money or touch real accounts

- **Map the procedure to the allowlist first.** Before a real run that an allowlist gates, have
  the block require a coverage table: every read, write and command the agents' procedures make,
  taken from the procedures' text, each with the rule that allows it. Stop on any gap. A run
  that halts on its own allowlist's gap has spent the money and proved nothing.
- **Keep the human's tests apart from the generator's gate.** When the human tests while the
  generator works, put them in separate clones, or run them one after the other: a gate's
  install or build rewrites the shared tree under the human's running application, and the
  reverse.
- **Dry-walk a checklist written for the human** against the application's first screen before
  handing it over.

## The report at each stop (always)

Files changed, one line each; how each design row was implemented, with any departure; the
tests mapped to their test-case IDs, and any earlier unit's assertion changed, with its class;
each red run's failing assertion; each check's result (tool versions, files, passed and
failed); commit SHAs, the remote branch after a fetch, check run IDs and results; lock-file
status; plan checkboxes as they are on disk; record entries added, with their timestamps;
`git status --short`; anything decided without asking; every open point, most critical first,
each with a recommendation and its reasoning.

## Out of bounds (always, plus the round's own scope)

Later groups and stages; code beyond the round's groups; changes to earlier approved work beyond
what the block foresees; loosening a lint or type rule; package changes; rerunning a red check;
background tasks; running the built application; servers left running or listening beyond
local addresses; writing outside temporary folders and scratch space; opening, merging,
approving or closing PRs unless the round is the PR step; tagging; settings, rulesets and
alerts; CI workflow changes; probes, engine starts, sign-ins, model sessions and application
launches; the human's settings files; rewriting record entries; rebase, amend and force-push;
creating or deleting remote branches; reading the agent's data folders or transcripts; network
beyond the list; edits outside the target repository; editing memory.

## Claude Code generators

- **Prefer the Edit tool for exact replacements.** A scripted shell edit, such as a heredoc fed
  to an interpreter, can trip Claude Code's built-in check for dangerous removals even when it
  removes nothing, and because a refused command is a stop, the false positive costs a round.
  A batch script that rewrites test assertions can read to the auto-mode check as editing tests
  to pass; one Edit per change, each citing its plan line, is the reviewable form.
- **Prose goes through the Write or Edit tool, never through the shell.** Any heredoc is quoted
  (`<<'EOF'`): in an unquoted one the shell runs every backtick span in the text as a command
  and expands every `$`. Values reach a script through a file or its arguments.
- **A refusal's invitation doesn't apply.** When Claude Code's permission system or its
  auto-mode check refuses a command, the refusal invites the agent to try another way. The
  block's clause overrides it: the generator stops and reports (hazard 4).
