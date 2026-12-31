<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# The adapter for GitHub

The rules say what they need from a code host as a *capability*, never as a command. This file says what each
capability means on GitHub, and how to use it there. `common/content-validation.md`, *Using a Code Host*, says when
this adapter applies.

## How to read it

- **A repository is on GitHub** if its remote, or its address, names the host `github.com`. For a company's own
  GitHub server, use [manual.md](manual.md).
- **A change request** is a pull request here. The rules mostly call it a PR.
- **Meaning** is what GitHub does that you could get wrong.
- **Source** is what an answer has to come from to count as verified. For a write, it is what to read back afterwards.
- **CLI** is an example with GitHub's command line tool, `gh`. `gh auth status` says whether it is signed in. Any
  other tool that reads the named source, or makes the same write, will do, such as one of a GitHub MCP server.
- **By hand** is where a person finds it on GitHub's pages. [manual.md](manual.md) says how to ask for it.
- **Status** is `unverified`, or `verified` with how and when. With `unverified`, use manual mode, even if `gh` works.
- **In the commands**, `{repo}` is `{owner}/{name}`, `{n}` a number, `{sha}` a full commit, and `{file}` the text that
  was checked before posting.

## Text on GitHub

This section has no status, because nobody runs it.

**What closes an issue**: a pull request that merges into the default branch, if its description has a closing keyword
before a reference to the issue, and a commit that reaches the default branch, if its message has one.

- **The keywords** are `close`, `closes`, `closed`, `fix`, `fixes`, `fixed`, `resolve`, `resolves` and `resolved`, in
  any case.
- **The references** are `#N`, `{owner}/{name}#N` and the issue's address.
- **Negation does not stop it**: "doesn't close #37" closes #37. Nor does a line break between the two.

The pattern for the search that `common/content-validation.md` describes:

```bash
P='(close[sd]?|fix(e[sd])?|resolve[sd]?)[^[:alnum:]#/]{0,3}(([[:alnum:]_.-]+/[[:alnum:]_.-]+)?#[0-9]+|https?://github\.com/[^[:space:]]+/issues/[0-9]+)'
```

**A permalink**, which shows a file as it was at one commit:
`https://github.com/{owner}/{name}/blob/{sha}/{path}#{anchor}`. An address with a branch in place of `{sha}` changes
its content with the branch.

## Reads

### A change request's state and merge commit

- **Meaning**: The state is `OPEN`, `MERGED` or `CLOSED`, and `CLOSED` means closed without a merge. The merge commit
  is the commit that the merge put on the base branch, also after a squash. A pull request that isn't merged has none.
  The contract calls this second half "a change request's merge commit".
- **Source**: The pull request's `state` and `mergeCommit`, never a text that says it was merged
- **CLI**: `gh pr view {n} --repo {repo} --json state,mergeCommit`
- **By hand**: The label under the pull request's title, and the line "merged commit … into …" near the end of its
  *Conversation* tab
- **Status**: `verified` on 2026-12-30, by a session whose answer equaled the known one (the run "reads on GitHub")

### The change request that brought in a commit

- **Meaning**: The merged pull request whose merge commit is this commit. The search also finds others that only
  mention or contain it, so compare the merge commits.
- **Source**: A merged pull request whose `mergeCommit` is the commit
- **CLI**: `gh pr list --repo {repo} --state merged --search {sha} --json number,title,mergeCommit`
- **By hand**: The commit's page, which names the pull request beside the branch, below the commit's message
- **Status**: `verified` on 2026-12-30, by a session whose answer equaled the known one (the run "reads on GitHub")

### A change request's review comments

- **Meaning**: GitHub keeps three kinds: the conversation, the text of each review, and comments on single lines of
  code. Read all three. As far as is known, the first command below leaves out the third kind, which the second one
  reads. That is unverified too. For a pull request without comments, the first command prints nothing.
- **Source**: The pull request's comments, its reviews, and its comments on lines
- **CLI**: `gh pr view {n} --repo {repo} --comments`, and `gh api --paginate repos/{repo}/pulls/{n}/comments`
- **By hand**: The pull request's *Conversation* tab, with every resolved or hidden thread opened
- **Status**: `unverified`

### The issues a change request will close

- **Meaning**: The issues that close when the pull request merges, by a keyword in its description or because someone
  linked them. It may not reflect the messages of its commits, so check those by the search above.
- **Source**: The pull request's `closingIssuesReferences`, never a reading of its description
- **CLI**: `gh pr view {n} --repo {repo} --json closingIssuesReferences`
- **By hand**: The *Development* section at the side of the pull request's page
- **Status**: `unverified`

### A change request's checks

- **Meaning**: Every check on the pull request's newest commit, not only those that the branch requires. Just after a
  push there may be none yet, and that isn't a pass. A wait for them can print the list more than once, and only the
  last one counts.
