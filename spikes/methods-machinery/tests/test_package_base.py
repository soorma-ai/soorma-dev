# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for the real package as a base: its version, its base.json and its stub contract.

They run the assembly command on plugins/methods-spike as it is in the working tree. Expected hashes come from
shasum, and expected values from D8g, D8p and session-start.md, never from assemble.py.
"""

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SPIKE = Path(__file__).resolve().parents[1]
PACKAGE = SPIKE.parents[1] / "plugins" / "methods-spike"
RULES = PACKAGE / "skills" / "build-method" / "rules"
SOURCE = "https://github.com/soorma-ai/soorma-dev"
VALUES = {"build-method-name": "AI-DLC", "build-docs-folder": "aidlc-docs", "build-state-file": "aidlc-state.md",
          "missing-base": "stop", "base-source": SOURCE}
OTHERS = {"build-method-name": "Example Flow", "build-docs-folder": "build-notes", "build-state-file": "progress.md",
          "missing-base": "continue", "base-source": "../a-mirror"}


def shasum(folder, paths):
    """What shasum -a 256 prints for these files: one line each, sorted by path."""
    return subprocess.run(["shasum", "-a", "256", *sorted(paths)], cwd=folder, capture_output=True, check=True).stdout


def shasum_of(data):
    return subprocess.run(["shasum", "-a", "256"], input=data, capture_output=True, check=True).stdout.split()[0].decode()


def files_in(folder):
    return {file.relative_to(folder).as_posix(): file.read_bytes() for file in folder.rglob("*") if file.is_file()}


class PackageBase(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def build(self, *layers):
        """The finished command, building the real package with these layers."""
        chosen = [part for layer in layers for part in ("--layer", str(layer))]
        return subprocess.run([sys.executable, "-I", str(PACKAGE / "machinery" / "assemble.py"), "--base", str(PACKAGE),
                               *chosen, "--out", str(self.root / "copy")], capture_output=True, text=True, timeout=60)

    def check_built(self, *layers):
        done = self.build(*layers)
        self.assertEqual((0, ""), (done.returncode, done.stderr))
        return files_in(self.root / "copy")

    def layer(self, kind, values):
        """A layer of this kind for the package's version 0.1.0, which sets these values and nothing else."""
        folder = self.root / kind
        folder.mkdir()
        (folder / "layer.json").write_text(json.dumps({
            "kind": kind, "name": f"example-{kind}", "version": "1.0.0", "base": "methods-spike 0.1.0",
            "values": {name: {"value": value, "lock": False} for name, value in values.items()}}), encoding="utf-8")
        return folder

    def test_with_no_layer_every_rule_file_comes_out_as_it_went_in(self):
        copy = self.check_built()
        rules = {f"build-method/rules/{path}": data for path, data in files_in(RULES).items()}
        self.assertEqual(39, len(rules))
        self.assertEqual({*rules, "contract/contract.md", "copy.json"}, set(copy))
        self.assertEqual([], [path for path, data in rules.items() if copy[path] != data])
        self.assertEqual((PACKAGE / "contract" / "contract.md").read_bytes(), copy["contract/contract.md"])

    def test_the_record_gives_the_package_the_contract_and_the_hashes(self):
        copy = self.check_built()
        record = json.loads(copy.pop("copy.json"))
        listed = shasum(self.root / "copy", copy)
        read = [".claude-plugin/plugin.json", "base.json", "contract/contract.md",
                *(f"skills/build-method/rules/{path}" for path in files_in(RULES))]
        self.assertEqual([{"kind": "base", "name": "methods-spike", "version": "0.1.0",
                           "sha256": shasum_of(shasum(PACKAGE, read))}], record["inputs"])
        self.assertEqual("0.1", record["contract"])
        self.assertEqual({path: digest for digest, path in (line.split("  ") for line in listed.decode().splitlines())},
                         record["files"])
        self.assertEqual(shasum_of(listed), record["sha256"])

    def test_the_values_have_todays_names_and_paths_as_defaults(self):
        record = json.loads(self.check_built()["copy.json"])
        self.assertEqual({name: {"value": value, "from": "methods-spike"} for name, value in VALUES.items()},
                         record["values"])

    def test_an_organisation_can_set_every_value(self):
        """D8g: the method's folder and state file are among them."""
        record = json.loads(self.check_built(self.layer("organisation", OTHERS))["copy.json"])
        self.assertEqual({name: {"value": value, "from": "example-organisation"} for name, value in OTHERS.items()},
                         record["values"])

    def check_refused(self, kind, values, problems):
        done = self.build(self.layer(kind, values))
        self.assertEqual((1, [f"layer example-{kind}: sets {problem}" for problem in problems]),
                         (done.returncode, done.stderr.splitlines()))

    def test_a_team_can_set_only_the_methods_name_and_the_stop(self):
        """D8g keeps folders and state files from teams. D8p lets a team relax the stop."""
        self.check_refused("team", OTHERS, [
            f'"{name}", which only these kinds of layer may set: organisation'
            for name in ("build-docs-folder", "build-state-file", "base-source")])

    def test_an_architecture_can_set_only_the_stop(self):
        only = "which only these kinds of layer may set: organisation"
        self.check_refused("architecture", OTHERS, [
            f'"build-method-name", {only}, team', f'"build-docs-folder", {only}', f'"build-state-file", {only}',
            f'"base-source", {only}'])

    def test_the_stop_can_only_stop_or_continue(self):
        self.check_refused("organisation", {"missing-base": "wait"}, [
            '"missing-base" to "wait", which isn\'t one of its allowed values: stop, continue'])

    def test_the_contract_gives_the_records_form_field_by_field(self):
        """ST7 A, in HC-4's fixed form: name, values, required or optional, writer, reader."""
        place = PACKAGE / "contract" / "contract.md"
        self.assertTrue(place.is_file(), "the package has no contract")
        text = place.read_text(encoding="utf-8")
        rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in text.splitlines() if line.startswith("|")]
        self.assertEqual(["Field", "Values", "Required", "Writer", "Reader"], rows[0])
        fields = ["start", "plugin", "copy", "contract", "input", "rebuild"]
        self.assertEqual([f"`{name}`" for name in fields], [row[0] for row in rows[2:]])
        self.assertEqual([], [row for row in rows if len(row) != 5 or not all(row)])
        example = re.search(r"```text\n(.*?)```", text, re.S)[1].splitlines()
        self.assertEqual("Methods provenance, contract 0.1", example[0])
        self.assertEqual(fields, list(dict.fromkeys(line.partition(": ")[0] for line in example[1:])))


if __name__ == "__main__":
    unittest.main()
