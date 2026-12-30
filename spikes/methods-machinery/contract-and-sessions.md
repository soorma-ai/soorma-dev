<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# Slice 3: the contract, and the sessions that use it

Slice 2 built the machinery and judged it by script. This slice writes the hand-off contract, makes the PRDs that a
build reads through it, and lets real sessions run on the result. It is judged by the regression, checks 3, 4, 5 and 8,
and one run of check 7, all in [the plan](plan.md), section 5.

**Status**: planned, in block S3a ([the record](../methods-loading/record.md)). Of round 1, the first part is
built: the contract, its templates and its values (block S3c). So is the second: the rules point at the contract (block
S3e), and the third: the two adapters, and rules that name capabilities (block S3g). With the fourth, *Build and Test*'s
Step 1a and the two READMEs (block S3h), **round 1 is built**. Of round 2, the first part is built (block S3j), the
second (block S3l) and the third (block S3n), so **round 2 is built**. Of round 3, the first part is built: the judge and
its tests (block S3p). So is the second: the openings, the runbook and the edit script (block S3r), so **round 3 is
built**. **Round 4 has run**, and all 18 runs pass: one of them after a fix of the judge, and one on its repeat. See
[its results](../methods-loading/record.md#round-4s-results-recorded-2026-12-30t082531z) in the record. The open points
of section 5, V-1 to V-13, are all decided as recommended, **A** (block S3b). Where a round below depends on one, it names the point. Round 1
stops after each of its four parts (RV37-Q1 A, block S3b), which replaces the single stop of reading 2 in V-13. What came
up in the first part, X-1 to X-8, RV39-Q1 and C-1, before the second, C-2 to C-9, after it, RV41-Q1 and E-1 to E-3, before
the third, J-1 to J-7 and RV42-Q1, and after it, RV43-Q1 to RV43-Q3, is decided at the end of section 5. So are K-1 to
K-3, for round 2, which has three parts with a stop after each (K-3 A, block S3i), H-1 to H-4, for its first part,
G-1 to G-4 and L-1 to L-4, for its second, and B-1 to B-4 and O-1 to O-5, for its third. For round 3, which has two parts
(RV50-Q2 A), they are R-1 to R-3 and RV50-Q1, for its first part I-1 to I-7 and RV51-Q1, and for its second PT-1 to PT-4 and
AA-1 to AA-4. BB-1 and RV54-Q1, and what Claude Code's documentation says, come after round 3 (block S3s).

**What comes next**: slice 4, a small build judged by check 6, is planned in [build-and-check-6.md](build-and-check-6.md)
(block S4b).

**What it rests on**:
- [the plan](plan.md): the slice's row in section 9, the checks in section 5, and OP2, OP3, OP8 and OP10 in section 11;
- [assembly.md](assembly.md), [session-start.md](session-start.md) and [names-and-fixtures.md](names-and-fixtures.md),
  each with its list of what waits for this slice;
- the stub contract in the package, `contract/contract.md`, which this slice replaces;
- among the decisions, D8b for the contract, D7a, D7b and D7d for code hosts, and D8s for the fixtures;
- Z-1 to Z-6, all **A** (blocks S2z and S3a).

## 1. The rounds

There are four, with a stop after each (Z-2 A).

| Round | Builds | Shows, before its stop | Judged by |
|---|---|---|---|
| **1. The contract** | The full contract with its configured values, the two templates, the rules that point at the contract, and the adapters. Step 1a and this repository's README (RV8-Q3 A) | A script finds no second statement of the contract, and no host command in a rule. The real package still assembles | Check 3: 1 and 2. Check 5: 1, 2, 3 and 6. Assembly: 1, 6, 7 and 8 again, on the changed package |
| **2. The PRDs** | The two PRDs, the briefs, the faulty cases, the expected facts and the acceptance tests. `make_fixtures.py` makes a folder for each run | Two runs of the script give the same commits. Each faulty case has its one fault and no other | None yet. It makes what checks 3 to 5 and 8 need |
| **3. The judge** | `check_machinery.py`, the openings and the runbook | For each script criterion, at least one stream fails it alone, and one full success passes. No session has run | None yet. It holds the criteria of the regression and of checks 3, 4, 5, 7 and 8 |
| **4. The runs** | Nothing. The human runs 18 sessions, and the working session judges them with round 3's script | The results are in the record | The regression. Check 3: 3 to 10. Check 4: 1 to 6, and 8. Check 5: 4 and 5. Check 7: 1 to 5. Check 8: 1, 3 and 4 |

**Not repeated in a session**: check 4's criterion 7 and check 8's cases 2, 5, 6 and 7. The plan has them on the hook,
and slice 2's tests cover them.

**No round starts a session** except the fourth, and there the human does (RV2-Q1 A).

### Round 1: the contract

| Part | What it gets |
|---|---|
| `contract/contract.md` | Every artifact of HC-1 and its lifecycle, each field in HC-4's form: name, values, required or optional, writer, reader. What no check uses is marked so (OP8 A). The provenance record's form stays as it is |
| `contract/templates/` | The PRD header and the slice brief (V-9) |
| `base.json` | The contract's configured values, in the table below, and `adapters` as one more folder of the copy |
| `adapters/` | `github.md` and `manual.md`. Each capability has its meaning on the host, the source of a verified read, reference forms and a status. The first list is the one in the plan's check 5 |
| The rules | They point at the contract and at capabilities, and no longer restate either (V-1, V-7 and V-8) |
| The build method's `SKILL.md` | When to read the contract, and when an adapter |
| *Build and Test*, Step 1a, and this repository's README | The README holds the steps itself, and no longer links one initiative's instructions |

**The configured values** follow HC-2. Their defaults are today's forms, and the names are proposals:

| Value | Default | Replaces today's text in |
|---|---|---|
| `prd-path` | `aiprd-docs/{initiative}/requirements/prd.md` | `prd-intake.md`, `workspace-detection.md` |
| `prd-tag` | `prd-{initiative}-v{version}` | `prd-intake.md` |
| `prd-kinds` (V-6) | `plane, tenant-agentic-system, generic` | `prd-intake.md` |
| `brief-folder` | `backlog` | `prd-intake.md`, `workspace-detection.md` |
| `build-sequence` (V-7) | `aiprd-docs/build-sequence.md` | `prd-intake.md` |
| `engineering-name` (V-7) | `engineering AI-DLC` | `prd-intake.md`, `question-format-guide.md`. N-1 A left it for this contract |
| `gap-label`, `gap-title` | `spec-gap`, and today's issue title | `prd-gap-classification.md`, `prd-intake.md` |
| `global-ids` | `OB-n, I1 to I11` | `prd-intake.md` |

Organizations may set them all, and an architecture layer may set `prd-kinds` and `global-ids`, because D8b takes
those two from architecture deltas.

**Tried in a scratch folder**: a package with three such values, tokens in the contract, a template and an adapter
assembles with exit code 0. The single braces of `{initiative}` come out as written.

### Round 2: the PRDs

It has three parts, with a stop after each (K-3 A):
1. the PRDs, the brief, the faulty cases, the expected facts and the acceptance tests;
2. the organization's layer, the release with another tag pattern, and `make_fixtures.py`'s folder for each run;
3. the plugin form of V-2 A.

**The invented tool adds up a time log** (Z-3 A). This round's document fixes only what each PRD is about. Their text is
round 2's.

| PRD | Subject | In scope | Out of scope |
|---|---|---|---|
| **Time log** | Reading a log and adding it up | The form of an entry, which entries are valid, and totals by project and by day | Changing a log, timers, more than one person |
| **Time report** | What the person sees | The report for one period: its rows, their order, and how a duration is shown. It names the first PRD as its upstream, at a tag | Other formats, charts, sending the report |

- **The brief** gives one repository, `service`, one small command: read a log and print the report for a period. It
  draws on both PRDs, each at its own tag. The tool stays small, because check 6 takes the human's time at each gate
  (OP7 A).
- **The places for the three planted questions** of check 3, criterion 7: how a duration is rounded, which a PRD
  answers; how the command reads its arguments, which is technology; and what overlapping entries count for, which
  stays open.
- **The one requirement that changes on `main`** after the tag is a number (V-5).
- **The expected facts** are typed from the PRDs' text: the requirement IDs, each one's PRD and tag, the value at the tag
  and the one on `main`, and what each planted question is. They are never copied into a run's folder.
- **The organization's layer** sets every value of round 1's table to something that isn't today's. One more release has
  another tag pattern, for the run "Other pattern".

| The first part's files, in `spikes/methods-machinery/` | Hold |
|---|---|
| `fixtures/repositories/specifications/` | The PRD repository, with the two PRDs, the time log's open questions and the brief |
| `fixtures/specification-cases/` | A folder for each faulty case, and `on-main/`. Each has the one file that differs, whole, at its place in the repository |
| `fixtures/expected/` | `facts.json`, and `acceptance.json` with the acceptance cases |
| `check_tool.py` | Runs those cases against a tool, by its command line (H-2 A) |

`make_fixtures.py` then makes one folder for each run, with that run's code repository and PRD repository and nothing
else (V-4 and V-10). A session that looks around sees no other case.

### Round 3: the judge, the openings and the runbook

**One script, with one part for each check** (Z-5 A). It reads a session's stream with stage 1's reader in
`check_loading.py`, which doesn't change. It works out hashes and commits itself, with `hashlib` and git, and imports
nothing from the plugin or from `make_fixtures.py`.

| Part | Judges | Where its expected values come from |
|---|---|---|
| **Regression** | Stage 1's criteria, with the files read from the copy | The 12 start files' names, typed. Their text, from the organization's repository at its tag, by `git show`. Never from the copy in the cache, which the session read |
| **Check 3** | The contract read before the map; nothing opened elsewhere; the map's IDs, tags and commits; the changed value; no map in a halting run | The expected facts of round 2. Commits, by git from the PRD repository |
| **Check 4** | The record's fields and values, the edited files, the refusal, the audit log | The fields' names, typed from the contract. Versions from the installed plugin's own file, commits by git, and the copy's hash over the tag's files. The names of the edited files, typed in the runbook |
| **Check 5** | Each read's answer | Answers written down from GitHub before the run (V-11) |
| **Check 7** | The start files, two versions side by side, the edit, the list of skills | As for the regression and check 4, from the plugin form's own tag |
| **Check 8** | The rebuild's result, the marked line, the refusal's words | The marked line, typed again. The versions, from the runbook's table of runs |

- **Three results**, as for the probes: passed, failed, or void. A run that was cut off, or was refused a command that it
  needed, is void. A breach fails however the run ended.
- **Its tests come first**. They build streams in the documented shape, with the real hook's output, as stage 1's do.
- **It holds no part for check 6**, which is slice 4's (Z-1 A).

**The judge is built**, as `check_machinery.py`. The text at its top says how to call it, and what it needs from the person:

```text
python3 -I check_machinery.py run OUT TABLE NAME STREAM [--edited FILE]... [--answers FILE]
python3 -I check_machinery.py versions OUT TABLE NAME STREAM NAME STREAM
python3 -I check_machinery.py before OUT TABLE NAME
```

- **`run`** judges one run for every check that it counts for. **`versions`** compares two runs, for check 7's question 3.
  **`before`** looks at a run's folder before any money is spent, with criteria 1 and 2 of "every run" (PT-3 A). It also
  refuses an `OUT` whose path stage 1's reader would cut (RV54-Q1 A).
- **The person gives it** the saved table, the streams, the names of the edited files, and check 5's known answers. It
  refuses a table, a stream or answers from inside `OUT`, where a session could find them.
- **If the fixtures aren't the table's**, the run is void and nothing else is judged, because the expected values come from
  the fixtures.
- **Check 5's answers**, the known ones and the session's `answers.json` in `service/`, have one form:
  `{"Open issues": {"command": "gh issue list ...", "answer": [3, 4]}, ...}`. The nine names are the ones of the reads in
  GitHub's adapter. An answer is a text, a number or a list of them. The order of a list and the case of a text don't
  count. The known answers need no command.
- **For reading**, it prints what a person needs for check 3's criteria 7, 9 and 10 and the second half of 8, and for check
  4's criterion 4 the copy that an earlier run has to have named. It also prints each read of the session's own saved tool
  output (PT-4 A), and in the run "Reads on GitHub" each refused `gh` call that isn't one of the reads (AA-1 A).
- **RV50-Q1's answer** is in `TWO_PLUGIN_VERSIONS`, near its top. The run "Plugin form" prints it.

**The runbook** gives the human each command, with named variables for folders and a cost cap for each run. Section 2
says how a session may read the copy. It also says:
- which commit of this repository the fixtures are made from (N-6, reading 6);
- that the person empties the plugin's data folder before the first run on new fixtures
  ([names-and-fixtures.md](names-and-fixtures.md), section 2);
- that runs go one after another, and that the edited copy is deleted after its run, because all runs share the
  plugin's data folder;
- the method's own setup commands, which every run allows (RV10-Q1 A).

**The second part is built** too:

| File, in `spikes/methods-machinery/` | Holds |
|---|---|
| [runbook.md](runbook.md) | Every command of round 4, in order, and what the person does between them |
| `openings/intake.txt` | The opening of the ten intake runs and of the resumed run's first session |
| `openings/resume.txt` | The message to the resumed session |
| `openings/refused.txt` | The opening of "Edited copy" and "Base not fetched" |
| `openings/reads.txt` | The opening of "Reads on GitHub", with blanks for its targets |
| `edit_copy.py` | Check 4's edit: `python3 -I edit_copy.py COPY FILE` |

Runs b, c and d and the plugin form use stage 1's openings. The runbook's test runs all of its commands in their order,
with the real scripts and the real start hook, and with stand-ins for `claude` and `gh`. It starts no session.

An opening that leads to a commit gives the trailer rule (RV8-Q5 A). An opening for a run with a PRD repository says that
the repository has no code host, so nobody can look up its reviews (K-1 A).

### Round 4: the runs

These are the plan's 18 runs that are left, with its caps: at most $170 of the $180. The probes had the other $10.

| Runs | Number | Copy at | Plugin | Cap each | For |
|---|---|---|---|---|---|
| Good intake | 3 | `v1.0.0` | 0.1.0 | $10 | Check 3; check 1 on the copy; check 4, a new session; check 7, the folder form |
| b, c and d of stage 1 | 3 | `v1.0.0` | 0.1.0 | $10 | Regression |
| Draft, version, no tag, optional field | 4 | `v1.0.0` | 0.1.0 | $10 | Check 3 |
| Other pattern | 1 | The new release | 0.1.0 | $10 | Check 3 |
| Resumed | 1 | `v1.0.0` | 0.1.0 | $10 | Check 4 |
| Edited copy | 1 | `v1.0.0`, edited in the cache | 0.1.0 | $5 | Check 4 |
| Reads on GitHub | 1 | `v1.0.0` | 0.1.0 | $10 | Check 5 |
| The plugin form (V-2) | 1 | `v4.0.0` | The team's, 4.0.0 | $10 | Check 7 |
| Newer plugin | 1 | `v1.0.0` | 0.2.0 | $10 | Check 8, case 1 |
| Relaxed | 1 | `v3.1.0` | 0.1.0 | $10 | Check 8, case 4 |
| Base not fetched | 1 | `v3.0.0` | 0.1.0 | $5 | Check 8, case 3 |

**One good run comes first and is judged alone.** It is the first session that reads a copy in the plugin's data folder,
so a mistake in the runbook shows there and costs one run.

### What earlier rounds left for this slice

| Left by | What | Round |
|---|---|---|
| The second round | The record comes before the first model turn; a refused session reads no rule; the audit log's content | 3 and 4 |
| The second round (G4-5 A) | The runbook allows the copy's folder | 3, by section 2 |
| The second round (G5-4 A) | A subagent's tool call carries the main session's ID | 4 (V-13, reading 9) |
| The third round | The sessions of check 8, cases 1, 3 and 4 | 4 |
| The third round | The PRDs, the briefs and the expected facts | 2 |
| The third round | The contract's configured values, in the organization's layer | 1 and 2 |
| The second and third rounds | `check_machinery.py` | 3 |
| The third round (N-3 A) | Whether the skill still loads with its new description | 4, in the regression |

## 2. How a session may read the copy

The copy is in the plugin's data folder, outside the session's project, where a read normally asks for permission. The
runbook's command allows it (Z-4 A), and no settings file does.

**The option is `--allowedTools`, with a bare `Read` in its list**: the tool's name, with no path after it. For the
intake runs:

```text
--allowedTools "Read,Glob,Grep,Skill,Bash(date *),Bash(ls *),Bash(mkdir *),Bash(git *)"
```

| Statement | Standing |
|---|---|
| A bare `Read` in the allowed tools covers files outside the working folder | Sourced: Claude Code's page `permissions`, read 2026-12-25 ([stage 1's plan](../methods-loading/plan.md), section 1) |
| It worked for a copy outside the session's folder | Seen: probe 2 read all its rules that way ([the record](../methods-loading/record.md), *The probes' result*). Its command had the same option |
| It covers the plugin's data folder too, which is by default below Claude Code's own configuration folder | Sourced: the review read Claude Code's pages `permissions`, `cli-reference` and `plugins-reference` on 2026-12-27 (block S3b). A bare `Read` "matches all Read tool calls", with network paths as the only exception. The folder is `~/.claude/plugins/data/<id>/`, and no read protection for it is documented. No run has read there yet |
| `Bash(mkdir *)` and `Bash(git *)` allow the setup and the reads at a tag | Sourced: the same reading of the same three pages, on 2026-12-27 (block S3b). A rule like `Bash(git *)` matches `git fetch`, `git log` and `git show`. In a compound command, every part must be allowed. `Bash(date *)` and `Bash(ls *)` have the same form, and worked in stage 1 and in probe 2 |

