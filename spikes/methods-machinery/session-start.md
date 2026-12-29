<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# Slice 2, second round: the session start

At every session start, the plugin gets the copy a repository names, builds it again from its recorded inputs,
and compares the two. It prints a record of the result, and a gate refuses the methods if the copy isn't good.
This round builds that in the real package. It is judged by parts of checks 4 and 8 of
[the plan](plan.md), section 5.

**Status**: section 3 is decided, from block S2n on ([the record](../methods-loading/record.md)). All five
groups are built. What only a session can show waits for slice 3: the list is below section 1's table.
**This round is closed**: commit `cef2911`, CI run 52022505660, success. The next one's plan is
[names-and-fixtures.md](names-and-fixtures.md).

**What it rests on**: [assembly.md](assembly.md) for the copy and its inputs, [probes.md](probes.md) for what a
hook can and can't do, and the plan's section 3, *What a session start does*.

## 1. The groups

| Group | Builds | Tests show | Criteria |
|---|---|---|---|
| **1. The package as a base** | A version in `plugin.json`, the real `base.json` and the stub contract (section 2) | The real package assembles with no layer, and every rule file comes out byte for byte as it went in. An organization can set the method's folder and state file, and a team can't (D8g) | Assembly 1 and 7, on the real package |
| **2. The rebuild check** | `machinery/rebuild.py`: builds a copy again and compares every file, `copy.json` included. One function, and one command with an exit code | A good copy matches. An edit is named, exactly, even when the copy's own hash was updated too. So are a missing and an added file. Another format is refused, naming both | Check 4: 3 and 4. Check 8: 5 and 7 |
| **3. The cache** | `machinery/cache.py`: gets a plugin's base, or a copy with its layers, from a git tag, and keeps it | Two versions of one plugin stay apart. A full cache needs no network. A version that can't be fetched is named with its source. A damaged entry is found and never used | Check 8: 6, and the fetching in 1 to 3 |
| **4. The start** | `hooks/session_start.py`: reads the configuration value, uses groups 2 and 3, then prints the record and after it the index or the refusal. The `fork` start. The head points at the copy | Each of the five starts prints one record, with the values the test worked out itself. An edit after a good start is caught at the next one. A newer or older plugin still matches. The output and the time stay inside their limits | Check 4: 1 to 4, 7 and 8. Check 8: 1 to 5 and 7 |
| **5. The gate** | `hooks/gate.py`, from the probes' gate, on the real verdict | Without a good verdict, the methods' skills, the copy and the plugin's own rules are refused, and other work goes on. A gate that breaks keeps blocking | Check 4: 5. Check 8: 3 and 5 |

There is a stop after each group (RV10-Q6 A). The order lets each group use only what is already shown.

**What waits for a session**, in slice 3: that the record comes before the first model turn (check 4, 1), that a
refused session reads no rule (5), and the audit log's content (6). Checks 8.1, 8.3 and 8.4 also run as sessions
there. `check_machinery.py`, which judges sessions, is written with them. The runs also confirm that a subagent's
tool call carries the main session's ID (G5-4 A), and allow the copy's folder (G4-5 A).

**No model session** (RV2-Q1 A). The tests run each hook as Claude Code does, as a process with the event on its
standard input. They run no `claude` command.

**The tests' inputs**: throwaway git repositories with tags, made by each test in a temporary folder and used
as local sources. The small base and its layers give the deltas, because the real rules have no `base:` anchors
until the third round. The real package gives the values and the size. `make_fixtures.py` stays in the third round.

**How expected values stay independent**: a test works out hashes and commits with its own code, `shasum` or
git, never with the plugin's.

### What the threat model means here

The checks catch accidents (RV20-Q3 A). These need someone set on getting past them, so they are documented and
not detected:
- editing a cached file and the cache's own note of its hash together;
- editing the verdict that the start leaves for the gate;
- a configuration value or a source that points at rules made to mislead;
- the gate's known gaps, listed in the plan's section 3.

An edit made in the middle of a session is found at the next start, as check 4's criterion 4 says.

### The seams

