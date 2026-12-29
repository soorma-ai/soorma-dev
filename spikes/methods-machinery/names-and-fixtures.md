<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# Slice 2, third round: the names in the real rules, and the fixture repositories

An organization can already configure the build method's name, folder and state file, but the real rules still have
today's values written in. This round puts tokens there, gives the same values to the session's start, and makes the
repositories that slice 3's runs need. It is judged by criterion 8 of *Assembly* and by check 8 of
[the plan](plan.md), section 5.

**Status**: section 4 is decided, in blocks S2t to S2z ([the record](../methods-loading/record.md)). All four groups
are built. What only a session can show waits for slices 3 and 4: the list is below section 1's table.
**This round is closed**: commit `3b3e2fc`, CI run 52074567390, success.

**What it rests on**: [assembly.md](assembly.md) for tokens and anchors, and [session-start.md](session-start.md) for
the check at a session's start. Among the decisions, D8g has the names and paths, D8l and D8p the stop on a missing
base, and D8s the fixtures.

## 1. The groups

| Group | Builds | Tests show | Criteria |
|---|---|---|---|
| **1. Tokens** | Tokens for the name, the folder and the state file in the real rules: 252 places in 35 of the 39 files | A copy with no layer has every rule file as it is at `cef2911`, by git hash (T-2 A). A copy with other values differs from that one only by those values, everywhere. Any other `aidlc` left is on a short written list | Assembly 8 |
| **2. The names outside the copy** | The index gives the copy's name for the method, its folder and its state file, and the head points there (T-1 A) | An organization's three values reach the session at all five starts. The head states none of them itself. Without a copy, the index gives the default name | None of its own. It is what D8g asks of a session, and check 6, criterion 4, needs it |
| **3. Anchors and the organization's layer** | Three `base:` anchors in the real rules (T-3 A). The fixture organization's layer: one delta of each kind, and four values that aren't today's | Each delta stands in its place in the real copy, and all other text is as without the layer. The replacement is listed. The anchors leave no trace in a copy | Assembly 1 and 6, on the real rules |
| **4. The repositories** | `make_fixtures.py`: the base at its versions, the organization at its tags and the code repository (T-4 A) | Two runs under different conditions give the same commits. The real start hook, run on the result, gives the right verdict for a newer plugin, an older one and a missing base | Check 8: 1 and 2 on the real base, 3 and 4 on the hook |

There is a stop after each group (RV10-Q6 A). Group 1 changes many lines in one mechanical way and group 3 a few by
choice, so they are apart and can be reviewed differently.

**What waits for slice 3**:
- the sessions of checks 8.1, 8.3 and 8.4. Check 6 waits for slice 4, as [the plan](plan.md) has it (Z-1 A, block S2z);
- the PRDs, the briefs and the expected facts (T-4 A);
- the contract's own configured values, such as the PRD tag's pattern. They join the organization's layer there;
- `check_machinery.py`.

**No model session** (RV2-Q1 A). The tests run the real commands and hooks as processes, with no network.

**How expected values stay independent**:
- The hashes at `cef2911` come from `git ls-tree` and are written into the test, because CI's clone doesn't hold that
  commit.
- Six rule files were respelled in block S2v. Each has the hash of its text at `cef2911` with those words changed, made
  with `git show`, `sed` and `git hash-object --stdin`, never with the assembler (U-1 C).
- For other values, the test takes the copy that those hashes have confirmed and replaces the names in it itself. It
  then compares every file.
- Commits, tags and hashes of the fixtures are read with git and `shasum`.

### Tried in a throwaway clone

| Tried | Result |
|---|---|
| Tokens in all 252 places, with N-2 A | The copy with no layer has all 39 rule files as they are today |
| Other values for all three | Every file equals today's text with the names replaced |
| Three anchors, and a layer with one delta of each kind | It builds, and each delta stands in its place |
| Every closed test, on the tokens and two of the anchors | One fails: the one that T-2 names |

### What the organization's layer holds

