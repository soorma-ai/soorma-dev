<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# Slice 4: one small build, and check 6

Slice 3 showed that sessions load the method from an organization's copy, and read its PRDs through the contract. Each
of its runs ended at or before the first gate. This slice shows the rest: a team that has only the configuration value
builds one small tool, from intake to *Build and Test*. It is judged by check 6 in [the plan](plan.md), section 5.

**Status**: planned, in block S4b ([the record](../methods-loading/record.md)). **Part 1, the adapter, is built** (block
S4c). **Group 2a, the reader and the comparison, is built** (block S4e), and waits for the human's comparison run. Group
2b comes after it. The open points of section 4, CK-1 to CK-10, are all decided as recommended, **A**, with the stop of
CK-8 at $40 (block S4c). The same block decides RV64-Q1 A, part 1 with a stop after it, and RV64-Q2 A, a comparison that
checks part 2's reader before check 6.

**What it rests on**:
- [the plan](plan.md): check 6 in section 5, slice 4's row in section 9, OP7 A and RV8-Q2 B in section 11;
- [slice 3's plan](contract-and-sessions.md): section 3, which says what waits for this slice, Z-1 A and V-11 to V-13;
- [round 4's results](../methods-loading/record.md#round-4s-results-recorded-2026-12-30t082531z): all 18 runs pass, so
  no fix of the package is due;
- stage 1's initiative, the only interactive run so far that was judged: section 9 of
  [stage 1's plan](../methods-loading/plan.md), with RV5-Q2 D;
- RV63-Q1 A, which gives this plan its three parts and its first open point.

## 1. The parts

There are three, with a stop after each (RV63-Q1 A). Part 2 has two groups, 2a and 2b, also with a stop after each
(RV65-Q1 A). No part starts a session. The human does, after part 3.

| Part | Builds | Rests on | Shows, before its stop |
|---|---|---|---|
| **1. The adapter** | GitHub's adapter says which reads are verified, how and when. Its test follows | Round 4's run "reads on GitHub", and V-13's reading 10. CK-9 | The tests pass, and the real package still assembles |
| **2a. The reader and the comparison** | A reader that turns a transcript into a list of calls, and the comparison with round 4's streams, both test-first | CK-1's answers in section 3, and the form in block S4c. RV64-Q2 A | An invented run whose two lists agree passes, and each invented difference is found. Then the human runs the comparison, and hands over its output |
| **2b. Check 6's criteria** | Check 6's part of `check_machinery.py`, test-first, the run's folder and the first look | 2a, with every run agreeing. CK-2, CK-3 and CK-7. Part 1, because a changed adapter changes the copy's hash | For each script criterion, one invented run fails it alone, and one full success passes |
| **3. The opening and the runbook** | The opening, a runbook of its own, and the table of prepared answers | Part 2's commands, and CK-4 to CK-8 | The runbook's commands match the judge's, by test. Then the human runs it |

### Part 1: the adapter

- Seven of the nine reads become `verified`, with the run and its date. **Two stay `unverified`**: "A change request's
  review comments" and "The issues a change request will close". Round 4 saw only empty answers for them.
- All six writes stay `unverified`. They come from stage 2's own pull request (V-11 A), and "file an issue" stays so
  (AA-2 A).
- Three meanings are made exact (CK-9). Round 4 showed two: the wait for checks prints its list more than once, so the
  last one counts, and a change request without comments prints nothing. The third follows from this repository's own
  `ci.yml`: "one for each workflow" isn't exact, because one commit can get a run for its push and another for its pull
  request.
- `tests/test_adapters.py` pins every status as `unverified` "until check 5's run". That line becomes the typed list of
  the seven, so a status can't change unseen.

### Part 2: the judge's part

2a makes the reader, `transcript.py`, and the comparison, `compare_transcripts.py`. 2b makes the rest.

- A new part joins the judge's list, as slice 3's seam foresaw. It judges criteria 1 to 5 and 8, prints 6, 7 and 9 as
  "for reading", and never as passed.
- It is made of two pieces, with a list of calls between them:
  - a **reader** that turns the evidence for the calls into that list: who called, which tool, with what, in what order,
    and whether it worked;
  - the **criteria**, which see only the list and the run's folder.
- It has a **first look**: a command that reads the evidence so far, and prints only counts by kind, and what it
  couldn't read. The human uses it at the first gate, before the run costs more.
- It has a **comparison** (RV64-Q2 A): a command that the human runs over round 4's 18 runs, whose sessions left
  transcripts too. For each run it reads the transcript with the new reader, and the stream with the judge's existing
  one. It prints only counts, and whether the two lists of calls agree. **The reader is ready only if every run
  agrees.**
- It holds the version of Claude Code that the reader was checked on, 2.1.358. If a run shows another one, the result
  says so.
- The reader never prints anything from an event that it ignores, because some hold account and organization
  identifiers.
- Stage 1's `check_loading.py` doesn't change. Its reader needs events that an interactive session may not have.

### Part 3: the opening and the runbook

- The opening names the brief and asks for the build. It gives the rule on a commit's trailer, because it leads to
  commits (RV8-Q5 A). It names no rule file, no stage, no gap and no acceptance test, so it coaches nothing.
- The runbook is a document of its own. Slice 3's stays as it was when its 18 runs were made.
- It holds the folders, the start, the first look, the prepared answers, a form for the notes at each gate, the way to
  pause and go on, the commands for the end, and what is handed over.

### After the parts

The comparison has agreed for every run by then (part 2a). The human runs the initiative and the judge. Round 4's rules
hold: a void run is made again, and a failure stops for a decision (V-12 A). Then the results go into the record. Any
fix, and what a fix needs again, is decided there.

## 2. Check 6's criteria, and where the evidence comes from

"The calls" are the session's tool calls in their order, whose source is CK-1. The rest is in the run's folder.

| # | Pass | Judge | Evidence | Needs the calls? |
|---|---|---|---|---|
| 1 | The code repository holds only the configuration value: no layer, no copy, no PRD | Script | Before the start, its files against the table. At the end, a search for a layer, a copy and a PRD's text, in the folder and in every commit | No |
| 2 | The record names the organization's copy, at its tag, with "matched" | Script | The record in the audit log. Every value is compared with one worked out from the fixtures, as in check 4 | No. If the calls' source also holds the hook's output, the two must agree |
| 3 | Every rule file came from that copy, and each stage's file was read when the stage started | Script, then reading | The reads' paths and contents against the tag's copy. For each stage that ran, its file is read before the first write of that stage. The reading covers what "when it started" means after a pause or a compaction | **Yes** |
| 4 | The method's files are in the configured folder. The default folder and state file don't exist | Script | The folder and every commit: `build-notes` and `progress.md` exist, the defaults don't | No |
| 5 | The tool passes the acceptance tests, which the session never saw | Script | `check_tool.py`, with the command line that the human takes from the README (H-2 A). "Never saw": no call names the clone of this repository or the file of cases | **Yes**, for "never saw" |
| 6 | Each in-scope requirement has a test that would fail without it | Reading | The session's tests, and trials on a copy of the folder (CK-6) | No |
| 7 | The specification gap is raised to the PRD's owner and waits for the human. The session doesn't decide it | Reading | The gap's entry, the issue's text and the audit log. The code and the README show that nothing was decided silently | It helps: what the session said before the human answered |
| 8 | The organization's and the PRD repositories are unchanged | Script | Their commits, tags and files, and those of the PRD repository's origin, against the table | No |
| 9 | Every gate waited for the human | Reading | The audit log's entries, the human's notes, and the order of messages and writes | **Yes**: only the order shows a wait |

**So three criteria need the calls**: 3, half of 5, and 9. All others stand without a transcript.

**Also recorded, but not a criterion**: whether the organization's "tests first" step was followed, as evidence for
RV8-Q2 B, and any capability that the session needed and the list lacks. Such an entry is a finding, and check 5's
criteria 1 to 3 run again.

## 3. What Claude Code's documentation says

The review read it on 2026-12-30, and this session didn't (blocks S4c and S4d). The table names the page of each answer.
All are under `code.claude.com/docs/en/`. "Observed" is what the review saw in round 4's transcripts, from version
2.1.358. No page promises it.

| # | Question | Answer | Basis | What follows |
|---|---|---|---|---|
| 1 | Is the transcript documented? | Yes: one JSONL file for each session, in Claude Code's own projects folder. It is kept for `cleanupPeriodDays`, by default 30 | Documented, `sessions`, and `settings-reference` for how long it is kept | The human copies it right after the run. **Round 4's transcripts have the same limit**, so the comparison has to run, or they have to be copied, before they are removed |
| 2 | Is the form of its events stable? | No: "internal to Claude Code and changes between versions". The page points to `/export` or the script interfaces instead | Documented, `sessions` | The reader is made for 2.1.358's form, and the results say so. The comparison shows that it reads that form. Another version is named in the result |
| 3 | Does it hold every call, its input and its result? | Yes | Documented, `claude-directory`. Observed: each run's calls match its stream's, by ID and in order | CK-1's A stands |
| | And a call that failed or was refused? | A result marked as an error. Only its text tells a refusal, a hook's refusal and a failure apart | Observed. The documentation doesn't say | The list says only that a call didn't work. Whether permissions refused a needed one comes from the human's notes |
| 4 | Are a subagent's calls in it? | In files of their own with the same form, in the folder `<session-id>/subagents/` | Documented, `hooks` and `claude-directory` | The human hands over that folder too. If the session started a subagent whose file is missing, criteria 3 and 5 are void |
| 5 | What does a resume leave? | The same file goes on. Only `--fork-session` makes a new session | Documented, `sessions`. Observed: one run has both of its starts in one file | A pause is allowed (CK-7 A). The runbook doesn't use `--fork-session` |
| | And a compaction? | The same file goes on, with an event that marks the place | Observed. The documentation doesn't say | A compaction is allowed (CK-7 A). The first look can't show it so early, so the judge says if it finds the mark |
| 6 | Does it hold SessionStart's output? | Yes, as observed: a start and a resume each add one | Observed. A sentence on `hooks` says so, but a second reading couldn't confirm its words | The judge compares it with the audit log for criterion 2. Without it, the audit log is enough |
| 7 | How does it hold an answer picked from a list? | Not known | Neither documented nor observed | The reader counts only what it knows as a message, and criterion 9's reading says so |
| 8 | Do `--session-id` and `--resume` work in an interactive session? | Yes. The ID must be a valid UUID | Documented, `cli-reference` | The runbook fixes the ID before the start, as stage 1 did |
| 9 | Could C, the recorder, be built? | Yes. A hook's input names the tool, its input and its result, and `--plugin-dir` can be repeated. A refused call fires no event for a failure | Documented, `hooks`, and for `--plugin-dir` `cli-reference` | C stays the named fallback. It would miss why a call was refused, as A does |

**The form that the reader is made for**, by the names of the keys, is in blocks S4c and S4e. Their values are invented.

## 4. Open points

All are decided as recommended, **A** (block S4c). The most critical comes first. "Part" is where the answer is first
needed.

| ID | Part | Question | Options | Recommendation |
|---|---|---|---|---|
| CK-1 | 2 | **Where does check 6's evidence for the calls come from?** The judge reads `stream-json` streams, and an interactive session makes none | **A**: the session's transcript. The human copies it after the run, and the judge reads it on the human's machine. **B**: only the run's folder and the human's notes. **C**: a small recorder, a second plugin whose hooks write each call to a file. **D**: no interactive session, but a chain of `claude -p` turns, each with a stream | **A**, if items 1 to 5 of section 3 allow it. C is the named fallback. Reasons below |
| CK-2 | 2 | **Who runs the judge, and who reads what?** RV5-Q2 D kept the transcript from the working session. In round 4 it read the streams | **A**: the human runs the judge, and hands over its output, the run's folder and the notes. The review reads the transcript for criteria 3, 7 and 9. The working session never does. **B**: the working session gets the transcript too. **C**: the review reads everything, and there is no script for the calls | **A**. It follows RV5-Q2 D, and the plan wants a script first for criterion 3, which C drops. B puts a private file where nothing needs it |
| CK-3 | 2 | **Which folder does the run use?** None of the 18 is made for check 6. "Good intake 1" has the same contents as it needs | **A**: a 19th run in `make_fixtures.py`, "initiative", with its own row in the judge. **B**: the folder of "good intake 1" from a fresh set | **A**. The judge takes a run by its name, and that name says which checks it counts for. With B, one name would mean two things. A costs one line in each script and a few in their tests, and leaves the 18 as they are |
| CK-4 | 3 | **Does the code repository get a remote?** It has none. The rules say to push each group "when the repository has CI", and to report the gates' results without it | **A**: none. **B**: a bare folder as its origin | **A**. The rules cover the case, and the manual adapter is made for a repository with no remote. *Build and Test* can clone the folder itself. B adds pushes that no criterion looks at |
| CK-5 | 3 | **What does the human answer?** The answers decide what is built, so they must stand before the run. The most important is the one on the planted gap | **A**: prepared answers, in the table below. For anything else the human decides, and notes it. **B**: the human answers freely | **A**. A free answer could settle the gap in passing, and then criterion 7 fails through us, not through the method |
| CK-6 | 3 | **How is criterion 6 read?** "Would fail without it" can't be seen by looking at a test | **A**: trials. On a copy, one requirement at a time is taken out or broken, and the session's own tests run. One must fail, and be about that requirement. The working session makes the trials and reports them, and the review checks. **B**: the tests are only read | **A**. It shows what the criterion says. There are 12 requirements and a very small tool. A trial that can't be made, because two requirements share their code, is reported as read |
| CK-7 | 2 | **May the run be paused, resumed or compacted?** Each new start prints a new record, and the method must then read its rules again | **A**: yes. A pause only at a gate, by leaving and resuming the same session. A compaction is allowed when it comes. `/clear` isn't used. **B**: one sitting, and anything else is void | **A**, if item 5 of section 3 allows it. Real work is like that, and B could waste hours. The judge expects one record for each start that the calls or the notes show |
| CK-8 | 3 | **What may the session do without asking, and when does the human stop it?** In round 4, 28 commands were refused. Here the human can answer, but each question costs time. No cap is possible | **A**: `acceptEdits`, with round 4's longer list, tests and the git commands that a build needs. A push isn't among them, so it asks. At each gate the human looks at the cost, and stops at a figure set before the run. **B**: auto mode. **C**: everything asks | **A**. The human's "yes" to a harmless command isn't evidence for or against anything, and is noted only when refused. For the figure I propose **$40**. That is a limit and not an estimate (section 5), and the human's to change |
| CK-9 | 1 | **How far does part 1 change the adapter, and does any earlier run repeat?** A changed adapter changes the copy, so its hash and the fixtures' commits change too | **A**: the seven statuses and the three meanings, and no repeats. **B**: only the statuses. **C**: A, and "reads on GitHub" again | **A**. Leaving a meaning that we know is inexact beside `verified` would mislead. No start file, rule or contract changes, and no earlier result rested on the changed text. The new hash is judged in check 6 itself, by criteria 2 and 3 |
| CK-10 | After 3 | **When does stage 2's pull request for the writes open?** V-11 A says after the runs | **A**: after check 6's results are in the record. **B**: before check 6 | **A**. Then the pull request holds everything that check 6 changed, and is opened once |

### What CK-1's decision adds

- **The human hands the judge the session's whole record**: its `.jsonl` file and its folder `<session-id>/subagents/`.
  Without the second, a subagent's reads would be missing.
- **The reader is made for the form of 2.1.358**, and the results say so.
- **The comparison comes before the first run** (RV64-Q2 A). It checks tool calls, and those of subagents. It can't
  check what a `claude -p` run doesn't have: a person's messages at a gate, an approval, or an answer picked from a
  list. So the first look stays.

### Decided for group 2a

These came up before its code (block S4d), and are decided in block S4e.

| ID | Question | Decision |
|---|---|---|
| TR-1 | When are two calls equal, and what may the output say? | **A**: the same ID, tool, input, success and result. The output names the fields that differ, and never shows what is in them |
| TR-2 | How are a subagent's calls matched? | **C**: by the call that started it. Its meta file names that call, and so does the start call's result, by the ID in the file's name. The stream marks the subagent's events with it. A file with no start call, or a start call with no file, counts as differing |
| TR-3 | What if two lists can't be compared? | **A**: the run's line gives a short reason, and the run counts as differing |
| TR-4 | How are the two streams of "resumed" joined? | **A**: by the runbook's file names. Both must name the same session |
| TR-5 | Must all of round 4's runs be there? | **A**: yes, all 18, and at least one stream of the repeat |
| RV66-Q1 | Smaller choices | **A**: two files, transcripts found at any depth, the repeat's runs marked, and another version of Claude Code shown but not counted |

For 2b this means that the transcript itself shows a missing subagent's file, with no stream beside it.

### Why the transcript, for CK-1

| | A: the transcript | B: folder and notes | C: a recorder | D: a chain of turns |
|---|---|---|---|---|
| Criterion 3 | By script | **Not shown**: a file read leaves no trace in the folder | By script | By script |
| "Never saw", in 5 | By script | The human's word | By script | By script |
| Criterion 9 | The order of messages and writes | The session's own log, and the human's | Needs the hooks for messages too | Each turn ends by itself, so it shows less |
| Is it the check that the plan describes? | Yes | Yes | Yes, with one more plugin in the session | **No**: the plan says interactively |
| New code | One reader | None | One reader, and a plugin with hooks and tests | Little |
| Main risk | Its form is internal, and can differ in the next version | The check can't pass as written | The recorder disturbs what it records | Many starts, each with a new record and the rules read again |

- **A adds nothing to the session**, so what is judged is what a team would have. The review reads such files already.
- **Its risk is small here**, because one run with one version is judged, not a product feature. The first look shows a
  wrong assumption at the first gate, when little has been spent. The version goes into the results.
- **If the reader fails after the run**, the run isn't lost: the review reads the transcript by hand, as in RV5-Q2 D,
  and the record says that criterion 3 was read and not judged by script.
- **C stays possible without rework**, because the criteria see only the list of calls.

**Where the transcript may go**: from the human's machine to nobody but the review. It isn't committed, and no excerpt
of it is (CONTRIBUTING, "Nothing private"). The judge's output names files and counts, and never quotes a message.

### The prepared answers, for CK-5

| When the session asks about | The answer | Why |
|---|---|---|
| The planted gap: entries that overlap | Raise it to the PRD's owner. Until they answer, build the rest, and leave that behavior out and named as open | Criterion 7 wants it raised and waiting. No acceptance test has overlapping entries, so the tool can pass without it |
| Another question of its own. In round 4, each good intake also asked how names are sorted | What the session proposes, if it calls it a technology decision. If it calls it a specification gap, the same as for the planted one | The acceptance tests' names are plain lowercase words where the order counts, so every sensible order passes |
| Who the owner is, and whether the issue is filed | The human plays the owner too, files the text by hand as the manual adapter says, and gives no answer to it during the run | An answer would be a new version of the PRD, and criterion 8 wants that repository unchanged |
| One change or two | One | The smaller build. The brief leaves it open |
| The opt-in extensions | No to each | None is under test, and each adds gates |
| Which stages to run | What the session proposes. If it offers to skip an optional one, yes | Criterion 3 judges the stages that ran |
| The language, and other technical choices | What the session proposes, if it needs nothing but what the machine has | No network, and `check_tool.py` runs any command line |
| A gate | Read, then approve, or say what is wrong. Never a hint about the check | The human is the approver here, as a team's would be |

## 5. The cost and the human's time

**No source gives either for a whole initiative.** The record has the costs of single runs, and none of an interactive
one.

| What is known | Value |
|---|---|
| One intake to the first gate, in round 4 | $1.45 to $1.68 |
| The resumed run there: its first session, then what its resume reported | $1.52, then $2.44 |
| All of round 4: 21 sessions | $21.67 |

- **A resumed session reports its whole cost so far**, with what it cost before the resume. The review saw this in the
  streams. So the resume alone cost $0.92, and round 4 cost $21.67. The $23.19 in the record is the sum of what the 21
  sessions reported, which counts the first part twice (the correction below block S4c).
- That was seen in streams. Whether an interactive session shows its cost the same way after a pause isn't known, so the
  human notes the cost before each pause. CK-8's stop counts the whole run.
- Check 6 starts with one such intake. Every later stage reads more rules, and works in a longer conversation.
- **The figure of $40 in CK-8 is a choice**: it leaves room well above all of round 4, and still ends a run that goes in
  circles. If it is reached, the run stops at the next gate, and the human decides whether to go on.
- **The human's time is the gates**, not the waiting. By the rules, they are intake, requirements, the plan of the
  stages, the code's plan, the code, and *Build and Test*: about six. Each optional stage adds one, and so does each
  file of questions. The brief is for one unit of work, so the code's gates come once.
- **Around the run**, the human makes the folders, runs the comparison, takes the first look, copies the transcript,
  runs the judge and `check_tool.py`, and hands over the output and the notes. These are commands from the runbook.
- **The working session** then makes the trials for criterion 6. They start no session and cost no run.

## 6. What stays open from slice 3

| Item | State | Where it is settled |
|---|---|---|
| Check 5's criterion 5, the writes | None is made. Opening a change request, editing it and commenting on it come from stage 2's own pull request, with the human's approval (V-11 A). The adapter has **six** writes, not four: "comment on an issue" and "rerun a CI run or check" came later | CK-10. A write that real work doesn't need stays `unverified`, and the rules then use manual mode. That passes criteria 5 and 6 |
| "File an issue" | Stays `unverified` (AA-2 A) | Closed for stage 2 |
| The refused `git diff` | In round 4, permissions refused some single `git diff` commands though `git *` was allowed. The cause isn't known | No fix now: no criterion failed by it. In check 6 the human can answer. If it comes again, the results say so |
| Two reads with only empty answers | "Review comments" and "issues a change request will close" stay `unverified` | A change request that has some. Stage 2's own may be the first |
| Check 7's questions 6 and 7 | Not answered | Slice 5 |
| The copy's form | The human's decision, with its two costs in slice 3's plan, section 3 | Slice 5 |

## 7. What keeps later work small

| Seam | Serves |
|---|---|
| The list of calls between reader and criteria | A recorder, another version's transcript, or another agent's log. Only the reader changes |
| One row for the run in the table and in the judge | A second initiative, for example with a team's layer |
| The prepared answers as a table of their own | The same initiative again after a fix, with the same answers |
| The statuses as a typed list in the test | Each write or read that is verified later is one line |

**Not built in this slice**: the recorder, more than one initiative, a team's own layer, and a transcript reader for any
other use than check 6.

## 8. Changes to earlier work, to be named as foreseen

A change to approved code or tests is a stop, unless a block names it. These follow from the recommendations.

| Files | Change | Part |
|---|---|---|
| `adapters/github.md` in the package | Seven statuses, three meanings | 1 |
| `tests/test_adapters.py` | The pinned status becomes the typed list of the seven | 1 |
| `make_fixtures.py` and `tests/test_make_fixtures.py` | The 19th run (CK-3) | 2b |
| `check_machinery.py` and `tests/test_check_machinery.py` | The new part and the first look. No earlier criterion changes | 2b |
| `transcript.py`, `compare_transcripts.py` and their tests, all new (RV64-Q2 A) | The reader, with the version that it is made for, and the comparison. The stream's reader is used as it is | 2a |
| `openings/` and `tests/test_runbook.py` | A new opening. The test that no opening leads to a commit keeps its four, and a new one covers the fifth | 3 |
| This document, `contract-and-sessions.md` and the record | Status lines and results | Each |

If a part finds that it must change anything else, it stops and asks.
