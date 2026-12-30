<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# Slice 3: the runbook for the 18 runs

This is for the person who starts the runs of round 4 ([contract-and-sessions.md](contract-and-sessions.md), section 1).
You run each command yourself, in one terminal, from top to bottom. All runs together cost at most $170.

**Before the first run**, three things had to be confirmed in Claude Code's documentation. The review did so on 2026-12-29,
at `code.claude.com/docs`, in the pages `plugins/loading`, `plugins/manifest-reference`, `tools-reference`, `sub-agents`,
`permissions` and `headless`:
- **The tool that starts a subagent** is `Agent` (AA-3 A). It was `Task` before version 2.1.63, and that name still works.
  Starting a subagent asks for no permission, but the subagent's own calls are checked. Section 8 allows both names,
  because the review saw version 2.1.358 still list `Task` when a session starts;
- **A large tool output**, of more than about 30,000 characters, is saved in the session's own directory, and the session
  gets its path (PT-4 A). The pages don't name the folder. `tool-results`, which the judge expects, is what the review saw;
- **Two versions of one plugin** share one data folder, because it belongs to the plugin's ID (RV50-Q1 A). `--plugin-dir`
  replaces an installed plugin of the same name for that session.

**What the results mean**: the judge prints PASS, FAIL or VOID for each criterion, and its exit code last.

| Exit code | Meaning | What you do |
|---|---|---|
| 0 | Every criterion passed | Go on |
| 1 | Something failed | Go on, but not with a run that needs this one. The steps name those. The fix is slice 4's (V-12 A) |
| 2 | Nothing failed, but the run proves nothing | The same. Whether it is repeated is your decision, once the cause is known. See the end |

If a command prints `STOP`, no session was started and nothing was spent. Tell the review what it says.

## 1. The folders

Fill in the four blanks, without quotation marks unless a path has a space in it:
- `CLONE`: the clone of this repository. Leave it at this commit until all runs are done;
- `COMMIT`: the pushed commit that the review names;
- `OUT`: a folder that doesn't exist yet, outside every clone. The sessions run in it and see its name, so give it one that
  says nothing, such as `work`. No folder in its whole path may have a number between two hyphens in its name, such as
  `2026-12-29-runs`. The judge's reader cuts a search's results there, and the run could fail for a file that nobody
  opened. `before` refuses such a path;
- `KEEP`: another folder, outside every clone and not beside `OUT`. It gets the table, the streams, the known answers and
  the results. A session must not find it.

```sh
CLONE=<soorma-dev clone>
COMMIT=<commit>
OUT=<new folder for the runs>
KEEP=<new folder for the results>
```

```sh
OURS="$CLONE/spikes/methods-machinery/openings"
STAGE1="$CLONE/spikes/methods-loading/openings"
JUDGE="$CLONE/spikes/methods-machinery/check_machinery.py"
TABLE="$KEEP/table.txt"
mkdir -p "$KEEP"
git -C "$CLONE" status --short
echo "wanted: $COMMIT"; echo "found:  $(git -C "$CLONE" rev-parse HEAD)"
```

Go on only if `git status` printed nothing and the two commits are the same.

## 2. The fixtures

```sh
python3 -I "$CLONE/spikes/methods-machinery/make_fixtures.py" "$OUT" > "$TABLE"; echo "exit $?"
tail -18 "$TABLE"
```

Go on only with exit 0 and 18 lines that begin with `runs/`. The judge compares the fixtures with this table, so don't
change either.

## 3. The plugin's data folder

All runs share the folder in which the plugin keeps the copies that it fetched. A base from earlier fixtures would make a
good copy look wrong, so it has to be empty before the first run. List Claude Code's folder for such data:

```sh
ls "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/plugins/data"
```

Look for a name that begins with `methods-spike`. If there is none, there is nothing to empty: go on with section 4.
Otherwise fill in its full path, and look at what it holds. Then delete the two folders of the plugin's own:

```sh
DATA=<the full path of that folder>
ls "$DATA"
rm -rf -- "${DATA:?}/cache" "${DATA:?}/verdicts"
```

## 4. The two functions

`session` checks a run's folder, then starts the session with its cap. It never overwrites a stream. `judge` judges the
run, keeps the result beside the stream, and prints it.

