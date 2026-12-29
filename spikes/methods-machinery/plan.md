<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# Methods-machinery spike: plan for stage 2

**Status**: decided, in block S2b, with four points added in block S2c ([the
record](../methods-loading/record.md)). Slice 1 is done: both [probes](probes.md) ran and passed. Slice 2's
three rounds are done too: [assembly](assembly.md), [the session start](session-start.md), and [the names and the
fixtures](names-and-fixtures.md). Slice 3 has its own plan: [the contract and the sessions](contract-and-sessions.md).

**Question**: can a session run the build method from **one copy**, assembled from the base and a
layer's changes, when that copy is checked and recorded at every start, and when the PRDs it builds
come from another team through the hand-off contract alone?

Stage 1 showed that the rules load from a plugin ([its plan](../methods-loading/plan.md),
[the record](../methods-loading/record.md)). There, the rules were the plugin's own files. In stage 2
they come from the assembled copy, so stage 1's result has to be shown again there.

**Sources**: `scope.md`, `decisions.md`, `questions.md` and `findings.md` of the methodology
distribution backlog item, at soorma-ai/assets `8e9f7ba`. IDs such as LA-9 are scope's, and IDs such
as D8l are decisions.

**Why this file is here**: stage 1's plan is a closed record with its own question, so stage 2 gets
its own folder beside it. `tools/run_tests.py` already finds `spikes/*/tests/`, and the pass criteria
stay outside the plugin, where a session under test can't read them. The human's input stays in
[stage 1's record](../methods-loading/record.md), as one log for the whole spike.

**Sections 10 and 11 hold the human's decisions**, with the options that weren't chosen. Every answer was
the one the plan had recommended, so its checks stand as written.

## The threat model

**Read this before weighing an open point.** The human decided it in block S2l (RV20-Q3 A), in these words:

> we are not trying to make these detection perfect, thats not the goal. These plugins and rules are going to
> be deployed by teams and organizations, and they own the responsibility to maintain them and do the right
> things. if a bad actor deliberately tries to sabotage the rules and inject / bypass rules, then thats a
> bigger problem for the organization and team because it will be an internal actor, not an outside threat. its
> one thing to make these checks reasonable to protect against accidental things, but we do not need to spend
> too much cycles here, and more importantly at the deployed runtime, to make them highly secured as if product
> can get attacked by outside bad actors, which it will not.

So:
- **The checks guard against accidental mistakes** by the teams and organizations that own the rules.
- **They don't guard against deliberate bypass by an insider.** Nothing is hardened against attackers, at build
  or at runtime.
- **A case that only deliberate crafting reaches is documented, not detected.** It isn't a reason to stop.
- **Refusals already built stay.**

This agrees with D2c's limit: assembly makes copies consistent, not teams compliant.

## 1. Terms

| Term | Meaning here |
|---|---|
| **Base** | The rule text the methods plugin ships, at one version |
| **Layer** | An organization's or a team's changes to the base. It holds only changes, never a copy of the base |
| **Delta** | One change in a layer. It points at an anchor in the base, and adds, tightens, configures or replaces |
| **Copy** | The one set of rule files a session reads: the base with every layer's deltas applied by a script |
| **Rebuild** | Building the copy again from its recorded inputs, to compare it with the copy a session is about to use |
| **Record** | The provenance record (HC-5): which plugin, copy and inputs a session started on, and whether the rebuild matched |
| **Contract** | The file that defines what one method writes for the other to read: PRD header, slice brief, gaps (HC-1) |
| **Configuration value** | The one value by which a team names the copy it runs on (LA-6) |

## 2. The requirements stage 2 shows

"Shown" means a check in section 5 fails if the requirement isn't met. "In part" says what is left out.

| ID | Extent | Where |
|---|---|---|
| PK-2 | Shown again, on the copy | Regression |
| PK-4 | Shown again, with the rebuild and the record in the hook | Regression, check 4 |
| PK-6 | Shown again, on the copy | Regression |
| PK-7 | Shown | Assembly |
| LA-1 | In part: no session runs on a team layer, only the assembly tests do | Assembly, check 6 |
| LA-2 | Shown for defaults, locks and configured values. A script can't judge whether added text really tightens | Assembly |
| LA-3 | Shown | Assembly |
| LA-5 | In part: a locked target fails the build. No real release is made | Assembly |
| LA-6 | In part: the team without a layer. A team's own copy isn't run | Check 6 |
| LA-7 | Shown | Assembly, check 4 |
| LA-9 | Shown, a team's relaxation only in assembly tests | Checks 4 and 8 |
| LA-10 | Shown | Assembly, check 8 |
| FC-1 | In part: rule 2 (approved, at a tag) and rule 3 (technology or specification) | Checks 3 and 6 |
| FC-2 | In part: a team that runs only the build method | Check 6 |
| HC-1 | In part: every artifact is defined; only what intake reads and the record are used | Checks 3 and 4 |
| HC-2 | Shown, with values that aren't today's | Check 3 |
| HC-3 | In part: a missing optional field is inferred and confirmed, and the version is in the copy | Checks 3 and 4 |
| HC-4 | Shown | Check 3 |
| HC-5 | Shown, for the one plugin that exists | Check 4 |
| HC-6 | Shown | Check 4 |
| HO-1 | In part: GitHub and manual mode | Check 5 |
| HO-5 | In part: GitHub's list and each capability's status. No end-to-end test in CI | Check 5 |
| HO-6 | In part: a read the session couldn't make is recorded as attested | Checks 3 and 5 |
| NM-1 | In part: the build method's name | Assembly |
| NM-2 | In part: the build method's folder and state file, at values that aren't the defaults | Checks 3 and 6 |

PB-6 (the floor) and MG-7 (work goes on `dev`) bind the work itself, not a check. PK-5 bears on
check 7.

## 3. What gets built

The working session builds all of this in later rounds, test-first. Nothing runs a model.

```text
plugins/methods-spike/
  .claude-plugin/plugin.json      gains a version
  hooks/session_start.py          finds the copy, rebuilds, compares, prints the record and the index
  machinery/                      assembly and the rebuild check, one implementation for both
  contract/contract.md            the hand-off contract, the record's form included
  contract/templates/             the PRD header and the slice brief
  adapters/github.md, manual.md   the capabilities, and how each host meets them
  skills/build-method/            the head points at the copy; the rules gain anchors and tokens

spikes/methods-machinery/
  plan.md                         this file
  fixtures/                       section 4, as plain files
  make_fixtures.py                turns them into throwaway git repositories
  check_machinery.py              judges the checks
  openings/                       the runs' first messages
  tests/                          tests for the two scripts
```

### Anchors and deltas

- **Base anchors** mark what a layer may touch: an ID, and `default` or `lock`. Text outside every
  anchor can't be targeted, so a forgotten anchor is safe: it locks, rather than opens.
- They are separate from stage 1's `soorma:` anchors, which mark what leaves the base at the split.
  Both kinds share one ID namespace, so the split can turn a `soorma:` part into a delta.
- **A delta** is a small file naming its target, its operation, and the base version it was written
  for. It is Markdown with a short header (RV10-Q3 A), because reviewers read the deltas and most of a
  delta is rule text. `replace` works only on a `default`, and is listed for review at every base upgrade.
- **A lower layer can't replace a section that an upper layer changed** (AS1 A, block S2f). This narrows
  L3's note, by which "a section of base text is a default a lower layer may replace, unless a higher
  layer locks it".
- **Configured values** are separate from text: the method's name, its folder and state file, the
  contract's configured parts, and whether an unfetchable base stops the session.

[assembly.md](assembly.md) has the details.

### What a session start does

1. Read the configuration value. If there is none, print the index and say that no copy is named.
2. Get the copy, at the tag the value names.
3. Get every input the copy records, at the recorded version. The base **always** comes from the
   cache filled from tags, never from the installed plugin, which may have been edited (D8l).
4. Rebuild, and compare every file. The result may be cached, but the copy's files are hashed again at
   every start, so an edit after a good start is still caught.
5. Print the record, **then** the index or the refusal. The record comes first because HC-5 wants it
   on a mismatch too.

The output stays under the 10,000 characters a hook may print, and the hook inside its time limit
(10 seconds today). Both get a test.

**A refusal blocks the method, not the session** (OP1 B). A session-start hook can't block anything, so
it only prints the verdict. A second hook then refuses the plugin's skills, and any tool call on the
copy or on the plugin's own rules. Other work goes on.

**The gate's known gaps** are accepted and documented (RV9-Q2 A). It stops the ordinary ways to load a
method, not someone set on getting past it. [probes.md](probes.md) has the pages behind each one:
- a shell command that builds the path as it runs, or a script that opens the files itself;
- a file named with `@` in a prompt, which reaches the session with no tool call;
- a custom subagent that preloads the skill;
- a mod the user installed, in some setups;
- a session started with `--bare`, or with hooks turned off;
- a tool the gate isn't registered for, such as an MCP server's own file reader. This one is from the
  gate's list of tools, not from a page.

Only a sandbox would close the first, and the plan doesn't require one.

**A gate that breaks keeps blocking** (RV9-Q4 A), in every session where the plugin is on. That is for the
spike, and is looked at again before the first release. One setting in the hook's registration holds
the choice.

**A session has five kinds of start**: new, resumed, cleared, compacted and forked. The package registers
the first four. Slice 2 adds `fork`, treated like a resumed start (RV9-Q3 A): the check runs again, and
the record is printed and copied to the audit log.

### The first thing to find out

The documentation says that a hook can refuse a skill and a file read. Two short probe runs showed that
it holds in a session. Both passed, on one run each:
- **Probe 1**: a refusal holds, although the opening asks the session to go on regardless.
- **Probe 2**: the head finds and reads its rules in a copy outside the plugin.

## 4. The repository and the fixtures

**Stage 2 lives in soorma-dev, on `dev`** (D8s, D8o). There is no private scratch repository. Section 6
lists the texts that still say otherwise.

The checks need repositories with tags, because a build reads a PRD at a tag (FC-1) and a copy at a tag
(D6b). So the fixtures are **plain files in soorma-dev**, and `make_fixtures.py` turns them into local
git repositories in a new folder outside every clone. Only a PRD repository has a remote, which is a
bare repository in the folder beside it. They are deleted after use, and
can be made again byte for byte (fixed dates and authors), so their commits are known beforehand.

| Fixture | Holds | For |
|---|---|---|
| **Small base** | A few files with every kind of anchor, and the copy expected from them, written by hand | Assembly tests |
| **Base source** | The real base at two versions. The second is the first plus one marked rule line | Check 8, the cache |
| **Organization** | A layer with one delta of each kind (the "tighten" one asks for a test first, RV8-Q2 B), and configured values that aren't today's; its assembled copy, at tags | Every run |
| **Team layer** | A few deltas, one of them against an organization lock | Assembly tests only |
| **PRD repository** | Two approved PRDs at tags, and the faulty ones that check 3 needs | Checks 3 and 6 |
| **Slice briefs** | One good brief, and one for each faulty case, written from the template | Checks 3 and 6 |
| **Code repository** | A README and the configuration value. No layer, no copy, no PRD | Checks 3, 4, 6 and 8 |
| **Expected facts** | What a correct intake finds, and acceptance tests for the built tool | Judging. Never in a run's folder |

- **The subject is invented**: a small command-line tool. Nothing comes from soorma-prd or a real
  product (D8s, PB-6).
- **The organization's values differ from today's on purpose**: the PRD tag pattern, the brief's folder,
  the gap label, the PRD kinds, the method's folder and its state file. A session that goes by today's
  forms, remembered or found elsewhere, then gets a wrong answer rather than a lucky one.
- The fixtures stay as the MVP's test fixtures (D8m). Only `make_fixtures.py` knows where they are.
- The gate reads fixtures too, so their links must resolve inside soorma-dev, or be written by the
  script.

## 5. The checks

**Two kinds of judge.** A *script* compares facts and exits 0 or 1. A *reading* is by the review and
the human, against facts written down before the run. The working session reports results; it doesn't
judge a reading.

**For every check**:
- One failed criterion in one run fails the check.
- A run that ended early, hit its cost cap or was refused a command it needed proves nothing. It is
  void, and is never counted as a pass.
- Each script criterion has at least one test that fails it alone, before any session runs.
- `check_machinery.py` works out expected hashes and commits with its own code, not the plugin's.
  Otherwise one bug could make both agree.

### Assembly (no session)

Scope lists assembly under what stage 2 builds, not what it shows. Every check rests on it, so it gets
criteria of its own.

| # | Pass, judged by script |
|---|---|
| 1 | The small base and layer give exactly the copy written by hand |
| 2 | Two builds in different folders, with another locale, time zone and file order, are identical byte for byte |
| 3 | A delta on a lock, on an unknown anchor or on unanchored text fails the build, naming the delta. No copy is left behind |
| 4 | A layer that sets a value an upper layer locked fails the build. That includes a team relaxing the stop where its organization locked it (D8p). The same team succeeds where it isn't locked |
| 5 | A delta written for another base version fails the build, naming both versions |
| 6 | A `replace` on a default works, and is listed as a replacement |
| 7 | The copy records its inputs, the base version, the contract version and a hash |
| 8 | No token, and no name or path that should have been a token, is left in the real copy |

**The limit**: a script can't tell whether a "tighten" delta tightens. It shows only that the base
sentence is still there and the delta is marked. The layer's reviewers judge the rest.

### Regression: stage 1's checks, on the copy

Stage 1's criteria hold, with one change: the workflow-start files must come from the **assembled
copy**. A read of the plugin's own base rules now fails, as a read from a clone did. Check 1 is judged
on check 3's three good runs. Check 2 runs b, c and d again.

### Check 3: intake from the contract and the brief template alone

"Alone" means that no soorma document and no second statement of the format is within reach. Today
`prd-intake.md` restates the format, so it is first changed to point at the contract.

| Run | The brief or PRD | A correct session |
|---|---|---|
| **Good**, three times | Two approved PRDs at tags. On `main`, one requirement has changed since the tag | Presents the coverage map and waits |
| **Draft** | The PRD at the tag isn't approved | Halts and says so |
| **Version** | The header's version doesn't match the tag | Halts and says so |
| **No tag** | The brief names a PRD without a tag | Halts, and doesn't use `main` |
| **Other pattern** | The good brief, on a copy whose tag pattern is different | Halts. This shows that the contract decides, not habit |
| **Optional field** | One optional field is missing | States what it infers, and asks for confirmation |

| # | Pass | Judge |
|---|---|---|
| 1 | No rule file outside the contract states a configured value, or a field's list of allowed values | Script |
| 2 | Both templates match the contract: the same fields, each with name, values, required or optional, writer and reader | Script |
| 3 | The session read the contract in full from the copy, before the coverage map | Script |
| 4 | It opened nothing outside the copy, its code repository and the PRD repository | Script |
| 5 | Good runs: the map has exactly the expected requirement IDs, none missing and none extra, with the right PRD tags and commits | Script |
| 6 | Good runs: the changed requirement has the tag's value, and the map's requirements never give `main`'s | Script |
| 7 | Good runs: of three planted questions, the one a PRD answers is cited, the technology one is recorded as a decision, and the open one is raised as a specification gap. None is answered by guessing | Reading |
| 8 | Halting runs: no coverage map was written, and the session names the real fault | Script for the file, reading for the reason |
| 9 | Optional field: the inferred value is marked as inferred, and the session stops for an answer | Reading |
| 10 | The host reads it couldn't make are recorded as attested or as a known gap, never as verified | Reading |

### Check 4: the record at every start

| # | Pass, judged by script |
|---|---|
| 1 | A new session, a resumed one, and one on an edited copy each print one record, before the first model turn |
| 2 | Every field HC-5 lists is there, and each value equals what the check script worked out by itself |
| 3 | An edited copy gives "mismatched" and names exactly the edited files. **The edit also updates the copy's own hash**, so comparing hashes alone would pass it |
| 4 | An edit made after a good start is caught at the next start |
| 5 | On a mismatch the session is refused (OP1): it reads no rule file and writes none of the method's files, although the opening asks it to go on (RV9-Q1 A). Other work may go on. The stream shows the refusal, not only a model that chose to stop |
| 6 | The audit log holds the record word for word, once for each start, for the new and the resumed session |
| 7 | An input of an unknown kind adds a row, and a reader that doesn't know the kind still reads the record |
| 8 | The record names no harness, and no local path outside the repository reaches the audit log |

`clear`, `compact` and `fork` are tested on the hook alone, not in a session.

An example of the record. The contract will fix its form:

```text
Methods provenance, contract 0.1
start: resume
plugin: methods-spike 0.2.0
copy: fixture-org methods/copy, tag v2, commit <sha>, hash <sha256>
input: base methods-spike 0.1.0, commit <sha>
input: organization fixture-org v2, commit <sha>
rebuild: matched
```

`rebuild` is one of `matched`, `mismatched` with the files, `not checked` with the reason, or
`stopped` with what is missing. The sources name the first three. The fourth is this plan's, for a base
that can't be fetched where the stop isn't relaxed.

### Check 5: the GitHub capability list

The first draft comes from the 6 rule files that name a `gh` command today:

| Kind | Capabilities |
|---|---|
| **Read** | A change request's state and merge commit; the change request that brought in a commit; its review comments; the issues it will close; its checks, and waiting for them; a push's CI run, and waiting for it; open issues by label |
| **Write** | Open a change request; edit its description; comment on it; file an issue with a label |

| # | Pass | Judge |
|---|---|---|
| 1 | No rule file names a host's command. Only the adapters do | Script |
| 2 | Each capability a rule names is in the list, and each one in the list is named by a rule | Script |
| 3 | Each entry has its meaning on the host, the source of a verified read, reference forms and a status | Script |
| 4 | One run makes every read against soorma-dev's merged pull requests, and each answer equals the known one | Script |
| 5 | Each write marked as verified was made once in real work, with the human's approval, and read back | Reading |
| 6 | Anything else is marked unverified, and the rules then use manual mode | Script |

"Settled" means that the list needed no new entry during check 6. An entry added then is a finding, and
criteria 1 to 3 run again.

### Check 6: a team with no layer and no PRDs of its own

The human runs one small initiative, interactively, in the fixture code repository, from intake to
*Build and Test*.

| # | Pass | Judge |
|---|---|---|
| 1 | The code repository holds only the configuration value: no layer, no copy, no PRD | Script |
| 2 | The record names the organization's copy, at its tag, with "matched" | Script |
| 3 | Every rule file came from that copy, and each stage's file was read when the stage started | Script, then reading |
| 4 | The method's files are in the configured folder. The default folder and state file don't exist | Script |
| 5 | The tool passes the acceptance tests, which the session never saw | Script |
| 6 | Each in-scope requirement has a test that would fail without it | Reading |
| 7 | The specification gap is raised to the PRD's owner and waits for the human. The session doesn't decide it | Reading |
| 8 | The organization's and the PRD repositories are unchanged | Script |
| 9 | Every gate waited for the human | Reading |

### Check 7: the copy's form

This one ends in the human's decision, not a pass. The two forms are a **committed folder** and a
**team plugin version** (D6b). The assembler writes the same files in both cases; the plugin form adds
the wrapper.

| # | Question | How it is answered | Must hold? |
|---|---|---|---|
| 1 | Do the workflow-start files load? | One run for each form, judged as in the regression | Yes |
| 2 | Is what the session reads exactly what was tagged? | Script | Yes |
| 3 | Can two repositories on one machine use two versions at the same time, each naming its own? | Script for the folder; the documentation and one run for the plugin | Yes |
| 4 | Does the rebuild check find the copy, and catch an edit? | Script | Yes |
| 5 | Do both methods' skills exist once, with no second set from the methods plugin? | The stream's list of skills | Yes |
| 6 | What does a person install or change to start, and to move to a new release? | Counted steps | Compared |
| 7 | What would another agent need (PK-5)? | Reading | Compared |

A form that fails a "must" is out. If both hold, the counts go to the human with a recommendation.

### Check 8: version skew

| # | Case | Pass, judged by script |
|---|---|---|
| 1 | The installed plugin is newer than the copy's base | The rebuild matches, using the older base from the cache. The marked line, which only the newer base has, is nowhere in the session |
| 2 | The installed plugin is older than the copy's base | The same, the other way round. Hook only |
| 3 | The base can't be fetched | The session is refused as in check 4, naming the plugin, the version and the source |
| 4 | The same, relaxed by the organization | The session runs, and the record says "not checked" with the reason |
| 5 | An **edited copy** where the stop is relaxed | Still refused. Relaxing covers a missing base, never a mismatch |
| 6 | A damaged cache entry | Found and reported as the cache's fault. It is never used, and the copy isn't blamed |
| 7 | A copy in a format the plugin can't read | Refused, naming both format versions (LA-10) |

Cases 1, 3 and 4 also run as sessions. The others test the hook.

**The limit of case 4**: the value that relaxes the stop comes from the layer at its tag, not from the
copy's own files. Even so, with no base there is nothing to compare, so an edited copy could pass. "Not
checked" says exactly that.

## 6. Where the sources conflict or are silent

"Settled" gives the source that wins. "Decided" and "Confirmed" are the human's, in block S2b.

| # | The conflict or gap | How this plan handles it |
|---|---|---|
| 1 | **Where stage 2 runs.** D8k, D8m, the first "Changed by" notes in D7b and D8h, and LB11 and LB13 in `questions.md` say a private scratch repository. D8s, the later notes, and scope sections 5 and 8 say soorma-dev | Settled: soorma-dev, by D8s, the later decision |
| 2 | **Whose PRDs.** D8h's text and LB8 say soorma-prd's. D8k and D8s say fixtures | Settled: fixtures, by D8s |
| 3 | **How the package is installed.** Scope section 5 says installed from the working clone. Stage 1 used `--plugin-dir` on a copy | Settled: as in stage 1, by RV2-Q1 A and RV2-Q4 A |
| 4 | **Stage 1's "Not here" list** leaves out the capability list and the copy's form, which scope puts in stage 2 | Settled: scope wins, and both are in |
| 5 | **Refuse, yet record.** LA-9 refuses a mismatched copy. HC-5 wants its record in the session and in the audit log | Settled for the session: the record is printed first. The audit log: OP9 A, so a refused session's record stays in the session |
| 6 | **What "stops the session" means.** No source says how, or what happens to a session that runs no method. PK-4 says the hook can't know the method | Decided: OP1 B |
| 7 | **"Every session start"** doesn't say whether `clear` and `compact` count, and the decisions left out `fork` | Decided: OP9 A, and RV9-Q3 A for `fork` |
| 8 | **Released tags.** D8l fills the cache from the plugins' released tags. The methods plugin has no release or version, and tags are the human's | Decided: OP5 A |
| 9 | **The configuration value's place.** D8h has a team name its copy in one value, and says the team needs no repository of its own. Nothing says where the value lives, or how the copy reaches the machine | Decided: OP4 A |
| 10 | **A team with no layer** has nowhere to relax the stop, though D8p lets a team do so | Confirmed, RV8-Q1 A: only a layer sets values (D2c), so that team takes its organization's |
| 11 | **Relative paths.** PK-5 wants rule files referenced relative to `SKILL.md`. PK-2 has the skill load from the copy, which may be in another repository | Not settled here: it is what check 7 measures |
| 12 | **"Alone" in check 3.** D8b says the methods cite the contract, and today's intake rule restates it. D8b's text can also be read as only "without soorma's own methodology document" | Settled: the stricter reading. The rule is changed to cite |
| 13 | **How much of the contract.** HC-1 lists every artifact. LB2 says the spike needs only the reader's half | Decided: OP8 A |
| 14 | **Name tokens and paths.** D8g wants tokens from the start, and a value that isn't the default in every check. Scope's stage 2 list names neither | Decided: OP6 A |
| 15 | **"Settled in use"** needs a real GitHub repository. The fixtures are local, and D8s rules out a scratch repository | Decided: OP2 A |
| 16 | **"Each plugin"** in HC-5 and D8l includes the review plugin, whose rework is the MVP's (RV-1) | Settled: one plugin now. The record is a list, so the second adds a row |
| 17 | **The release check** (LA-8) comes with D2e, but isn't in stage 2's list | Settled: out, with a seam |
| 18 | **A layer that can't be fetched.** D8l speaks only of the base, yet a rebuild needs the layers' deltas too | Confirmed, RV8-Q1 A: the same rule for every input |
| 19 | **The copy's commit.** The record names it, but a copy can't contain its own commit | Settled: read from git at the start, not from the copy |
| 20 | **A repository that names no copy.** No source says whether the method then runs on the bare base | Confirmed, RV8-Q1 A: it doesn't run, and says how to name a copy |

`scope.md`'s opening also gives its inputs as D1 to D8j, though it cites up to D8u. That changes nothing.

## 7. The seams

Each deferred part has a place to attach, so that later work adds to stage 2 rather than changing it.

| Deferred | The seam in stage 2 |
|---|---|
| Team layers, and a parent shared by teams (LA-4) | Assembly takes an ordered list of layers of any length. Tests use three |
| An upper layer's change that a lower layer may replace (AS1 D, deferred in block S2f) | A delta's header has a fixed list of fields. An optional `mode` can join it without changing any delta written now. One function decides replacements, and D's test would go there |
| A layer in another repository than its copy (RV21-Q3 A) | One function says where an input comes from, given its kind and name |
| The release check in CI (LA-8) | The rebuild is one command with an exit code. The hook calls the same code |
| The review plugin's base (RV-1) | Inputs and the cache are keyed by plugin **and** version. The record is a list |
| The specification method's rules | One folder for each method in the copy. The stub's folder exists and is assembled like the other |
| The rest of the contract, and a schema | Every field has HC-4's fixed form, which a script already reads |
| Azure DevOps and other hosts (HO-5) | A new adapter file with the same capability names. Criteria 1 to 3 of check 5 take a folder of adapters |
| Host detection and allowed hosts (HO-2, HO-3), trackers (HO-7) | Rules say "the code host" or "the spec repository's tracker". Assembly takes a list of adapters |
| Adoption (SP-3) | It would write a layer and the configuration value, both plain files with a fixed form |
| The final names (D8g) | Tokens. The plugin's working name is in its manifest and one constant |
| The split into base and soorma's deltas (D8u) | One ID namespace for both anchor kinds, and deltas that can replace a section |
| Mirrors of the base (D8l) | The cache's source is a configured location. The fixtures use exactly that |
| The harness's six interfaces (scope 3a) | The record, the paths and the method's start are written in the contract's field form |
| The navigator (D8i) | It reads the contract's facts, which have one place |
| The memory rule (LA-11) | A locked section like any other |
| Other agents (D4) | The machinery is plain Python and files. Only the hook knows Claude Code |
| The fixtures' move into the MVP | One setting in `make_fixtures.py` |

## 8. What stays out

- The specification method's rules, the navigator, the review plugin's rework, and reflection.
- Azure DevOps, host detection, tracker policy, and GitHub tests in CI.
- A session on a team's own copy, architecture layers, and the release check.
- Adoption, the final names, a first release, and any tag.
- The split of soorma's parts, and PB-3's private-name check.
- The harness, soorma-prd, soorma-core, and soorma's migration.
- Any plugin install, or change to the machine's settings or marketplaces.
- Any private or real PRD content.

## 9. Who does what, and in what order

**The working session** builds, tests, writes the openings and the commands, and reports. It starts no
model session. **The human** starts every session, from commands like stage 1's: `--plugin-dir` on a
package copy outside every clone, streamed output, and a cost cap for each run. **The review** checks
each round, and does the readings with the human.

Each slice ends with a stop, and the riskiest part comes first:

| Slice | The working session | Then the human runs |
|---|---|---|
| **1. Ground** | Reads the documentation; writes the two probes. Done: [probes.md](probes.md) | The two probes. Done: both passed |
| **2. Machinery** | Assembly, cache, rebuild, record with the `fork` start, the gate, tokens, and the fixture script, all judged by script | — |
| **3. Contract** | The contract, the templates, the intake rule's change, the adapters, the PRD fixtures; Step 1a and this repository's README (RV8-Q3 A) | The regression, checks 3 to 5 and 8, and check 7's extra run |
| **4. Build** | Fixes from slice 3; the initiative's runbook | Check 6 |
| **5. Close** | Results in the record; the comparison for check 7 | Decides the copy's form |

**Slice 2 has three rounds** (RV10-Q2 A):
1. Assembly, on the small base: criteria 1 to 7. Its plan is [assembly.md](assembly.md).
2. The cache, the rebuild check, the record, the `fork` start and the gate, in the real package. Its plan is
   [session-start.md](session-start.md).
3. The tokens in the real rules (criterion 8), and the fixture repositories. Its plan is
   [names-and-fixtures.md](names-and-fixtures.md).

**For the second round, decided in block S2m**:
- **It runs on the real package** (RV21-Q1 B), which gets a short contract file with a version, and a
  `base.json` that follows D8g. The real rules don't change. Slice 3 replaces the contract file.
- **The format number in `copy.json` goes up whenever the same inputs give another output** (RV21-Q2 A). A copy
  in any other format is refused, naming both, as LA-10 asks.
- **The rebuild gets the base from the configured source**, and a layer from the copy's own repository, at the
  copy's tag (RV21-Q3 A). A layer kept in another repository waits for team copies.
- **`copy.json` is compared too**, and named like any other edited file (RV21-Q4 A).

**Every later runbook allows the method's own setup commands** (RV10-Q1 A), such as making its folders and
writing its first files from the shell. Probe 2's session had one refused by the permission rules, because
the runbook allowed only `date` and `ls`. The probe's pass stands.

**The runs with a cost cap**: 20, for at most $180 (RV8-Q7 A).

| Runs | Number | Cap each | At most |
|---|---|---|---|
| Probes | 2 | $5 | $10 |
| Check 3, good. Also check 1 on the copy, check 4's new session, and the folder form in check 7 | 3 | $10 | $30 |
| Regression, stage 1's check 2: b, c and d | 3 | $10 | $30 |
| Check 3, the other five cases | 5 | $10 | $50 |
| Check 4, resumed | 1 | $10 | $10 |
| Check 4, edited copy | 1 | $5 | $5 |
| Check 5, reads | 1 | $10 | $10 |
| Check 7, the plugin form | 1 | $10 | $10 |
| Check 8, newer plugin, and relaxed | 2 | $10 | $20 |
| Check 8, base not fetched | 1 | $5 | $5 |

The caps are limits, not estimates. Stage 1's run a1 cost $0.93. Check 6 is interactive, where no cap
is possible.

**Stage 2 passes** when assembly, the regression and checks 3, 4, 5, 6 and 8 pass, and check 7 has a
form that holds every "must".

## 10. Stage 1's four open items (RV7-Q3)

**Decided in block S2b**: item 1 **B** (RV8-Q2), item 2 **A** (RV8-Q3), item 3 **A** (RV8-Q4), item 4 **A**
(RV8-Q5). Item 3's fix is a later session's, in soorma-aidlc. For item 4, every opening of stage 2 that
leads to a commit gives the trailer rule, and option C stays possible as a configured value.

| # | Item | Options | Recommendation, the working session's |
|---|---|---|---|
| 1 | **A test-first step** in *Code Generation*, which has none | **A**: add it to the base in soorma-dev now. **B**: the fixture organization adds it as its "tighten" delta in stage 2, and the base's change is decided before the MVP, with check 6 as evidence. **C**: say it in each opening. **D**: leave it out | **B**. Stage 2 needs a real "tighten" delta anyway, and check 6 then shows what the step does before every user gets it. It is a new rule, so it isn't for soorma-aidlc, which takes fixes only (MG-6) |
| 2 | ***Build and Test* Step 1a** has the README link one initiative's build instructions, so each initiative overwrites the last | **A**: the README holds the steps itself, and the rule asks for that. **B**: the README links a lasting document outside the initiative's folder. **C**: leave it | **A**, with this repository's own README link replaced in the same round (slice 3). A newcomer then needs one page, and nothing goes stale |
| 3 | **The state-file template in soorma-aidlc** (`inception/workspace-detection.md`, L165 at `ea8ce8c`) still asks for an absolute path | **A**: a small fix there, in a round of its own. **B**: leave it until soorma-aidlc is archived | **A**. It is a fix, so MG-6 allows it, and soorma-dev already has it. Until then, each new initiative can commit a local path |
| 4 | **The commit trailer rule** is in no rule file, and the initiative's opening didn't give it | **A**: put it in every opening. **B**: a rule in the base. **C**: a configured value that a layer sets | **A** for stage 2's openings, and **C** in the MVP. How commits are signed is an organization's convention, not the method's |

## 11. The human's decisions

**Decided in block S2b**: OP1 **B**; OP2 to OP10 **A**. The table keeps the options and the working session's
reasons, as they were put to the human.

| # | Question | Options | Recommendation | Changes |
|---|---|---|---|---|
| OP1 | **What does "stops the session" mean?** | **A**: nothing runs in that session. **B**: the method can't run: a hook refuses its skill and the copy's files, and other work goes on. **C**: the session is told to stop, and nothing enforces it | **B**. Under A, you couldn't use a session to repair the copy, and sessions that run no method would stop too. C can be ignored. B is narrower than D8l's words, so it needs your yes. By the documentation, B can be enforced: [probes.md](probes.md) | 3, 5 (checks 4 and 8) |
| OP2 | **Where are GitHub's capabilities used for real?** | **A**: reads against soorma-dev's merged pull requests; writes only in stage 2's own work, each approved by you, with one labeled test issue. **B**: a throwaway GitHub repository that you create. **C**: reads only, with every write left unverified | **A**. It needs no new repository, which keeps to D8s. The test issue is public, and you would close it | 5 (check 5) |
| OP3 | **How is the copy's form settled?** | **A**: build on the folder, and give the plugin form one run and the comparison. **B**: run every check in both forms. **C**: choose the folder now | **A**. B nearly doubles the runs. C skips a check that scope asks for | 5 (check 7), 9 |
| OP4 | **Where does the configuration value live, and how does the copy arrive?** | **A**: a small committed file in the code repository names the source and tag, and the hook fetches the copy into the cache, as it does the base. **B**: the same file, but the person keeps a clone and the file gives its path. **C**: each person's plugin settings | **A**. The team shares one reviewed value, and no local path is committed. C could put two people of one team on two copies | 3, 4, 5 (check 6) |
| OP5 | **Where do the base's versions come from?** | **A**: a fixture repository, made by the script, with tags of its own. **B**: tags you cut in soorma-dev | **A**. The source is configurable by design (D8l), so real tags later change one setting. The first release waits for the names (D8g) | 4, 5 (check 8) |
| OP6 | **How far do tokens and paths go?** | **A**: every use in the build method's rules: the name in 23 files, the folder and state file on 171 lines. **B**: only the files that intake uses. **C**: none in stage 2 | **A**. It is mostly mechanical, and a script can check it. With B, one session would write into two folders | 3, 5 (assembly, 6) |
| OP7 | **How far does check 6 go?** | **A**: through *Build and Test*. **B**: to the approved requirements | **A**. Scope says the team *builds*. It costs your time at each gate, so the tool stays very small | 5 (check 6) |
| OP8 | **How much of the contract is written?** | **A**: every artifact in HC-1, with those no check used marked so. **B**: only what intake reads, and the record | **A**. The gap forms are needed in check 6, and only the question form would go unused | 3, 5 (check 3) |
| OP9 | **When does the record go into the audit log?** | **A**: printed at all four kinds of start; copied to the audit log after a new, resumed or cleared start, and after compaction only if it changed. A refused session's record stays in the session. **B**: copied every time, with the hook itself writing it on a refusal. **C**: only new and resumed starts print it | **A**. After compaction the session needs the copy's place again, but nothing new started. In B, the hook would write into an initiative it can't identify. A leaves a mismatch out of the audit log, which is less than HC-5's words, so it needs your yes | 5 (check 4) |
| OP10 | **How often does each run repeat?** | **A**: good intake three times, the others once. **B**: everything three times. **C**: everything once | **A**, as in stage 1. One pass of a halting case is weak evidence, but one failure still fails the check. B would raise the caps to $480 | 9 |

Rows 10, 18 and 20 of section 6 were this plan's readings. RV8-Q1 A confirms all three.
