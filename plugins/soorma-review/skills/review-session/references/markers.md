<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# Markers: the fixed lines of a report and a block

A few lines in your reply have a fixed form, so that whatever carries the work, a human or a
harness, finds them without guessing: the verdict, the concerns and stops for the human, the
decision line, where the block starts, and a close-out. This file gives each one's form, place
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