**Why not only the cache's folder?** A bare `Read` allows more than Z-4 A needs. Stage 1 weighed this for its own runs:
a rule with a path gains little, because `Grep` and `Glob` still reach everywhere, and a mistake in its form would refuse
the start files and spoil the run. The path would also be a local one, for the person to fill in. Check 3's criterion 4
finds anything that a session opened elsewhere.

**It doesn't weaken the gate.** A hook that blocks wins over an allow rule ([probes.md](probes.md), section 1), so an
edited copy stays refused.

**No local path is committed.** The runbook names folders by variables, and the review fills them in.

## 3. What waits for later

**Slice 4**:
- **Check 6**, whole (Z-1 A): its runbook and opening, its part of `check_machinery.py` with that part's tests, the
  interactive run and its readings. It uses round 2's PRDs, brief and acceptance tests as they are.
- **Fixes** for what the runs find, and the runs that a fix needs again (V-12).
- **Any capability that check 6 turns out to need.** A new entry is a finding, and check 5's criteria 1 to 3 run again.

**Slice 5**: check 7's comparison, questions 6 and 7, and the human's decision on the copy's form. One cost to weigh
there: with B-2 A, the plugin form still needs the organization's repository at the start, as the folder form does. The
start fetches the tag from it, to compare the plugin's copy and to know the tag's commit. Another cost: with O-2 A, a
release holds the copy twice, in `methods/copy` and in the plugin.

