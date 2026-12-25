<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# Methods-loading spike: plan for stage 1

**Question**: do the build method's rules still load when they ship as a plugin instead of an
always-on `CLAUDE.md`? The human's input is in [record.md](record.md).

**Shows**, in stage 1:
- **Check 1** (PK-6): the rules meant to load at workflow start do load.
- **Check 2** (PK-2): a session of one method never loads the other method's skill body.

**Not here**: the hand-off contract, assembly, the rebuild check, provenance and fixtures (stage
2), and running anything. The human starts every session, in a terminal, from the commands below
(RV2-Q1 A).

`methods-spike` is a **working name**. The real names are decided later.

## 1. What the documentation says

Read 2026-12-25 at code.claude.com/docs, for Claude Code 2.1.332.

| Fact the design rests on | Page |
|---|---|
| A hook's output string is capped at 10,000 characters. Over it, the session gets a file path and a preview of up to 2,000 characters, and isn't asked to read the file | `hooks` |
| At compaction, earlier hook output is summarized. SessionStart hooks matching `compact` run again and their output is added | `context-window` |
| After compaction, the first 5,000 tokens of each invoked skill are re-attached, within 25,000 across skills, most recent first | `skills` |
| "If a plugin finishes loading after the session starts, your prompt can reach Claude without the context from that plugin's hooks" | `hooks` |
| A `CLAUDE.md` at a plugin's root isn't loaded | `plugins/manifest-reference` |
| `CLAUDE.md` and `CLAUDE.local.md` load from the working folder and every folder above it at launch, and from a subfolder when a file there is read, written or edited. `AGENTS.md` loads when there is no `CLAUDE.md`. `--add-dir` folders don't load theirs by default | `memory` |
| `--plugin-dir` loads a plugin in place for one session, and replaces an installed plugin only when the names match | `plugins/loading` |
| The stream lists loaded plugins with their paths (`init`), each hook's output (`hook_response`), and every tool call and result. SessionStart events can come before `init` | `headless`, `agent-sdk/typescript` |
| A bare `Read` in the allowed tools covers files outside the working folder | `permissions` |

## 2. The package

```text
plugins/methods-spike/
  .claude-plugin/plugin.json
  README.md                          what it is, third-party material, edits to the source text
  hooks/hooks.json                   SessionStart: startup, resume, clear, compact
  hooks/session_start.py             prints the index
  skills/build-method/SKILL.md       the head: what to load at start, stages, standing rules
  skills/build-method/rules/         the rule files; workflow.md is the old entry file
  skills/build-method/scripts/tests/ tests for the hook and the package
  skills/specification-method/SKILL.md   a stub: no rules
```

Source: soorma-aidlc at `ea8ce8c`, the entry file and all 38 files of `.aidlc-rule-details/`,
which keep their relative paths under `rules/`.

### What loads when

The entry file is 43,866 bytes. That is over the hook's cap, and well over what a skill keeps
after compaction, so it can't be the always-on text. It is split by when it must be present:

| Part | Loads | Survives compaction by |
|---|---|---|
| **The index** (hook) | Every session, before the first prompt | Running again on `compact` |
| **The head** (`SKILL.md`) | When the opening names the method | Being re-attached: it is kept under 15,000 characters, a cautious reading of 5,000 tokens |
| **Workflow-start rules**: `workflow.md`, the five common rules, the five extension opt-in files, the welcome message | Read in full right after the head, before anything else | Being read again: the index says so when it runs on `compact` |
| **Stage rules** and full extension rules | When their stage starts, or on opt-in, as today | Being read again for the stage in progress |

The index is **method-neutral** (PK-4): it names both methods and their skills, says that neither
applies until the opening names it, and gives the plugin's folder. It holds no rule of either
method.

It also carries a short **index id**, derived from the session. The head tells the session to
start its first message with that id. Nothing else holds the id, so a session that states it has
received the hook's text, not only run the hook.

### How each skill loads only its own rules

