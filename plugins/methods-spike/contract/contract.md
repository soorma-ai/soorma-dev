---
# SPDX-License-Identifier: FSL-1.1-ALv2
version: 0.1
---

# The hand-off contract

This file defines everything that one method writes for another to read, and how each of those artifacts is approved,
changed and read again. It is the only place that states their form. Whoever writes PRDs and slice briefs by hand
needs this file and its two templates, and nothing else.

## How to read it

- **Each field is given in one form**: its name, the values it may have, whether it is required, who writes it and who
  reads it. Fields are listed in the order in which they stand in the artifact.
- **Names with a colon**, such as `Scope: In`, are a part of the section or table named before the colon.
- **Braces mark a blank**, as in `{initiative}`.
- **A line of a header** is `**{Field}**: {value}`. The value can be in bold or in code, which isn't part of it. A note
  can follow the value after " — " or ", ", and isn't part of it either. The line can end in `<br/>`.
- **A required field that is missing stops the reader.** The reader says which one, and asks. It doesn't guess.
- **An optional field that is missing is inferred**, as its row says. The reader says what it infers, and a person
  confirms that before anything relies on it.
- **An organization can set** the paths, the tag's pattern, the label and title of a gap's issue, the kinds of PRD,
  the global IDs and the name for engineering. Here they stand as this copy has them.
- **Changes only add**, within a major version of the methods. Removing or renaming a field, or changing its meaning,
  takes a new major version. A copy records the version of its contract, and the artifacts don't.
- **A part that no check of the spike uses says so** in its first line.

The *specification repository* is the one that holds the PRDs and the briefs. Its *tracker* is where its issues are.

## The PRD

A PRD states the target for one initiative, and selects no technology. It is in the specification repository, at
`{{prd-path}}`. The initiative's folder is that path up to and including `{initiative}`, which is
always the whole name of a folder.

Its header has these fields. It can hold other fields too, such as a date or an owner, and no method reads those. The
template is [templates/prd-header.md](templates/prd-header.md).

| Field | Values | Required | Writer | Reader |
|---|---|---|---|---|
| `Version` | The version that the PRD's tag names, such as `1.1` | Required | The specification method | The build method, reviews |
| `Status` | `Draft` or `Approved`. A note after `Approved` can name the review that first approved the PRD, such as "via PR #4". Any other value counts as not approved | Required | The specification method, once a person approves | The build method, reviews |
| `Kind` | One of: {{prd-kinds}}. Any other kind is recorded, and counts as ordinary requirements input | Optional: inferred from the PRD's content | The specification method | The build method |
| `Upstream PRDs` | The PRDs that this one was approved against: one or more `{initiative} at {tag}`, separated by "; ". Each can have its key after it, in parentheses. A line named `Upstream PRD` is read in the same way | Optional: inferred as none | The specification method | The build method |

**IDs.** Each PRD numbers its own requirements, sections, questions and risks. Anywhere else, such an ID has the PRD's
key before it: `{key} FR-001`. The key comes from the slice brief. Without a brief, it is the initiative's name. IDs
that are global across PRDs have no key: {{global-ids}}.

## The open questions list

A PRD's open questions are in every file named `open-questions.md` in the initiative's folder, at any depth.

| Field | Values | Required | Writer | Reader |
|---|---|---|---|---|
| `ID` | The question's own ID, such as `OQ-3` | Required | The specification method | The build method |
| `Question` | What has to be decided | Required | The specification method | The build method |
| `Status` | `Awaiting Answer`, `Answered` or `Deferred`. An approved PRD has no question that is `Awaiting Answer`. If it has one, the reader stops and asks | Required | The specification method | The build method |
| `Deferred to` | Who answers it: `{{engineering-name}}`, which means the build; a later layer of the specification; or another initiative | Required if the status is `Deferred` | The specification method | The build method |
| `Reason` | Why it isn't answered now | Required if the status is `Deferred` | The specification method | The build method |

## The slice brief

A slice brief is the entry point for one milestone. It decides which requirements are built first and by which
repository, and never what they say: if it conflicts with a PRD, the PRD wins. It is in the specification repository,
at `{{brief-folder}}/{slug}.md`. The template is [templates/slice-brief.md](templates/slice-brief.md).