| Delta | Section, and its file | Operation | Why there |
|---|---|---|---|
| `test-first` | `code-plan-steps`: the list under *Step 2* in `construction/code-generation.md` | `tighten` | RV8-Q2 B. The person approves that plan, so check 6 shows whether the rule worked |
| `opening` | `welcome-opening`: the first paragraph of the greeting in `common/welcome-message.md` | `replace` | It changes only a greeting, and a person sees it at once |
| `dates` | `error-prevention`: the numbered list under *Error Prevention Rules* in `common/content-validation.md` | `add` | A new small rule about how dates are written, in a file that is read at workflow start |

All three sections have the mode `default`, and none holds a `soorma:` part. The layer's file holds 13 values: a name, a
folder, a state file, `base-source`, which points at the fixture base beside it, and since slice 3 the contract's nine
(H-1 A in [contract-and-sessions.md](contract-and-sessions.md), section 5). The script adds `missing-base` for the one
release that needs `continue` (Q-2 A). The deltas' texts and the values are in section 4.

### What the script makes

`make_fixtures.py OUT` makes a new folder outside every clone:

| In `OUT` | Holds |
|---|---|
| `base/` | The real package, at the tags `methods-spike-v0.1.0` and `methods-spike-v0.2.0`. The second adds one marked line to a rule file that is read at workflow start |
| `organization/` | The layer and its assembled copy, at the tags below. Two tags also hold a team's plugin, in `plugins/methods-spike/` (O-2 A) |
| `installed/0.1.0/` and `installed/0.2.0/` | The plugin at each version, for `--plugin-dir` |
| `installed/4.0.0/` and `installed/4.1.0/` | The team's plugin at each of its versions, for the same |
| `runs/01/` to `runs/18/` | A folder for each run of slice 3 (G-1 A, L-1 A and L-2 A) |

| In a run's folder | Holds |
|---|---|
| `service/` | The code repository: a README and `.methods.json`, which names one of the organization's tags |
| `specifications/` | The PRD repository, good or with one fault. Five runs have none |
| `specifications.git/` | The bare repository that `specifications/` is a clone of |

| Organization's tag | Its base | `missing-base` | For |
|---|---|---|---|
| `v1.0.0` | 0.1.0 | `stop` | Most runs. With plugin 0.2.0 installed, check 8, case 1 |
| `v1.1.0` | 0.1.0 | `stop` | Check 3's run "Other pattern": its contract has another form for a PRD's tag (G-3 A) |
| `v2.0.0` | 0.2.0 | `stop` | With plugin 0.1.0 installed, check 8, case 2. Only the hook is tested with it, so no run names it |
| `v3.0.0` | 0.3.0, which has no tag | `stop` | Check 8, case 3 |
| `v3.1.0` | 0.3.0, which has no tag | `continue` | Check 8, case 4 |
| `v4.0.0` | 0.1.0 | `stop` | Check 7, the plugin form (B-4 A). This tag also holds the team's plugin |
| `v4.1.0` | 0.1.0 | `stop` | Check 7: the team's plugin once more, with another `gap-label`. Only the hook is tested with it, so no run names it |

**The team's plugin** is the package under its own name, at the tag's version (B-1 A), with the assembled copy in `copy/`. It
leaves out what the copy is made from, `skills/build-method/rules/` and `adapters/`, and the tests (O-5 A). The script adds
this wrapper, not the assembler.

A base version that was never released can't be in anybody's cache. So cases 3 and 4 don't depend on what earlier runs
left there. The script's table of runs gives each run's `service/` its tag. The script prints which run each number is, and
that is nowhere in `OUT`, because a session sees the name of its own folder.

## 2. The cases