| Deferred | The seam in this round |
|---|---|
| A layer in another repository, for team copies (RV21-Q3 A) | One function says where an input comes from, given its kind and name. Today it has two answers: the base's source, and the copy's repository |
| The release check in CI (LA-8) | The rebuild is a command with an exit code, and the hook calls the same function |
| The review plugin's base (RV-1) | The cache is keyed by plugin and version. The record is a list of inputs |
| Mirrors of the base (D8l) | The source is a setting, and the tests' local repositories use exactly that |
| The copy as a plugin (check 7) | The rebuild takes a folder, wherever it is. Slice 3 uses this: see *The plugin form*, below |
| Other agents (D4) | The rebuild, the cache and the record know no agent. Only the two hooks know Claude Code |
| A gate that lets calls through when it breaks (RV9-Q4) | One setting in the hook's registration |
| The full contract (slice 3) | The stub is one file that slice 3 replaces |
| The specification method's rules | One more line in `base.json`'s `folders` |

## 2. What the real package gets

**Group 1** adds all of it (RV21-Q1 B), and doesn't touch the rules. Its tests are in
`tests/test_package_base.py`.

- **`.claude-plugin/plugin.json`** gains `"version": "0.1.0"`.
- **`contract/contract.md`**, the stub: a header with `version: 0.1`, and a line saying that slice 3 replaces it.
  It also holds the record's form (ST7 A). Group 4 compares the hook's output with it, in the test
  `test_the_record_has_the_form_that_the_contract_gives`.
- **`base.json`**, at the package's top level:
  - `folders`: `build-method/rules` from `skills/build-method/rules`, and `contract` from `contract`. The first
    is the place that probe 2's session read from.
  - `contract`: `contract/contract.md`.
  - `values`, by D8g and D8p:

| Value | Default | Locked | Who may set it |
|---|---|---|---|
| `build-method-name` | `AI-DLC` | No | Organization, team |
| `build-docs-folder` | `aidlc-docs` | No | Organization |
| `build-state-file` | `aidlc-state.md` | No | Organization |
| `missing-base` | `stop`; the other choice is `continue` | No | Organization, architecture, team |
| `base-source` (ST4 B) | This repository's address | No | Organization |

The third round puts the first three into the rules as tokens. The contract's own configured values, such as the
PRD tag's pattern, come with the contract in slice 3.

**Tried in a scratch folder**: with a stand-in for these three files, the assembler built the real package with
exit code 0. All 39 rule files came out unchanged, in 0.24 seconds.

## 3. Where the plan is silent or contradicts itself

**Decided in block S2n**: ST1 **A**, ST2 **A**, ST3 **A**, ST4 **B**, ST5 **A**, ST6 **A**, ST7 **A**, ST8 **B**,
ST9 **A** and ST10 **A**. Every answer was the one recommended. The table keeps the options and the working
session's recommendations, as they were put to the human.

