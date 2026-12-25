<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# Markers: the fixed lines of a report and a block

A few lines in your reply have a fixed form, so that whatever carries the work, a human or a
harness, finds them without guessing: the verdict, the concerns and stops for the human, the
decision line, where the block starts, a close-out, and the question that confirms a merge or a
tag. This file gives each one's form, place
and meaning. SKILL.md steps 4 and 7 say when to write them; hazard 36 says why the form matters.

## The form, for every marker

- At the **start of its own line**, with nothing before it: no indent, list marker (`-`, `1.`),
  quote mark (`>`) or emphasis (`**`, `__`).
- **Exactly as shown**, in capitals, with one space after the colon. `STOP 3:` has one space
  before the number and the colon straight after it.
- **Outside any code fence** in the report. The block's lines are inside its own fence, and a
  block has no fence nested inside it.
- **Only for its meaning.** Never start a line with a marker you only mention or quote: write
  "at stop 3" or "the verdict was sound", or put the quoted text inside a fence. A quote mark
  doesn't protect it: a reader that tolerates `>` before a marker counts a quoted one as yours.

Readers may tolerate more than this (emphasis, a list marker, a note after the verdict). Write
the strict form anyway: it is the form every reader finds.

## In the report

| Line | Meaning | Where | How many |
|---|---|---|---|
| `VERDICT: sound` / `VERDICT: needs changes` / `VERDICT: blocked` | Your verdict on the generator's turn | The report's first line, the value alone; the reason goes on the next line | Exactly one |
| `CONCERN: <one line>` | A problem the human must look at before the generator goes on | Under *Problems*, on the line before the problem it heads | None or more |
| `STOP <n>: <the decision>` | A decision the human must make before the block goes, which your recommendation must not carry alone: design ambiguity, security, scope, or a departure from an earlier decision | Under *Decisions for the human*, before the decision it heads; `n` counts from 1 in each report | None or more |
| `CLOSE-OUT: <what finished, and where its final record is>` | The work is finished and nothing is left for the generator | On the line after the verdict's reason | At most one, and then the reply has no block |

