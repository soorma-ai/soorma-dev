<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# Slice 2, first round: assembly

Assembly turns a base and an ordered list of layers into one copy. This round builds that and nothing
around it, on a small base written by hand. It is judged by criteria 1 to 7 of *Assembly* in
[the plan](plan.md), section 5. Criterion 8 needs the real rules, and belongs to the slice's third round.

**Status**: section 2 is decided, in blocks S2e and S2f ([the record](../methods-loading/record.md)).
All five groups are built.
**This round is closed**: commit `615dea7`, CI run 51985610974, success. The next one's plan is
[session-start.md](session-start.md).

**Why this file is here**: the plan says what stage 2 shows, and stays readable if each slice keeps its
own details beside it, as [probes.md](probes.md) does. It is also the one place that describes the file
formats, in sections 2 and 3.

## 1. The groups

The code is one script, `plugins/methods-spike/machinery/assemble.py`. The tests are in
`tests/test_assembly.py`, and the fixtures in `fixtures/assembly/`.

| Group | Builds | Tests show | Criteria |
|---|---|---|---|
| **1. Fixtures** | The small base; three layers (organization, architecture, team); the copies expected from one layer and from all three, written by hand | Nothing yet. No stop after this group | — |
| **2. Read and refuse** | Reading the base, its anchors, the layers and their deltas | A delta on a lock, on an unknown ID, or on text with no anchor is refused, and the message names it. So is one written for another base version, naming both versions. So are damaged anchors and headers, a delta with no text, a `replace` on a section that an upper layer changed, and text that hides or fakes a rule | 3 (all but its last sentence), 5 |
| **3. Text** | Adding, tightening and replacing, through several layers | The rule files equal the ones written by hand. A replacement is listed. A lower layer can't undo what an upper one added | 1 (the text), 6 |
| **4. Values** | Configured values, their locks, and tokens in the text | A locked value can't be set below, with the team that relaxes the stop as a case, both locked and not locked. An undeclared token is refused | 4 |
| **5. The copy** | The copy's record and hash, writing the folder, and the command with its exit code | The whole copy equals the one written by hand. Two builds under different conditions are identical. A failed build leaves nothing | 1, 2, 3 (its last sentence), 7 |

There is a stop after each of groups 2 to 5 (RV10-Q6 A).

**How the expected copies stay independent**: they are typed from the base and the layers, before the
code exists. Their hashes come from the system's own checksum command, not from `assemble.py`.

Block S2j changed one value in them (RV18-Q1 B, below). The affected lines were edited by hand, and hashed
again the same way.

**Seams kept**: the layers are a list of any length, and every input is keyed by name and version. The
rebuild check of the next round calls the same function that the command does.

## 2. Where the plan was silent or contradicted itself

**Decided**: AS1 to AS11 **A**, and AS1-Q4 **A**. Block S2e answered AS1 with D and the rest with A.
Block S2f then changed AS1 to A, deferred D, and answered AS1-Q4.

The table keeps the options and the working session's recommendations, as they were put to the human.
AS1 to AS4 change what a layer may do or how it is written. AS5 to AS10 are formats, which are cheap to
change now and costly once layers exist.

