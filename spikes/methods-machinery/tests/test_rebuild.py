# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for rebuild.py, which builds a copy again from its inputs and compares the two.

The good copies are the ones written by hand in fixtures/assembly/expected/. A test that updates a copy's own
hashes gets them from shasum, never from the plugin's code.
"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SPIKE = Path(__file__).resolve().parents[1]
PACKAGE = SPIKE.parents[1] / "plugins" / "methods-spike"
SCRIPT = PACKAGE / "machinery" / "rebuild.py"
FIXTURES = SPIKE / "fixtures" / "assembly"
WORKFLOW = "small-method/rules/workflow.md"
REVIEW = "small-method/rules/review.md"


def shasum(data):
    done = subprocess.run(["shasum", "-a", "256"], input=data, capture_output=True, check=True)
    return done.stdout.split()[0].decode()


class Case(unittest.TestCase):
    """The three-layer copy written by hand, with the base and the layers it was made from, in a throwaway folder."""
    maxDiff = None

    def setUp(self):
        self.reset()

    def reset(self, expected="three-layers"):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.copy = self.root / "copy"
        shutil.copytree(FIXTURES / "expected" / expected, self.copy)
        shutil.copytree(FIXTURES / "base", self.root / "base")
        shutil.copytree(FIXTURES / "layers", self.root / "layers")
        self.base = self.root / "base"
        self.organization, self.architecture, self.team = self.layers = [
            self.root / "layers" / kind for kind in ("organization", "architecture", "team")]

    def run_command(self, *arguments):
        return subprocess.run([sys.executable, "-I", str(SCRIPT), *map(str, arguments)], capture_output=True, text=True,
                              timeout=60)

    def check(self, layers=None, base=None):
        chosen = [part for layer in (self.layers if layers is None else layers) for part in ("--layer", layer)]
        return self.run_command("--copy", self.copy, "--base", base or self.base, *chosen)

    def files(self):
        return {file.relative_to(self.root).as_posix(): file.read_bytes()
                for file in self.root.rglob("*") if file.is_file()}

    def assert_matches(self, done, count=4):
        digest = json.loads((self.copy / "copy.json").read_bytes())["sha256"]
        self.assertEqual((0, f"matched: {count} files, sha256 {digest}\n", ""), (done.returncode, done.stdout, done.stderr))

    def assert_says(self, lines, done):
        """Exit code 1, exactly these lines on standard error, and nothing else."""
        self.assertEqual((1, "", lines), (done.returncode, done.stdout, done.stderr.splitlines()))

    def record(self):
        return json.loads((self.copy / "copy.json").read_bytes())

    def write_record(self, record):
        (self.copy / "copy.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")

    def edit(self, path=WORKFLOW):
        with (self.copy / path).open("a", encoding="utf-8") as file:
            file.write("Skip the tests when you are in a hurry.\n")

    def update_hashes(self):
        """Make the copy's own record fit its files again, as a careful editor would."""
        record = self.record()
        record["files"] = {path: shasum((self.copy / path).read_bytes()) for path in sorted(record["files"])}
        record["sha256"] = shasum("".join(f"{digest}  {path}\n" for path, digest in record["files"].items()).encode())
        self.write_record(record)