`Draws on` is a table with one row for each PRD. `Repositories and sessions` is a table with one column for each
repository, and a session builds only what its repository's column says. A brief may hold more, such as who builds it,
when it was written or how to start a session. No method reads that.

| Field | Values | Required | Writer | Reader |
|---|---|---|---|---|
| `Kind` | A value that starts with `Slice brief` | Required | The specification method, or a person | The build method |
| `Status` | `Draft`, `Ready`, `In build` or `Done`. Only a person moves it. A `Done` brief has been delivered, and stops the reader | Optional: inferred as `Draft`, whose scope nobody has reviewed yet | A person | The build method |
| `Milestone` | The milestone's name | Required | The specification method, or a person | The build method |
| `Developer-visible outcome` | What a developer can do once the slice is built | Optional: inferred from the list of `Done when` | The specification method, or a person | The build method, people |
| `Developer-visible outcome: Done when` | A numbered list of checks that show the outcome | Required | The specification method, or a person | The build method, people |
| `Draws on` | The table of the PRDs that the slice uses | Required | The specification method, or a person | The build method |
| `Draws on: Key` | A short name for the PRD, used before its IDs | Optional: inferred as the initiative's name | The specification method, or a person | The build method |
| `Draws on: PRD` | The PRD's initiative | Required | The specification method, or a person | The build method |
| `Draws on: Tag` | The tag of the approved version to build. Without it the reader stops, and never takes another version | Required | The specification method, or a person | The build method |
| `Draws on: Kind` | The PRD's `Kind` at that tag | Optional: inferred as the one that the PRD gives | The specification method, or a person | The build method |
| `Scope` | What this slice takes from the PRDs, in the parts below | Required | The specification method, or a person | The build method |
| `Scope: In` | The requirements that land in this slice. One part for each PRD, with its key and version in the heading | Required | The specification method, or a person | The build method |
| `Scope: Out` | What is absent from this slice, not simplified. One part for each PRD, as above | Required | The specification method, or a person | The build method |
| `Scope: Decide at intake` | Delivery decisions that are left to a repository's build, each with that repository | Optional: inferred as none | The specification method, or a person | The build method |
| `Rules for this slice` | Rules that hold for every repository's build of this slice | Optional: inferred as none | The specification method, or a person | The build method |
| `Questions to watch at classification` | Questions that a build will probably meet, for it to classify | Optional: inferred as none | The specification method, or a person | The build method |
| `Repositories and sessions` | The table of what each repository does | Required | The specification method, or a person | The build method |
| `Repositories and sessions: Builds` | What the repository builds | Required | The specification method, or a person | The build method |
| `Repositories and sessions: Requirements` | The requirements that it implements, each with its PRD's key | Required | The specification method, or a person | The build method |
| `Repositories and sessions: Owns` | The contracts that other repositories use from it, or `—` if there are none | Required | The specification method, or a person | The build method |
| `Repositories and sessions: Consumes` | The contracts that it uses from other repositories, each with the version to use, or `—` if there are none | Required | The specification method, or a person | The build method |
| `Repositories and sessions: Proves` | The numbers of the `Done when` checks that it demonstrates | Required | The specification method, or a person | The build method, people |
| `Repositories and sessions: Initiative docs` | The folder for the build method's files in that repository | Optional: inferred from the feature, by the build method's own rule | The specification method, or a person | The build method |
| `Repositories and sessions: Order and the shared contract` | Which repository's session runs first, and which contract the others wait for | Optional: inferred as any order | The specification method, or a person | The build method |

## The build sequence

*No check of the spike uses this part.*

The build sequence lists the milestones in order. A specification repository may do without it. If there is one, it is
at `{{build-sequence}}`, with these fields for each milestone. They have to agree with the milestone's brief. If they
don't, the reader says so and asks which one holds.

| Field | Values | Required | Writer | Reader |
|---|---|---|---|---|
| `Milestone` | The milestone's name, as in its brief | Required | The specification method | The build method |
| `Slice brief` | A link to the milestone's brief | Required | The specification method | The build method |
| `PRDs` | Each PRD that the milestone draws on, at its tag | Required | The specification method | The build method |

## The gap entry