| # | Question | Options | Recommendation |
|---|---|---|---|
| AS1 | **May a lower layer replace a section that an upper layer changed?** D2c says each layer only adds or tightens what is above it. L3's note says a section can be replaced unless a higher layer locks it. So a team could replace a section, and the organization's tightening would go with it | **A**: no. The build fails and names both deltas. **B**: yes, unless the upper layer also locked the section. **C**: yes, and the loss is listed | **A**. An organization shouldn't have to remember a lock to keep its own rule. The team can still replace sections that nobody above has touched |
| AS1-Q4 | **May a delta have no text?** An empty `replace` would delete a section | **A**: no. The build refuses it and names it. **B**: yes, for `replace` only | **A** |
| AS2 | **How does a layer lock a section of text?** L3's note allows it. The plan has locks only in the base, and for values | **A**: a list of section IDs in the layer's own file. **B**: a field in a delta's header. **C**: layers lock values only | **A**. It also works for a section the layer doesn't change, which B doesn't |
| AS3 | **Where is the target base version stated?** The plan says in each delta. D6d and R3 say once, for the whole layer | **A**: in each delta, and in the layer's file for its values and locks. **B**: once, in the layer's file | **A**. After a base upgrade, the build then names every delta that nobody has looked at yet. With B, changing one line would pass them all |
| AS4 | **Is a configured value a delta file?** The plan's terms list "configures" as a kind of delta. Its section 3 keeps values apart from text | **A**: no. Values are in the layer's own file, `layer.json`. **B**: yes, one Markdown file for each value | **A**. A value is one short word or path. A reviewer sees them all in one place |
| AS5 | **What does an anchor look like, and does it stay in the copy?** | **A**: comments on lines of their own, removed from the copy (shown below). **B**: the same, kept in the copy. **C**: headings, with no comments | **A**. It matches stage 1's anchors. The session gains nothing from them, and headings change too easily |
| AS6 | **What is in a delta's header, and where does its text go?** | **A**: `target`, `operation` and `base`. Its name is its file name. `tighten` goes at the end of the section, `add` right after it, and `replace` in its place. Each one is marked in the copy with its layer and name. **B**: the same, with marks only in the copy's record | **A**. The plan says a delta is marked, and a reader of the copy sees whose rule it is |
| AS7 | **How is a configured value declared and used?** D8g also lets an organization change a path but not a team, which a lock alone doesn't say | **A**: in the base's `base.json`: a default, whether it is locked, the allowed values if there are few, and which kinds of layer may set it. The text uses `{{name}}`, which no rule file contains today. **B**: the same facts in a Markdown table | **A**. It needs no parser of our own, and a mistake in it can't be read as something else |
| AS8 | **What does the copy record, and how is its hash made?** The plan's example record gives the organization's commit. The copy can't hold that: it is part of that commit | **A**: `copy.json`, holding the copy's format version; each input's kind, name, version and content hash; the contract's version; every value and who set it; the replacements; each file's SHA-256; and one hash over that list of files. Commits are added at session start, from git. **B**: the same, as Markdown | **A**. Scripts read it. People read the record that the session prints |
| AS9 | **Where do the versions come from?** The real `plugin.json` has none yet, and the contract isn't written | **A**: from the inputs' own files: the plugin's `plugin.json`, the layer's `layer.json`, and a header in the contract. The small base has its own. **B**: given on the command line | **A**. A rebuild then needs nothing but the inputs. A later round checks that a layer's version matches its tag |
| AS10 | **May a layer bring a whole new rule file?** R1 says a delta points at an anchor, which a new file doesn't | **A**: not in this round. A later operation can add it. **B**: now | **A**. Nothing in stage 2 needs it, and somebody has to decide when a session would load such a file |

### What AS1 A means

- A lower layer may not `replace` a section that any layer above it changed, by whatever operation. The
  build fails, and names the lower delta and every upper one.
- It may still `add` or `tighten` there, unless the section is locked.
- It may `replace` a default section that no layer above has changed.

This narrows L3's note, which lets a lower layer replace any section that no higher layer locks.

**Deferred: option D**, the review's: "A, plus an optional field in a delta's header, mode: default, by
which the upper layer offers its change as one a lower layer may replace. Without the field the change is
protected, as in A. A lock still forbids every delta on the section, and still covers sections the layer
didn't change (AS2 A)." Until D is built, the field is refused like any unknown one. The seam is in
[the plan](plan.md), section 7. Building D means answering three questions first:
- What does the lower `replace` remove: the whole section with every offered change, or less?
- Must it name the offered changes it removes, with their versions?
- What if a layer both locks a section and offers its own change there?

### What a text may not contain

**Decided in blocks S2g and S2h**: RV15-Q2, RV15-Q3, RV16-Q1 to Q4, RV16-G1 and RV16-G2, all **A**.

A code block or comment left open would hide the rules after it, locked ones included. A fake mark would
pass one layer's text off as another's. So the build refuses these, naming the file, the line and the
problem:

| In | Refused |
|---|---|
| The base and deltas | A code block or an HTML comment left open (RV15-Q2). An anchor or mark reached while a comment is open (RV16-Q1). An anchor, a mark or `<!--` in inline code (RV16-Q3) |
| A delta | A `base:` anchor, a `soorma:` anchor or a `delta:` mark (RV15-Q2, RV16-Q4). A text that is only a comment (RV15-Q2) |
| The base | A `delta:` mark (RV16-Q4). An indented `base:` anchor, for now, because a delta's text isn't indented to match (RV16-G1). A whole `soorma:` part inside a `base:` section, until the real rules get their anchors in slice 2's third round (RV15-Q3) |

How the text is read:
- **Whichever opens first wins** (RV16-Q1). A code fence inside a comment is plain text, and so is `<!--`
  inside a code block.
- **A code fence may stand after a list or quote mark** (RV16-Q2), by the rule in `tools/validate.py`.
- **An anchor, a mark or `<!--` is just text only in a closed code block** (RV16-Q3), in the base and in
  deltas alike.

**Blank lines at the start or end of a delta's text** go into the copy as written (RV17-Q2 A, block S2i). The
script adds only a missing final line end, so that its own mark starts on a new line.