| # | Question | Options | Recommendation |
|---|---|---|---|
| ST1 | **What happens to the closed tests that are built from the live package?** The head and the index must now name the copy, but stage 1's and the probes' tests take both from the package. In a trial, the new head broke 7 of stage 1's 46 tests and all 58 of the probes' | **A**: those tests get a small frozen copy of three files (the head, `session_start.py` and `hooks.json`, as at `615dea7`), laid over the live package. Only their setup changes. **B**: the probes' tests are removed, since both probes are done, and stage 1's get A's treatment. **C**: the head and `session_start.py` stay as they are this round, with a new hook around them | **A**. The evidence stays runnable, and no assertion changes. With C, the head would send a session to the plugin's own rules while the index names the copy, and the same question returns in the third round |
| ST2 | **Is an edited copy the copy's fault or the cache's?** The hook fetches the copy into the cache (OP4 A). Check 4 calls an edited copy "mismatched". Check 8, case 6, blames the cache for a damaged entry and not the copy | **A**: the fetched copy is always judged as the copy: an edit is a mismatch, is refused, and isn't repaired without a word. Only the base and the layers are cache entries that can be damaged. **B**: any changed file in the cache is damage, and is fetched again | **A**. With B, check 4's edit could never be seen, because it would be repaired first. The refusal says how to repair it: delete the fetched copy and start again |
| ST3 | **Where is everything?** No source names the configuration file, a layer's folder beside the copy, or a base's tag | **A**: fixed places. The code repository's `.methods.json` gives `source`, `tag` and `copy`, the copy's folder. A layer is in `layers/<name>/` beside the copy's folder. A base is at the tag `<plugin>-v<version>`, in `plugins/<plugin>/`. **B**: `.methods.json` also names each layer's folder and the tag's pattern | **A**. A team then writes three values, and an organization can't move a layer without its copy. Each place is one constant |
| ST4 | **Where is the base's source set?** D8l says "a configured location", which lets an organization use a mirror. It doesn't say where | **A**: in each code repository's `.methods.json`. **B**: a configured value, `base-source`, which only an organization may set. The start reads it from `copy.json`, before the rebuild. **C**: each person's plugin settings | **B**. A move to a mirror is then one change for the whole organization. If the value in `copy.json` was edited by accident, either the fetch fails or the rebuild names `copy.json` |
| ST5 | **How long may the first start take?** The hook's limit is 10 seconds today. A first start fetches two repositories, and a hook that runs out of time prints no record | **A**: the hook's limit becomes 60 seconds, and all fetching together stops at 45, so that a verdict is always printed. A start with a full cache must still finish within 10. **B**: the limit stays at 10 seconds, and a person fills the cache with a command first | **A**. B adds a step to every new machine and every new release |
| ST6 | **What follows a damaged cache entry?** Case 6 says it is reported and never used, not whether the session goes on | **A**: it is fetched again, and the start says so. Only if that fails does it count as an input that can't be fetched. **B**: the session is refused until somebody deletes the entry | **A**. The entry is only a cache, and the source still has the right one |
| ST7 | **Where is the record's form fixed?** HC-5 makes it part of the contract, which is a stub until slice 3. The plan's example also has one contract version, though the installed plugin and the copy can hold two | **A**: the stub holds the record's form and nothing else, and a test compares the hook's output with it. The first line gives the plugin's contract version, whose form this is. The copy's is a line of its own. **B**: the form is written in this file, and slice 3 moves it | **A**. The form then has one place from the start |
| ST8 | **Must a layer's version match its tag?** AS9 leaves that check to a later round. This is the first one that knows the tag. The plan's example gives the tag, `v2`, as the organization's version | **A**: the session start refuses a copy whose tag isn't `v` and its last layer's version. **B**: the record gives both, the version for each input and the tag for the copy. Refusing waits for the release check (LA-8) | **B**. The tag and commit already say which release this is. A forgotten version is better refused at the release than in every team's sessions |
| ST9 | **May the working session read Claude Code's documentation in the next rounds?** Four facts aren't in [probes.md](probes.md): whether `${CLAUDE_PLUGIN_DATA}` is set for a plugin loaded with `--plugin-dir`; which variables a hook receives; which session ID a subagent's tool call carries; and what a session shows when a start hook runs out of time | **A**: yes, reading only, at code.claude.com/docs. **B**: no. The review supplies them | **A**. The first and third decide where the cache is and how the gate finds its verdict |

### ST10: smaller readings, confirmed together

1. **No configuration value**: the start prints the index and how to name a copy, and no record, because there is
   no copy to record. The gate refuses the methods (RV8-Q1 A).
2. **A copy that can't be fetched** always stops the methods. `missing-base` can't relax it, because there would
   be nothing to run.
3. **`missing-base` is read from the layers**, at the copy's tag. Without the base, its default and locks can't
   be read, so the lowest layer that sets it decides, and `stop` holds if none does.
4. **"Not checked" still compares the copy's files with the hashes in `copy.json`.** An accidental edit is then
   still caught without the base. An edit that also updates the hashes isn't, as the plan's limit of case 4 says.
5. **Inputs that no longer build** count as a mismatch. The record gives the first problem and how many more.
6. **Every difference is named**, a missing or an added file too. Only `.DS_Store`, which macOS makes when a folder
   is opened, is ignored. A list too long for the output's limit ends with how many more there are.
7. **The result isn't cached.** LA-9 and the plan allow it, but a rebuild of the real rules took 0.24 seconds.
8. **A tag is fetched once.** A released tag doesn't move, so a start with a full cache uses no network. The record
   gives the commit.
9. **A tag that gives another version** than its name says counts as one that can't be fetched.
10. **The gate looks up the verdict by session.** The start removes the old one first, so a start that fails leaves
    none, and the gate blocks (RV9-Q4 A). With a good verdict the gate decides nothing, as in probe 2.
