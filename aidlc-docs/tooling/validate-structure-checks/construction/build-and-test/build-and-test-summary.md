# Build and Test Summary

For #10.

## Build Status
Nothing to build. The scripts run as they are, on Python 3.

## Runs

Local logs aren't kept in the repository. CI's are on the pull request, soorma-dev 11.

| # | Stage | Run | Result |
|---|---|---|---|
| 1 | Code Generation | Both checks at `260b2f0`, before any change | Pass, 93 tests |
| 2 | Code Generation | The new check on the files at `260b2f0` | Exit 1, as expected: the four known split spans |
| 3 | Code Generation | Both checks on commit `af8d054` | Pass, 93 tests |
| 4 | Code Generation | Both checks on commit `4253f91` | Pass, 126 tests |
| 5 | Code Generation | Both checks on commit `a381915` | Pass, 126 tests |
| 6 | Code Generation | Both checks, right before the push | Pass, 126 tests |
| 7 | Code Generation | CI on `a381915`, run 51864912775 | Pass |
| 8 | Build and Test | Fresh clone of the branch at `a381915` | Pass |
| 9 | Build and Test | The README's two `claude plugin` commands, as written | Pass |
| 10 | Build and Test | The same, with the clone as the marketplace | Pass |
| 11 | Build and Test | `validate.py` in the clone | Pass, 96 files |
| 12 | Build and Test | `run_tests.py` in the clone | Pass, 126 tests |
| 13 | Build and Test | Scenario 1, both mistakes added | Exit 1, as expected: the two findings |
| 14 | Build and Test | Scenario 2, file restored | Pass |
| 15 | Build and Test | Scenario 3, old script and new script | Same output, exit 1, as expected |
| 16 | Build and Test | Both checks, before committing these records | Pass, 126 tests |
| 17 | Build and Test | CI on `6856ca6`, run 51865885854 | Pass |

No run failed unexpectedly.

## README
- **Followed from a fresh clone at**: `a381915`
- **Result**: Pass, runs 9 and 10. Run 9 installs what is on the default branch, as a new user would
  get it; run 10 installs from this branch. Both used an empty Claude Code configuration
- **README updated**: Yes, one sentence that links these instructions. The steps needed no change
- **Links this stage's instructions**: Yes

## Test Execution Summary

| Kind | Result |
|---|---|
| Unit tests | Pass: 126 of 126. Coverage isn't measured |
| Integration scenarios | Pass: 3 of 3 |
| Performance tests | Not applicable. `validate.py` takes about 0.5 s |
| Contract, security and L1 conformance tests | Not applicable |

## Open Obligations
- **Deferred questions**: 0
- **PRD gaps and contract-backed questions**: none; no PRD or contract is in play
- **Status**: Pass

## Overall Status
- **All tests**: Pass
- **Ready for Operations**: Yes. That stage is a placeholder, and there is nothing to deploy