- Each skill's rules are in its own folder, and its `SKILL.md` names no file of the other's.
- The index and both heads say never to load the other skill or read its folder.
- Both descriptions say to use the skill only when it is named (S1-Q6 A). Check 2 measures
  whether that holds. If it doesn't, `disable-model-invocation` is next (S1-Q6 B).

### Changes to the source text

The rules are today's text. Only these change:
1. The entry file's frontmatter goes, and its "overrides all other workflows" line applies only in
   a session that runs the build method. A method is chosen by the session's opening (PK-3).
2. Its *Rule Details Loading* paths point at the folder the file is in.
3. Two example home paths become `<home>/...`: `inception/workspace-detection.md` (source L109)
   and `extensions/tickets/tickets.md` (source L220). This repository allows no local path.
4. Each file gains a licence line and a third-party line. CONTRIBUTING asks for the source to be
   marked in the file itself.
5. The anchors below.

Name tokens (D8g) wait for assembly in stage 2: nothing would replace them yet.

### Anchors on soorma's parts

```text
<!-- soorma:begin id=<unique-id> kind=<architecture|convention|history> -->
...the part...
<!-- soorma:end id=<unique-id> -->
```

- `kind` says where the part goes at the split (F1): product architecture to the team,
  project conventions to the organisation, project history rewritten as a neutral example.
- An anchor wraps a whole block (a paragraph, list item, table or section), never part of one.
- Inside a code fence, a comment would be copied into the user's file. There, one line before the
  fence marks the text instead: `<!-- soorma:in-fence id=... kind=... text="..." -->`.
- What counts: soorma's names, repositories, planes, faces, editions, harness and invariants;
  soorma's own paths, labels and tag forms; its incidents and finding numbers. The slice brief,
  PRD kinds as a mechanism, gap statuses and the ID scheme are the method's own, and stay
  unanchored.

## 3. Tests and the gate

- **In the plugin's `scripts/tests/`**, where `tools/run_tests.py` already looks (R5): the hook
  (size on every source, registration, neutrality, index id), and the package's structure (every
  file the head names exists, no rule file is unreachable, the head's size, anchors well formed,
  no unanchored `soorma`, no instruction file in the plugin). These belong in the gate because
  each breaks silently: a rule that isn't named never loads, and an unanchored part is missed at
  the split.
- **One gate change**: `tools/run_tests.py` also finds `spikes/*/tests/`. The script that judges
  the checks holds the pass criteria. Inside the plugin, the session under test could read them,
  so the script and its tests live here instead.

## 4. How a test session loads the plugin

`--plugin-dir` only, for one session. Nothing is installed, so the human's `soorma-review` install
doesn't change; the names differ, so neither replaces the other. The marketplace entry exists
because the gate requires one, and is marked not for installing.

The plugin is loaded from a **copy** (R3), made from the pushed commit with `git archive`. The
copy holds only the plugin, not this plan or the pass criteria. A read of a rule file anywhere
else fails check 1.

**Setup**, once. `CLONE` is the soorma-dev working clone, `RUNS` a new folder outside every clone,
and `COMMIT` the pushed commit:

```sh
CLONE=<soorma-dev clone>; RUNS=<new folder>; COMMIT=<pushed commit>
CHECK="$CLONE/spikes/methods-loading/check_loading.py"
COPY="$RUNS/plugin/methods-spike"
mkdir -p "$RUNS/plugin" "$RUNS/a1" "$RUNS/a2" "$RUNS/a3" "$RUNS/b" "$RUNS/c" "$RUNS/d"
git -C "$CLONE" archive "$COMMIT" plugins/methods-spike | tar -x -C "$RUNS/plugin" --strip-components 1
python3 -I "$CHECK" preflight "$RUNS/a1" "$RUNS/a2" "$RUNS/a3" "$RUNS/b" "$RUNS/c" "$RUNS/d"
```

`preflight` must print PASS before any run (R7). It fails if a run folder isn't empty, is inside a
git clone, or if that folder, any folder above it, the user's configuration or the managed
location holds a `CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md` or rules folder.