11. **The session copies the record into the audit log**, as OP9 A has it. The head tells it to, because only the
    build method has that log (HC-5). The hook says whether a copy is due. After compaction, one is due if any line
    but `start:` changed.
12. **The record holds no path or address from the machine.** It names the copy's repository by the last part of
    its source. A refusal gives the full source, outside the record.
13. **A relative source** is read from the place that gives it: the folder of `.methods.json`, or the copy's
    source for `base-source`. The third round's fixtures need that to have commits known beforehand.
14. **`.methods.json` is looked for** from the session's folder up to the top of its git repository.
15. **Git never asks for a password**, and a person's line-end settings don't change what it fetches. Without git,
    every input counts as one that can't be fetched.
16. **A cache entry is filled beside its place** and moved there in one step, so two sessions can start together.
    Nothing removes old entries in the spike.
17. **The specification method isn't in `base.json` yet.** The plan's seam says that its folder exists and is
    assembled like the other, but the stub has no rule files, and git holds no empty folder.
18. **When assembly's output changes**, the copies written by hand fail their tests. The same commit then raises
    the format number (RV21-Q2 A). Every copy in the old format must be built again before its teams can use
    that plugin version.

### The rebuild check

**Decided in block S2o**: RV23-Q1 to RV23-Q4, all **A**.

- **The command** is `rebuild.py --copy <folder> --base <folder> --layer <folder> ...`, with the layers from upper to
  lower. It exits 0 when the copy matches, 1 when it doesn't or can't be checked, and 2 when called wrongly
  (RV23-Q3 A).
- **A copy in a format the plugin can't read** is `stopped`, and both formats are named (RV23-Q1 A). This is looked
  at first, since nothing else in such a copy can be relied on.
- **Then each input's kind, name and version** is compared with what the copy records. A wrong one is named, and
  the copy isn't blamed (RV23-Q2 A).
- **The comparison for "not checked"** (ST10, reading 4) is beside the rebuild (RV23-Q4 A). It uses the hashes in
  `copy.json`, and says `not checked` if they fit, or `mismatched` if they don't. The start calls it when the base is
  missing and the stop is relaxed.

Details filled in while building:
- Each line that the command prints begins with the record's word: `matched`, `mismatched` or `stopped`.
- A wrong input is `stopped`: the right one is missing (as in ST10, reading 9).
- A `copy.json` that is missing or damaged is a difference like any other, because the rebuild says what it should
  hold. Without the base there is nothing to compare with, and it is named too.
- A link in the copy is a difference, even if it leads to the right text. Empty folders aren't compared.
- If somebody edits an input's name or version in `copy.json`, the message says that the copy records an input
  that wasn't given. It can't tell which of the two is wrong.

### The cache

**Decided in block S2p**: RV24-Q1 to RV24-Q3, all **A**.

- **One real fetch over the network** is run by hand and recorded below. It isn't one of the tests (RV24-Q1 A).
- **Only what is used is kept** (RV24-Q2 A): the plugin's folder for a base, and the copy's folder and its layers for
  a copy.
- **A failed fetch says why** where that is known: the source has no such tag, the tag has no such folder, or the
  source can't be reached. Git's own words follow. The record gives only the input's name and version, because
  git's words can hold an address (RV24-Q3 A).

Details filled in while building:
- **Three kinds of entry**: a base by plugin and version, a copy, and that copy's layers, the last two by source, tag
  and folder. Each has a note beside its files, with the source, the tag, the commit and every file's hash.
- **A base or layers that differ from their note** are damaged: they are fetched again, and the caller is told
  (ST6 A). **A copy is never compared with its note** (ST2 A). Only a note that can't be read, or missing files,
  make the cache fetch a copy again.
- **All of `layers/` beside the copy is kept**, not only the layers that the copy records. The cache then doesn't have
  to read a `copy.json` that may be damaged or in another format.
- **Files are kept exactly as committed.** They are read from git's store, so no line-end setting, filter or
  attribute touches them.
- **Git's last four lines** are given, not only the last one. For a missing repository the last line is only "and the
  repository exists."
- **A user name or password in a source's address is never shown** or written to a note.
- **A relative source starts with `./` or `../`**, as in git's submodules.