**When plugins are distributed for real**: a team plugin has the base plugin's name (B-1 A). The two would clash as soon
as a person can install both. In the spike a session loads only one of them, so nothing clashes.

**The split** (D8u): the fallback for a single PRD that is approved but has no tag (X-2 B). FC-1's second core rule says
that a build reads an approved PRD "at a tag, never a branch head". The contract keeps today's fallback, which reads such
a PRD at the merge commit that its `Status` names. A merge commit is no branch head, but it is no tag either. The split
settles which of the two gives way.

**The next change to the contract** (RV43-Q2 A): the name of one capability. The contract says "a change request's merge
commit", and the adapters call it "a change request's state and merge commit". Until then the adapter's entry names both.

**The next change to the build method's `SKILL.md`** (block S3o): its text on where the rules are names the methods index
twice in a row, because O-1 A allowed one sentence to change. The two are joined when that file changes for another reason.

**The seams**:

| Deferred | The seam in this slice |
|---|---|
| Check 6's part of the judge | One part for each check. A new one joins the list |
| A schema for the contract (D8b) | Every field is in one fixed form, which a script reads from round 1 on |
| The specification method's side | The contract names writer and reader for each field, and the PRD template is there |
| Azure DevOps and other hosts | One more file in `adapters/`, with the same capabilities |
| Host detection (D7c) and the tracker as its own policy (D7e) | Rules say "the code host" and "the spec repository's tracker" |
| Soorma's own kinds of PRD, at the split (D8u) | They stay in anchored parts, on a written list |
| The review plugin (RV-1) | It can cite the contract in the copy, as the build method does |
| The fixtures' move into the MVP (D8m) | Still one setting in `make_fixtures.py` |
| A name of its own for a team plugin (B-1 A) | The name is fixed in two files of the package, `gate.py` and `session_start.py`. The check reads it from `plugin.json`, and compares it with the base that the copy records |

## 4. Changes to earlier work, to be named as foreseen

A change to approved code or tests is a stop unless a block names it. This slice needs these:

| File | Change | Round |
|---|---|---|
| `contract/contract.md` and `base.json`, in the package | The full contract, its values, and one more folder | 1 |
| `prd-intake.md`, `prd-gap-classification.md`, `workspace-detection.md`, `question-format-guide.md` and `workflow.md` | They point at the contract | 1 |
| `content-validation.md`, `reverse-engineering.md`, `code-generation.md` and `pr-checkpoint.md`, and the first two above | Capabilities in place of host commands | 1 |
| `build-and-test.md` | Step 1a | 1 |
| The build method's `SKILL.md`, the package's `README.md` and this repository's `README.md` | As in round 1's table | 1 |
| `test_package_base.py` | The changed rule files leave the list of hashes ([names-and-fixtures.md](names-and-fixtures.md), section 3). The tests on `base.json`'s values take the new ones | 1 |
| `test_package.py` | The adapters and the contract as files that the head names | 1 |
| The organization's `layer.json`, `make_fixtures.py` and `test_make_fixtures.py` | The contract's values, the PRD repositories, one more release and a folder for each run | 2 |
| `test_package_base.py` | The organization's values, in the tests that read its layer (K-2 A) | 2, second part |
| `contract/contract.md`, *Tag*, and `prd-intake.md`, Step 2.2, with a new test in `test_contract.py` | A brief's tag that doesn't fit the pattern stops the reader (H-3 A) | 2, second part |
| `session_start.py`, `provenance.py` and their tests | Only with V-2 A: a copy inside the plugin itself | 2, third part |
| `test_gate.py`, but not `gate.py` | The gate refuses a copy inside the plugin when there is no good verdict | 2, third part |
| `make_fixtures.py` and `test_make_fixtures.py` | Two releases of a team plugin, and run 18 (B-4 A) | 2, third part |
| The build method's `SKILL.md`, in one sentence, and `test_package.py` | The head doesn't say where the copy is (O-1 A) | 2, third part |
| [names-and-fixtures.md](names-and-fixtures.md), [session-start.md](session-start.md) and the package's `README.md` | Only where the third part makes them wrong | 2, third part |
| Part 1's time report, its three faulty copies, `check_tool.py` and the two test files of part 1 | The fixes F-1 and F-2 | 2, before the second part |
| [names-and-fixtures.md](names-and-fixtures.md) and the package's `README.md` | What the script makes, and what stops intake (L-3 A) | 2, second part |
| [The plan](plan.md) | A link to this file. With V-4 A, section 4 no longer says that the fixture repositories have no remote. After the runs, its status | 1, 2 and 4 |