Not a concern: a risk the human or the review has already accepted, or a choice that was the
generator's to make; report those without the marker. Not a stop: the generator's own next gate
(a stage approval its workflow asks for), which the block names in plain words ("stop at the
approval gate and report").

## In the block

| Line | Meaning | Where | How many |
|---|---|---|---|
| `INSTRUCTION BLOCK:` | The fenced block that follows is the block | Outside the fence, on the line just before the block's opening fence; the text after the colon, if any, is ignored | Exactly one, except in a close-out |
| `HUMAN DECISION: <answers>` | The human's decision, or your prefilled recommendation for the human to edit | Inside the block, after the verified state | At most one |

The block is the last thing in the reply: one fenced `text` block, no fence nested inside it,
and nothing after its closing fence. A close-out has no fenced block at all, not even a quoted
command: a reader looking for the block would take any fence as one.

A reader may take only your turn's last message as the reply. When a merge, a tag or an answer
to a side question comes between the report and the block, the last message carries the report
again, `VERDICT:` first, and the block (SKILL.md steps 5 and 7).

## The decision line's answers

Give each question an ID ending in `-Q<n>`: the generator's own (`FD3-Q2`), or one of the
review's (`RV12-Q1`), defined in the block with its options. Then:

- write each answer once, as `<ID> <option>`: `HUMAN DECISION: FD3-Q1 A; FD3-Q2 B; RV12-Q1 A`;
- use `;` only between answers, never inside one;
- cite an earlier decision outside the line, or by its ID alone: an earlier answer in
  parentheses, such as "(CG6-Q2 A)", reads as a new answer;
- end the line after the last answer: a trailing sentence becomes part of it.

A reader can then record each answer apart. A line it can't split is still kept whole, so
nothing is lost, but the per-answer record is.

## The reply's shape

~~~~text
VERDICT: needs changes
The tests pass, but the push never reached the remote; the block has the generator push and stop.

**What I checked**
- <evidence>

**Problems**
CONCERN: <one line the human must see before the generator goes on>
<the fix>

**Decisions for the human**
STOP 1: RV12-Q1, <the decision>. I recommend A, because <reason>.
RV12-Q2, <a decision your recommendation can carry>. I recommend B, because <reason>.

INSTRUCTION BLOCK:
```text
<distinctive first line>
...
HUMAN DECISION: RV12-Q1 A; RV12-Q2 B
...
```
~~~~

A close-out looks like this, and ends there:

~~~~text
VERDICT: sound
The records commit is on the base branch and every check passed.
CLOSE-OUT: the initiative is complete; its final record is <file> at <commit>.
~~~~

## Confirming a merge or a tag

Ask each merge or tag as a question of its own, after the report (SKILL.md step 5): a
structured question where the agent offers one (for Claude Code, AskUserQuestion), otherwise
the same lines in your reply, after the report, with the human answering by an option's label.
A harness that grants commands may bind its grant to the `COMMAND:` lines of the question the
human confirmed, and to nothing else.

**A merge.** The question's text is a sentence that summarises your report, then these lines,
with the `COMMAND:` line last and nothing after it:

```text
<a sentence summarising your report>
CONFIRM MERGE: <owner/repo>#<n> into <base>
HEAD: <the head commit you reviewed, full SHA>
CHECKLIST: 1 pass; 2 pass; 3 pass; 4 pass; 5 pass; 6 pass; 7 pass
COMMAND: gh pr merge <n> --repo <owner/repo> --merge --match-head-commit <full SHA>
```

- `CONFIRM MERGE:` names the PR by its full reference and the branch it merges into.
- `HEAD:` is the full SHA of the head you reviewed, which is the PR's head when you ask.
- `CHECKLIST:` gives step 5's items by number, each `pass` or `fail`, with a few words where
  they help: `2 pass (CLEAN)`, `5 pass ([])`.
- `COMMAND:` is the exact command. `--repo` makes it independent of the working directory, and
  `--match-head-commit` merges only the head you reviewed: if anything was pushed since, the
  merge fails rather than merging unreviewed work. It comes last, with nothing after it, so the
  command ends where the text ends, even where the lines run together.

Offer three options: the action, whose label starts `Merge #<n>` (marked recommended, in the
agent's own way, only when every item passed), `Request changes`, and `Hold`. If the agent asks
for a short header, use `Merge #<n>`.

**A tag.** The same shape, with the annotation's text shown in the report above the question,
and its two `COMMAND:` lines last, with nothing after them:

```text
<a sentence summarising your report>
CONFIRM TAG: <tag> in <owner/repo>
TARGET: <the merge commit it marks, full SHA>
CHECKLIST: merge verified; tree is the CI-tested tree; tag absent on the remote; message shown above
COMMAND: git tag -a <tag> -F <message file> <full SHA>
COMMAND: git push origin refs/tags/<tag>
```

Options: `Tag <tag>`, `Request changes`, `Hold`.

**Running it.** On the action, run each `COMMAND:` line exactly as written, in order, and
nothing else: no prefix, wrapper or environment assignment added, since a grant may match the
confirmed text byte for byte. Any other command needs a confirmation of its own.

**Line breaks, checked in two places only** (hazard 22). Claude Code's AskUserQuestion, in its
VS Code extension, keeps the line breaks in a question's text: a test question with the four
labelled lines showed them on separate lines. A harness that shows the question on a card of
its own kept them too, at the first merge asked there. The terminal interface and other agents
haven't been checked. So the labels still matter: each field starts with its label
(`CONFIRM MERGE:`, `HEAD:`, `CHECKLIST:`, `COMMAND:`), and the `COMMAND:` lines come last, so
the question still reads, and each field can still be found by its label, if the lines run
together. Where the agent or its interface hasn't been checked, look at how the question shows
at its first use, and record what you see.

**Other code hosts.** The lines don't depend on the host. Only the `COMMAND:` lines do: give the
host's own command for the merge or the tag.