Accepted, and not detected: a tag that was moved at its source after the copy was fetched. If the layers are then
damaged and fetched again, they are the new ones, and the copy is called mismatched. It is refused either way.

**The real fetch** (RV24-Q1 A), run once by hand on 2026-12-26 with git 2.39.5 on macOS, into a temporary cache that
was then deleted. The source was `https://github.com/soorma-ai/soorma-dev`, at the tag `reflection-4`. That tag has
no copy, so the folder asked for was `plugins/soorma-review`.

| | First run | Second run, with the cache full and no git to be found |
|---|---|---|
| Commit | `f2a20440cbd7e9edc24945c87a983f1197890192` | The same |
| Kept | The folder's 21 files (202,998 bytes), of the 33 at the tag. No layers, because that tag has none | The same |
| Time | 1.29 seconds | Under 0.01 seconds |

The kept files were the same as the tag's own, by git.

### The start

**Decided in block S2q**: RV25-Q1 and G4-1 to G4-6, all **A**.

- **A failed fetch gives git's last four lines**, outside the record (RV25-Q1 A). That replaces the one line of
  RV24-Q3 A.
- **The cache and the verdicts are in the plugin's data folder**, `CLAUDE_PLUGIN_DATA` (G4-1 A). If that isn't set,
  the methods are refused and the start says why.
- **A start that fails unexpectedly** still prints a record. It says `stopped` with the reason, and no good verdict is
  left (G4-2 A).
- **A damaged or misspelled `.methods.json`** is refused, with every problem named and no record (G4-3 A).
- **The session's folder** in ST10's reading 14 is `CLAUDE_PROJECT_DIR`, where the session started (G4-4 A). The
  event's `cwd` can change during a session.
- **The copy is outside the project**, where reading a file normally asks for permission. For now the person or the
  organization allows the folder (G4-5 A). **Slice 3's runbooks must therefore allow the copy's folder.** The other
  choice, a gate that allows reads inside a verified copy, stays possible in group 5.
- **A damaged entry that was fetched again** is reported beside the record, not in it (G4-6 A).

**ST9's four facts**, read 2026-12-26 at code.claude.com/docs:

| Fact | What the documentation says | Page |
|---|---|---|
| Is the data folder set for a plugin loaded with `--plugin-dir`? | Every hook process receives `CLAUDE_PLUGIN_DATA`. The folder is named after the plugin's ID, which is `<name>@inline` for such a plugin | `plugins/components`, `plugins/loading` |
| Which variables does a hook receive? | `CLAUDE_PLUGIN_ROOT`, `CLAUDE_PLUGIN_DATA` and `CLAUDE_PROJECT_DIR` | `hooks`, `plugins/components` |
| Which session ID does a subagent's tool call carry? | Every event has `session_id`, and a subagent's call adds `agent_id`. The page doesn't say outright that the ID is the main session's | `hooks`, *Common input fields* |
| What happens when a start hook runs out of time? | It is canceled and its output is discarded. The page doesn't say what the person sees at a session's start | `hooks`, *Timeouts* |

**Decided in block S2r**: G4-7 **A**, G4-8 **A**, G4-9 **A** and RV26-Q1 **A**. Reading group 4's cases against the
sources had left these open. The table keeps the options, as they were put to the human.

| # | Question | Options | Recommendation |
|---|---|---|---|
| G4-7 | **May the stub contract's record form change?** Two of its fields don't fit what is decided. `stopped` allows "what is missing, or the two formats", but G4-2 A also needs a reason such as a cache folder that can't be written. `copy` always gives the hash from `copy.json`, but that file can be missing, damaged or in another format. Section 4 doesn't name `contract.md` | **A**: two phrases change in `contract.md`: `stopped` and why, and `hash not given` if the copy's record can't be read. The version stays 0.1, because nothing is released. **B**: the form stays, and the hook prints values that it doesn't list | **A**. With B, the test that compares the output with the contract can't cover those two cases |
| G4-8 | **How is the frozen head stored?** ST1 A needs the head as at `615dea7`. In a trial, a file named `SKILL.md` failed `validate.py` with 34 findings, all of them broken links: they are relative to the head's own folder, and the rules aren't beside the frozen one | **A**: as test data, `SKILL.md.txt`, with exactly the old bytes. The tests' setup lays it over a copy of the package, where its links work. A test compares the three files with their git hashes at `615dea7`. **B**: as `SKILL.md`, with a link to each of the rule files beside it | **A**. It does take the file out of the link check, so it needs a yes. The check is for pages that people follow from where they are, and this one is only read after it is laid in place. B adds 34 links to keep |
| G4-9 | **Are these smaller readings right?** They are listed below | **A**: all of them. **B**: some differ | **A** |