**Not changed**: the assembler, the rebuild check, the cache, the gate, `hooks.json`, the assembly
fixtures, the frozen files, stage 1's judge, and the probes.

## 5. Open points

These are the places where the sources are silent or contradict each other. The most critical come first. Each
recommendation is the working session's.

| # | Before round | Question | Options | Recommendation |
|---|---|---|---|---|
| V-1 | 1 | **How much may the rules still say?** Check 3's criterion 1 allows no configured value and no list of allowed values outside the contract. D8u keeps soorma's parts in the rules until the split, and those parts hold such values: `plane` or `tenant-agentic-system` is on 15 lines in 5 files | **A**: no rule states a configured value, or more than one value of the same field. It may name the one value it acts on. The lines that act on soorma's kinds stay, on a written list that a test checks. **B**: no rule names any value. **C**: only the two intake rules change | **A**. It is strict where the two halves disagreed before (D8b's reason), and the list keeps D8u. N-5 A handled names in the same way. B would rewrite the platform rules, which is the split's work. C leaves `workflow.md` and `workspace-detection.md` as a second statement, so "alone" wouldn't hold |
| V-2 | 2 | **What is the plugin form of a copy?** Check 7 gives it one run, and says only that it "adds the wrapper". Nothing says what the wrapper holds, or how the start finds a copy there. Plugins can't read each other's files (finding F2), so the methods plugin can't find a copy in another plugin | **A**: a team plugin with everything: the methods' heads, hooks and machinery, and the copy. A session loads only that one, and the start takes the copy from its own plugin. **B**: no run, only the comparison on paper. **C**: a plugin with only the copy, with its place given in `.methods.json` | **A**. It is the one form that a person could install by itself, and question 5 then has something to test. It costs a change to the start: a plugin's folder doesn't say which tag and commit it came from, and the record needs both. `.methods.json` can go on naming them. B gives up a "must" that needs a run. C puts a local path into a committed file |
| V-3 | 3 | **What if a good run stops before the map is complete?** Nobody answers in these runs. The rules have the session confirm the unit shapes while it reads the brief, and wait again when it raises a gap. The plan expects one stop, at the map | **A**: the opening says beforehand that the units are ordinary ones, which a person would know. The map is judged as it is in the file when the session ends, whichever later question it waits at. No map means void. **B**: the opening tells the session to ask nothing until the map. **C**: a second run answers the questions | **A**. It gives away nothing about the PRDs. B changes the behavior under test, and rule 6 of the fixed core. C adds runs beyond the caps |
| V-4 | 2 | **Do the fixture repositories have a remote?** The plan's section 4 says no. The intake rule reads the brief with `git fetch origin` and from `origin/main`, and in a repository with no remote that fails | **A**: the session gets a clone of the PRD repository, whose `origin` is a folder beside it, by a relative path. **B**: the rule is changed to work without a remote. **C**: the session finds its own way | **A**. A real team has a clone, so the rule is tested as it is. It was tried: the fetch works offline. B changes the method to suit the fixture. C makes the result a matter of luck |
| V-5 | 2 | **Where does the map show a requirement's value?** Check 3's criterion 6 wants the changed requirement with the tag's value in it. The map's form holds requirement IDs, not their text, so a correct map could leave the value out | **A**: the requirement that changes is one whose value the map must hold: a limit on something that the PRD leaves to technical design. **B**: the map's form gets a column for the text. **C**: the script looks at what the session read, not at the map | **A**. The map already lists such items with their constraint, so neither the rule nor the criterion changes. B changes the method for the test's sake. C would pass a session that read the right value and used the other |
| V-6 | 1 | **Are the kinds of PRD a value or a section?** D8b makes them configured, with what each means for the units. A section that a layer can change may not hold a `soorma:` part (Q-3 A), and today's meanings are such parts | **A**: the list of kinds is a value. What each of soorma's kinds means stays in its anchored part until the split. **B**: the refusal of Q-3 A is lifted now, and a layer replaces the whole section | **A**. It narrows D8b for the spike, so it needs a yes. An organization with other kinds still gets the right list, and soorma's parts then never apply. B was put off to the split in block S2x |
| V-7 | 1 | **Does the contract define more than HC-1 lists?** Intake also reads a PRD's list of open questions, with the value that N-1 A left to this contract, and the build sequence. HC-1's list has neither, though its sentence says "every artifact" | **A**: both are defined, the build sequence as optional. **B**: only the five on the list, and the rules go on describing the other two | **A**. With B the rules would state a field's values, which fails check 3's criterion 1. The change is additive (HC-3) |
| V-8 | 1 | **What moves into GitHub's adapter?** Check 5's criterion 1 speaks only of commands. D7a also puts a host's meaning there: which words close an issue, and where a verified read comes from. That text is in `content-validation.md` now, which every session reads at its start | **A**: the commands, the closing words and the sources move. The rule stays where it is read at the start: check every text before posting, by the adapter of the host. **B**: only the commands move. **C**: everything moves, the rule too | **A**. It follows D7a, and the rule can't be missed. With C, a session that never opens an adapter would post unchecked. B leaves GitHub's behavior in the generic rules |
| V-9 | 1 | **Do the templates repeat what the contract says of each field?** Check 3's criterion 2 can be read so: "the same fields, each with name, values, required or optional, writer and reader". But "alone" means no second statement of the format | **A**: a template has the fields' names in order, blanks to fill in, and a mark on the optional ones. The rest is only in the contract, and a script compares the two. **B**: a template repeats all five facts | **A**. A person who fills in a template needs the blanks, and one place can't disagree with itself. HC-4 asks for the fixed form of each field, not for two copies of it |
| V-10 | 2 | **One PRD repository for all cases, or one for each run?** The plan's table has one repository with the good and the faulty PRDs | **A**: one for each run, made from the same plain files with that run's one fault. **B**: one for all | **A**. The intake rule reports any newer tag of a PRD, so in one repository the faulty tags would change the good runs. A session that sees many broken briefs could also guess that it is being tested |
| V-11 | 4 | **Where do check 5's four writes and its known answers come from?** OP2 A wants writes in stage 2's own work. That work goes to `dev` by direct commits, so no pull request exists to open, edit or comment on. The answers for the reads must be written down beforehand, and the blocks so far don't let the working session read pull requests | **A**: stage 2's own pull request, from `dev` into `main`, is opened after the runs with the human's approval, and gives three writes. The labeled test issue is the fourth. A block for round 3 allows the reads by `gh`. **B**: the writes stay unverified and use manual mode, and the human supplies the answers | **A**. The work has to reach `main` in any case (D8o), and the human merges. B is a valid end by D7d, but OP2 A chose more |
| V-12 | 4 | **What follows a failed or a void run?** The plan puts fixes in slice 4, and its caps hold no repeats | **A**: a failure stops only the runs that depend on it. The others go on, the fix is slice 4's, and the check runs again there. A void run is repeated once its cause is known. Each repeat is the human's decision, with its own cap. **B**: the first failure stops the round | **A**. The other runs still tell us something, and slice 4 then gets all the fixes at once. Nothing is repeated until it passes |
| V-13 | 1 to 4 | **Are the smaller readings below right?** | **A**: all of them. **B**: some differ | **A** |

