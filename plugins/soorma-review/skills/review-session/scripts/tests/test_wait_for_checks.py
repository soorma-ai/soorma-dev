# SPDX-License-Identifier: FSL-1.1-ALv2
"""wait_for_checks.sh against a fake gh on PATH.

The fake answers the script's gh calls the way gh would after applying --jq,
from a list of check snapshots: the Nth gh call sees snapshot N (the last one
from then on). Each check is [name, status, conclusion]; a check that isn't
COMPLETED has no conclusion yet, which gh reports as an empty string.

The PR head is a full 40-character SHA, while the expected head is given as
the 7-character form people type: the case that once made the script wait
until its timeout with every check finished.
"""

import json
import os
import pathlib
import stat
import subprocess
import tempfile
import textwrap
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "wait_for_checks.sh"
HEAD = "dffaa48c0ffee0123456789abcdef0123456789a"

FAKE_GH = textwrap.dedent('''\
    #!/usr/bin/env python3
    import json, os, sys
    args = sys.argv[1:]
    jq = args[args.index("--jq") + 1] if "--jq" in args else ""
    fields = args[args.index("--json") + 1] if "--json" in args else ""
    head = os.environ["FAKE_HEAD"]
    states = json.loads(os.environ["FAKE_STATES"])
    counter = os.environ["FAKE_COUNTER"]
    n = int(open(counter).read()) if os.path.exists(counter) else 0
    open(counter, "w").write(str(n + 1))
    checks = states[min(n, len(states) - 1)]
    PASS = ("SUCCESS", "SKIPPED", "NEUTRAL")
    def conclusion(c):
        return c[2] if c[1] == "COMPLETED" else ""
    def kind(c):
        if c[1] != "COMPLETED":
            return "pending"
        return "passed" if c[2] in PASS else "failed"
    if '"passed"' in jq:
        # One snapshot: the head, then one row per check, its kind first.
        print(head)
        for c in checks:
            print("\\t".join([kind(c), c[0], conclusion(c), "CI", "https://example.invalid/" + c[0]]))
    elif "headRefOid" in fields:
        # The summary query: head, total checks, pending checks.
        shown = head[0:12] if ".headRefOid[0:12]" in jq else head
        print(shown + "\\t" + str(len(checks)) + "\\t" + str(sum(kind(c) == "pending" for c in checks)))
    elif "detailsUrl" in jq:
        # The per-check listing.
        for c in checks:
            print("\\t".join([c[0], conclusion(c), "CI", "https://example.invalid/" + c[0]]))
    else:
        # The failed-check count: an unfinished check's empty conclusion isn't a pass.
        print(sum(conclusion(c) not in PASS for c in checks))
    ''')

DONE = [["Validate", "COMPLETED", "SUCCESS"], ["Dependency review", "COMPLETED", "SKIPPED"],
        ["cla-assistant", "COMPLETED", "SUCCESS"], ["Validate", "COMPLETED", "SUCCESS"]]


class WaitForChecks(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        gh = pathlib.Path(self.dir.name, "gh")
        gh.write_text(FAKE_GH)
        gh.chmod(gh.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        self.counter = pathlib.Path(self.dir.name, "calls")

    def tearDown(self):
        self.dir.cleanup()

    def run_script(self, expected, states=(DONE,), timeout=10):
        env = dict(os.environ, PATH=f"{self.dir.name}{os.pathsep}{os.environ['PATH']}",
                   FAKE_HEAD=HEAD, FAKE_STATES=json.dumps(list(states)),
                   FAKE_COUNTER=str(self.counter), WAIT_FOR_CHECKS_INTERVAL="0")
        return subprocess.run(
            ["bash", str(SCRIPT), "owner/repo", "1", expected, "60"],
            env=env, capture_output=True, text=True, timeout=timeout)

    def test_short_expected_sha_matches_the_full_head(self):
        try:
            result = self.run_script(HEAD[:7])
        except subprocess.TimeoutExpired:
            self.fail("the script was still waiting after 10 s with every check finished")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"head {HEAD[:12]}: 4 checks finished", result.stdout)

    def test_full_expected_sha_matches(self):
        self.assertEqual(self.run_script(HEAD).returncode, 0)

    def test_a_failed_check_exits_1(self):
        failed = [["Validate", "COMPLETED", "FAILURE"], ["cla-assistant", "COMPLETED", "SUCCESS"]]
        self.assertEqual(self.run_script(HEAD[:7], states=(failed,)).returncode, 1)

    def test_a_new_prs_checks_are_waited_for(self):
        # Right after `gh pr create`, the head's push run has finished and the
        # PR's own run hasn't registered yet; a moment later its checks appear,
        # still running; then they pass. The script must wait for them, and
        # never count a check that is still running as a failure.
        push_only = DONE[:1] + DONE[2:3]
        pr_running = push_only + [["Validate", "IN_PROGRESS", ""], ["Dependency review", "QUEUED", ""]]
        result = self.run_script(HEAD[:7], states=(push_only, pr_running, pr_running, pr_running, DONE))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(f"head {HEAD[:12]}: 4 checks finished", result.stdout)
        self.assertNotIn("IN_PROGRESS", result.stdout)


if __name__ == "__main__":
    unittest.main()