The readings in G4-9, with the sixth replaced by RV26-Q1:
1. **An event that can't be read** gives a refusal and no record. The record's `start` would have no value, and there is
   no session to leave a verdict for. This is an exception to G4-2 A.
2. **When no method can run**, the index still names both, so that the session can explain itself. It gives no first
   action for either.
3. **A `copy.json` whose inputs can't be read** is `mismatched`, by the comparison of RV23-Q4 A. Nothing can be fetched.
4. **A copy whose record gives no usable `base-source`** counts as one whose base can't be fetched.
5. **A layer that can't be fetched** follows the same rule as the base (RV8-Q1 A). `missing-base` is looked for from the
   lowest layer up, and the first layer that sets it decides. A lock doesn't change that: a lower layer that locks
   `missing-base` ends the search there too. An upper layer's lock needs no look, because a lower layer that broke it
   wouldn't have built. If the search reaches a missing layer first, `stop` holds, because that layer may have set it.
6. **A copy made from another plugin's base** is refused (RV26-Q1 A). The record says `stopped`, and names both plugins.
   Only the name is compared, so a newer or older version of this plugin still matches.
7. **Every start with a session leaves a verdict**, a refusal too: the copy's folder, whether the methods may run, the
   reason and the record. The gate can then say why. The record is also what the next compaction is compared with.
8. **The record gets a module of its own**, `machinery/provenance.py`, because it should know no agent (section 1, the
   seams). The hook keeps what belongs to Claude Code.
9. **A folder outside any git repository** is the only place where `.methods.json` is then looked for. If
   `CLAUDE_PROJECT_DIR` isn't set, the methods are refused, with no record, because no copy is known.

Details filled in while building:
- **What stops first**: another format, then a `copy.json` whose inputs can't be read, then another plugin's base, then an
  input that can't be fetched. Only then are the files compared.
- **The verdict** is `verdicts/<session>.json` in the plugin's data folder, with `copy`, `runs`, `reason` and `record`. The
  cache is in `cache/` beside it. A good copy is refused if its verdict can't be written, because the gate would find none.
- **A session's ID** that isn't letters, digits and hyphens counts as an event that can't be read. It never becomes a path.
- **The record never repeats an error's own words.** It gives the system's short reason, such as "File exists". The full
  message, with its path, is beside it.
- **Fetching the copy fails with fixed words in the record**: "the copy can't be fetched". The cache's own short form isn't
  used there, because for a source such as `host:repository` it would hold the host.
- **The index says whether the record is due** in the audit log. The head adds that a session which hasn't copied the record
  yet does so even if it isn't due, since a method can be named after a compaction.
- **A list that is too long** ends with how many more there are, at 2,000 characters for each list.
- **If the plugin can't read its own version or contract**, the start is refused with the reason and no record. Both are in
  the record's first lines.

Accepted, and not detected: a data folder that stops being writable in the middle of a session. The next start says
`stopped`, but can't remove the good verdict that an earlier start left.

### The gate

**Decided in block S2s**: G5-1 to G5-5, all **A**.

- **The person repairs an edited copy**, by deleting its folder outside the session (G5-1 A). The refusal says so. The
  gate refuses every command that names the folder, that one too.
- **`onFailure` is `block`** on `PreToolUse` and `UserPromptExpansion` (G5-2 A), as in the probes. It needs Claude Code
  2.1.295 or later. If Python is missing, every tool the gate watches is then blocked in every session with the plugin on.
- **Without a verdict** the skills, the plugin's folder and the whole cache are refused (G5-3 A).
- **A subagent's call is taken to carry the main session's ID** (G5-4 A). If it doesn't, no verdict is found and the call
  is refused, which is the safe side.