- **Source**: The result of each check on the newest commit
- **CLI**: `gh pr checks {n} --repo {repo} --watch`, which waits until all have finished
- **By hand**: The list of checks at the end of the pull request's *Conversation* tab, with all of them shown
- **Status**: `verified` on 2026-12-30, by a session whose answer equaled the known one (the run "reads on GitHub")

### A push's CI run

- **Meaning**: The runs of GitHub Actions on the pushed commit. One workflow can have more than one, such as one for the
  push and one for a pull request. Just after the push there may be none yet. Another CI system reports only a check on
  the commit, and has no run here.
- **Source**: The `conclusion` of every run whose `headSha` is the pushed commit
- **CLI**: `gh run list --repo {repo} --commit {sha} --json databaseId,headSha,status,conclusion`, then for each run
  `gh run watch {id} --repo {repo} --exit-status`, which waits until it has finished
- **By hand**: The repository's *Actions* tab, in the runs of that commit
- **Status**: `verified` on 2026-12-30, by a session whose answer equaled the known one (the run "reads on GitHub")

### Open issues

- **Meaning**: The open issues with a label, or with words in their title or text. A list ends at its limit without
  saying so, and the search can miss other words for the same thing. In round 4, only the form with a label was
  verified, and the form with words is unverified.
- **Source**: The repository's list of open issues, read to its end
- **CLI**: `gh issue list --repo {repo} --state open --label {label} --limit 500`, or with `--search "{words}"` in place
  of the label
- **By hand**: The repository's *Issues* tab, filtered by the label or the words
- **Status**: `verified` on 2026-12-30, by a session whose answer equaled the known one (the run "reads on GitHub")

### An issue's state

- **Meaning**: `OPEN` or `CLOSED`. A closed one has a reason, such as `COMPLETED` or `NOT_PLANNED`. Neither says that
  the question in it was answered, because a keyword can close an issue by accident.
- **Source**: The issue's `state` and `stateReason`
- **CLI**: `gh issue view {n} --repo {repo} --json state,stateReason,closedAt`
- **By hand**: The label under the issue's title
- **Status**: `verified` on 2026-12-30, by a session whose answer equaled the known one (the run "reads on GitHub")

### An issue's comments

- **Meaning**: All comments, in the order in which they were written. Anyone who can see a public issue can comment on
  it, so look at who wrote one before relying on it.
- **Source**: The issue's `comments`, with their authors
- **CLI**: `gh issue view {n} --repo {repo} --json comments`
- **By hand**: The issue's page
- **Status**: `verified` on 2026-12-30, by a session whose answer equaled the known one (the run "reads on GitHub")

## Writes

### Open a change request

- **Meaning**: A pull request from the pushed branch into the base branch. Its description can close issues when it
  merges, and so can the messages of its commits.
- **Source**: The new pull request's base, branch and description
- **CLI**: `gh pr create --repo {repo} --base {base} --head {branch} --title "{title}" --body-file {file}`
- **By hand**: The repository's *Pull requests* tab, *New pull request*
- **Status**: `unverified`

### Edit a change request's description

- **Meaning**: The new text replaces the whole description. The issues it will close follow the new text.
- **Source**: The pull request's description, and then the issues it will close
- **CLI**: `gh pr edit {n} --repo {repo} --body-file {file}`
- **By hand**: The menu of the pull request's first comment, *Edit*
- **Status**: `unverified`

### Comment on a change request

- **Meaning**: A comment in the conversation, and not a review
- **Source**: The new comment's text, at the address that the write gives
- **CLI**: `gh pr comment {n} --repo {repo} --body-file {file}`
- **By hand**: The field at the end of the pull request's *Conversation* tab
- **Status**: `unverified`

### File an issue

- **Meaning**: A new issue, with a label or without. The label has to exist in the repository, and setting one takes
  more rights than opening an issue. Without a label, leave out `--label`.
- **Source**: The new issue's title, text and labels
- **CLI**: `gh issue create --repo {repo} --title "{title}" --body-file {file} --label {label}`
- **By hand**: The repository's *Issues* tab, *New issue*, with the label chosen at the side
- **Status**: `unverified`

### Comment on an issue

- **Meaning**: A comment at the end of the issue. It doesn't change the issue's state.
- **Source**: The new comment's text, at the address that the write gives
- **CLI**: `gh issue comment {n} --repo {repo} --body-file {file}`
- **By hand**: The field at the end of the issue's page
- **Status**: `unverified`

### Rerun a CI run or check

- **Meaning**: The same commit again, as a new attempt of the same run, once that has finished. The run then shows the
  newest attempt first, so record the failed one beforehand. A check of another CI system is rerun there.
- **Source**: The run's `attempt`, which has gone up by one, and the `conclusion` of that attempt
- **CLI**: `gh run rerun {id} --repo {repo} --failed`, then `gh run view {id} --repo {repo} --json attempt,conclusion`
- **By hand**: The run's page, *Re-run jobs*
- **Status**: `unverified`