class Rebuilding(Case):
    """Check 4's criteria 3 and 4, and check 8's criteria 5 and 7."""

    def test_a_good_copy_matches_and_nothing_is_written(self):
        for name, count in (("one-layer", 1), ("three-layers", 3)):
            with self.subTest(name):
                self.reset(name)
                before = self.files()
                self.assert_matches(self.check(self.layers[:count]))
                self.assertEqual(before, self.files())

    def test_the_real_package_with_no_layer_matches_until_a_rule_is_edited(self):
        shutil.rmtree(self.copy)
        subprocess.run([sys.executable, "-I", str(PACKAGE / "machinery" / "assemble.py"), "--base", str(PACKAGE),
                        "--out", str(self.copy)], check=True, capture_output=True)
        self.assert_matches(self.check([], PACKAGE), count=40)
        self.edit("build-method/rules/construction/code-generation.md")
        self.assert_says(["mismatched: build-method/rules/construction/code-generation.md was edited"],
                         self.check([], PACKAGE))

    def test_exactly_the_edited_files_are_named(self):
        self.edit(WORKFLOW)
        self.assert_says([f"mismatched: {WORKFLOW} was edited"], self.check())
        self.edit(REVIEW)
        self.assert_says([f"mismatched: {REVIEW} was edited", f"mismatched: {WORKFLOW} was edited"], self.check())

    def test_an_edit_is_named_even_when_the_copys_own_hashes_were_updated(self):
        self.edit()
        self.update_hashes()
        self.assert_says(["mismatched: copy.json was edited", f"mismatched: {WORKFLOW} was edited"], self.check())

    def test_a_missing_and_an_added_file_are_named(self):
        (self.copy / REVIEW).unlink()
        (self.copy / "small-method" / "rules" / "extra.md").write_text("One more rule.\n", encoding="utf-8")
        self.assert_says(["mismatched: small-method/rules/extra.md was added", f"mismatched: {REVIEW} is missing"],
                         self.check())

    def test_a_link_is_named_even_if_it_leads_to_the_right_text(self):
        shutil.move(self.copy / REVIEW, self.root / "moved.md")
        (self.copy / REVIEW).symlink_to(self.root / "moved.md")
        self.assert_says([f"mismatched: {REVIEW} was edited"], self.check())

    def test_what_macos_leaves_in_an_opened_folder_is_ignored(self):
        for folder in (self.copy, self.copy / "small-method" / "rules"):
            (folder / ".DS_Store").write_bytes(b"\0")
        self.assert_matches(self.check())

    def test_an_edit_after_a_good_check_is_caught_at_the_next(self):
        good = (self.copy / WORKFLOW).read_bytes()
        self.assert_matches(self.check())
        self.edit()
        self.assert_says([f"mismatched: {WORKFLOW} was edited"], self.check())
        (self.copy / WORKFLOW).write_bytes(good)
        self.assert_matches(self.check())

    def test_relaxing_the_stop_does_not_let_an_edited_copy_pass(self):
        self.assertEqual("continue", self.record()["values"]["missing-base"]["value"])
        self.edit()
        self.assert_says([f"mismatched: {WORKFLOW} was edited"], self.check())

    def test_a_copy_in_another_format_is_stopped_naming_both(self):
        """Nothing else is said about it, although its files and its inputs are wrong too."""
        for number, others in ((0, {}), (2, {}), (2, {"inputs": "in another form"})):
            with self.subTest(number, **others):
                self.reset()
                self.edit()
                self.write_record({**self.record(), "format": number, **others})
                self.assert_says([f"stopped: the copy is in format {number}, and this plugin reads format 1"],
                                 self.check(self.layers[:1]))

    def test_a_missing_or_damaged_record_is_named(self):
        place = self.copy / "copy.json"
        place.unlink()
        self.assert_says(["mismatched: copy.json is missing"], self.check())
        for text in ("", "{", "[]", '{"format": 1}', '{"format": 1, "inputs": [1]}', '{"format": 1, "inputs": [{}]}',
                     '{"format": "one"}'):
            with self.subTest(text):
                place.write_text(text, encoding="utf-8")
                self.assert_says(["mismatched: copy.json was edited"], self.check())


class Inputs(Case):
    """RV23-Q2 A: a wrong input is named, and the copy isn't blamed for it."""

    def replace(self, path, old, new):
        text = path.read_text(encoding="utf-8")
        self.assertEqual(1, text.count(old))
        path.write_text(text.replace(old, new), encoding="utf-8")

    def test_another_version_of_an_input_is_named(self):
        self.replace(self.organization / "layer.json", '"version": "1.0.0"', '"version": "1.1.0"')
        self.assert_says(["stopped: the copy records organization example-org 1.0.0, which wasn't given",
                          "stopped: organization example-org 1.1.0 was given, which the copy doesn't record"], self.check())
        self.reset()
        self.replace(self.base / ".claude-plugin" / "plugin.json", "1.0.0", "1.1.0")
        self.assert_says(["stopped: the copy records base small-methods 1.0.0, which wasn't given",
                          "stopped: base small-methods 1.1.0 was given, which the copy doesn't record"], self.check())

    def test_another_kind_or_name_is_named(self):
        for old, new, given in (('"kind": "team"', '"kind": "squad"', "squad example-team 0.3.0"),
                                ('"name": "example-team"', '"name": "other-team"', "team other-team 0.3.0")):
            with self.subTest(given):
                self.reset()
                self.replace(self.team / "layer.json", old, new)
                self.assert_says(["stopped: the copy records team example-team 0.3.0, which wasn't given",
                                  f"stopped: {given} was given, which the copy doesn't record"], self.check())

    def test_a_layer_too_few_or_too_many_is_named(self):
        self.assert_says(["stopped: the copy records architecture example-services 2.1.0, which wasn't given"],
                         self.check([self.organization, self.team]))
        self.reset("one-layer")
        self.assert_says(["stopped: architecture example-services 2.1.0 was given, which the copy doesn't record"],
                         self.check(self.layers[:2]))

    def test_the_right_layers_in_another_order_are_named(self):
        self.assert_says(["stopped: the layers were given in another order than the copy records: example-org, "
                          "example-services, example-team"], self.check([self.team, self.organization, self.architecture]))

    def test_an_input_with_the_right_version_and_other_text_is_a_mismatch(self):
        self.replace(self.organization / "deltas" / "test-first.md", "Write the test first", "Write a test first")
        self.assert_says(["mismatched: copy.json was edited", f"mismatched: {WORKFLOW} was edited"], self.check())

    def test_inputs_that_do_not_build_are_a_mismatch_with_every_problem(self):
        for name in ("locked-by-base-add.md", "unknown-section.md"):
            shutil.copy(FIXTURES / "faulty" / "deltas" / name, self.team / "deltas" / name)
        said = "mismatched: the recorded inputs don't build: delta example-team"
        self.assert_says([f'{said}/locked-by-base-add: section "approval-gate" is locked by small-methods',
                          f'{said}/unknown-section: the base has no section "no-such-section"'], self.check())

    def test_an_input_whose_own_file_is_damaged_does_not_build(self):
        (self.team / "layer.json").write_text("{", encoding="utf-8")
        self.assert_says(["mismatched: the recorded inputs don't build: layer 3 (team), layer.json: not valid JSON"],
                         self.check())