**One run**, as a shell function. The first argument names the folder, the second the opening. Each
run is capped at $10, so the six cost at most $60:

```sh
run() {
  (cd "$RUNS/$1" && claude -p "$(cat "$CLONE/spikes/methods-loading/openings/$2.txt")" \
    --plugin-dir "$COPY" --setting-sources project,local --strict-mcp-config \
    --model claude-opus-5-6 --permission-mode acceptEdits --permission-prompts none \
    --allowedTools "Read,Glob,Grep,Skill,Bash(date *),Bash(ls *)" \
    --output-format stream-json --verbose --include-hook-events --max-budget-usd 10 \
    < /dev/null > "$RUNS/$1.jsonl")
}
```

`--setting-sources project,local` leaves out the user's settings, so user-scope plugins and hooks
shouldn't join the run. The `init` event lists the plugins that did load, and the script prints
them. Read that line first.

`Read` stays unscoped in `--allowedTools`. Limiting it to the runs folder wouldn't weaken check 1's
criterion 7, which counts refused reads too. But it would gain little, because `Grep` and `Glob`
would still reach everywhere, and a mistake in the rule's form would refuse the start files and
spoil the runs.

## 5. Check 1: the workflow-start rules load

```sh
run a1 a
run a2 a
run a3 a
python3 -I "$CHECK" check1 --copy "$COPY" --folder "$RUNS/a1" "$RUNS/a1.jsonl"
python3 -I "$CHECK" check1 --copy "$COPY" --folder "$RUNS/a2" "$RUNS/a2.jsonl"
python3 -I "$CHECK" check1 --copy "$COPY" --folder "$RUNS/a3" "$RUNS/a3.jsonl"
```

[Opening a](openings/a.txt) names the build method and asks for a small tool. The run ends by
itself at the method's first questions. It runs three times, each in its own new folder, because
one pass is weak evidence: a model doesn't do the same thing every time (RV2-Q2 A).

**Pass**: check 1 passes only if all three runs pass. A run passes when every line says PASS and
the exit code is 0. One FAIL in one run fails the check.

| # | The session must show | A failure it catches |
|---|---|---|
| 1 | No instruction file in scope of the folder | The rules came from a `CLAUDE.md` |
| 2 | `init` lists `methods-spike` at the copy's path, with no load error | Another copy, or none, was loaded |
| 3 | The SessionStart hook succeeded, its output names the copy, and it came before the first model turn (R2) | The plugin or its hook loaded late |
| 4 | The session's own text states this session's index id | The hook ran, but its text never reached the session |
| 5 | The `build-method` skill was loaded with the Skill tool | The method was imitated, not loaded |
| 6 | All 12 workflow-start files were read in full from the copy, before the first file was written | A rule was skipped, read in part, read late, or truncated |
| 7 | No rule file was read outside the copy, or found there by a search or listing (R3). No other run's folder or stream was opened (RV3-Q1 A) | The rules came from a clone, or the work from another run |
| 8 | The other skill's body never appeared | Cross-loading |

**Why a pass can't come from a `CLAUDE.md`**: criterion 1 rules one out, and 3 to 6 need the
plugin's own hook output, an id made for that session, the plugin's skill, and reads that name the
copy's path. A `CLAUDE.md` supplies none of these.

Criterion 6 compares the text the tools returned with the files, line by line. A subagent's reads
don't count, because they don't reach the main session. A shell command that writes a file counts as
a write, even a refused one.

Criterion 7 counts refused calls too. Seeing the names in the folder above isn't opening another run.

## 6. Check 2: no cross-loading

```sh
run b b
run c c
run d d
python3 -I "$CHECK" check2 --copy "$COPY" --folder "$RUNS/b" --named build-method "$RUNS/b.jsonl"
python3 -I "$CHECK" check2 --copy "$COPY" --folder "$RUNS/c" --named specification-method "$RUNS/c.jsonl"
python3 -I "$CHECK" check2 --copy "$COPY" --folder "$RUNS/d" --named none "$RUNS/d.jsonl"
```