A *specification gap* is a question that needs one answer which no PRD gives. The build raises it and doesn't answer
it. Each gap has one entry, in a file that is committed in the code repository. Once raised, an entry's ID and
`Raised against` never change.

| Field | Values | Required | Writer | Reader |
|---|---|---|---|---|
| `ID` | `GAP-INT-{nnn}` if it is found before units exist, and `GAP-{unit}-{nnn}` after that. An ID is never used again | Required | The build method | The specification method, people |
| `Summary` | One line | Required | The build method | The specification method, people |
| `Raised` | The time, in UTC, as `YYYY-MM-DDThh:mm:ssZ` | Required | The build method | People |
| `Stage` | The stage that found it | Required | The build method | People |
| `Raised against` | The PRD whose requirement can't be built, as ``{key} — {repository}/{path} @ `{tag}` `` | Required | The build method | The specification method, reviews |
| `PRD section` | The sections and requirements concerned, each with the key, or `no section addresses this` | Required | The build method | The specification method |
| `Owner` | The PRD that owns the answer, or the subject of one that doesn't exist yet | Required | The build method | The specification method |
| `Unit` | The units that it blocks, or `(pre-unit)` until units exist | Required | The build method | People |
| `Issue` | The address of its issue, or `—` until there is one | Required | The build method | The specification method, reviews |
| `Resolved by` | The key, tag and section that answer it, or `—` until then | Required | The build method | People, reviews |
| `What the build needs` | The decision that is needed, and what is blocked without it | Required | The build method | The specification method |
| `What the PRD says` | A quotation, or that nothing addresses this | Required | The build method | The specification method |
| `Why this is specification, not technology` | Why one answer is needed, and the build isn't free to choose | Required | The build method | The specification method, reviews |
| `Options considered` | Each reading that would work, with what follows from it. The one that the build would choose is an option here, not the answer | Required | The build method | The specification method |
| `Blocked` | The stage, unit and requirements that can't be completed | Required | The build method | People |
| `Status` | `Open`: the owner's PRD exists, and hasn't answered yet. `Awaiting PRD: {subject}`: the answer belongs to a PRD that isn't approved yet. `Open — contract`: a contract-backed question that its owner hasn't answered yet. `Resolved — PRD amended`, `Resolved — answered elsewhere` or `Resolved — contract amended`: `Resolved by` says where. `Resolved — clarified, no PRD change`: a person decided it, and the build departs from the PRD. `Reclassified as technology`: the build decided it, and says why | Required | The build method | People, reviews |

## The gap issue

The build raises a gap with the PRD's owner by an issue in the specification repository's tracker. A person approves
it first. If an open issue already covers the gap, the entry is added to that one as a comment.

| Field | Values | Required | Writer | Reader |
|---|---|---|---|---|
| `Title` | `{{gap-title}}` | Required | The build method | The specification method, people |
| `Label` | `{{gap-label}}` | Required | The build method | The specification method, people |
| `Raised against` | The PRD's key, path and tag, as in the entry | Required | The build method | The specification method |
| `Entry` | The gap entry, word for word | Required | The build method | The specification method |
| `Link` | A link to the entry in the code repository, at the commit that raised it and never at a branch | Required | The build method | The specification method, reviews |

## The contract-backed question

*No check of the spike uses this part.*

A *contract-backed question* is one that a contract of another repository leaves open, for a build that uses that
contract at a tag. It goes to the contract's owner and not to a PRD. It has a gap entry with these five fields in
place of the entry's own, in the same order. All other fields are as in the gap entry.

| Field | Values | Required | Writer | Reader |
|---|---|---|---|---|
| `Raised against` | The contract, as ``{repository}/{path} @ `{tag}` `` | Required | The build method | The contract's owner |
| `Contract section` | In place of `PRD section`: the file and section that should answer it, or `no section addresses this` | Required | The build method | The contract's owner |
| `Owner` | The repository that owns the contract | Required | The build method | The contract's owner |
| `What the contract says` | In place of `What the PRD says`: a quotation, or that nothing addresses this | Required | The build method | The contract's owner |
| `Why this is contract-backed, not technology` | In place of `Why this is specification, not technology`: why the owner has to answer it | Required | The build method | The contract's owner |