**Relative links in a delta** are written as seen from the file of the copy that they end up in, not from the
layer's folder (RV16-G2). Nothing checks them yet. The seam is `check_layers` in `assemble.py`: it matches
each delta to its section, so it has the delta's text, that file's place in the copy and the list of the
copy's files. A link check attaches there.

### The forms

An anchor in the base, around whole blocks:

```text
<!-- base:begin id=code-tests mode=default -->
Write tests for every change.
<!-- base:end id=code-tests -->
```

A delta, `deltas/test-first.md` in a layer:

```text
---
target: code-tests
operation: tighten
base: small-methods 1.0.0
---
Write the test first, and see it fail.
```

What the copy then holds:

```text
Write tests for every change.
<!-- delta:begin layer=example-org name=test-first operation=tighten target=code-tests -->
Write the test first, and see it fail.
<!-- delta:end layer=example-org name=test-first -->
```

The layer's own file, `layer.json`:

```json
{
  "kind": "organization",
  "name": "example-org",
  "version": "1.0.0",
  "base": "small-methods 1.0.0",
  "values": {"docs-folder": {"value": "build-notes", "lock": true}},
  "locks": ["approval-gate"]
}
```

One value in the base's `base.json`:

```json
{"docs-folder": {"default": "aidlc-docs", "lock": false, "set-by": ["organization"]}}
```

### Values and tokens

**Decided in block S2j**: RV18-Q1 **B**, and RV18-Q2, RV18-Q3 and RV18-Q4 **A**.

- **The team's value in the fixtures is `method-name`** (RV18-Q1 B). It was `state-file`, but D8g lets only an
  organization set a method's folder and state file. A display name fits: D8g's first tier makes it
  configurable, and its reason is that "a team can provide an override to default".
- **The real `base.json` must follow D8g**: `set-by` names only the organization for each method's folder and
  state file.
- **Every `{{` must begin a declared `{{name}}`**, or the build fails (RV18-Q2 A). `}}` alone is plain text. One
  exception, from block S2u (N-2 A): in `{{{name}}`, the first brace is plain text.
  Today's rules have it in a few places.
- **Nothing is left out of an entry** (RV18-Q3 A). A layer's needs `value` and `lock`. The base's needs
  `default`, `lock` and `set-by`, and may have `allowed`.
- **A value is text** (RV18-Q4 A, and AS11): not empty, with no space at either end, no line break, no
  backtick, no `{{` and no comment mark. That holds for a layer's value, and for the base's defaults and
  allowed values. A default is one of its own allowed values.
- **A layer can lock a value without changing it** by giving the same value again with its lock. D8p has an
  organization lock the stop "either way".

### The finished text, the contract and the command

**Decided in block S2k**: RV19-Q1, RV19-Q2 and RV19-Q3 **A**. **Decided in block S2l**: RV20-Q1 **C**, RV20-Q2
**B** and RV20-Q3 **A**, with the readings below.

- **The finished text is scanned again** once the tokens are filled (RV19-Q1 A). The build is refused if
  anything is left open. A value such as `~~~` can open a code block.
- **`contract` is required in `base.json`** (RV19-Q2 A). It gives the path, in the base, of a file that goes into
  the copy. That file's header must have a `version`, and may have other fields. Otherwise the build is refused.
- **The contract is checked only once the rest of the base reads with no problem.** To build this, `read_base`
  and `Base` changed, and no other code of the earlier groups did (RV20-Q2 B).
- **The command** (RV19-Q3 A) is `assemble.py --base <folder> --layer <folder> ... --out <folder>`, with the
  layers from upper to lower. A build with no `--layer` is allowed.
- **Its exit codes**: 0 when built, 1 when refused, and 2 when called wrongly. Every problem goes to standard
  error, one per line.
- **`--out` may be a new or an empty folder.** If it already holds something, or its parent doesn't exist, the
  build is refused. A failed write also exits 1 and leaves nothing.

