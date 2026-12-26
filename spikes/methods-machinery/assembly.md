<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# Slice 2, first round: assembly

Assembly turns a base and an ordered list of layers into one copy. This round builds that and nothing
around it, on a small base written by hand. It is judged by criteria 1 to 7 of *Assembly* in
[the plan](plan.md), section 5. Criterion 8 needs the real rules, and belongs to the slice's third round.

**Status**: no code yet. Section 2 waits for the human's answers.

**Why this file is here**: the plan says what stage 2 shows, and stays readable if each slice keeps its
own details beside it, as [probes.md](probes.md) does. Once section 2 is answered, this is also the one
place that describes the file formats.

## 1. The groups

The code is one script, `plugins/methods-spike/machinery/assemble.py`. The tests are in
`tests/test_assembly.py`, and the fixtures in `fixtures/assembly/`.

| Group | Builds | Tests show | Criteria |
|---|---|---|---|
| **1. Fixtures** | The small base; three layers (organisation, architecture, team); the copies expected from one layer and from all three, written by hand | Nothing yet. No stop after this group | — |
| **2. Read and refuse** | Reading the base, its anchors, the layers and their deltas | A delta on a lock, on an unknown ID, or on text with no anchor is refused, and the message names it. So is one written for another base version, naming both versions. So are damaged anchors and headers | 3 (all but its last sentence), 5 |
| **3. Text** | Adding, tightening and replacing, through several layers | The rule files equal the ones written by hand. A replacement is listed. A lower layer can't undo what an upper one added | 1 (the text), 6 |
| **4. Values** | Configured values, their locks, and tokens in the text | A locked value can't be set below, with the team that relaxes the stop as a case, both locked and not locked. An undeclared token is refused | 4 |
| **5. The copy** | The copy's record and hash, writing the folder, and the command with its exit code | The whole copy equals the one written by hand. Two builds under different conditions are identical. A failed build leaves nothing | 1, 2, 3 (its last sentence), 7 |

There is a stop after each of groups 2 to 5 (RV10-Q6 A).

**How the expected copies stay independent**: they are typed from the base and the layers, before the
code exists. Their hashes come from the system's own checksum command, not from `assemble.py`.

**Seams kept**: the layers are a list of any length, and every input is keyed by name and version. The
rebuild check of the next round calls the same function that the command does.

## 2. Where the plan is silent or contradicts itself

The recommendations are the working session's. AS1 to AS4 change what a layer may do or how it is
written. AS5 to AS10 are formats, which are cheap to change now and costly once layers exist.

| # | Question | Options | Recommendation |
|---|---|---|---|
| AS1 | **May a lower layer replace a section that an upper layer changed?** D2c says each layer only adds or tightens what is above it. L3's note says a section can be replaced unless a higher layer locks it. So a team could replace a section, and the organisation's tightening would go with it | **A**: no. The build fails and names both deltas. **B**: yes, unless the upper layer also locked the section. **C**: yes, and the loss is listed | **A**. An organisation shouldn't have to remember a lock to keep its own rule. The team can still replace sections that nobody above has touched |
| AS2 | **How does a layer lock a section of text?** L3's note allows it. The plan has locks only in the base, and for values | **A**: a list of section IDs in the layer's own file. **B**: a field in a delta's header. **C**: layers lock values only | **A**. It also works for a section the layer doesn't change, which B doesn't |
| AS3 | **Where is the target base version stated?** The plan says in each delta. D6d and R3 say once, for the whole layer | **A**: in each delta, and in the layer's file for its values and locks. **B**: once, in the layer's file | **A**. After a base upgrade, the build then names every delta that nobody has looked at yet. With B, changing one line would pass them all |
| AS4 | **Is a configured value a delta file?** The plan's terms list "configures" as a kind of delta. Its section 3 keeps values apart from text | **A**: no. Values are in the layer's own file, `layer.json`. **B**: yes, one Markdown file for each value | **A**. A value is one short word or path. A reviewer sees them all in one place |
| AS5 | **What does an anchor look like, and does it stay in the copy?** | **A**: comments on lines of their own, removed from the copy (shown below). **B**: the same, kept in the copy. **C**: headings, with no comments | **A**. It matches stage 1's anchors. The session gains nothing from them, and headings change too easily |
| AS6 | **What is in a delta's header, and where does its text go?** | **A**: `target`, `operation` and `base`. Its name is its file name. `tighten` goes at the end of the section, `add` right after it, and `replace` in its place. Each one is marked in the copy with its layer and name. **B**: the same, with marks only in the copy's record | **A**. The plan says a delta is marked, and a reader of the copy sees whose rule it is |
| AS7 | **How is a configured value declared and used?** D8g also lets an organisation change a path but not a team, which a lock alone doesn't say | **A**: in the base's `base.json`: a default, whether it is locked, the allowed values if there are few, and which kinds of layer may set it. The text uses `{{name}}`, which no rule file contains today. **B**: the same facts in a Markdown table | **A**. It needs no parser of our own, and a mistake in it can't be read as something else |
| AS8 | **What does the copy record, and how is its hash made?** The plan's example record gives the organisation's commit. The copy can't hold that: it is part of that commit | **A**: `copy.json`, holding the copy's format version; each input's kind, name, version and content hash; the contract's version; every value and who set it; the replacements; each file's SHA-256; and one hash over that list of files. Commits are added at session start, from git. **B**: the same, as Markdown | **A**. Scripts read it. People read the record that the session prints |
| AS9 | **Where do the versions come from?** The real `plugin.json` has none yet, and the contract isn't written | **A**: from the inputs' own files: the plugin's `plugin.json`, the layer's `layer.json`, and a header in the contract. The small base has its own. **B**: given on the command line | **A**. A rebuild then needs nothing but the inputs. A later round checks that a layer's version matches its tag |
| AS10 | **May a layer bring a whole new rule file?** R1 says a delta points at an anchor, which a new file doesn't | **A**: not in this round. A later operation can add it. **B**: now | **A**. Nothing in stage 2 needs it, and somebody has to decide when a session would load such a file |

### The forms, if every recommendation is accepted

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
  "kind": "organisation",
  "name": "example-org",
  "version": "1.0.0",
  "base": "small-methods 1.0.0",
  "values": {"docs-folder": {"value": "build-notes", "lock": true}},
  "locks": ["approval-gate"]
}
```

One value in the base's `base.json`:

```json
{"docs-folder": {"default": "aidlc-docs", "lock": false, "set-by": ["organisation"]}}
```

### AS11: smaller readings, to confirm together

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
