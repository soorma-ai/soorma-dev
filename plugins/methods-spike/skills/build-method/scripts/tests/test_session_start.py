# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for the plugin's SessionStart hook.

The hook is in the plugin's hooks/ folder because it belongs to neither method. Its
tests are here because this is where tools/run_tests.py looks.
"""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[4]
HOOK = PLUGIN / "hooks" / "session_start.py"
SOURCES = ("startup", "resume", "clear", "compact")
CAP = 10_000  # characters per hook output string (code.claude.com/docs, hooks)


def run_hook(source="startup", session="session-1", hook=HOOK, stdin=None):
    payload = json.dumps({"session_id": session, "source": source}) if stdin is None else stdin
    return subprocess.run(
        [sys.executable, "-I", str(hook)], input=payload, capture_output=True, text=True
    )


def index_id(text):
    return re.search(r"index id: ([0-9a-f]{10})\b", text).group(1)


class Registration(unittest.TestCase):
    def test_registered_for_each_source_and_runs_the_script(self):
        config = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))
        self.assertEqual(["SessionStart"], list(config["hooks"]))
        matched = set()
        for group in config["hooks"]["SessionStart"]:
            matched |= set(group["matcher"].split("|"))
            for hook in group["hooks"]:
                self.assertIn('"${CLAUDE_PLUGIN_ROOT}/hooks/session_start.py"', hook["command"])
                self.assertFalse(hook.get("async"), "an async hook can miss the first prompt")
        self.assertEqual(set(SOURCES), matched)


class Output(unittest.TestCase):
    def test_every_source_is_under_the_cap_even_at_a_long_install_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            while len(str(root)) < 900:  # near macOS's 1,024-character path limit
                root = root / ("p" * 90)
            (root / "hooks").mkdir(parents=True)
            copy = shutil.copy(HOOK, root / "hooks" / HOOK.name)
            for source in SOURCES:
                with self.subTest(source=source):
                    done = run_hook(source, hook=copy)
                    self.assertEqual(0, done.returncode, done.stderr)
                    self.assertIn(str(root), done.stdout)
                    self.assertLess(len(done.stdout), CAP)

    def test_names_the_plugin_folder_the_source_and_both_skills(self):
        for source in SOURCES:
            with self.subTest(source=source):
                out = run_hook(source).stdout
                self.assertIn(f"source: {source}", out)
                self.assertIn(str(PLUGIN), out)
                self.assertIn("methods-spike:build-method", out)
                self.assertIn("methods-spike:specification-method", out)

    def test_the_index_id_belongs_to_one_session_and_source(self):
        ids = {index_id(run_hook(src, ses).stdout) for src in SOURCES for ses in ("one", "two")}
        self.assertEqual(8, len(ids))
        self.assertEqual(index_id(run_hook().stdout), index_id(run_hook().stdout))

    def test_only_compact_asks_for_the_rules_to_be_read_again(self):
        for source in SOURCES:
            with self.subTest(source=source):
                self.assertEqual(source == "compact", "read again" in run_hook(source).stdout.lower())

    def test_holds_no_line_of_either_method(self):
        out = "".join(run_hook(source).stdout for source in SOURCES)
        for skill in ("build-method", "specification-method"):
            text = (PLUGIN / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
            for line in text.splitlines():
                if len(line.strip()) >= 40:
                    self.assertNotIn(line.strip(), out)

    def test_unreadable_input_still_gives_the_index(self):
        for stdin in ("", "not json", "[]"):
            with self.subTest(stdin=stdin):
                done = run_hook(stdin=stdin)
                self.assertEqual(0, done.returncode, done.stderr)
                self.assertIn("source: unknown", done.stdout)


if __name__ == "__main__":
    unittest.main()