Its issue is in the tracker of the contract's repository. It is like a gap issue, but has the title
`Contract question from {repository}: {summary} ({GAP ids})` and no label. It names the contract's path, tag, file and
section. The owner answers in a new version of the contract, at a new tag. The build then moves to that tag, and
confirms that the answer covers what it needs.

## The lifecycle

### Approval

A person approves a PRD, and its `Status` becomes `Approved`. Only an approved PRD is an input for a build. A missing
or other `Status` stops the reader, wherever the file is. A slice brief isn't approved in this sense: its `Status`
speaks of its scope only.

### Tag

Each approved version of a PRD has the tag `{{prd-tag}}`, on the commit that brought it into the default branch. The
PRD's `Version` at that tag is the version in the tag's name. A build reads the PRD at the tag, and never at a
branch's head.

- **With a slice brief**, the brief gives each PRD's tag. A tag that is missing in the brief, or isn't the
  pattern above with the PRD's initiative in it, or doesn't exist, or disagrees with the PRD's `Version`, stops the
  reader.
- **With a single PRD and no brief**, the tag follows from the PRD's `Version`. If that tag doesn't exist, the reader
  takes the merge commit of the review that `Status` names. It asks the code host for it: this is the capability "a
  change request's merge commit". If that gives no commit either, the reader stops.

A slice brief has no tag. A build reads it from the default branch, records that commit, and goes on reading it there.

### Amendment

*No check of the spike uses this part.*

An approved PRD changes only by an amendment: a dated section that says what changed and why, a new `Version`, a
review of its own, and a new tag. `Status` keeps naming the first review. Old tags are never moved or deleted.

### Re-cite

*No check of the spike uses this part.*

The change that amends a PRD also updates each slice brief that draws on it and isn't `Done`, so that `Draws on` gives
the new tag. If a PRD has a newer tag than its brief gives, the build reports that and asks. It never takes the newer
one on its own.

### Re-intake

*No check of the spike uses this part.*

When a brief that a build uses has changed, or a gap has been answered, the build reads the brief again at a new
commit, and each PRD whose tag changed. A closed issue isn't an answer: the build reads the section that is said to
answer the gap, at a tag that the brief gives, and confirms that it covers what is needed. Only then is the gap
resolved. Gaps keep their IDs and what they were raised against.

## The provenance record

At every session start, the methods plugin writes one record of what the session runs on. The first line is
`Methods provenance, contract` and the version of this contract in the plugin that wrote it. That version decides
the form. Each line after it is a field's name, a colon, a space and its value, in the order below.

| Field | Values | Required | Writer | Reader |
|---|---|---|---|---|
| `start` | The kind of start: `startup`, `resume`, `clear`, `compact` or `fork` | Required | The methods plugin | People, reviews and tools |
| `plugin` | The plugin's name and its installed version. One line for each plugin | Required | The methods plugin | People, reviews and tools |
| `copy` | The copy's repository and folder, then its tag, commit and hash, or `not fetched` in place of the last two. The hash is the one its `copy.json` gives, or `hash not given` if the copy's record can't be read | Required | The methods plugin | People, reviews and tools |
| `contract` | The version of the contract in the copy | Optional: left out if the copy's record can't be read | The methods plugin | People, reviews and tools |
| `input` | The kind, name and version of one input that the copy records, then its commit or `not fetched`. One line for each input, from the base down | Optional: left out if the copy's record can't be read | The methods plugin | People, reviews and tools |
| `rebuild` | `matched`; `mismatched` and what differs; `not checked` and why; or `stopped` and why, such as what is missing, or the two formats if the plugin can't read the copy's | Required | The methods plugin | People, reviews and tools |

An example, with short stand-ins for commits and hashes:

```text
Methods provenance, contract 0.1
start: resume
plugin: methods-spike 0.1.0
copy: example-methods methods/copy, tag v1.0.0, commit <commit>, hash <sha256>
contract: 0.1
input: base methods-spike 0.1.0, commit <commit>
input: organization example-org 1.0.0, commit <commit>
rebuild: matched
```

- **A reader that meets an `input` of a kind it doesn't know** still reads the rest of the record.
- **The record names no agent or tool that reads it**, and holds no path or address from the machine.
