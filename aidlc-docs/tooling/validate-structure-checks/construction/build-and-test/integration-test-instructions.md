# Integration Test Instructions

There is one unit and no service. These scenarios run the whole script on this repository's own
files. Use a fresh clone, so that nothing is left in your working copy.

## Scenario 1: both mistakes fail the check

Append this to `CONTRIBUTING.md`, after a blank line:

```markdown
A span `split across
lines` here.

| # | Item |
|---|---|
| 1 | a |
| 2 | b |
| 4 | c |
```

Run `python3 -I tools/validate.py`. **Expected**: exit code 1, with one finding for the span, at the
line it starts on, and one for row 4, at its own line. CI's `Validate` job runs this same command,
so it fails too.

## Scenario 2: the restored file passes

Run `git checkout -- CONTRIBUTING.md`, then the script. **Expected**: no findings, exit code 0.

## Scenario 3: the earlier checks still behave as before

Add a link to a missing file in `README.md`, and replace `.claude-plugin/marketplace.json` with text
that isn't JSON. Run the script as it was at `260b2f0`, then the current one. **Expected**: the same
output and exit code 1 from both. Restore the files with `git checkout -- .`.
