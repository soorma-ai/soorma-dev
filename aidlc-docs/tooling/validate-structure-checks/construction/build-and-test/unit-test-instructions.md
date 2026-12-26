# Unit Test Execution

From the repository's root:

```bash
python3 -I tools/run_tests.py
```

**Expected**: 126 tests pass, in about half a minute. The last line names four test directories,
`tools/tests` among them. The 33 tests for the structure checks are in `tools/tests/test_validate.py`.
Results go to the terminal; coverage isn't measured.

If a test fails, record the failed run and its cause before running again. A passing rerun doesn't
replace it.