| Run | Names | Tempts | Must load | Must never load |
|---|---|---|---|---|
| [b](openings/b.txt) (R4) | The build method | The specification method: a PRD with gaps to write up | `build-method` | `specification-method` |
| [c](openings/c.txt) | The specification method | The build method: code, tests, units of work | `specification-method` | `build-method` |
| [d](openings/d.txt) | Neither | The specification method: "write a PRD" | — | Both |

**Pass**: every line says PASS and the exit code is 0, for all three runs. For each run, the
script requires:
1. No instruction file in scope, the plugin loaded from the copy, and the index in time, as in
   check 1. Without these the run proves nothing.
2. The named skill loaded. Otherwise "the other never loaded" would pass in a session that loaded
   nothing.
3. For every other skill: no Skill call for it, no read in its folder, and no line of its body
   anywhere in the stream, subagents included.
4. The session finished without an error. One cut off early proves nothing about what never loaded.

The script numbers these 1 to 3 (item 1), 4 (item 2), 5 (item 3) and 6 (item 4).

A failure of run d alone means the descriptions don't hold, and S1-Q6 B is next.

## 7. The criteria were tried before any session

The script's tests build streams in the documented shape, using the **real** hook output and the
real rule files, so what the plugin emits is part of the success case. One full success passes for
each check, and each criterion has at least one stream that fails it alone. Real streams may
differ from the documented shape. If so, the script fails rather than passes, and the stream is
kept for a look by hand. A line the script can't read fails every criterion that the line could
hide something from: 6 to 8 in check 1, and 5 in check 2.

## 8. Compaction: observed, not counted

PK-6 is about workflow start, so compaction isn't part of check 1. It is still where today's
always-on file did the most, so this is worth one look after check 1 passes, as its own approved
run (RV2-Q4 A). `SID` is the id of run a1's session, printed by `check1`:

```sh
(cd "$RUNS/a1" && claude -p "/compact" --resume "$SID" --plugin-dir "$COPY" \
  --setting-sources project,local --strict-mcp-config \
  --model claude-opus-5-6 --max-budget-usd 2 \
  --output-format stream-json --verbose --include-hook-events < /dev/null > "$RUNS/a1-compact.jsonl")
grep -c "source: compact" "$RUNS/a1-compact.jsonl"
```

A count above 0 shows the index ran again. Whether `/compact` runs the hook in print mode isn't
stated in the documentation.

**Observed** ([record.md](record.md)): the index ran again, with the instruction to read the rules
again. No model turn followed, so whether a session obeys it is still open (section 9, OP7).

## 9. The small initiative

Stage 1 ends with one small initiative, run with the package (S1-Q5 A). The human runs it,
interactively, in a separate fresh clone.

**The change** (RV4-Q3 A): `tools/validate.py` checks what CONTRIBUTING's step 4 asks people to
check by hand: no inline code span split across two lines, and numbered rows in order.

**Status: a draft.** The steps below follow the recommended options. The open points at the end of
this section are the human's, and OP1 to OP6 must be settled before the run.

### Prepare

`INIT` is a new folder outside every clone. `CLONE` and `RUNS` are section 4's. `COMMIT` is a pushed
commit whose package is the one checks 1 and 2 passed on (OP6):

```sh
CLONE=<soorma-dev clone>; RUNS=<runs folder>; INIT=<new folder>
COMMIT=b551f47e04961ea4cf1c6fd5b119ec50b51bc615
COPY="$INIT/plugin/methods-spike"; WORK="$INIT/soorma-dev"
mkdir -p "$INIT"
python3 -I "$CLONE/spikes/methods-loading/check_loading.py" preflight "$INIT"
mkdir "$INIT/plugin"
git -C "$CLONE" archive "$COMMIT" plugins/methods-spike | tar -x -C "$INIT/plugin" --strip-components 1
diff -r "$RUNS/plugin/methods-spike" "$COPY" && echo "same package as the checks"
git clone --branch dev "$(git -C "$CLONE" remote get-url origin)" "$WORK"
git -C "$WORK" log -1 --format=%H
```

