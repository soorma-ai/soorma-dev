# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for edit_copy.py, which makes the edit for check 4: one rule of a fetched copy, and the copy's own hashes.

The copies here are small, and their hashes are worked out in this file. That a start on such a copy says "mismatched"
and names exactly the edited files is tested in test_runbook.py, with a real copy.
"""

import contextlib
import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_probe_hooks import SPIKE, load  # noqa: E402

SCRIPT = SPIKE / "edit_copy.py"
RULE = "build-method/rules/inception/intake.md"
FILES = {RULE: "# Intake\n\nWait for the review — always.\n", "build-method/rules/workflow.md": "# Workflow\n",
         "contract/contract.md": "# Contract\n", "notes.json": "{}\n"}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def all_of(copy):
    """The hash that `find | sort | shasum -a 256 | shasum -a 256` gives for a copy without its copy.json."""
    names = sorted(p.relative_to(copy).as_posix() for p in copy.rglob("*") if p.is_file() and p.name != "copy.json")
    return sha256("".join(f"{sha256((copy / name).read_bytes())}  {name}\n" for name in names).encode())


class EditCopy(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SCRIPT.is_file(), "edit_copy.py doesn't exist")
        self.script = load(SCRIPT)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.copy = self.make(self.root / "data/cache/copies/0123456789abcdef0123/files")

    def make(self, copy):
        for name, text in FILES.items():
            (copy / name).parent.mkdir(parents=True, exist_ok=True)
            (copy / name).write_text(text, encoding="utf-8")
        record = {"format": 1, "inputs": [{"kind": "base", "name": "x", "version": "1", "sha256": "0" * 64}],
                  "values": {"name": "Flow — ours"}, "files": {name: sha256(FILES[name].encode()) for name in sorted(FILES)},
                  "sha256": all_of(copy)}
        (copy / "copy.json").write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return copy

    def state(self):
        return {p.relative_to(self.root).as_posix(): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def call(self, copy=None, file=RULE):
        printed, wrong = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(wrong):
            code = self.script.main([str(self.copy if copy is None else copy), file])
        return code, printed.getvalue(), wrong.getvalue()

    def refused(self, why, **given):
        before = self.state()
        code, _, wrong = self.call(**given)
        self.assertEqual(1, code)
        self.assertRegex(wrong, why)
        self.assertEqual(before, self.state(), "something was changed")

    def test_the_rule_has_one_more_line_and_both_hashes_fit_again(self):
        before = self.state()
        self.assertEqual((0, ""), self.call()[::2])
        after = self.state()
        changed = {name for name in before.keys() | after.keys() if before.get(name) != after.get(name)}
        inside = self.copy.relative_to(self.root).as_posix()
        self.assertEqual({f"{inside}/{RULE}", f"{inside}/copy.json"}, changed)
        text = (self.copy / RULE).read_text(encoding="utf-8")
        self.assertRegex(text, r"\A" + FILES[RULE] + r"[^\n]+\n\Z")
        record = json.loads((self.copy / "copy.json").read_text(encoding="utf-8"))
        self.assertEqual(sha256(text.encode()), record["files"][RULE])
        self.assertEqual(all_of(self.copy), record["sha256"])

    def test_the_rest_of_copy_json_stays_as_it_was_byte_for_byte(self):
        before = (self.copy / "copy.json").read_text(encoding="utf-8").split("\n")
        self.assertEqual(0, self.call()[0])
        after = (self.copy / "copy.json").read_text(encoding="utf-8").split("\n")
        self.assertEqual(len(before), len(after))
        changed = [line.split(":")[0].strip() for line, new in zip(before, after) if line != new]
        self.assertEqual([f'"{RULE}"', '"sha256"'], changed)

    def test_it_says_what_it_changed(self):
        self.assertIn(RULE, self.call()[1])

    def test_a_copy_outside_the_plugin_s_cache_is_refused(self):
        for place in ("organization/methods/copy", "data/cache/copies/files", "data/cache/bases/0123/files"):
            with self.subTest(place=place):
                self.refused("isn't a copy in the plugin's cache", copy=self.make(self.root / place))

    def test_a_folder_that_holds_no_copy_is_refused(self):
        (self.copy / "copy.json").unlink()
        self.refused("copy.json")
        self.refused("isn't a copy in the plugin's cache", copy="")

    def test_a_copy_whose_hashes_do_not_fit_before_the_edit_is_refused(self):
        for name in (RULE, "contract/contract.md"):
            with self.subTest(name=name):
                (self.copy / name).write_text("Another text.\n", encoding="utf-8")
                self.refused("doesn't fit")
                self.make(self.copy)
        (self.copy / "more.md").write_text("Not listed.\n", encoding="utf-8")
        self.refused("doesn't fit")

    def test_a_file_that_is_no_rule_of_the_copy_is_refused(self):
        for file in ("copy.json", "notes.json", "contract/contract.md", "build-method/rules/none.md", "../files/" + RULE,
                     str(self.copy / RULE)):
            with self.subTest(file=file):
                self.refused("isn't a rule file of this copy", file=file)

    def test_a_second_edit_of_the_same_file_is_refused(self):
        self.assertEqual(0, self.call()[0])
        self.refused("edited already")


if __name__ == "__main__":
    unittest.main()