Weighed against [the threat model](plan.md#the-threat-model) (RV20-Q3 A): what an accident can cause is refused or
tested, and the rest is documented.

| Case | Can it be an accident? | What happens |
|---|---|---|
| Somebody writes "AI-DLC" or `aidlc-docs` into a rule again | Yes, easily | The test with other values fails and names the file |
| A token is misspelled, or the wrong one is used | Yes | A misspelled one is refused by assembly, as today. A wrong one fails the hash test |
| A brace stands right before a token, as in `{{{build-state-file}}` | Yes: the rules use `{...}` for blanks to fill in, and one line has this | The brace is plain text (N-2 A). Two braces, or one before anything but a declared token, are refused |
| "AI-DLC" is a value in somebody else's file, not the method's name | Yes: two lines today | They stay as they are (N-1 A) |
| A copy whose base doesn't declare a value | Yes: the tests' small base is one | The index gives the default name, and leaves out the line for a folder or state file that the copy doesn't give |
| The organization renamed the method, and a person asks for it by the default name | Yes, out of habit | The index says which name is used here, and has the session ask whether that is meant (P-1 B) |
| No copy is named, or the copy is refused | Yes | The index gives the name in the copy's `copy.json` if it can be read there, and the default in the plugin's `base.json` if not. It gives no folder and no state file |
| `copy.json` was edited while the base is missing and the stop is relaxed | Hardly | Not detected: the plan's limit of check 8, case 4. A value that isn't one line of text isn't printed |
| A folder value ends with `/`, or a name holds a table's bar | Yes, but harmless | Documented. The first gives `//` in paths, the second a crooked table row |
| A folder value is absolute, or leaves the repository | Hardly, and seen at the first file | Documented |
| An organization changes the folder when it already has initiatives | Yes | Documented: a session doesn't find the old ones. Moving them belongs to adoption (SP-3) |
| `OUT` exists already, or is inside a clone | Yes | Refused, and nothing is written |
| The person's git settings, time zone or file permissions differ | Yes | The same commits. The script uses fixed names and dates, and none of the person's settings |
| Fixtures are made again after the rules changed | Yes | See the note for slice 3, below |

**For slice 3's runbook**: the plugin's data folder outlives a run, and the cache holds a base by plugin and version
only. After the rules change, new fixtures still say 0.1.0, so a base left from earlier fixtures would make a good copy
"mismatched". The person therefore empties the plugin's data folder before the first run on new fixtures. The mistake
is loud, not silent: the methods are refused.

## 3. The seams

| Deferred | The seam in this round |
|---|---|
| The PRD repository, the briefs and the expected facts (slice 3) | Each repository is one function in the script and one folder of plain files. A new one joins the list |
| The contract's configured values (slice 3) | More lines in `base.json` and in the organization's `layer.json` |
| A copy with another PRD tag pattern (check 3) | One more row in the script's table of the organization's tags |
| Changes to the rules' text (slice 3 and later) | A file leaves the list of hashes when a block changes its text. The test with other values stays for all files |
| The specification method's name, folder and state file | Three more values, and three more lines in the index. The index's "AI-PRD" stays until that method has rules |
| More anchors, for the MVP | An anchor changes no copy, so it can be added at any time |
| A `soorma:` part inside a `base:` section (RV15-Q3) | Still refused, because none of the three sections needs it. The split will (D8u) |
| The final names (D8g) | One default each in `base.json` |
| The copy as a plugin (check 7) | The script has the assembled copy in a folder, and can add the wrapper. Since slice 3 it does (B-4 A) |
| The fixtures' move into the MVP (D8m) | One setting in the script says where the plain files are |

## 4. What is decided

**Decided in block S2t**: T-1 to T-5, all **A**. The table keeps the options, as they were put to the human.

| # | Question | Options |
|---|---|---|
| T-1 | How do the head and the index, which aren't in the copy, get an organization's values? | **A**: the start prints the copy's method name, folder and state file in the index, and the head points there. **B**: the head's text moves into the copy |
| T-2 | A closed test says that every real rule file comes out of assembly as it went in. What replaces it? | **A**: a copy with no layer must equal the rules as at `cef2911`, by git hash. **B**: compare with the new text, with tokens filled in by the test |
| T-3 | Which `base:` anchors do the real rules get? | **A**: only those that the fixture organization's layer needs. **B**: anchors throughout |
| T-4 | What does `make_fixtures.py` make now? | **A**: the base at two versions, the organization and the code repository. Slice 3 adds the PRDs and briefs. **B**: everything |
| T-5 | In a session started in the home folder with no good copy, recursive commands are refused. Does that stay? | **A**: yes, and it is looked at again with the gate before the first release (RV9-Q4). **B**: it is narrowed now |

**Decided in block S2u**: N-1 to N-6, all **A**. The table keeps the options and the working session's recommendations,
as they were put to the human.

| # | Question | Options | Recommendation |
|---|---|---|---|
| N-1 | **Is "engineering AI-DLC" the method's name?** Two lines use it as a value in a PRD's list of open questions: who has to answer (`prd-intake.md`, line 543, and an example in `question-format-guide.md`, line 272). OP6 A says that every use of the name becomes a token | **A**: these two stay as they are, until slice 3's contract defines the value. **B**: they become tokens like the rest | **A**. The PRD comes from another team, and a team may set the method's name for itself. With B, that team's copy would look for a word that the PRD doesn't have, and would miss the question without saying so |
| N-2 | **What about a brace right before a token?** One line has `{aidlc-state.md, code host ...}`. As a token it begins with `{{{`, which the assembler refuses (RV18-Q2 A). T-2 A allows no change to the text | **A**: the assembler takes a single brace before a token as plain text. That is one expression in `assemble.py`, with new tests. **B**: the line's words change, and that file's hash is an exception to T-2 A | **A**. T-2 A then holds for all 39 files. Rule authors will meet this again, because the rules use `{...}` for blanks. No copy changes, so the format number stays |
| N-3 | **Does the skill's description still say "AI-DLC"?** It decides when Claude Code loads the skill, and it is fixed text that no organization can set | **A**: no. It says that the method can also go by the name that the methods index gives. **B**: it stays, as a second name that always works | **A**. With B, an organization that renamed the method still sees the old name in its list of skills. The index gives "AI-DLC" wherever the default holds. Slice 3's regression shows whether loading still works |
| N-4 | **Is the organization's assembled copy kept in this repository?** | **A**: no. The script assembles it from the package and the layer. **B**: yes, as plain files, like the small base's expected copies | **A**. B keeps about 40 rule files twice, and every rule change must be made in both. Assembly itself is already tested against copies written by hand |
| N-5 | **Which other names stay as they are?** Criterion 8 forbids a name "that should have been a token", and no source lists them | **A**: four stay, and the test lists their places: the branch prefix `aidlc/` (`pr-checkpoint.md`), the words "AI-Driven Development Life Cycle", the repository `soorma-aidlc` with its folder `.aidlc-rule-details`, and `awslabs/aidlc-workflows`. **B**: the branch prefix becomes a sixth value | **A**. D8g names only the name, the folder and the state file. The next two go with the split or the final names, and the last is a third party's. A value for the prefix can be added later without changing a layer |
| N-6 | **Are the smaller readings below right?** | **A**: all of them. **B**: some differ | **A** |

What the answers change:
- **N-1 A narrows OP6 A**, which has every use of the name become a token. In these two lines the name is a value that
  another team's PRD holds. A copy that looked for its own team's name there would miss the question without saying so.
  Slice 3's contract defines the value.
- **N-2 A narrows RV18-Q2 A in exactly one case**: a single `{` right before a well-formed token is plain text. These are
  still refused, each with its message: two braces before a token, `{{{` with no name after it, a brace before a
  malformed token such as `{{{build-state-file}`, and an undeclared token, with or without the brace.
- **N-5 A leaves these names** in every copy. `test_package_base.py` lists each with its files and how often it is there:

| Name that stays | Where | What a copy with the name "Example Flow" says |
|---|---|---|
| "AI-Driven Development Life Cycle", the long form | `welcome-message.md`, line 10 | "Welcome to Example Flow (AI-Driven Development Life Cycle)!" |
| The same | `terminology.md`, line 192 | "**Example Flow**: AI-Driven Development Life Cycle" |
| The branch prefix `aidlc/` | `pr-checkpoint.md`, two lines | The same as today |
| The repository `soorma-aidlc`, and its folder `.aidlc-rule-details` | `workflow.md`, `workspace-detection.md` and `artifact-durability.md` | The same as today |
| `awslabs/aidlc-workflows` | The second line of every rule file | The same as today |

The long form no longer fits another name. That is accepted for the spike, until the final names (the review's, S2u).

The readings in N-6:
1. **The package stays at version 0.1.0, and `copy.json` at format 1.** Nothing is released, and the same inputs give the
   same output as before.
2. **Tokens go inside `soorma:` parts too**, and into code blocks and file trees. The name of a folder there is the same
   folder.
3. **A refused session still learns the organization's name for the method**, if `copy.json` can be read. Otherwise a
   person who asks for the method by that name would get no explanation.
4. **The default name has one place**, `base.json`. The start reads it from there and holds none itself.
5. **`test-first` asks that each test step comes before the step it tests.** The base's list names them the other way
   round, but doesn't say that its order is binding. So the delta adds a demand and removes none.
6. **`make_fixtures.py` takes the package from the working tree**, without Python's caches, and prints each tag's commit.
   Slice 3's runbook has to say which commit of this repository it is run from.
7. **The marked line is only in the fixtures**, never in the real rules.
8. **The code repository's README says only that it is an example for these checks.** The invented tool comes with its
   PRDs, in slice 3.

**Decided in block S2v, for group 2**: P-1 **B**, P-2 **A** and P-3 **A**.

- **A person who asks for the method by its default name** (P-1 B): if the copy's name for the method isn't the default,
  the index has one more line. It gives the name used here, and has the session ask whether that is meant. Asking
  doesn't load the method.
- **The description of the build method's skill** (P-2 A): "The build method, which takes a change through inception and
  construction in a code repository. Use only when the user or the session's opening message names the build method, the
  name that the methods index gives for it, or this skill. Never infer it from a request to build, fix, design or plan
  something."
- **The index** (P-3 A):
  - From a copy in another format it takes no name, and gives the default one.
  - If the plugin's own `base.json` can't be read, it says only "the build method", and the check goes on. That is for a
    session with no name from a copy. If the copy can be read, the index gives the copy's name, folder and state file, and
    asks nothing (RV33-Q1 A, block S2x).
  - The three new lines are `- build method name:`, `- build method folder:` and `- build method state file:`.

Details filled in while building group 2:
- **The line that asks** is also there when the copy is refused, if its name for the method can be read. The person is
  then told why the method can't run.
- **It needs both names.** If the plugin's `base.json` can't be read but the copy can, the index gives the copy's name, its
  folder and its state file. There is no default to compare with, so nothing to ask.
- **A name is compared letter for letter.** "ai-dlc" isn't the default, so it adds the line.
- **A long name isn't cut.** The index gives it up to five times, and the output's limit is 10,000 characters, so only a
  name of many hundreds of characters could pass it. That is documented, not detected.

**Decided in block S2x, for group 3**: Q-1 to Q-4, all **A**.

- **The three deltas say** (Q-1 A):
  - `test-first`: "- [ ] **Tests first**: in the plan, put each unit testing step before the generation step it tests. The
    tests are written first, and are seen to fail before the code exists."
  - `opening`: "Welcome. This is {{build-method-name}}, as our organization uses it. I'll guide you through it step by step,
    and nothing goes ahead without your approval."
  - `dates`: "**Dates in documents**: write every date as YYYY-MM-DD."
- **The layer's file holds four values** (Q-2 A), and none is today's. It doesn't set `missing-base`. Group 4's script adds
  that for the one release that needs `continue`. *Since slice 3 it holds the contract's nine values too (H-1 A).*
- **A `soorma:` part inside a `base:` section stays refused** until the split (Q-3 A). [assembly.md](assembly.md) says so
  too.
- **The four values** (Q-4 A): "Example Flow", `build-notes`, `progress.md`, and `../base` as the base's source.

Details filled in while building group 3:
- **The layer is in `fixtures/repositories/organization/methods/layers/example-org/`**, where it will also be in the
  organization's repository: beside its copy, in `methods/copy/` (ST3 A in [session-start.md](session-start.md)).
- **It locks nothing**, neither a value nor a section, because no layer comes below it.
- **The tests are in `test_package_base.py`**, because they start from the copy that its hashes confirm.

**Decided in block S2y, for group 4**: W-1 to W-5, all **A**.

- **The marked line** (W-1 A) is the last line of `common/process-overview.md`, and only in the 0.2.0 base that the script
  makes: "- Fixture marker: only version 0.2.0 of the test base has this line."
- **The organization's releases** (W-2 A): the layer's own version follows its tag, and the script also changes the base
  version in `layer.json` and in the deltas. Only `v3.1.0` adds `missing-base`.
- **Base 0.3.0** (W-3 A) is made in a temporary folder, as 0.2.0's text with another version number. It appears in neither
  `base/` nor `installed/`.
- **A failure leaves nothing** (W-4 A): the script builds beside `OUT`, and moves the result into place at the end.
- **Smaller readings** (W-5 A): every commit is by `Example <person@localhost>`, with one fixed date. Each repository has one
  branch, `main`, with one commit for each release. `--tag` takes only the four tags. `installed/` holds the whole plugin as
  it is at each base tag. `service/` names its source as `../organization`. *Replaced in slice 3 by G-1 A: `--tag` is gone,
  there is a `service/` for each run, and it names its source as `../../../organization`. By B-4 A, `installed/` also holds the team's plugin at its two tags.*

Details filled in while building group 4:
- **An `OUT` that exists is refused even if it is empty**, and so is one whose parent folder doesn't exist.
- **Git runs with a home folder that doesn't exist**, so that none of the person's settings, ignored files or attributes
  count, and without the machine's own. One part isn't tested, because a test would have to change the machine:
  attributes in `/etc/gitattributes`.
- **A Mac's `.DS_Store` files are left out**, like Python's caches.
- **The commits belong to one state of the package.** After any change to it, the same script gives other commits. The tests
  therefore compare two runs, and hold no commit.
- **`service/` has one commit, which differs with `--tag`**, since `.methods.json` is in it. *Replaced in slice 3 by
  G-1 A: it differs with the tag that the run names.*
- **The package has to be at version 0.1.0.** At another version the script refuses, because the fixtures' versions and the
  layer start from that one.

**US English, also in block S2v**: the package and the spikes were respelled before group 2, and
`tests/test_us_english.py` keeps them so. `copy.json` stays at format 1 (RV31-Q1 A), because nothing is released. Six
rule files changed their spelling: `prd-intake.md`, `prd-gap-classification.md`, `question-format-guide.md`,
`build-and-test.md`, `qa-test-cases.md` and `soorma-platform-invariants.md`. They left the list of hashes, and block S2w
put them back with the hashes of their respelled text (U-1 C), so the list has all 39 again.

## 5. Changes to earlier work, to be named as foreseen

A change to approved code or tests is a stop unless a block names it. This round needs these:

| File | Change | Group |
|---|---|---|
| 35 files in the build method's `rules/` | Tokens for the three names. No other text | 1 |
| `test_package_base.py` | The test that every rule file comes out as it went in, by T-2 A. The tests with other values join it | 1 |
| `assemble.py` and `test_assembly.py` | Only with N-2 A: one expression, and new tests for it. No existing test changes | 1 |
| `session_start.py` | The index: three lines more, and the method's name in place of "AI-DLC" | 2 |
| `provenance.py` | One addition: it gives the start the values that a copy records. Its checks and its record don't change | 2 |
| The build method's `SKILL.md` | The state file's name, where the head points at the index, and the description (N-3) | 2 |
| `test_start.py`, `test_session_start.py` and `test_package.py` | New tests for the index and the head. In `test_session_start.py`, the setup of the test on the output's size must also copy `base.json`. No existing assertion changes | 2 |
| `code-generation.md`, `welcome-message.md` and `content-validation.md`, in the rules | One `base:` anchor each | 3 |
| The package's `README.md` | The tokens and the anchors, in *Where the rules come from* and *Anchors*. The organization's names, in *Naming a copy* | 1 to 3 |

New files: `make_fixtures.py`, the layer and the plain files in `fixtures/repositories/`, the list of hashes, and the
tests for groups 3 and 4.

**Not changed**: `rebuild.py`, `cache.py`, the gate, `hooks.json`, `contract.md`, `base.json`, the assembly fixtures, the
frozen files, stage 1's tests and judge, and the probes with their tests. The trial ran all of those tests on the
changed rules, and they passed.