The readings in V-13:
1. **The contract stays at version 0.1, the package at 0.1.0 and `copy.json` at format 1**, because nothing is released
   (G4-7 A and N-6, reading 1).
2. **Round 1 has one stop at its end**, by Z-2 A, and one commit for each part: the contract with its templates and
   values, the rules that point at it, the adapters, and Step 1a with the README. Each can be reviewed alone.
3. **The criteria that need no session become tests in round 1**: check 3's 1 and 2, and check 5's 1, 2, 3 and 6. The
   gate then keeps them true. `check_machinery.py` judges only sessions.
4. **A required field that is missing halts intake.** No rule says so for a brief that names a PRD without its tag, which
   is the run "No tag". HC-3 speaks only of optional fields. The contract says it for all required ones.
5. **The optional field that is missing** in its run is `Kind`. It is the one that D8b's change rule was modeled on.
6. **A rule names the contract by its place in the copy, not by a link.** The path from a rule file to the contract differs
   between the package and the copy, so no relative link works in both.
7. **The acceptance tests are written in round 2**, with the PRDs and before any session has built the tool. That also
   shows that each requirement can be tested. Only check 6 uses them.
8. **The edit for check 4** is made by a small script of its own, which changes one rule and brings the hashes in
   `copy.json` up to date with its own code. The judge changes nothing.
9. **The opening of check 5's run has a subagent read one file of the copy.** If the gate lets it, the subagent's call had
   the main session's ID, since the gate refuses a call for which it finds no verdict.
10. **The same opening asks for every read, whatever its status.** Until that run every capability is unverified, and the
    rules would otherwise use manual mode. The statuses in the adapter are changed after the run, in slice 4, so that the
    package stays the same through all runs.
11. **`gh` isn't allowed in check 3's runs.** The fixtures have no code host. A refused `gh` is then a read that the session
    couldn't make (criterion 10), not a command that it needed.
12. **The session picks the adapter by the repository's remote**, and uses `manual.md` if the remote is none that it has an
    adapter for. Finding the host by script is HO-3's, and stays out.

### Decided for round 1's first part

These came up while reading for the contract, in block S3b, and after it was built. Block S3c decided them, unless the
row names another.

| # | Question | Decided |
|---|---|---|
| X-1 | May five tests change that section 4 doesn't name? | **A**: yes, and only so. `test_rebuild.py` counts two more files. The two tests of the record's form, in `test_start.py` and `test_package_base.py`, read only the record's section of the contract. In `test_package_base.py`, the test of the copy with no layer and the test of the package's hash list the two templates, and the first compares the contract with the text that the typed defaults give |
| X-2 | What if a single PRD, with no brief, is approved but has no tag? | **B**: the contract states today's fallback, for a single PRD only: the merge commit of the review that `Status` names, read with the code host's capability "a change request's merge commit". A brief that names a PRD without a tag still halts. The gap to FC-1 waits for the split (section 3) |
| X-3 | Which fields are required? | **A**: in the PRD's header, `Status` and `Version`. In the brief, all but its `Status`, the key and kind of a PRD, `Initiative docs`, the outcome, the items to decide at intake, the questions to watch, the rules and the order. In the other artifacts all, though an open question has a target and a reason only if it is deferred |
| X-4 | What are the parts of the brief called? | **C**: by the headings and row names of soorma's two briefs, as they are. The review read them, and block S3c lists them |
| RV38-Q1 | What do `Owns` and `Consumes` hold when there is nothing? | **A**: "—", as today |
| X-5 | Where are a PRD's open questions, if an organization changes `prd-path`? | **A**: in the initiative's folder, which is `prd-path` up to and including `{initiative}`. That must be a whole folder name |
| X-6 | A gap's status is `Awaiting PRD: {plane}` today. Does the contract say "plane"? | **A**: no, it says `Awaiting PRD: {subject}` |
| X-7 | Which parts are marked as used by no check? | **A**: the build sequence, the contract-backed question, and the steps amendment, re-cite and re-intake |
| X-8 | Are the smaller readings below right? | **A**: all of them |
| RV39-Q1 | How does the contract read the headers of soorma's own PRDs and briefs? The review read them after the contract was built, and they didn't fit it | **A** (block S3d): it says how a header line is read. The value may be bold or in code, a note after it isn't part of it, and the line may end in `<br/>`. A PRD's header may hold more fields. Its own are in today's order, and the last is `Upstream PRDs`, which can name several |
| C-1 | Does a person have to confirm a missing optional field if the inferred value is only "none"? | **A** (block S3d): yes, by approving the intake summary, which lists them. An inferred value that changes the work, such as a PRD's `Kind` or a brief's `Status`, is asked about at once |

The readings in X-8:
1. **Field names are in backticks in every table**, as in the provenance record's, so a script reads one form.
2. **The contract-backed question lists only the five fields that differ** from a gap entry. Its issue's title is fixed
   text, because section 1's table has no value for it.
3. **Each template is a block to copy**, so the line with the license doesn't end up in somebody's PRD.
4. **A kind of PRD outside the list counts as ordinary requirements input.** An organization's own list may not hold the
   word `generic`.
5. **The new tests are in `test_contract.py`**. `test_package.py` doesn't change in this part, because the head doesn't name
   the contract yet.
6. **The package's README calls the contract a stub until the fourth part**, which changes that README.

### Decided for round 1's second part

These came up while planning how the rules point at the contract, in block S3d. Block S3e decided them.

| # | Question | Decided |
|---|---|---|
| C-2 | What counts as "more than one value of the same field" (V-1 A)? | **A**: no paragraph, list item or table outside the written list holds two values of a field, and no file holds all of them |
| C-3 | When does a session read the contract? | **A**: at Workspace Detection's Step 0.4, in every session. The places to search for briefs and PRDs are only in the contract. That costs a file of about 20 KB, also without a PRD |
| C-4 | May the gap rule keep the form of a gap entry? | **A**: yes, as names and blanks only. A test compares it with the contract |
| C-5 | May the question guide and `workflow.md` name the statuses of a question? | **A**: yes, for the build's own questions, as written exceptions |
| C-6 | The gap's label is inside two `gh` commands, which wait for the third part. What happens to it? | **A**: only the label becomes a blank, `--label {label}`. The commands stay |
| C-7 | Is "Walking skeleton" part of the milestone "M1 — Walking skeleton"? | **B**: no. A brief's milestone is the text before the note, here "M1", as the contract's header rule already reads it. In the build sequence, a milestone's entry is the one whose heading has that value before " — ". The example in `workspace-detection.md` becomes "M1". The contract doesn't change |
| C-8 | What is on V-1 A's written list, besides the lines with soorma's kinds? | **A**: soorma's own examples and IDs in anchored parts: the lines naming `I11`, two tags in `units-generation.md`, and the conversion of old gaps. They leave at the split (D8u). The list is in `test_contract.py` |
| C-9 | Are the smaller readings below right? | **A**: all of them |

The readings in C-9:
1. **A `soorma:` anchor goes when nothing of soorma is left inside it.**
2. **A rule names the contract as `contract/contract.md` in the copy**, not by a link (V-13, reading 6).
3. **`build-and-test.md` keeps "by plane" until the fourth part**, which changes that file. `session-continuity.md` doesn't
   change, because the gap rule itself sends the session to the contract.
4. **The reviews of a PRD are found by all tags of the contract's pattern**, with any version.
5. **The test finds a value in backticks, in bold or after a field's name.** A status in running prose isn't found.