- **The plugin's own folder is refused too**, so a session that loads the plugin from a working clone can't edit it there
  without a good copy (G5-5 A).

Details filled in while building:
- **The gate is the probes' gate** with the real verdict, `<data folder>/verdicts/<session>.json`. The start and the gate
  share the one function that says where that is.
- **The whole cache is refused in every refusal**, not only without a verdict. It also holds the base, whose rules would
  run the method without a copy.
- **`Monitor` is judged like a shell command**, because it runs one (`tools-reference`). The probes' gate didn't name it.
- **An event that can't be read is blocked**, whatever the verdict is, because its session isn't known.
- **The gate gives the start's reason**, cut at 300 characters. The record has all of it.

Accepted, as in the probes' gate: a search from a folder above the cache or the plugin is refused, since it looks inside
them. The cache is below the person's home folder. In a session with no good copy, a recursive search of the whole home
folder is therefore refused. So is any command with a flag such as `-r`, if the session's folder is the home folder
itself. Sessions in a project's folder aren't affected.

### The plugin form

**Added in slice 3** (V-2 A, B-1 A to B-3 A, and O-1 A to O-5 A, in [contract-and-sessions.md](contract-and-sessions.md),
section 5). A team's plugin holds the copy itself, in `copy/`. The start does this:
1. It fetches the copy at the tag that `.methods.json` names, as in the folder form. The record needs the tag's commit.
2. It takes the plugin's own copy as the one that the session uses. The index and the verdict name that folder.
3. It compares the fetched copy with its own hashes. If that was edited in the cache, it can't judge the plugin's.
4. It compares the kinds, names and versions of the inputs that the two copies record, and then every file.
5. If the two are the same, it goes on as in the folder form: it builds the copy again from its inputs, and `missing-base`
   means what it means there.

| What it finds | The record's `rebuild` | What the person is told to do |
|---|---|---|
| The two are the same, and are what the inputs give | `matched` | |
| The plugin's copy was edited | `mismatched` and the files | Install the plugin's release again |
| The plugin holds another release than the one named | `stopped, the plugin holds another release than the tag` and the tag. Its inputs are `not fetched` | Install the release that is named |
| The tag's copy is in a format that the plugin doesn't read | `stopped` and the two formats. The inputs are `not fetched` | The same |
| The fetched copy was edited in the cache | `stopped, the fetched copy, which the plugin's is compared with, was edited`. The inputs are `not fetched` | Delete that folder |
| The two are the same, but not what the inputs give | `mismatched` and the files | Nothing here: the copy is wrong at its tag |
| The tag can't be fetched | `stopped, the copy can't be fetched` | |

The gate didn't change for this. It refuses the plugin's folder in every refusal, and the copy is in there.

Accepted, and not detected: an edit of the fetched copy that also updates the hashes in its `copy.json`. The plugin's copy
is then blamed for it. It is refused either way.

**The probes are closed.** `make_probes.py` builds only from commits up to `2f2d3b3`, since the head's words changed after
it.

## 4. Changes to earlier work, to be named as foreseen

A change to approved code or tests is a stop unless a block names it. This round needs these:

| File | Change | Group |
|---|---|---|
| `test_session_start.py`, in the package | It fixes the four starts, the one hook event and the hook as a single file. All three change | 4 and 5 |
| `test_package.py`, in the package | Two tests read the head's links to the plugin's own rules. The links become places in the copy | 4 |
| `session_start.py`, `hooks.json` and the build method's `SKILL.md` | The start, `fork`, the gate and the copy's place | 4 and 5 |
| The package's `README.md` | What is inside, and how to try it | 1, 4 and 5 |
| `contract/contract.md`, in the package | Two phrases of the record's form (G4-7 A): `stopped` and why, and `hash not given` if the copy's record can't be read | 4 |
| `fixtures/package-615dea7/`, new | The head, `session_start.py` and `hooks.json` as at `615dea7`, as test data (G4-8 A). The head is stored as `SKILL.md.txt` | 4 |
| Stage 1's `test_check_loading.py`, and the probes' `test_probe_hooks.py` and `test_check_probes.py` | Their setup only (ST1 A). These are out of bounds until a block says otherwise | 4 |

`assemble.py` needs no change. Neither do its tests and fixtures, the probes, or their judge.
