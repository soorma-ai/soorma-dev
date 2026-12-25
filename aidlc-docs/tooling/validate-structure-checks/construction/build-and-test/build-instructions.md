# Build Instructions

There is nothing to build or install: the checks are Python scripts that use the standard library
only.

## Prerequisites
- Python 3 and git
- Claude Code, only to try a plugin (the README's getting-started steps)

## Steps

```bash
git clone https://github.com/soorma-ai/soorma-dev.git
cd soorma-dev
python3 -I tools/validate.py
```

**Expected**: `Validate: N tracked files, no findings.` and exit code 0.

## Troubleshooting
- **A link to a new file reads as broken**: `validate.py` reads only tracked files. Run `git add` on
  the file first.
- **`inline code span is split across lines`**: put the whole span on one line.
- **`numbered row 5 follows row 3, expected 4`**: renumber the rows, or restore the missing one.
