# Requirements: structure checks in validate.py

For #10.

## Intent

- **Request**: `tools/validate.py` checks the two things that step 4 of "Making a change" in
  CONTRIBUTING.md asks people to check by hand, so that CI's `Validate` job does it too.
- **Type**: Enhancement
- **Scope**: One script and its tests, plus the files that the new checks make wrong
- **Complexity**: Simple
- **Depth**: Standard

## Functional requirements

| ID | Requirement | From |
|---|---|---|
| FR-1 | Report every inline code span, in a tracked `.md` file, that starts on one line and ends on another | Request |
| FR-2 | In a table, report every numbered row whose number isn't one more than the previous numbered row's. The first number can be anything | Q1 A, Q2 A |
| FR-3 | Report findings as the other checks do: `path:line: message`, and exit 1. A split span is reported at the line it starts on, and a row at its own line | Existing behaviour |
| FR-4 | Join the four spans that are split today by moving line breaks only, and list the edit in the methods-spike README | Q3 A |
| FR-5 | Add `tools/tests/test_validate.py`, and have `tools/run_tests.py` find it, so CI runs it | Q4 A |
| FR-6 | Reword CONTRIBUTING's step 4: `validate.py` checks these two things, and the rest of the structure still needs a look | Q5 A |
| FR-7 | Update other text the change makes wrong: the script's own list of checks, and the CI step's name | CONTRIBUTING, step 5 |

### What the checks look at

- A **numbered row** is a table row whose first cell is a whole number, bold or not. Other rows are
  ignored. Each table is checked on its own.
- An ordered list isn't checked (Q1).
- Fenced code blocks are skipped by both checks.
- A code span ends at a run of backticks as long as the one that opened it, in the same paragraph.
  A backtick that is never closed isn't a code span, so it isn't reported.
- No tracked Markdown file is exempt, `aidlc-docs/` included.

### Known consequence

A table whose first column holds whole numbers as data, such as HTTP status codes, would be
reported. No table in the repository does this today. If one is needed, its numbers can go in code
spans or in another column.

## Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-1 | Python standard library only, run as `python3 -I tools/validate.py` |
| NFR-2 | The existing five checks behave as before |
| NFR-3 | Both repository checks pass, locally and in CI |

## Working rules

- Branch from `dev`; the pull request targets `dev`. It says "for #10", with no closing keyword.
- Before every push, and before the pull request is opened, show the user what is new in
  `aidlc-docs/` and wait for their approval.

## Out of scope

Ordered lists, numbered headings, prefixed IDs, unclosed backticks, and a table cut in two.