**Accepted, and not detected** (RV20-Q1 C). The checks guard against accidents, not deliberate crafting
([the threat model](plan.md#the-threat-model), RV20-Q3 A). Two values hide or fake a rule and leave nothing open:
- `~~~`, used at the start of two lines of one file. The second closes the code block that the first opens, and
  the text between them becomes code.
- One like `delta:end layer=example-org name=x`, used inside a comment. The copy then holds a fake mark.

### AS11: smaller readings, confirmed together

1. **"On unanchored text"** (criterion 3): a delta names an ID, so it can't point at bare text. The tests
   use a heading's words and a `soorma:` anchor's ID as the target. Both fail.
2. **Two deltas of one layer on one section**: `tighten` and `add` apply in the order of their file names.
   A `replace` together with any other delta of the same layer fails, because the result would depend on
   the order.
3. **A locked value fails when set again, even to the same value.** So does a delta of any kind on a locked
   section.
4. **Versions match exactly**, plugin name included. There are no ranges.
5. **An anchor or token rule has no exceptions**: anchors can't overlap or be left open, IDs are unique
   across `base:` and `soorma:` anchors, and an anchor inside a code block is plain text. Tokens are
   replaced everywhere, code blocks and deltas included. A token nobody declared fails, and so does a
   value that holds a token, a line break or a comment mark.
6. **Files are UTF-8 text with plain line ends.** Links and other files are refused. The copy holds no
   date, user name or path from the machine.
7. **Output**: the copy is built beside its place, then moved there. A place that already holds something is
   refused, never overwritten.
8. **What goes into the copy** is listed in `base.json`, folder by folder. That is where the second
   method, the contract and the adapters join later.

## 3. Details filled in while building

The answers don't spell these out, and the fixtures needed one form for each. They are the working
session's, for the review to check.

**The inputs**
- `base.json` has three fields. `folders` maps each folder of the copy to the base's folder it comes from.
  `contract` names the contract file. `values` declares the configured values.
- The contract's version is the `version` field of a header like a delta's.
- A header line that starts with `#` is a comment. The license line goes there, so that it stays out of
  the copy.
- A layer's or a delta's name, and a section's ID, are lowercase letters, digits and hyphens. Two layers
  of one build can't share a name, because the marks in the copy give only the name.
- An unknown or repeated field is refused in `layer.json`, `base.json` and a delta's header. A misspelled
  `locks` would otherwise drop a lock without a word. A layer's kind can be any name.
- `deltas/` holds only delta files. Anything else in it is refused, since it could be a delta that somebody
  expects to be applied. The rest of a layer's folder isn't read.
- A layer's locks bind the layers below it, not its own deltas. Locking a section that is already locked
  changes nothing, and passes.
- A `soorma:` anchor and a `base:` one can't overlap either, even when one is wholly inside the other.
- One build reports every problem it finds, not just the first (AS3's reason). The layers' rules and the
  tokens are checked only against a base that was read with no problem.
- A comment runs from `<!--` to the next `-->`, even across blank lines. One that starts with `base:`,
  `soorma:` or `delta:` counts as an anchor or mark, however it goes on.
- In a rule file with a damaged line, only the damaged lines are reported. They can make the other anchors
  look wrong too.

**The copy**
- `soorma:` anchors stay in it. They are the base's own text until the split.
- A section's text comes first, then each `tighten`, then each `add`. Within each, upper layers come first.
- A list of files is hashed as the checksum command prints it: one line for each file, with its SHA-256,
  two spaces and its path, sorted by path.
- An input's hash is over the files that the build reads from it. For a layer, those are `layer.json` and
  its deltas. For the base, they are `plugin.json`, `base.json` and every file in its `folders`.
- `copy.json` is UTF-8, like the rules, so a value in any script can be read there.
- The finished text is refused for anything that `scan` finds wrong in it. The message gives the file and line of
  the copy.

**The command**
- `build()` gives every file of the copy, `copy.json` included, and writes nothing. The command writes what it
  gives, and the next round's rebuild check compares it.
- When it has built a copy, it prints the number of files and the copy's hash. `copy.json` isn't counted.
- It writes the copy into a temporary folder beside `--out`, then moves it into place in one step. A process
  killed while writing can leave that folder behind, named like `.copy-` and some letters. `--out` is never left
  half written.
- `--base` or `--out` given twice is a wrong call, and so is a shortened option.
- A value written with half of a surrogate pair (a JSON escape such as `\ud800`) ends the build with Python's own
  error, not a listed problem. The exit code is still 1, and nothing is left. Only crafting reaches it (RV20-Q3 A).

**The fixtures**, in `fixtures/assembly/`:

| Folder | Holds |
|---|---|
| `base/` | The small base, `small-methods 1.0.0` |
| `layers/` | Three layers that build together: organization, architecture and team |
| `expected/` | The copies expected from the organization alone, and from all three. Groups 3 to 5 use them |
| `faulty/` | Files with one fault each. A test puts one into a throwaway copy of the inputs above |
| `unusual/` | Files that look faulty and aren't, used the same way |

A few faults can't be tracked as files here, so the tests make them: a file that isn't UTF-8, a carriage
return, a link, a folder among the deltas, a missing file, and damaged JSON.

To make the hashes again, run this in `expected/one-layer/` or `expected/three-layers/`. It gives the hash
of each file in the copy. Piped into `shasum -a 256` once more, it gives the copy's own hash:

```bash
find . -type f ! -name copy.json | sed 's|^\./||' | LC_ALL=C sort | xargs shasum -a 256
```

An input's hash is made the same way, in the input's folder and without the `! -name copy.json`.