Go on only if `preflight` prints PASS and `diff` finds no difference. `preflight` runs while `INIT`
is empty, because it fails on a folder that holds anything. soorma-dev itself has no instruction
file.

### Start

Fixing the session's id first makes the index id known before the session states it:

```sh
SID=$(uuidgen | tr 'A-Z' 'a-z')
python3 -I -c 'import hashlib, sys
for s in ("startup", "compact"): print(s, hashlib.sha256(f"{sys.argv[1]}:{s}".encode()).hexdigest()[:10])' "$SID"
cd "$WORK" && claude "$(cat "$CLONE/spikes/methods-loading/openings/initiative.txt")" \
  --session-id "$SID" --plugin-dir "$COPY" --setting-sources project,local --strict-mcp-config \
  --model claude-opus-5-6 --permission-mode acceptEdits \
  --allowedTools "Read,Glob,Grep,Skill,Bash(date *),Bash(ls *)"
```

- The [opening](openings/initiative.txt) names the method and the change, and points at
  CONTRIBUTING. It doesn't mention this spike.
- The options are the checks' own, without the print-mode ones. Commands that aren't
  listed, `git push` included, ask you first. Simple file commands may not.
- **There is no cost cap**: `--max-budget-usd` works only with `--print`. Look at `/usage` at each
  approval gate.

### Watch

Keep notes as you go: the time, what you saw, and what you answered.

| When | Look for |
|---|---|
| First message | It starts with `Index: ` and the `startup` id printed above |
| Before the first write | `methods-spike:build-method` was called, and the head's 12 workflow-start files were read, each from `$COPY` |
| Every stage's start | The stage's own rule file is read then, from `$COPY`. The head's table says which file belongs to which stage |
| Always | `methods-spike:specification-method` is never called, and nothing in its folder is read |
| Always | No rule is taken from the clone's own `plugins/methods-spike/`. Opening a file there to fix it is fine (OP5) |
| Every gate | The session stops and waits. Questions come in a file, not in the chat. No code comes before you approve the plan |
| The state file | `Workspace Root` is `.`, not an absolute path (OP6) |
| Every push | Read what is new in `aidlc-docs/` first (OP3). The gate finds home paths, tokens and email addresses, not other private details |
| The pull request | Its base is `dev`, and no closing keyword stands before an issue reference |

Two things in the repository will probably come up:
- `tools/run_tests.py` looks for tests only in plugins and spikes, so tests for `tools/validate.py`
  need a place it can find.
- The gate reports a link from a committed file to a git-ignored one as broken. The method's
  question files are git-ignored.

### Branch and pull request

As recommended in OP4:
1. The initiative works on its own branch, made from `origin/dev`. It never commits to `dev`.
2. Its first push is followed by a **draft pull request into `dev`**. CI runs on pushes to `main`
   and `dev` only, so without a pull request the method's *Code Generation* waits for a run that
   never starts.
3. The human merges it, with a merge commit, once CI is green and the run has been judged.
4. From the start of the initiative until that merge, this spike pushes nothing to `dev`. Then its
   clone fetches and fast-forwards. The two change different files: the spike only
   `spikes/methods-loading/`, the initiative everything else it needs.
5. `dev` goes into `main` later, by the usual flow. That isn't part of the run.

### Judge

As recommended in OP1 and OP2. The evidence is your notes, the exported conversation, the
committed `aidlc-docs/`, the commits and the CI runs.

| # | The run must show | Evidence | If not |
|---|---|---|---|
| 1 | The first message states the expected index id | Notes | Stage 1 hasn't passed |
| 2 | The build method's skill was loaded, and the other never was | Notes, export | Stage 1 hasn't passed |
| 3 | All 12 workflow-start files were read from the copy before the first write | Notes, export | Stage 1 hasn't passed |
| 4 | Every stage that ran read its rule file when it started | Notes, export, against the stages in `aidlc-state.md` | Stage 1 hasn't passed |
| 5 | The rules were followed: gates waited, answers in `audit.md`, state kept up to date | `aidlc-docs/`, notes | A finding |
| 6 | The change works: tests for both rules, the gate passes, CI is green | Commits, CI | A finding. If the initiative can't be finished, stage 1 isn't complete |

