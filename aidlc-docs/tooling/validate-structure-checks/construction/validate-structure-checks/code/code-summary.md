# Code Summary: validate-structure-checks

For #10.

| Requirement | Where |
|---|---|
| FR-1, split code spans | `tools/validate.py`: `split_spans` |
| FR-2, numbered rows | `tools/validate.py`: `check_structure` |
| FR-3, how findings read | `tools/validate.py`: `check_structure`, through the existing `report` |
| FR-4, existing splits joined | Three rule files in `plugins/methods-spike/`, and its README |
| FR-5, tests | `tools/tests/test_validate.py`, found by `tools/run_tests.py` |
| FR-6, CONTRIBUTING's step 4 | `CONTRIBUTING.md` |
| FR-7, other text | The docstring of `tools/validate.py`; two step names in `.github/workflows/ci.yml` |

## How it works

`markdown_blocks` splits a file into paragraphs and tables, and leaves fenced code out.
`check_structure` looks for split spans in the paragraphs and numbered rows in the tables. The five
earlier checks are unchanged.

A table needs a delimiter row (`|---|---|`). A line that only starts with `|` can be a command that
was split before a pipe, so it stays part of its paragraph.

## Evidence

- On the files at `260b2f0`, the new check reports the four known split spans and nothing else.
- The rule files differ from `260b2f0` only in white space.
- `validate.py` has no findings, and `run_tests.py` passes 126 tests, 33 of them new.

## Known limits

- Indented code blocks and frontmatter are read as ordinary text, which could give a false finding.
- A line inside a split span that looks like a list item or heading ends the paragraph, so that split
  isn't reported.
- A table whose first column holds whole numbers as data is reported unless they count up by one.