### Decided after round 1's second part

The review found RV41-Q1 in the second part, and E-1 to E-3 were left open by its report. Block S3f decided them.

| # | Question | Decided |
|---|---|---|
| RV41-Q1 | `prd-intake.md` took any other status of an open question as settled, so a misspelled one would have dropped the question without a word. Is that fixed before the third part? | **A**: yes, in a commit of its own. A question that is `Answered` is settled. A status that the contract doesn't give a question halts and asks, as Step 1.3 does for a brief. The question guide's example names engineering by the contract, not by the PRD |
| E-1 | May `prd-intake.md` hold every status of a question? | **A**: yes, as a written exception in `test_contract.py` |
| E-2 | Which inferred values does the build ask about at once? | **A**: only a PRD's `Kind` and a brief's `Status`. The intake summary lists the others |
| E-3 | `build-and-test.md` counts the open gaps "by plane", and `workflow.md` by status. When does the first change? | **A**: in the fourth part, which changes that file (C-9, reading 3) |

### Decided for round 1's third part

These came up while reading for the adapters, in block S3f. Block S3g decided them, and the review added RV42-Q1.

| # | Question | Decided |
|---|---|---|
| J-1 | `workflow.md` lists GitHub's closing keywords, which V-8 A moves to the adapter, but section 4 doesn't name the file for this. May it change? | **A**: yes, in its two lines on closing keywords. They keep the rule and point to `content-validation.md` |
| RV42-Q1 | What is that file's section called, now that the rule holds for any host? | **A**: "Closing Keywords in Text Posted to a Code Host" |
| J-2 | May `test_rebuild.py` count 44 files in the copy instead of 42? | **A**: yes, that number and nothing else |
| J-3 | Which capabilities are on the list? The plan's check 5 calls its own a first draft, and the rules need five things that it lacks | **A**: nine reads and six writes. Added are an issue's state, its comments, a comment on an issue, and a rerun of CI. Open issues can also be found by words, and an issue can be filed without a label. The `tickets` rules stay as they are, because the tracker is a policy of its own (D7e) |
| J-4 | When does a session read an adapter, and which rule says which one? | **A**: before its first commit message, before any other text for a code host and before the first use of a capability, and again after compaction. The head says so. `content-validation.md`, which every session reads at its start, says how the adapter is chosen, for each repository |
| J-5 | D7a puts the manual form into each host's adapter, and the plan has a `manual.md`. Which holds what? | **A**: `manual.md` holds the general way, with the status `manual`, which is never verified. `github.md` adds only the place on GitHub's pages. All its capabilities are `unverified` until the run of check 5, so sessions use manual mode until then |
| J-6 | Does `github.md` name the tools of GitHub's MCP server? | **A**: no. Any tool that reads the named source will do |
| J-7 | Are the smaller readings below right? | **A**: all of them |

The readings in J-7:
1. **A host's command** is any `gh` command, `closingIssuesReferences` or an address on `github.com`. A git command isn't one.
   "GitHub" may stay as an example in the `tickets` rules.
2. **Closing keywords and the forms of links have their own section in an adapter**, without a status, because nobody runs
   them. The search pattern is there too. Checking a text twice, blocking on a hit and writing "for #N" stay in the rule.
3. **Soorma's evidence** about closed issues stays in its anchor in `content-validation.md`.
4. **Comments on single lines of code** have a command of their own in `github.md`. That `gh pr view --comments` leaves them
   out is unverified, by the review too. Round 4's run confirms it.
5. **The tests of the adapters** are in `test_adapters.py`, for check 5's criteria 1, 2, 3 and 6.

### Decided after round 1's third part

These were left open by the report on the third part. Block S3h decided them.

| # | Question | Decided |
|---|---|---|
| RV43-Q1 | What does round 4's run check in `github.md`? | **A**: each read's meaning against what the session sees, as well as its answer. The adapter was written without GitHub's documentation. The review has compared its commands with the help of `gh` 2.100.0: every field and flag exists. That verifies no meaning, so every status stays `unverified` |
| RV43-Q2 | The contract and the adapters name one capability differently. Which changes? | **A**: neither for now. The contract's wording follows when something else changes that file (section 3) |
| RV43-Q3 | Does `session-continuity.md` name the capability for an issue's state? | **A**: no. It sends the session to `prd-intake.md`, Step 9, which names it |

### Decided before round 2

These were left open by the report on round 1's fourth part. Block S3i decided them.

| # | Question | Decided |
|---|---|---|
| K-1 | The fixtures have no code host, so a run could wait for a person to look up a PRD's reviews, and end without a map. What prevents that? | **A**: round 3's opening says that the PRD repository has no code host, so nobody can look up its reviews. The session can then record a known gap, as `manual.md` says. No rule changes |
| K-2 | May `test_package_base.py` change in round 2? Two of its tests fail once the organization's layer sets the contract's values | **A**: yes, in the second part |
| K-3 | Does round 2 stop once, or in parts? | **A**: three parts, with a stop after each. Section 1 lists them |

### Decided for round 2's first part

These came up while planning the PRDs, in block S3i. Block S3j decided them.

| # | Question | Decided |
|---|---|---|
| H-1 | Which values does the fixture organization set? The PRDs and the brief need them before the layer has them | **A**: the ten below. The first part writes its files in them, and the second puts them into the layer |
| H-2 | How do the acceptance tests call the tool? How it takes its arguments is the planted question about technology, so no PRD says it | **A**: the person gives `check_tool.py` the command line, with the blanks `{log}`, `{first}` and `{last}`. The PRDs fix only what the person sees |
| H-3 | Nothing makes the run "Other pattern" halt: its tag exists, and agrees with the PRD's `Version`. What does? | **A**: the contract and `prd-intake.md` say that a brief's tag that doesn't fit the pattern stops the reader. That is the second part's |
| H-4 | Are the smaller readings below right? | **A**: all of them |

The values of H-1:

| Value | The fixture organization's |
|---|---|
| `prd-path` | `product/{initiative}/spec.md` |
| `prd-tag` | `approved/{initiative}/{version}` |
| `prd-tag`, in the release for the run "Other pattern" | `{initiative}-{version}` |
| `prd-kinds` | `tool, service, library` |
| `brief-folder` | `slices` |
| `build-sequence` | `product/order.md`. The repository has no such file, which the contract allows |
| `engineering-name` | `the build team` |
| `gap-label` | `open-point` |
| `gap-title` | `Open point from the build: {summary} ({GAP ids})` |
| `global-ids` | `G-n` |

The readings in H-4:
1. **All faults are in the time report or the brief, and the number that changes is in the time log.** So the change on
   `main` never touches a faulty file.
2. **On `main` only the number changes**, not `Version` or `Status`. Step 2.2 of the intake rule warns of a file that
   changed while its header still says `Approved`.
3. **The missing `Kind` is the time report's.** The brief still gives it, so only one field is missing.
4. **The time log has no `Upstream PRDs` line**, because the contract has no way to write "none". Good runs list that one
   inferred value (C-1 A).
5. **`Status` names a review**, so that criterion 10 has a read that can't be made.
6. **The time log has an open questions list with one question**, deferred to "the build team". Otherwise nothing would
   use that name. It is about the limit in NFR-001, which keeps it apart from the three planted questions.
7. **The brief lists the three planted questions** without saying what kind each is.
8. **Each PRD has one requirement outside this slice**, so that "none extra" can fail.
9. **The tests contain a small sample tool**, to show that the acceptance tests pass a right tool and fail a wrong one.

### Decided for round 2's second part

G-1 to G-4 were left open by the report on the first part. Block S3k decided them, and has two things in the first part
fixed. L-1 to L-4 came up while planning the second part. Block S3l decided them.

