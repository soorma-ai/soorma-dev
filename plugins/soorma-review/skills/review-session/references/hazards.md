<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# Hazards

Each hazard below cost at least one round trip in practice. For each: the lesson, why it
matters, what to do, and one line of generic evidence. Project-specific incidents, where a
project records them, are in that project's reference folder.

## Contents

1. [Closing keywords](#1-closing-keywords)
2. [Trusted-trigger workflows run the default branch's copy](#2-trusted-trigger-workflows-run-the-default-branchs-copy)
3. [zsh-isms](#3-zsh-isms)
4. [A refused command is a stop](#4-a-refused-command-is-a-stop)
5. [Stale checks](#5-stale-checks)
6. [Bot commands](#6-bot-commands)
7. [Secrets in scratch files](#7-secrets-in-scratch-files)
8. [Published tags never move](#8-published-tags-never-move)
9. [The generator never merges or tags](#9-the-generator-never-merges-or-tags)
10. [Unproven explanations](#10-unproven-explanations)
11. [Bare issue references across repositories](#11-bare-issue-references-across-repositories)
12. [Required-check names](#12-required-check-names)
13. [A local gate narrower than CI](#13-a-local-gate-narrower-than-ci)
14. [Non-unique edit anchors](#14-non-unique-edit-anchors)
15. [Missing commit trailers](#15-missing-commit-trailers)
16. [A work branch behind its base](#16-a-work-branch-behind-its-base)
17. [Rules placed where they aren't loaded](#17-rules-placed-where-they-arent-loaded)
18. [The reviewer can be wrong](#18-the-reviewer-can-be-wrong)
19. [Stale PR titles and descriptions](#19-stale-pr-titles-and-descriptions)
20. ["Done" can mean local](#20-done-can-mean-local)
21. [Toolchain drift](#21-toolchain-drift)
22. [Third-party behaviour stated as fact](#22-third-party-behaviour-stated-as-fact)
23. [Settings belong to the human](#23-settings-belong-to-the-human)
24. [Gate order](#24-gate-order)
25. [Shared memory edited by more than one session](#25-shared-memory-edited-by-more-than-one-session)
26. [Decisions the human hasn't made](#26-decisions-the-human-hasnt-made)
27. [Predicted identifiers](#27-predicted-identifiers)
28. [Claiming versus checking](#28-claiming-versus-checking)
29. [Project state lives in the repositories](#29-project-state-lives-in-the-repositories)
30. [The generator's recommendation](#30-the-generators-recommendation)
31. [Instruction blocks that reword the workflow's rules](#31-instruction-blocks-that-reword-the-workflows-rules)
32. [Truncated views and negative claims](#32-truncated-views-and-negative-claims)
33. [Facts in the decision line](#33-facts-in-the-decision-line)
34. [Git-ignored isn't unreadable](#34-git-ignored-isnt-unreadable)
35. [A block's steps against its own limits](#35-a-blocks-steps-against-its-own-limits)
36. [Markers are read by machines](#36-markers-are-read-by-machines)

## 1. Closing keywords

**Lesson:** GitHub closes an issue when a PR description, or a commit message that reaches the
default branch, puts `close`, `fix` or `resolve` (in any form) before an issue reference:
`#N`, `owner/repo#N`, or the issue's URL. It does so even in a negation ("doesn't close #N"),
and even when a line break separates the keyword from the reference.

**Why:** the issue closes silently on merge, and nobody notices until someone looks for it.

**Do:** write "for #N" or "#N stays open until ...". Before posting any PR description,
comment or commit message, run `scripts/closing_keywords.py` on it; it checks the text as
written and with line breaks joined. Before every merge, `closingIssuesReferences` must be `[]`
unless closing is intended.

Where closing is intended, because the generator's workflow means this PR to close an issue,
leave it alone: don't tell the generator to remove the closing phrase. Check instead that
`closingIssuesReferences` lists exactly the issues meant to close, and no others.

**Evidence:** a merged PR whose description said an amendment "resolves" a gap closed the gap's
issue weeks early; later, two draft bodies saying "doesn't close #N" were caught before posting.

## 2. Trusted-trigger workflows run the default branch's copy

**Lesson:** workflows triggered by `pull_request_target` (and `issue_comment`) run the workflow
file from the default branch, not from the PR. A PR that changes such a workflow is tested by
the old version.

**Why:** the PR's green check proves nothing about the change, and a broken change blocks every
later PR once merged, including the revert, if the check is required.

**Do:** after merging such a change, prove it with a throwaway PR, closed unmerged. Know the
escape route before merging: who can lift the branch protection briefly if the check breaks.

**Evidence:** a fix to a sign-off check could never run on its own PR and was reverted; a later
action-pin change showed its own PR still downloading the old pin, and a throwaway PR proved the
new one.

## 3. zsh-isms

**Lesson:** when the agent's shell is zsh, POSIX habits break, for the reviewer as much as for
the generator:

- unquoted variables don't word-split (`set -- $c` leaves one argument);
- a word starting with `=` is expanded as a command path (`echo ===` fails with "== not found");
- `$VAR:x` is read as a history modifier, so `"$T:contract"` loses characters; write `"${T}:contract"`;
- `path` is tied to `PATH`, so a loop variable named `path` empties the command search path.

**Why:** the failures are quiet. A wait loop runs out its full timeout, a check reads no files
and reports nothing wrong, a revision string is silently mangled.

**Do:** run scripts with `bash` explicitly, read multiple values with
`read -r a b <<< "$line"`, brace every variable that is followed by `:` or text, and don't
name a variable `path`. macOS ships bash 3: no associative arrays. Print separators that don't
start with `=` (`echo ----`): a gate that parses commands before they run may hold one it can't
read, and holds the rest of the command with it.

**Evidence:** a CI wait loop timed out after 25 minutes with every check finished; a link
check passed a whole file list as one argument and read nothing; `===` separators failed in the
reviewer's own commands more than a dozen times. Later, a harness's command gate couldn't parse
a reviewer's `echo ======` and held the whole command for the human.

## 4. A refused command is a stop

**Lesson:** an agent's permission or safety check may refuse a command, such as opening a PR.

**Why:** routing around a refusal (another command, another tool) defeats the reason for the
check, and the reason is usually not visible.

**Do:** the generator stops and reports the refusal, with the exact command and any file it
prepared. It doesn't retry in another form, even when the refusal's message invites it to try
another way. The review's next block decides what happens: it may have the generator retry the
separable parts (push first, then open the PR), or the human or the reviewer takes the step,
after reading what would be posted. Every block carries this clause (SKILL.md step 7): a
generator whose block doesn't say it will follow the refusal's invitation.

**Evidence:** a combined push-and-open-PR command was refused twice; the prepared body turned
out to contain a closing keyword, which the reviewer fixed before opening the PR itself. Later,
in an autonomous trial whose reviewer's blocks didn't carry the clause, a generator reran a
refused install five seconds later, with its output sent elsewhere.

## 5. Stale checks

**Lesson:** a PR's checks tested its head merged with the base as it was then. Once the base
moves, the checks no longer describe what the merge will produce.

**Why:** where nothing re-tests the base branch after a merge, an untested combination ships.

**Do:** before merging, confirm the PR's tested base is the base branch's current head. If it
moved, update the branch or re-run the checks. Before tagging a merge commit, confirm its tree
is the tree CI tested.

**Evidence:** after one dependency PR merged, a second one was held for a fresh run rather than
merged on checks from the old base.

## 6. Bot commands

**Lesson:** dependency bots act on comment commands, and they are particular about them.

**Why:** several commands posted within seconds can be ignored, and an attribution line in the
comment can stop the command being recognised.

**Do:** post one command per comment, a little apart, with nothing else in the comment. If a
rebase command is ignored, the recreate command rebuilds the PR. A bot closes a PR whose update
is already on the base branch only on its next run; close it yourself with a pointer if it
matters sooner.

**Evidence:** three rebase commands posted within three seconds got one response; recreate
worked at once.

## 7. Secrets in scratch files

**Lesson:** test databases, sign-in flows and backups leave credentials in scratch files and
logs.

**Why:** scratch directories outlive the session, get copied, and get published by accident.

**Do:** keep credentials in memory or in a mode-0600 file, and delete it when done; stop the
throwaway services that used it. Before the generator finishes, have it scan its scratch space
for secret-shaped strings, and say what it deleted.

**Evidence:** a test database's connection string, password included, was left in a scratch
env file; a backup copy of a workflow file in scratch also matched the secret scan.

## 8. Published tags never move

**Lesson:** once pushed, a tag is a promise that its name means one commit. Consumers pin it,
cache it, and compare against it.

**Why:** moving or recreating a tag breaks every consumer that recorded the old target, and
nothing tells them.

**Do:** publish a new tag instead (for example a revision suffix). Create any tag only on the
human's confirmation of that tag (hazard 9). Write the annotation to a file, show it to the
human, create the tag from that file unchanged, push only that tag (never
`--tags`), and re-check that every earlier tag still points where it did.

**Evidence:** a contract release needed a fix; it went out as a new revision tag, and the
original tag was verified unchanged after each push.

## 9. The generator never merges or tags

**Lesson:** merging and tagging are the human's decisions. Where the reviewer carries them out,
it does so only on the human's confirmation of that merge or that tag. The generator stops when
its PR is ready, and records nothing as merged or tagged until the code host shows it.

**Why:** a merge is the gate the whole review exists for, and a published tag can't be taken
back (hazard 8). A generator told "merged" before the merge either records false state or stops
and costs a round trip.

**Do:** the reviewer runs the pre-merge checklist, the human confirms, the reviewer merges and
verifies, and only then does the instruction block say "merged as `<sha>`". A tag follows the
same path: the human confirms that tag, then the reviewer creates it, pushes it alone, and
verifies it before reporting it.

**Evidence:** twice, a generator was told a PR was merged when it wasn't; both times it checked,
found the PR open, and stopped.

## 10. Unproven explanations

**Lesson:** when something odd happens and you can't prove why, record it as unexplained.

**Why:** a guessed cause written down becomes a rule, and the rule outlives the guess.

**Do:** state the observation and what was ruled out. Correct any note that recorded the guess.

**Evidence:** a PR read as blocked to one token and clean anonymously; a token-scope theory was
written down, then disproven when the same token merged a workflow change.

## 11. Bare issue references across repositories

**Lesson:** `#N` links to issue N of the repository where the text is posted.

**Why:** an instruction or issue body copied from one repository to another silently points at
the wrong issue, and with a closing keyword, closes it.

**Do:** write `owner/repo#N` for any issue outside the repository the text lands in.

**Evidence:** a handover prompt saved as an issue in a consuming repository referred to the
producer's issue as a bare number, and was qualified before posting.

## 12. Required-check names

**Lesson:** branch protection requires checks by job name. Renaming a required job leaves the
required name pending for ever, so every PR is blocked. A job skipped by its own condition
counts as passing.

**Why:** the first sign is a PR that can never merge, or a required check that never really ran.

**Do:** keep required job names stable, with a comment on the job saying it is required, or
change the protection in the same change. Know which required jobs skip on which events.

**Evidence:** workflow comments in protected repositories warn that a rename blocks every PR
into the default branch.

## 13. A local gate narrower than CI

**Lesson:** if the generator's pre-commit checks skip something CI runs (an image build, an
integration suite), failures surface in CI, after the push.

**Why:** each CI round trip costs minutes to tens of minutes, and a red PR invites rushed fixes.

**Do:** run locally whatever CI runs that the change reaches, such as the image build when a
dependency of the image changes.

**Evidence:** a new workspace package was missing from a Dockerfile's copy list; the local gate
never built the image, so the failure first appeared in CI.

## 14. Non-unique edit anchors

**Lesson:** a scripted insert or replace anchored on text that also appears elsewhere edits
the wrong place.

**Why:** the damage is structural (a table split in two, a section inside another) and easy to
miss in review.

**Do:** anchor on a whole line, such as `"\n## Heading\n"`, assert it occurs exactly once,
and re-check the structure you touched: numbered rows still in order, and no inline code span
split across lines by a reflow (give a long command a line of its own).

**Evidence:** an insertion anchored on a heading's words matched the same words inside a table
row and split the table. Later, a scripted insert put numbered rows after the wrong row, and a
reflow split a command's code span across two lines, so it no longer copied cleanly.

## 15. Missing commit trailers

**Lesson:** where a check requires a trailer on every commit (a sign-off, for example), one
commit without it fails the PR.

**Why:** the fix is a history rewrite and a force push, which needs the human's permission.

**Do:** set the trailer on every commit from the start (`git commit -s`), and check the whole
range before pushing.

**Evidence:** two early commits without a sign-off forced a one-off rebase and force push.

## 16. A work branch behind its base

**Lesson:** where work happens on a long-lived branch and reaches the default branch by PR,
that branch must contain the default branch's head before new work starts.

**Why:** a PR from elsewhere, or a bot's PR into the default branch, leaves the work branch
behind, and the next PR carries a confusing diff or a conflict.

**Do:** before committing, fetch, and check that the work branch contains `origin/<default>`
and matches its own remote. Fast-forward it after each merge: a merge commit on the default
branch leaves the work branch one commit behind it. So a block written after a merge starts
with the sync (fetch, `git merge --ff-only origin/<default>`, push, stop if it fails), and the
next review checks `git merge-base --is-ancestor origin/<default> origin/<work branch>`. A
lesson kept only in memory doesn't act; the step in the block does.

**Evidence:** a PR merged from a feature branch left the work branch behind, and the branches
had to be re-synced. Later, twice in one day, the block a reviewer wrote after a merge carried
over "no merge into the work branch" from the blocks before it and had no sync step, so the
generator's records commit landed on a branch without the merge commit. The second time, the
lesson was already in the reviewer's memory.

## 17. Rules placed where they aren't loaded

**Lesson:** a rule only applies if the agent loads the file it is in, at the point it is needed.

**Why:** a rule placed in an optional module and marked "applies whether or not this module is
enabled" is never read when the module is off.

**Do:** for any change to rules or instructions, trace the loading path: which file is always
loaded, which only on opt-in, which at a later stage. The same goes for your blocks: before you
write a precondition about the generator's setup ("stop if the rules are missing"), check where
its workflow actually loads them from, which may be a different folder from the repository it
works in.

**Evidence:** a planned closing-keyword rule was first placed in an opt-in extension; it was
moved to a file every session loads. Later, a reviewer's opening block told the generator to
stop if the workflow's rule files were missing from the target repository; they lived in the
generator's own workflow folder, so it stopped for nothing.

## 18. The reviewer can be wrong

**Lesson:** your instruction can be wrong: a misread section, a convention misremembered.

**Why:** a generator that follows a wrong instruction to the letter builds the error in.

**Do:** invite push-back in your instructions. When the generator disagrees, check its argument
against the source, and say plainly when you were wrong. Re-check your own earlier claims when
a later review depends on them. A rule or wording you propose for the generator's work gets
the same test as the generator's own: walk it through the real cases before it goes in a block.
That includes an option you write yourself for the human's menu: check it against the earlier
rules it touches, the earlier decisions on the same rule or file, and every value the data can
hold, not just the case in front of you.
When you rewrite a prompt the generator wrote, diff it against the original for every job the
original's sentences did.

**Evidence:** reviews cited a specification section by its title and missed a subsection; a
generator spotted that an instruction contradicted a settled convention and asked instead of
following it. A precedence rule the reviewer added to a methodology change failed its first
walkthrough, raised three further gaps without changing any result, and was removed before
merge. Later, three options the reviewer wrote itself each cost a round: one made links
clickable for every scheme, against two earlier rules; one matched a session's repository by a
folder that every session had; and a rewritten opening prompt dropped the sentence that gave the
agent its role. Another option would have changed a policy row that every pair reads, against an
earlier decision to leave that row alone; the generator caught it.

## 19. Stale PR titles and descriptions

**Lesson:** as more work lands on a PR's branch, its title and description stop describing it.

**Why:** the description is the record reviewers and future readers use; a stale one misleads
both, and may overstate scope.

**Do:** re-read the title and description before every merge, and update them with the scope.

**Evidence:** a long-running PR's title still named its first stage after it had come to carry
a whole phase.

## 20. "Done" can mean local

**Lesson:** a generator may report work as done that was committed but never pushed, or pushed
to a different branch.

**Do:** compare the local branch with its remote, and look for the commit on the remote.

**Evidence:** a commit reported as ready was one ahead of its remote, because the push had been
refused.

## 21. Toolchain drift

**Lesson:** the tools on the machine (runtime, package manager, CLI) drift from the versions
the project pins.

**Why:** a local result from the wrong version proves little, and some tools refuse to work at
all on an old version.

**Do:** before trusting a local run, compare tool versions with the project's pins. Prefer
running a pinned version explicitly.

**Evidence:** a stale `PATH` ran an old runtime until the generator noticed; an old package
manager couldn't read a newer lockfile format.

## 22. Third-party behaviour stated as fact

**Lesson:** claims about how a tool, a specification or a service behaves are often stated
from memory.

**Do:** where you can read the code (a repository the work depends on), check the code at the
commit the work is pinned to: a README or other summary describes the usual path and can omit
a mode. Otherwise check the documentation, or test it. If you can do none of these, label the
claim as inference in the report and the record. Before calling a dependency fix unavailable,
check the registry's newer releases within the declared range, not only the installed versions.
A fact you hand to a generator that can't reach its source within its block's limits is
checked at the source first: an "unverified" label doesn't help an agent that can't verify.

**Evidence:** a release note claimed a version with build metadata orders after the plain one,
which SemVer contradicts; a bot configuration's grouping was assumed, and the docs said
otherwise. A review called a security fix out of range after reading only the installed
versions; a newer release inside the range had it. A block gave a generator with no web access
an unchecked reading of a CI platform's concurrency rules, and it built a question's options on
it; the docs offered a setting that made one option unnecessary.

## 23. Settings belong to the human

**Lesson:** repository and organisation settings (protection rules, policies, forks, Actions
permissions) change what every later PR can do.

**Do:** the generator stops before any settings change and says what it would change. The
human applies it, or the reviewer does with the human's explicit approval, and reads it back
afterwards.

**Evidence:** a generator that created a fork stopped before protecting it, and the protection
was applied and read back from the reviewing side.

## 24. Gate order

**Lesson:** when a process reviews a PR at a later gate, merging the PR early skips that review.

**Do:** know which gate each PR belongs to, and keep it open until that gate. Let later work
land on the same branch so it joins the PR.

**Evidence:** a phase's PR was kept open past an earlier recommendation to merge it, because the
phase's formal review gate came later.

## 25. Shared memory edited by more than one session

**Lesson:** generator and reviewer may both edit the same memory notes and index.

**Why:** an edit made from a copy read earlier overwrites the other session's change, and a
search-and-replace whose target changed silently matches nothing.

**Do:** re-read a note immediately before editing it, edit by exact match with a tool that fails
when the target is missing, and confirm afterwards that the edit changed what you meant. Merge
duplicate notes rather than keeping both.

**Evidence:** a scripted replacement in the memory index changed nothing, because the other
session had rewritten the line in the meantime.

## 26. Decisions the human hasn't made

**Lesson:** an instruction block states as decided only what the human actually decided.

**Why:** the generator acts on whatever the block calls a decision. A reviewer's recommendation
written as "the human's decision" becomes one without the human having made it, and the record
the generator keeps says the human chose it.

**Do:** before writing the block, separate what the human decided from what you recommend.
Put the human's decision on the block's decision line: one line, at most one per block, that
starts with the exact marker `HUMAN DECISION:` (SKILL.md step 7). Where the human has decided,
write their decision there, in their words where they gave them. For an open choice, ask the
human first, or prefill the line with your recommendation for the human to edit before
sending. Where the human's own words or explicit approval are required, ask them as a
structured question first and write their answer on the line; only where no structured
question exists, leave a placeholder, which the generator treats as no decision, and ask in the
report for their words. The line as sent is the human's decision, edited or not; your report
still calls a prefill a recommendation. So a prefilled line carries no condition of its own ("if
this is unchanged, treat it as a draft and stop"), and the line never holds a non-decision such
as "none yet". Have the generator record the whole block as sent as the human's
input, not only the line, and stop for the answer wherever the block has no decision line for
it.

The marker is fixed so that anything reading the block, a human or a harness, finds the one
line that is the human's to fill. Its text is the marker alone: words added to it (such as
"edit before pasting") become part of what the human is recorded as saying.

**Evidence:** a trial review's instruction block listed two fixes under the human's decisions,
to be made before the merge, when the human had not yet decided anything. Later, in one day,
reviewers wrote the decision line's marker in two different forms, and one was split across
a line break by wrapping, so nothing reading the blocks could find the line reliably. In an
autonomous trial, a reviewer added "if this line is still exactly this text, treat it as a
draft and stop" to its prefilled answers, so a human release without edits would have stopped
the generator; another opening block's line said "none yet", which a router read as a
placeholder. Later, approvals left as a placeholder on the decision line went out unedited once,
which cost a round, and twice came back as chat replies the reviewer then copied in; asked as
a structured question, the same approval was answered at once.

## 27. Predicted identifiers

**Lesson:** an instruction never states an identifier that doesn't exist yet: a PR or issue
number, a run ID, a commit SHA. And no record states one that was typed rather than copied:
each timestamp, SHA and run ID in a log or report comes from the output of the command that
produced it.

**Why:** numbers are assigned when the thing is created, and anything else created first (a bot's
PR, another session's issue) takes the number you guessed. The generator then waits on, checks,
or comments on the wrong item.

**Do:** say "the new PR" or "the commit you make", and ask for the identifier the command
returns. Use that identifier from then on. Have the generator take every timestamp from the
clock's output and every SHA and run ID from the command that produced it, and check one
identifier from each new record entry against its source. A "fallback" value in a design (a
default index, a first number assumed when none is reported) is often a predicted identifier
in disguise: prefer a stop where the real value is missing.

**Evidence:** an instruction for a follow-up named it by the PR number it expected to get, before
the PR existed. Later, a generator wrote into its audit log a timestamp it hadn't taken from the
clock, and on another day a run ID that the code host answered with "not found"; each time it
appended a correction. A design's fallback turn number, assumed when the engine reported none,
would have numbered every send's turn the same.

## 28. Claiming versus checking

**Lesson:** keep two things apart: who did an action, and whether its result is right. The
generator doesn't claim another actor's action (a merge, a tag, a setting) as its own work. It
does verify that action's result itself.

**Why:** an instruction that says "don't re-check the merge" removes an independent check, and a
report that says "I merged" when the reviewer did misstates the record. Both errors come from
treating attribution and verification as the same thing.

**Do:** write "the reviewer merged #N as `<sha>`; don't describe it as your work, but check
main's head yourself".

**Evidence:** an instruction told the generator not to re-check a merge the reviewer had made,
where the point was only that it shouldn't claim the merge.

## 29. Project state lives in the repositories

**Lesson:** a project's current state (what is open, what is green, which milestone is in
flight) lives in its repositories: state files, briefs, the methodology's current position, and
git itself. A skill and its references hold procedure and lessons. A reviewer's memory holds
pointers to that state, lessons, and a dated record of events: "#N merged as `<sha>` on
`<date>`", "the human decided X on `<date>`". A dated event stays true; present-tense status
("open", "green", "still to be applied") is the copy that goes stale.

**Why:** a copy of state goes stale as soon as the repository moves on, and a stale copy read
with confidence is worse than none.

**Do:** record where the state is ("the brief's status line", "aidlc-state.md in that
repository"), not what it says, and record events with their date and commit. Never write
status in the present tense. Read the source when you need the state.

**Evidence:** a memory note written during the work recorded a repository's branch protection as
still to be applied; within the hour it was applied, the note was stale, and the other session
had to correct it.

## 30. The generator's recommendation

**Lesson:** when a generator puts a choice to the human, it gives its recommendation with its
reasoning. An instruction never tells it to withhold one.

**Why:** the generator has read the specifications, the earlier decisions and the code in
full; the reviewer has read parts of them. A generator told to present options "without
answering them" drops the best-informed reasoning the human would have seen, and the human is
left with the reviewer's less-informed recommendation instead. Hazard 26 keeps the decision
with the human; that rule concerns what the block states as decided, not whether anyone
recommends. The gap is in how each reads, not in access: both can open the same files, but
the generator read everything the stage depends on to do the work, while the reviewer reads
one targeted section per claim, cold each turn, with command output cut short in its extract.
Selective reading suits checking claims; it doesn't suit design judgement.

**Do:** ask the generator for a recommendation on each choice, with its reasoning and sources,
marked as its own, and tell it to stop for the human's answer. In your report, set your
recommendation beside the generator's. Before recommending against it, read in full the
sources its reasoning cites; if you won't, defer to it and say so. Say where its reasoning is
better than yours.

**Evidence:** an opening instruction for a specification session told it to put the framing
questions to the human "without answering them", so it gave no recommendations. A follow-up
asked for them; its recommendations differed from the reviewer's on three of six questions,
were better grounded on at least two, and the human chose to answer with them. The reviewer's
weaker recommendation on one of them came from not having read an invariant and a brief
clause that the generator had read.

## 31. Instruction blocks that reword the workflow's rules

**Lesson:** when the generator runs a workflow with rules of its own, an instruction block that
restates those rules from memory becomes a second rulebook, and the generator follows the block.

**Why:** the reviewer reads the sections it checks, not every rule file the generator loads, so
its paraphrase drifts: stricter than the rule, looser, or credited to a rule that doesn't exist.
The generator then either obeys the block against its own rules or stops to ask, and either way
a round trip is lost. Hazard 26 governs what a block calls decided; this one governs what it
calls a rule.

**Do:** read the stage's section of the generator's rules before writing the block. Restate a
workflow rule only as a reminder, citing its section, never stricter. A state, status or field
value the workflow defines is named only as its rule file spells it, or the block tells the
generator to use its rules' value without naming one. Label the review's own
constraints and the human's decisions as theirs. Add a precedence line: where the block
conflicts with the rules, the rules win, and the generator stops and reports the conflict.

**Evidence:** in one day, two blocks contradicted the generator's rules. One told it to put
questions to the human without recommendations, which its rules allow. The other forbade
closing phrases even in artifact text, where its rules require them for an intended close, and
the generator amended an approved artifact before the conflict was found. Later blocks
credited a gate item to the workflow's rules that none of its rule files contained, and one
told the generator to record a PR in a state its rules don't allow for that PR.

## 32. Truncated views and negative claims

**Lesson:** a claim that a source does *not* say something needs the whole text. A view cut to
a width or a line count (`cut`, `head`, an extract's per-result limit) hides the sentence that
says it.

**Why:** a positive claim is checked by finding the sentence; a negative one by not finding it.
A truncated view fails silently, because it looks like the whole section. The reviewer then
corrects the generator wrongly, and the generator either follows or spends a turn proving the
text.

**Do:** before reporting that a source doesn't say something, or contradicting the generator
about what a source says, read the section whole, at the version the work is pinned to. Treat
command output in a transcript extract as cut: re-run the command or read the file. Say in the
report when a check rests on a partial read.

**Evidence:** a review cut each line of a specification to 200 characters, missed a
requirement's last sentence, and called the generator's correct citation wrong. The generator
showed the full text, and in doing so found a real error elsewhere.

## 33. Facts in the decision line

**Lesson:** the decision line holds decisions only. Once sent, its text is recorded as the
human's own words, so a factual premise in it becomes a claim the human made.

**Why:** the generator quotes the line into its record as the human's decision and may act on
its premise. If the premise is wrong, the record says the human asserted it, and the decision
rests on it. A generator that catches it has to hold the point open, and a round is lost.
Hazard 26 keeps a recommendation from passing as the human's decision; this one keeps the
review's claim from passing as the human's statement.

**Do:** before sending a block, read the decision line for statements of fact ("today X does
Y", "the spec requires Z"). Move each into the block's verified state, labelled as the
review's claim with its source, after checking it at its source of truth (hazard 22): for
code you can read, the code at the commit the work is pinned to, not its README or another
summary. If you can't check it, label it as inference, or ask the generator to check it. This
governs what you prefill; the human may still give reasons in their own words.

**Evidence:** a reviewer prefilled the human's answer line with how a library handled
credentials, taken from the library's README. The library's code had a mode the README didn't
mention. The generator caught it, recorded the human's words unchanged, and held the point
open for another round.

## 34. Git-ignored isn't unreadable

**Lesson:** a workflow often keeps its session files out of git: question files, plans and their
checkboxes. Git can't show them, but they are on disk.

**Why:** a reviewer that checks only what git shows skips them, and then relays the generator's
summary of a question file to the human instead of the file, or reports a checkbox as unticked
from an editor's preview that hadn't refreshed after a script changed the file.

**Do:** read session files on disk, at the path the workflow writes them, before you check a
claim about them or carry a decision from them to the human. Find when a checkbox was ticked
from the generator's tool calls in its transcript, not from a preview.

**Evidence:** a reviewer skipped a design stage's question file because it was git-ignored, and
relayed the generator's summary of its questions; the file was readable on disk. Earlier, an
editor's preview still showed a plan step unticked after the file on disk had it ticked.

## 35. A block's steps against its own limits

**Lesson:** a block's limits (the network calls it allows, the reads it forbids, its OUT OF
BOUNDS list) are written with care, and often carried over from the block before. Its steps can
then need something the limits rule out.

**Why:** a careful generator follows both, can't, and stops: a round is lost. A less careful one
picks one of them silently. Either way the conflict was in the block before it was sent.

**Do:** before sending a block, walk each step through its limits: every network call, read and
command the step needs is on the allowed list, and nothing under OUT OF BOUNDS forbids it. When
you carry a limit over from an earlier block, check it still fits this round (after a merge,
"no merge into the work branch" no longer does: hazard 16), and at a new unit or stage read
what it carries in (its open items, the human's authorisations for it) and the stage's rule
file: a limit of the review's own never overrides what the human authorised or the rules
require. Trace how the step's scripts invoke their tools (a rebuild flag, a default folder),
not only which files they touch. When the evidence you want sits where the generator may not
read, check it yourself and say so in the block.

**Evidence:** after a merge, a block required the work branch to contain the base while ruling
out merging into it, so the fast-forward step couldn't pass. A block's "only these code-host
calls" left out the check waits its own steps needed. A block's network list left out the
package registry its gate installs from. A block asked for session IDs that only the agent's own
data folder held, while forbidding reads there. Each time the generator stopped, correctly.
Later, a limit carried into a new unit ("no real model session") ruled out a probe the human had
authorised for that unit; a block built images in a worktree and then ran a script that
rebuilt them from the main tree; and a stage's limits left out a step its rule file marks
mandatory.

## 36. Markers are read by machines

**Lesson:** the report's `VERDICT:`, `CONCERN:` and `STOP <n>:` lines, and the block's
`HUMAN DECISION:`, `INSTRUCTION BLOCK:` and `CLOSE-OUT:` lines, are read by whatever carries the
work, a human or a harness. A reader finds them only in their exact form, on a line of their
own, in their place. Each also carries one meaning, and the reader acts on that meaning.

**Why:** a marker a reader can't find is a fact it doesn't have: a verdict hidden by bold type
reads as no verdict, and the block pauses for a human for no reason. A marker used for something
else is worse: a `CONCERN:` written about a risk already accepted, or a `STOP <n>:` written for
the generator's own next gate, tells the reader the human must act when nothing waits on them.
And a marker line that only quotes or mentions one (a quoted report, a list of earlier stops)
counts as a new one.

**Do:** write each marker exactly as [markers.md](markers.md) gives it: at the start of its own
line, with no emphasis, list marker, indent or quote mark before it, outside code fences, and
the verdict's value alone on its line. Put each where markers.md says. Use `CONCERN:` only for
what the human must look at before the generator goes on, and `STOP <n>:` only for a decision
the human must make before the block goes; name the generator's own stops in plain words in the
steps. Never start a line with a marker you only mention or quote.

**Evidence:** in an autonomous trial a router read the reviewer's facts from its replies. The
reviewer raised a concern about choices it had already called the generator's to make, and the
block paused. It wrote `STOP` both for the human's decisions and for the generator's next
approval gate, and the router counted both as open. It put its marker lines after the fenced
block, where the harness then didn't look, and inside numbered steps. It wrote its verdict with a
sentence after it, which the parser first read as unrecognised, and later in bold, which hid it.
What worked, and should stay: the stops raised for security and design questions reached the
human for the right reason.