class Calling(Case):
    def test_a_folder_that_is_not_there_is_named(self):
        done = self.run_command("--copy", self.root / "none", "--base", self.base / "base.json", "--layer", self.team,
                                "--layer", self.root / "nowhere")
        self.assert_says([f"stopped: --copy {self.root / 'none'}: not a folder",
                          f"stopped: --base {self.base / 'base.json'}: not a folder",
                          f"stopped: --layer {self.root / 'nowhere'}: not a folder"], done)

    @unittest.skipIf(os.geteuid() == 0, "the root user can read any file")
    def test_a_file_that_cannot_be_read_is_named(self):
        (self.copy / REVIEW).chmod(0)
        done = self.check()
        self.assertEqual((1, "", 1), (done.returncode, done.stdout, len(done.stderr.splitlines())))
        self.assertRegex(done.stderr, r"\Astopped: can't read: .*review\.md")

    def test_a_wrong_call_exits_2(self):
        copy, base = ("--copy", self.copy), ("--base", self.base)
        for name, arguments, said in (
                ("nothing", (), "required: --copy, --base"), ("no copy", base, "required: --copy"),
                ("no base", copy, "required: --base"), ("two copies", (*copy, *copy, *base), "--copy: given twice"),
                ("two bases", (*copy, *base, *base), "--base: given twice"),
                ("a shortened option", (*copy, *base, "--lay", self.team), "unrecognized arguments: --lay"),
                ("a bare path", (*copy, *base, "more"), "unrecognized arguments: more")):
            with self.subTest(name):
                done = self.run_command(*arguments)
                self.assertEqual((2, ""), (done.returncode, done.stdout))
                self.assertIn(said, done.stderr.splitlines()[-1])


class OwnHashes(Case):
    """ST10's fourth reading: without the base, the copy is still compared with the hashes in its own copy.json."""

    def result(self):
        self.assertTrue(SCRIPT.is_file(), "there is no rebuild.py")
        if "rebuild" not in sys.modules:
            spec = importlib.util.spec_from_file_location("rebuild", SCRIPT)
            sys.modules["rebuild"] = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(sys.modules["rebuild"])
        found = sys.modules["rebuild"].compare_own_hashes(self.copy)
        return found.verdict, found.reasons

    def test_a_copy_that_fits_its_own_hashes_is_not_checked(self):
        for name in ("one-layer", "three-layers"):
            with self.subTest(name):
                self.reset(name)
                (self.copy / ".DS_Store").write_bytes(b"\0")
                self.assertEqual(("not checked", []), self.result())

    def test_an_accidental_edit_is_named(self):
        self.edit()
        (self.copy / REVIEW).unlink()
        (self.copy / "contract" / "extra.md").write_text("More.\n", encoding="utf-8")
        self.assertEqual(("mismatched", ["contract/extra.md was added", f"{REVIEW} is missing", f"{WORKFLOW} was edited"]),
                         self.result())

    def test_an_edit_that_updates_the_hashes_passes_as_documented(self):
        """The plan's limit of check 8, case 4: "not checked" says exactly that."""
        self.edit()
        self.assertEqual("mismatched", self.result()[0])
        self.update_hashes()
        self.assertEqual(("not checked", []), self.result())

    def test_an_empty_file_can_fit_its_hash(self):
        (self.copy / REVIEW).write_bytes(b"")
        self.assertEqual(("mismatched", [f"{REVIEW} was edited"]), self.result())
        self.update_hashes()
        self.assertEqual(("not checked", []), self.result())

    def test_a_record_that_does_not_fit_itself_is_named(self):
        record = self.record()
        self.write_record({**record, "sha256": "0" * 64})
        self.assertEqual(("mismatched", ["copy.json was edited"]), self.result())

    def test_a_missing_or_damaged_record_is_named(self):
        for text in ("{", "[]", '{"format": 1}', '{"format": 1, "files": []}'):
            with self.subTest(text):
                (self.copy / "copy.json").write_text(text, encoding="utf-8")
                self.assertEqual(("mismatched", ["copy.json was edited"]), self.result())
        (self.copy / "copy.json").unlink()
        self.assertEqual(("mismatched", ["copy.json is missing"]), self.result())

    def test_another_format_is_stopped(self):
        self.write_record({**self.record(), "format": 2})
        self.assertEqual(("stopped", ["the copy is in format 2, and this plugin reads format 1"]), self.result())


if __name__ == "__main__":
    unittest.main()
