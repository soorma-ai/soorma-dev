<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# Manual mode

In manual mode the session prepares a step, and a person takes it. It works for every capability, on any code host and
with any tracker. `common/content-validation.md`, *Using a Code Host*, says when it applies.

## How it works

1. **Write out the step**: what to do or look up, in which repository, and the exact text to post. Check that text
   first, and give it as a file or a block to copy. If the repository's host has an adapter, add the place on the
   host's pages from that adapter's **By hand**.
2. **Wait for the person's answer**: what they saw, or a link to what they made. Don't go on as if a step were done.
3. **Record it in `audit.md`**: the question, the answer in the person's words, and the mark **attested**. Never
   record it as verified, whatever the answer. An artifact that uses the answer says "attested" too.

**If nobody can answer**, record a known gap. A gate that needs the answer stays closed.

**The entries below** say what to ask for. **Meaning** is what the answer has to settle, **Source** is what the person
should look at, and **By hand** is what to write out. The **Status** is `manual` for all, and never becomes verified.

## Text on another host

This section is for a host without an adapter. It has no status, because nobody runs it.

**What closes an issue** differs between hosts, and a team can change it. So take the widest view: any form of close,
fix, resolve, implement or complete closes the issue whose reference follows it, in a description, a comment or a
commit message, also if negated.

The pattern for the search that `common/content-validation.md` describes:

```bash
P='(clos(e[sd]?|ing)|fix(e[sd]|ing)?|resolv(e[sd]?|ing)|implement(s|ed|ing)?|complet(e[sd]?|ing))[^[:alnum:]#/]{0,3}([[:alnum:]_./-]*#[0-9]+|https?://[^[:space:]]+/[0-9]+)'
```

**A permalink** shows a file as it was at one commit. Ask the person for the host's form of it. Without one, give the
repository, the full commit, the path and the section in words.

## Reads

### A change request's state and merge commit

- **Meaning**: Whether it is open, merged, or closed without a merge, and the commit that the merge put on the base branch
- **Source**: The change request's own page, not a message about it
- **By hand**: Ask for the state, and for the full merge commit if it is merged
- **Status**: `manual`

### The change request that brought in a commit

- **Meaning**: The merged change request whose merge commit is this commit, and no other that mentions it
- **Source**: The commit's page, or the host's search for the commit
- **By hand**: Give the full commit, and ask for the number and title of its change request
- **Status**: `manual`

### A change request's review comments

- **Meaning**: The conversation, the text of each review, and the comments on lines of code
- **Source**: The change request's page, with every resolved or hidden thread opened
- **By hand**: Ask for the comments as text, or for the constraints and rejected alternatives they hold
- **Status**: `manual`

### The issues a change request will close

- **Meaning**: Every issue that closes when it merges, by a keyword or by a link
- **Source**: The place where the host lists the linked issues, not the description
- **By hand**: Ask for the list, and for an explicit "none" if it is empty
- **Status**: `manual`

### A change request's checks

- **Meaning**: The result of every check on its newest commit, not only of the required ones
- **Source**: The change request's list of checks, once all have finished
- **By hand**: Give the newest commit, and ask for each check's name and result
- **Status**: `manual`

### A push's CI run

- **Meaning**: The result of every CI run on the pushed commit
- **Source**: The CI system's page for that commit, once all runs have finished
- **By hand**: Give the pushed commit, and ask for each run's result, and for the log of a failed one
- **Status**: `manual`

### Open issues

- **Meaning**: Whether an open issue already covers the question
- **Source**: The tracker's list of open issues
- **By hand**: Give the label or the words to look for, and ask for the numbers and titles found, or "none"
- **Status**: `manual`

### An issue's state

- **Meaning**: Whether it is open or closed. That doesn't say whether its question was answered
- **Source**: The issue's own page
- **By hand**: Ask for the state, and for the reason if it is closed
- **Status**: `manual`

### An issue's comments

- **Meaning**: What was answered, by whom, and where it points
- **Source**: The issue's own page
- **By hand**: Ask for the comments since the last look, with their authors and links
- **Status**: `manual`

## Writes

### Open a change request

- **Meaning**: A request to merge the pushed branch into the base branch
- **Source**: The new change request's page
- **By hand**: Give the branch, the base branch, the title and the description, and ask for the link
- **Status**: `manual`

### Edit a change request's description

- **Meaning**: The new text in place of the whole old one
- **Source**: The change request's page after the edit
- **By hand**: Give the change request and the whole new description, and ask for a confirmation
- **Status**: `manual`

### Comment on a change request

- **Meaning**: A new comment in its conversation
- **Source**: The new comment on the change request's page
- **By hand**: Give the change request and the text, and ask for the link
- **Status**: `manual`

### File an issue

- **Meaning**: A new issue in the repository's tracker, with the label if the rule asks for one
- **Source**: The new issue's page
- **By hand**: Give the tracker, the title, the text and the label, or say that it gets none, and ask for the link
- **Status**: `manual`

### Comment on an issue

- **Meaning**: A new comment on the issue, which leaves its state as it is
- **Source**: The new comment on the issue's page
- **By hand**: Give the issue and the text, and ask for the link
- **Status**: `manual`

### Rerun a CI run or check

- **Meaning**: The same commit again, after the failure and its cause are recorded
- **Source**: The CI system's page for the new attempt
- **By hand**: Name the run or check and the recorded cause, and ask for the new result
- **Status**: `manual`