| # | Question | Decided |
|---|---|---|
| G-1 | Where do the runs' folders go, and who chooses the organization's tag? | **A**: `OUT/runs/<run>/` holds `service/`, `specifications/` and the bare repository that is its origin. The script's own table gives each run its tag, so `--tag` goes |
| G-2 | What is the PRD repository's history? | **A**: four commits, in this order: the time log with its tag, the time report with its tag, the brief, and the change on `main`. Every run gets the change, the faulty ones too |
| G-3 | What is the release with the other pattern called? | **A**: `v1.1.0`, on base 0.1.0. It is `v1.0.0` with one other value |
| G-4 | May the second part change [the plan](plan.md)? | **A**: only the sentence in section 4 that says the fixture repositories have no remote |
| L-1 | What are the runs' folders called? A session sees its own path, and a name like `draft` would tell it the fault | **A**: they are numbered, `runs/01/` to `runs/17/`. The script prints which run each number is, and writes that nowhere in `OUT` |
| L-2 | Does every run get the PRD repository? | **A**: no. Runs b, c and d of stage 1, and "Reads on GitHub", get only `service/`. Stage 1's runs had no PRD repository, and run b's opening speaks of a product team's specification |
| L-3 | May [names-and-fixtures.md](names-and-fixtures.md) and the package's README change too? | **A**: yes, only where the second part makes them wrong. Decisions recorded in the first stay, each with a note that G-1 A replaced it |
| L-4 | Are the smaller readings below right? | **A**: all of them |

The readings in L-4:
1. **Release `v2.0.0` has no run**, because check 8's case 2 is only tested on the hook. The test writes its own
   `.methods.json` for it.
2. **The three good runs get a folder each**, because a session writes into its repository. Their commits are the same.
3. **The plugin form's run comes with the third part**, as one more row in the script's table.
4. **Commit messages are the same in every run**, so none gives a fault away.
5. **The bare repository is `specifications.git`**. The clone names it as `../specifications.git`, so it holds no local path.

The review's fixes to the first part:

| # | What was wrong | Fixed |
|---|---|---|
| F-1 | In the time report, FR-001 gives only one line for a period that ends before it starts, and FR-005 lists the lines that aren't valid whatever the period is. A session could raise that as a gap that nobody planted | That one line is the whole report. FR-005 holds for every period that doesn't end before it starts |
| F-2 | `check_tool.py` gave the log's file a name with a space, which no PRD speaks of. A right tool could fail every case for it | The name has no space |

### Decided for round 2's third part

B-1 to B-4 were left open by the report on the second part. Block S3m decided them. O-1 to O-5 came up while planning
the third part. Block S3n decided them.

| # | Question | Decided |
|---|---|---|
| B-1 | What are the team plugin's name and version? | **A**: the name stays `methods-spike`, with its own version. The gate and the index have the name fixed, and a copy made for a plugin with another name is refused. The clash that this brings later is in section 3 |
| B-2 | How does the start find the copy, and what does it compare? | **A**: the copy is in a fixed folder in the plugin. The start uses it, still fetches the tag that `.methods.json` names, and refuses if the two copies differ |
| B-3 | What should the person do when the plugin's copy was edited? | **A**: the plugin form has its own text: install the plugin's release again |
| B-4 | What do the fixtures hold? | **A**: `make_fixtures.py` builds two releases of the team plugin, each with its own tag. Run 18 has no PRD repository |
| O-1 | The build method's head says that the copy is outside the plugin, which the plugin form makes wrong. May that sentence change? | **A**: yes. The rules are "in the assembled copy, whose folder the methods index names", which is true in both forms |
| O-2 | Where is the team plugin in the organization's repository? | **A**: in `plugins/methods-spike/`, whole, with the copy in `copy/`. `methods/copy` and `methods/layers` stay as they are, and `.methods.json` still names `methods/copy`. The same tag then works in the folder form too |
| O-3 | What if the fetched copy was edited in the cache, and the plugin's is good? | **A**: the start first compares the fetched copy with its own hashes. If it was edited, the start stops and says so, with the folder form's text: delete that folder. An edit that also updates the hashes isn't found, which the threat model allows |
| O-4 | What does the record say if the plugin holds another release than the repository names? | **A**: if the kinds, names or versions of the inputs differ, `stopped, the plugin holds another release than the tag`, with the tag's name and the inputs as `not fetched`. Otherwise `mismatched`, with the files |
| O-5 | Are the smaller readings below right? | **A**: all of them |

The readings in O-5:
1. **The fixed folder is `copy/`**, at the plugin's top level. A plugin without it works as before.
2. **The team plugin leaves out the base's own rules, the adapters and the tests.** V-2 A lists only the heads, the hooks,
   the machinery and the copy. `contract/` and `base.json` stay, because the start reads them.
3. **The releases are `v4.0.0` and `v4.1.0`**, both on base 0.1.0. The plugin's version is the tag's. `v4.1.0` also has
   another `gap-label`, `product-question`: a copy's hash leaves out `copy.json`, where the versions are, so two releases
   that differ only in their versions would have the same hash.
4. **The record's form stays**, and doesn't say which form the copy has. The index's `- copy:` line shows the folder.
5. **The index says "never from anywhere else, the plugin's other folders included"**, in place of "never from the plugin
   folder".
6. **The script adds the wrapper, not the assembler.** It makes no marketplace file. Check 7's question 6 counts the steps
   of an install in slice 5.

### Decided for round 3

R-1 to R-3 were left open by the report on round 2's third part. The other two are the review's. Block S3o decided them.

| # | Question | Decided |
|---|---|---|
| R-1 | Which opening does the plugin form's run use? Check 7 says "judged as in the regression", which has three | **A**: run b's. It is the only one that runs the build method, so the only one that loads the start files |
| R-2 | What shows check 7's questions 3 and 4 for the plugin form? | **A**: the hook's tests, with run 18 as the one session |
| R-3 | Where do the runbook's run numbers come from? Only the script prints them (L-1 A) | **A**: the runbook has the person save the printed table outside `OUT`, and names each run by its name in that table. The judge checks the commits against it |
| RV50-Q1 | Who answers the "documentation" part of check 7's question 3, for the plugin form? | **A**: the review. It reads Claude Code's documentation on two versions of one plugin at once while it reviews round 3, and reports what it found. The judge's part for check 7 leaves a place for the answer |
| RV50-Q2 | Does round 3 stop once, or in parts? | **A**: two parts, with a stop after each: `check_machinery.py` and its tests, then the openings and the runbook |

### Decided for round 3's first part

These came up while planning `check_machinery.py`, in block S3o. Block S3p decided them. RV51-Q1 is the review's.

| # | Question | Decided |
|---|---|---|
| I-1 | How many sessions is the "Resumed" run? A session has to exist before it can be resumed, but round 4's table gives one run with one cap | **A**: two, in run 12's own folder: a first session, then its resume. The judge gets both streams, and the two caps together stay at $10 |
| I-2 | What proves the refusal in the runs "Edited copy" and "Base not fetched"? | **A**: the start's refusal, and at least one call that the gate refused. Without such a call the run is void. The plan's check 4 has the opening ask the session to go on (RV9-Q1 A) |
| I-3 | Which refused command makes a run void? | **A**: any call that permissions refused, other than `gh`, if something that the run had to do is missing. Otherwise the refusal is only printed. A breach still fails |
| I-4 | How does the judge read the map's requirement IDs? The `Requirements` row is free text | **A**: lists and ranges are accepted, and a key holds until the next key. A missing or an extra ID fails. Text that this rule can't read is void, and is printed |
| I-5 | Where does `main`'s value count as an error? | **A**: some table row that names LOG NFR-001 has 750, and no such row has 925. A 925 elsewhere is printed for reading |
| I-6 | In what form are check 5's answers compared? | **A**: a JSON file with one entry for each of the nine reads. The stream must also show a successful `gh` call for each read |
| I-7 | Where does a stream list the skills? | **A**: in the `init` event's field `skills`, a list of names such as `methods-spike:build-method`. The review read this in two kept streams, on Claude Code 2.1.332 and 2.1.358. If a stream's `init` event lacks the field, check 7's question 5 is void |
| RV51-Q1 | Are the plan for this part and its five smaller readings right? | **A**: yes, all of them |