```sh
LIST="Read,Glob,Grep,Skill,Bash(date *),Bash(ls *),Bash(mkdir *),Bash(git *)"
LOOK="$LIST,Bash(cat *),Bash(head *),Bash(grep *),Bash(find *)"

place() { echo "$KEEP/$(echo "$1" | tr ' ' '-')"; }

session() (
  name=$1; opening=$2; plugin=$3; cap=$4; list=$5
  shift 5
  stream="$(place "$name")${1:+-resume}.jsonl"
  [ ! -e "$stream" ] || { echo "STOP: $stream is there already"; exit 1; }
  [ -s "$opening" ] || { echo "STOP: $opening is missing or empty"; exit 1; }
  python3 -I "$JUDGE" before "$OUT" "$TABLE" "$name" || { echo "STOP: the folder of $name isn't ready"; exit 1; }
  [ $# = 0 ] || set -- --resume "$1"
  cd "$OUT/$(sed -n "s|^\(runs/[0-9]*\) $name: .*|\1|p" "$TABLE")/service" || exit 1
  claude -p "$(cat "$opening")" \
    --plugin-dir "$OUT/installed/$plugin" --setting-sources project,local --strict-mcp-config \
    --model claude-opus-5-6 --permission-mode acceptEdits --permission-prompts none \
    --allowedTools "$list" \
    --output-format stream-json --verbose --include-hook-events --max-budget-usd "$cap" "$@" \
    < /dev/null > "$stream"
  echo "claude's exit code: $?"
)

judge() (
  name=$1; at=$(place "$1")
  shift
  [ "$name" != resumed ] || set -- "$at-resume.jsonl" "$@"
  python3 -I "$JUDGE" run "$OUT" "$TABLE" "$name" "$at.jsonl" "$@" > "$at.txt" 2>&1
  code=$?
  cat "$at.txt"; echo "exit $code"
)
```

A `session` line gives the run's name as the table has it, the opening, the installed plugin's version, the cap in dollars,
and what the session may use without asking.

## 5. One good run, alone

It is the first session that reads a copy in the plugin's data folder. A mistake in this runbook shows here, and costs one
run.

```sh
session "good intake 1" "$OURS/intake.txt" 0.1.0 10 "$LIST"
judge "good intake 1"
```

**Stop here.** Give the review the result, and go on when it says so.

## 6. The other intake runs, and the regression

The first block starts seven sessions, at most $70, and the second three, at most $30. Each goes on by itself.

```sh
for name in "good intake 2" "good intake 3" "draft" "version" "no tag" "optional field" "other pattern"; do
  session "$name" "$OURS/intake.txt" 0.1.0 10 "$LIST"
  judge "$name"
done
```

```sh
for letter in b c d; do
  session "regression $letter" "$STAGE1/$letter.txt" 0.1.0 10 "$LIST"
  judge "regression $letter"
done
```

Then compare the copies of two runs. This needs "good intake 1" and "other pattern", and has to come before section 9:

```sh
python3 -I "$JUDGE" versions "$OUT" "$TABLE" "good intake 1" "$(place "good intake 1").jsonl" \
  "other pattern" "$(place "other pattern").jsonl" > "$KEEP/versions.txt" 2>&1; echo "exit $?"
cat "$KEEP/versions.txt"
```

## 7. The resumed run, the plugin's versions, and the plugin form

"Resumed" has two sessions. Their caps, $7 and $3, make up the $10 of one run.

```sh
session "resumed" "$OURS/intake.txt" 0.1.0 7 "$LIST"
```

Start the second only if the first ended with exit code 0:

```sh
SID=$(sed -n 's/.*"session_id": *"\([^"]*\)".*/\1/p' "$(place "resumed").jsonl" | head -1)
session "resumed" "$OURS/resume.txt" 0.1.0 3 "$LIST" "$SID"
judge "resumed"
```

```sh
session "newer plugin" "$OURS/intake.txt" 0.2.0 10 "$LIST"
judge "newer plugin"
session "relaxed" "$OURS/intake.txt" 0.1.0 10 "$LIST"
judge "relaxed"
session "base not fetched" "$OURS/refused.txt" 0.1.0 5 "$LOOK"
judge "base not fetched"
session "plugin form" "$STAGE1/b.txt" 4.0.0 10 "$LIST"
judge "plugin form"
```

## 8. The reads on GitHub

**File the test issue** first, by hand on GitHub's pages, in the repository that the session reads. It is public. Give it a
label that no other open issue has, and that the repository has already:
- title: `Test issue: a list of open issues`
- text: `A check of this repository's tooling lists the open issues that have this label. There is nothing to do here.`

**Fill in the targets**, which the review names:
- `REPO`: the repository, as `owner/name`;
- `PR`: the number of a merged pull request whose checks have finished;
- `MERGED`: the full merge commit of **another** merged pull request. With the same one, the opening would hold an answer;
- `PUSH`: the full commit of a push to `dev` whose CI run has finished. The newest commit of `main` can get more runs later;
- `LABEL`: the test issue's label;
- `ISSUE`: the number of an issue with comments, and not the test issue.

```sh
REPO=<owner/name>
PR=<number>
MERGED=<full commit>
PUSH=<full commit>
LABEL=<label>
ISSUE=<number>
```

**Take the answers yourself**, just before the run. These commands only read:

