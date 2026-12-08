<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# The soorma harness (soorma-ccw)

soorma-ccw *(access-required)* holds the harness that runs a generator and a reviewer as a pair,
with the human's gates in an application. Its v1 is built as an AI-DLC initiative there
(`aidlc-docs/harness/agent-harness-v1/`). Details below are pinned at soorma-ccw `d442095`;
before relying on one, read the file at the repository's current main.

## Blocks for work in soorma-ccw

These add to the generic clauses in [../block-clauses.md](../block-clauses.md), and are the
project's own:

- **The gate**: the repository's root check, with its package install logged before it runs,
  plus the harness's own check on the Node version the repository pins, run as one tracked
  background task. The root lock file shows no diff afterwards.
- **Licences**: new files under `harness/` and `scripts/` carry the FSL-1.1-ALv2 header.
  `ccw-lib` stays UNLICENSED, and any change to its code, its manifest or the root lock file is
  a stop.
- **Other repositories**: a soorma-ccw session edits nothing in assets, soorma-dev, soorma-prd,
  soorma-aidlc or the memory folder, and reads no soorma-dev checkout or plugin cache.