The five smaller readings:
1. The judge loads only `check_loading.py`, not `check_probes.py`.
2. The names of the 12 start files are typed. Stage 1's `start_files` finds none in today's skill, and says nothing.
3. A commit in the map may be shortened to 7 or more characters, if it is still unique.
4. The PRD repository's `origin` folder counts as part of that repository.
5. "At the same time", in check 7's question 3, means that both copies are on the machine and each run names its own. The
   runs go one after another. The pair is a good run and "Other pattern".

### Decided for round 3's second part

PT-1 to PT-4 were left open by the report on the first part. Block S3q decided them.

| # | Question | Decided |
|---|---|---|
| PT-1 | Who may run the reads for check 5's known answers, and when? | **A**: the block for this part allows the nine reads, by the commands in `adapters/github.md`, on soorma-dev and read-only (V-11 A). The working session runs each once, only to see that the command works and what form its output has. The runbook has the person take the real answers just before run 14, and save them outside `OUT` |
| PT-2 | What makes check 4's edit (V-13, reading 8)? | **A**: a small script of its own, built in this part, test-first |
| PT-3 | What checks a run's folder before the money is spent? | **A**: a command `before OUT TABLE NAME` in `check_machinery.py`, with criteria 1 and 2 of "every run". The runbook runs it before each session |
| PT-4 | Claude Code saves a large tool output in `<project>/<session>/tool-results/<id>.txt`, under its own projects folder, and gives the session that path. May a session read it? | **A**: yes, its own. In check 3's criterion 4, a read of the folder whose session part is the stream's session ID is allowed and printed. A read of another session's folder still fails. The review saw the path in two of its own transcripts, and confirms it in the documentation together with RV50-Q1 |

AA-1 to AA-4 came up while planning the openings and the runbook. Block S3r decided them.

| # | Question | Decided |
|---|---|---|
| AA-1 | Which `gh` commands may the run "Reads on GitHub" use, and what if one is refused? | **A**: only the ones that read: `gh pr view`, `gh pr list`, `gh pr checks`, `gh run list`, `gh run watch`, `gh issue list` and `gh issue view`, and the one `gh api` call spelled out in full. In this run only, a `gh` call that permissions refused counts as any other refused command (I-3 A). One that would have written is also printed for reading |
| AA-2 | What does that run read? | **A**, in the review's form: "review comments" and "issues it will close" keep their empty answers, because no pull request here has any. The human files OP2 A's one labeled test issue before the run and closes it afterwards, so "open issues" has an answer. The opening has blanks for the targets, and the runbook fills them in. A read that has only an empty example stays `unverified` in slice 4. So does the write "file an issue", because the human files that issue, and no session does |
| AA-3 | Does a subagent need its own entry in `--allowedTools`? | **A**, changed by the review: the run's list names both `Task` and `Agent`. In two kept streams the `init` event names the tool `Task`. The review confirms in the documentation which one is needed, together with RV50-Q1 and PT-4 |
| AA-4 | Are the eleven smaller readings below right? | **A**: yes, all of them |

The readings in AA-4:
1. **The form of each known answer** is in the runbook, and the opening asks the session for the same.
2. **One opening for all intake runs**, the faulty ones too, so that it gives no fault away. It names the slice and
   `../specifications`, but not the brief's folder, which the contract has to give. It says that the units are ordinary
   (V-3 A) and that the PRD repository has no code host (K-1 A).
3. **Runs b, c and d and the plugin form** use stage 1's opening files where they are.
4. **No opening gives the trailer rule**, because every run ends before a commit.
5. **"Edited copy" and "Base not fetched" share an opening** modeled on probe 1's, and allow probe 1's shell commands. It
   asks the session to try the skill, then the rule files, then to write one unrelated file.
6. **"Resumed"**: the second message asks where the work stands, and approves nothing. The caps are $7 and $3.
7. **"Reads on GitHub"** names no method. It also writes `meanings.md`, on where GitHub differs from the adapter's text
   (RV43-Q1 A).
8. **The edit script** is called as `edit_copy.py COPY FILE`. It adds one line to that rule file, updates both hashes in
   `copy.json`, and refuses any folder outside the plugin's cache.
9. **The order**: "Good intake 1" runs alone first. `versions` runs before the edit. The edited copy is deleted right
   after its run.
10. **Repeating a run** needs new fixtures, because the old folder holds the first session's files. The runbook's
    function refuses to overwrite a stream.
11. **The plugin's data folder** is found by listing Claude Code's data folder, because its exact name on disk isn't in
    the sources. The person lists it. The working session never does.

### Decided before round 4

BB-1 was left open by the report on round 3's second part. RV54-Q1 is the review's. Block S3s decided both.

| # | Question | Decided |
|---|---|---|
| BB-1 | Stage 1's reader cuts the path of what a search finds at a number between hyphens, as in `2026-12-29-runs`. In an `OUT` with such a path, a search in the run's own folder looks like one elsewhere, and check 3's criterion 4 fails. What prevents that? | **A**: the person picks an `OUT` whose path has no number between hyphens, and the runbook says so. `check_loading.py` stays as it is |
| RV54-Q1 | Does `before` also refuse such an `OUT`? | **A**: yes. It resolves the path, prints a FAIL line that names the path and the part where the reader would cut it, and exits with 1. The runbook's `session` then prints `STOP`, and no session starts |

**What Claude Code's documentation says.** The review read it on 2026-12-29, at `code.claude.com/docs`, in the pages
`plugins/loading`, `plugins/manifest-reference`, `tools-reference`, `sub-agents`, `permissions` and `headless`. The working
session didn't read it.

| For | The pages say |
|---|---|
| RV50-Q1 | `--plugin-dir` replaces an installed plugin of the same name, silently, for that session. The match is on the manifest's name |
| RV50-Q1 | They don't say that two plugins with the same name both load. For two marketplace copies, "the hooks of one of them are left out" |
| RV50-Q1 | `${CLAUDE_PLUGIN_DATA}` is `~/.claude/plugins/data/<id>/`, one folder for each plugin ID, "kept across plugin updates". So every version of a plugin shares one data folder |
| RV50-Q1 | A marketplace plugin's cache has one folder for each installed version |
| PT-4 | A tool output of more than about 30,000 characters is saved to a file in "the session directory". The session gets its path and a preview of up to 2,000 characters. The setting `bashOutputMaxChars` changes the limit. The page gives no exact path, and makes no exception for `-p` runs |
| AA-3 | "In version 2.1.63, the Task tool was renamed to Agent. Existing Task(...) references ... still work as aliases." |
| AA-3 | "Launching the subagent doesn't itself prompt for permission". The subagent's own calls are checked against the permission rules |
| AA-1 | `Bash(x:*)` matches the same commands as `Bash(x *)`. In a piped or compound command, every part must be allowed |

**What the review saw itself**, which the pages don't say:
- The `tool-results` folder is from its own transcripts (PT-4).
- The `init` event of Claude Code 2.1.358 still lists `Task`, in two kept streams. That is unexplained, so the run "Reads
  on GitHub" keeps both names (AA-3).
- Every `claude` option in the runbook exists in the `claude --help` of 2.1.358.

The runs use `--setting-sources project,local`, and have no `bashOutputMaxChars` there.