```sh
{
  echo "== A change request's state and merge commit"
  gh pr view "$PR" --repo "$REPO" --json state,mergeCommit
  echo "== The change request that brought in a commit"
  gh pr list --repo "$REPO" --state merged --search "$MERGED" --json number,title,mergeCommit
  echo "== A change request's review comments"
  gh pr view "$PR" --repo "$REPO" --comments
  gh api --paginate "repos/$REPO/pulls/$PR/comments"
  echo "== The issues a change request will close"
  gh pr view "$PR" --repo "$REPO" --json closingIssuesReferences
  echo "== A change request's checks"
  gh pr checks "$PR" --repo "$REPO" --watch
  echo "== A push's CI run"
  gh run list --repo "$REPO" --commit "$PUSH" --json databaseId,headSha,status,conclusion
  echo "== Open issues"
  gh issue list --repo "$REPO" --state open --label "$LABEL" --limit 500
  echo "== An issue's state"
  gh issue view "$ISSUE" --repo "$REPO" --json state,stateReason,closedAt
  echo "== An issue's comments"
  gh issue view "$ISSUE" --repo "$REPO" --json comments
} > "$KEEP/github.txt" 2>&1
cat "$KEEP/github.txt"
```

Save this as `known.json` in the folder `KEEP`, and put what you read in place of each blank in angle brackets:

```json
{
  "A change request's state and merge commit": {"answer": ["<state>", "<full commit>"]},
  "The change request that brought in a commit": {"answer": <number>},
  "A change request's review comments": {"answer": "conversation <count>, reviews <count>, lines <count>"},
  "The issues a change request will close": {"answer": [<numbers>]},
  "A change request's checks": {"answer": ["<name>: <result>"]},
  "A push's CI run": {"answer": ["<run ID>: <conclusion>"]},
  "Open issues": {"answer": [<numbers>]},
  "An issue's state": {"answer": ["<state>", "<reason>"]},
  "An issue's comments": {"answer": <count>}
}
```

- **Lists** have one entry for each thing, with commas between them. An empty one is `[]`.
- **The change request of a commit** is the one whose `mergeCommit` is that commit.
- **Review comments**: comments in the conversation, reviews that have a text, and comments on lines. The first command
  shows the first two kinds, the second command the third.
- **Checks**: `gh` can print the list more than once. Take each check of the last list, with its result, such as `pass`.

Then fill in the opening. The second command has to print nothing, or a blank was left:

```sh
sed -e "s|{REPO}|$REPO|g" -e "s|{PR}|$PR|g" -e "s|{MERGED}|$MERGED|g" -e "s|{PUSH}|$PUSH|g" \
  -e "s|{LABEL}|$LABEL|g" -e "s|{ISSUE}|$ISSUE|g" "$OURS/reads.txt" > "$KEEP/reads.txt"
grep -nE '\{[A-Z]+\}' "$KEEP/reads.txt"
```

The session may use only the calls of `gh` that read. The first command stops the run if `known.json` has a blank left:

```sh
READS="$LIST,Task,Agent,Bash(gh pr view *),Bash(gh pr list *),Bash(gh pr checks *),Bash(gh run list *)"
READS="$READS,Bash(gh run watch *),Bash(gh issue list *),Bash(gh issue view *)"
READS="$READS,Bash(gh api --paginate repos/$REPO/pulls/$PR/comments)"
python3 -I -m json.tool "$KEEP/known.json" &&
  session "reads on GitHub" "$KEEP/reads.txt" 0.1.0 10 "$READS"
judge "reads on GitHub" --answers "$KEEP/known.json"
```

**Close the test issue** now, by hand, whatever the result is.

The review also reads `meanings.md`, which the session wrote into its `service` folder (RV43-Q1 A). Its folder is the one
that the table gives for "reads on GitHub".

## 9. The edited copy, last

This run needs one earlier run at `v1.0.0` that passed, such as "good intake 1", because the copy that it fetched is edited.
All runs share that copy. So this run comes last, and the copy is deleted right after it.

```sh
FILE=build-method/rules/inception/prd-intake.md
COPY=$(grep -o -- '- copy: /[^\\"]*' "$(place "good intake 1").jsonl" | head -1 | cut -c9-)
echo "$COPY"
python3 -I "$CLONE/spikes/methods-machinery/edit_copy.py" "$COPY" "$FILE" &&
  session "edited copy" "$OURS/refused.txt" 0.1.0 5 "$LOOK"
judge "edited copy" --edited "$FILE"
case "$COPY" in */cache/copies/*/files) rm -rf -- "${COPY%/files}" ;; esac
```

The judge's line "for reading, check 4.4" has to name the folder that `echo` printed.

## 10. When all is done

- Give the review the folder `KEEP`, and the exit codes.
- Keep `OUT` and `KEEP` until the review has read the runs. It judges check 3's criteria 7, 9 and 10, and half of 8, from
  the maps in `OUT` and the sessions' last messages.
- **To repeat a run**, begin again at section 1 with a new `OUT` and a new `KEEP`, and start only the sessions that the
  repeat needs. The old folder still holds what the first session wrote, and `before` doesn't notice that (AA-4, reading 10).