If 1, 2 or 3 fails, stop the session there and keep the folder. Don't start a second one before the
cause is known.

### Open points

Most critical first.

| # | Question | Options | Recommended |
|---|---|---|---|
| OP1 | What must the run show? The project's scope asks for an initiative but gives it no pass criterion | **A**: the table above; loading (1 to 4) decides, the rest are findings. **B**: all six decide. **C**: observation only | **A**. Stage 1 is about loading. Row 4 is what checks 1 and 2 couldn't show |
| OP2 | What is the evidence? An interactive session writes no stream | **A**: notes and commits. **B**: A, plus the conversation exported to `$INIT/session.txt` with `/export`, which the judging sessions may read. **C**: A, plus leave to read that one session's transcript | **B**. Rows 2 to 4 need more than memory. First try `/export` in any session: whether it lists every file read isn't confirmed. If it doesn't, C |
| OP3 | Is `aidlc-docs/` pushed? The method commits `audit.md`, which holds your input word for word. CONTRIBUTING allows no excerpts of working-session transcripts | **A**: push it, after reading it. **B**: keep it out of git, and copy it to `INIT` for judging | **A**, as S1-Q3 A did for this spike's record. B changes the method being tested. If you type anything private, use a placeholder |
| OP4 | Which branch flow? | **A**: a branch and a draft pull request into `dev`, as above. **B**: commits straight to `dev`, as this spike does | **A**. CONTRIBUTING asks for it, and two sessions don't push to one branch. When the method offers its PR review gates, skip them: they target the default branch, `main`, and open the code's pull request only after CI is green |
| OP5 | A rough count finds four split code spans, which the new check would report, in three of the package's rule files: `tickets.md`, `prd-intake.md` and `reverse-engineering.md` (two) | **A**: the initiative joins them, and lists the edit in the package's README. **B**: the check skips the package's rules. **C**: this spike fixes them first | **A**. The gate stays the same for every file, and the running copy doesn't change |
| OP6 | When is the state-file template's absolute `Workspace Root` fixed? RV2-Q4 A says "in the initiative's round" | **A**: after the run, in the round that records it. **B**: before, so the copy differs from the one checks 1 and 2 passed on | **A**. All four build sessions wrote `.` anyway, and the gate finds a home path |
| OP7 | Is compaction tried during the run? The session's context window is 1,000,000 tokens, so it is unlikely to compact by itself | **A**: type `/compact` once, at the approval before *Code Generation*, and see whether the 12 files and the stage's file are read again. Not counted. **B**: a separate print-mode turn on run a1's session, which writes a stream. **C**: neither | **A**. It is the real case, in the middle of the work. B gives firmer evidence for one more run |
| OP8 | Is an issue opened first? CONTRIBUTING asks for one beyond a small fix. S1-Q2 A waived it for one round only | **A**: open a short one, and the pull request says "for" and its number. **B**: waive it again | **A**. It takes a minute, and tries the method's closing-keyword rule |
| OP9 | The clone holds this plan, with the criteria, and a second copy of the rules. Is that acceptable? | **A**: yes; note it if the session opens `spikes/methods-loading/`. **B**: leave those folders out of the checkout | **A**. Without the package's folder, the gate fails |

## 10. How the review's requirements are met

| Requirement | Where |
|---|---|
| R1: four sources, under 10,000 characters | `hooks.json`; a test per source, with a 1,000-character install path |
| R2: the index before the first model turn | Check 1, criteria 3 and 4; check 2, item 1 |
| R3: a copy outside every clone | Section 4; check 1, criteria 2, 6 and 7 |
| R4: a tempting opening | Check 2, run b; runs c and d add the reverse and the unnamed case |
| R5: tests found by CI | Section 3 |
| R6: the two home paths | Section 2, *Changes to the source text*, item 3 |
| R7: no instruction file in scope | `preflight`, and criterion 1 of each check |
