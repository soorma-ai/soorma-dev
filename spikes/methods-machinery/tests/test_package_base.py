# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for the real package as a base: its version, its base.json, its contract's place and the tokens in its rules.

They run the assembly command on plugins/methods-spike as it is in the working tree. Expected hashes come from
shasum and git, and expected values from D8g, D8p, session-start.md and contract-and-sessions.md, never from assemble.py.
"""

import json
import re
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

SPIKE = Path(__file__).resolve().parents[1]
PACKAGE = SPIKE.parents[1] / "plugins" / "methods-spike"
RULES = PACKAGE / "skills" / "build-method" / "rules"
SOURCE = "https://github.com/soorma-ai/soorma-dev"
VALUES = {"build-method-name": "AI-DLC", "build-docs-folder": "aidlc-docs", "build-state-file": "aidlc-state.md",
          "missing-base": "stop", "base-source": SOURCE,
          "prd-path": "aiprd-docs/{initiative}/requirements/prd.md", "prd-tag": "prd-{initiative}-v{version}",
          "prd-kinds": "plane, tenant-agentic-system, generic", "brief-folder": "backlog",
          "build-sequence": "aiprd-docs/build-sequence.md", "engineering-name": "engineering AI-DLC",
          "gap-label": "spec-gap", "gap-title": "Specification gap from build: {summary} ({GAP ids})",
          "global-ids": "OB-n, I1 to I11"}
OTHERS = {"build-method-name": "Example Flow", "build-docs-folder": "build-notes", "build-state-file": "progress.md",
          "missing-base": "continue", "base-source": "../a-mirror",
          "prd-path": "specs/{initiative}/spec.md", "prd-tag": "{initiative}/{version}", "prd-kinds": "service, library",
          "brief-folder": "slices", "build-sequence": "specs/order.md", "engineering-name": "the build",
          "gap-label": "open-point", "gap-title": "Open point: {summary} ({GAP ids})", "global-ids": "X-n"}
CONTRACT_FILES = ["contract/contract.md", "contract/templates/prd-header.md", "contract/templates/slice-brief.md"]

# The rules as they were at cef2911, before any token (T-2 A). From
# `git ls-tree -r cef2911:plugins/methods-spike/skills/build-method/rules`. CI's clone doesn't hold that commit.
# Block S2v respelled six of them in US English, in 18 places: question-format-guide.md, build-and-test.md,
# qa-test-cases.md, soorma-platform-invariants.md, prd-gap-classification.md and prd-intake.md. Each has the hash of its
# text at cef2911 with those words respelled (U-1 C): `git show cef2911:<path>`, the words changed with sed, then
# `git hash-object --stdin`. assemble.py had no part in it.
# When a block changes a file's text, the file leaves this list, or gets a hash made in the same way.
AS_AT_CEF2911 = """\
4897c3b5a821349cc98de4c77c989dddcb75a8c4  common/artifact-durability.md
c05ae6e78bd9accfc1d0c5160b0ccf0f22194536  common/ascii-diagram-standards.md
934157075c028dfcefbe33eadbc3dbfdc2f57a33  common/content-validation.md
c4af491667634e76513b1a0e21c7c8b44f15dc72  common/depth-levels.md
8954819f68bbd0bf694c6225a4e76d43263fe185  common/error-handling.md
bc66a39ddcd4734408eae07ec3bb131d52ff9a57  common/overconfidence-prevention.md
94c2e24be543ff4ef7120b507f93fe8e3d84b21c  common/process-overview.md
25e5b3c19bf561a18e9113b8a39ef9bddf9e479c  common/question-format-guide.md
0bad9016de8fb8568a0bf802a6caeacf4ce2158c  common/session-continuity.md
260953b657de7a03ab68469d4345cfdd48c427be  common/terminology.md
c958e0055b9b3772ea06555939f6df8edf506603  common/welcome-message.md
a397c7c74f27318f07d32e07130340d3114fcb1b  common/workflow-changes.md
6ab6e34190b89f7fdaa67c85f0fd21809eafa2ef  construction/build-and-test.md
34fa5599887352b6c92a6aa7756136d520dd23c2  construction/code-generation.md
7a7c373121b9a40036c771a0d2f1ffee284cbf4b  construction/functional-design.md
31362f0895312ec5ad347cbcbd1ae4403838cf91  construction/infrastructure-design.md
6c73249771fac9e1d072dd04a0b09366863c2eb6  construction/nfr-design.md
6096396dd27d36b7973a4f7663318f3e4dd3f235  construction/nfr-requirements.md
251dff692908d7b8b5fa77246b2c74fd08ee8e0b  extensions/pr-checkpoint/pr-checkpoint.md
5de1f9af10690dec11b36e46a0b4d03d03878ca3  extensions/pr-checkpoint/pr-checkpoint.opt-in.md
e100f3b70f4d6ff6cf6426a5da20762569a0c4f8  extensions/qa-test-cases/qa-test-cases.md
deb76409ed2d1c526ad6d64f9a717348c351bfbb  extensions/qa-test-cases/qa-test-cases.opt-in.md
3314b3ef41ad0adbc5c307eac465c438d6718193  extensions/security/baseline/security-baseline.md
e83b9f4ac88f7f8edccec8ca865af48a0518e73d  extensions/security/baseline/security-baseline.opt-in.md
a5897fe204ea26ab2eff861a4c20046ce221e0c2  extensions/soorma-platform-invariants/soorma-platform-invariants.md
7b69d964bcd77f55a682a7611361ae5a144051d0  extensions/soorma-platform-invariants/soorma-platform-invariants.opt-in.md
9519d8a5c4793c1c067701b760957443dd33dbbf  extensions/tickets/tickets.md
5e500d12ef209ceb6a4dda6a8775ffb2c82d86e8  extensions/tickets/tickets.opt-in.md
46e4d1b5e233c8eaf82ab25bcb835abe647af0cf  inception/application-design.md
50481f614c5356d138417d729eb8ce4ccdb51a0e  inception/prd-gap-classification.md
c15d7a9eab6d75dd3066e5f2d9ba23d6d10a9b0e  inception/prd-intake.md
75c011c0c3400c11c409772dd5283c302db8be38  inception/requirements-analysis.md
01662a636c84dff512ef946dde4ce20ae0a2438a  inception/reverse-engineering.md
bde90793ee65b34d3f77bce89710189aaf931270  inception/units-generation.md
a156e37fdd8a0bfad2788d0baabf4934d5c326a3  inception/user-stories.md
c06422c399dd016db256319e3c04eec8c8539693  inception/workflow-planning.md
5be2958e2afe63c8d67b62d09f91d84538459e01  inception/workspace-detection.md
50d858f97a2875f82ebf9e293e616df87161e0ff  operations/operations.md
d39ca9d5206cd6291bb9a12ffbdbfd8da0870360  workflow.md
"""

# A name inside a PRD's value, which isn't the method's name (N-1 A, until slice 3's contract defines it).
OWNER = "engineering AI-DLC"
# What stays when the names change: N-1 A, and the four that N-5 A lists. By hand, from the rules as at cef2911.
LONG = "AI-Driven Development Life Cycle"
STAYS = {
    "common/artifact-durability.md": {"soorma-aidlc": 2, ".aidlc-rule-details": 1},
    "common/question-format-guide.md": {OWNER: 1},
    "common/terminology.md": {LONG: 1},
    "common/welcome-message.md": {LONG: 1},
    "extensions/pr-checkpoint/pr-checkpoint.md": {"aidlc": 2},  # the branch prefix
    "inception/prd-intake.md": {OWNER: 1},
    "inception/workspace-detection.md": {"soorma-aidlc": 6},
    "workflow.md": {"soorma-aidlc": 5},
}
THIRD_PARTY = "aidlc-workflows"  # once in every file, in its second line
# The fixture organization's layer, and what its deltas say, word for word as decided (Q-1 A, in names-and-fixtures.md).
ORGANIZATION = SPIKE / "fixtures" / "repositories" / "organization" / "methods" / "layers" / "example-org"
TESTS_FIRST = ("- [ ] **Tests first**: in the plan, put each unit testing step before the generation step it tests. The tests "
               "are written first, and are seen to fail before the code exists.\n")
OPENING = ("Welcome. This is {{build-method-name}}, as our organization uses it. I'll guide you through it step by step, and "
           "nothing goes ahead without your approval.\n")
DATES = "**Dates in documents**: write every date as YYYY-MM-DD.\n"
# The three base: anchors of the rules (T-3 A): each one's file and ID, the line before it, its first line and its last
# line, by how they begin, and the line after it. By hand, from section 1 of names-and-fixtures.md and the rules.
ANCHORS = {
    "common/content-validation.md": ("error-prevention", "### Error Prevention Rules",
                                     "1. **Always validate before", "4. **Test syntax**", ""),
    "common/welcome-message.md": ("welcome-opening", "", "I'll guide you through an adaptive",
                                  "I'll guide you through an adaptive", ""),
    "construction/code-generation.md": ("code-plan-steps", "## Step 2: Create Detailed Unit Code Generation Plan",
                                        "- [ ] Read workspace root and project type", "- [ ] When this unit changes", ""),
}
LIKE_A_NAME = re.compile(rf"{OWNER}|{LONG}|[\w.-]*ai[ _-]?dlc[\w.-]*", re.I)


def shasum(folder, paths):
    """What shasum -a 256 prints for these files: one line each, sorted by path."""
    return subprocess.run(["shasum", "-a", "256", *sorted(paths)], cwd=folder, capture_output=True, check=True).stdout


def shasum_of(data):
    return subprocess.run(["shasum", "-a", "256"], input=data, capture_output=True, check=True).stdout.split()[0].decode()


def contract_with(values):
    """The package's contract, with these typed values in place of its tokens."""
    text = (PACKAGE / "contract" / "contract.md").read_text(encoding="utf-8")
    for name, value in values.items():
        text = text.replace("{{" + name + "}}", value)
    return text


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

    def check_default_copy(self):
        """Build the copy with no layer, and confirm that the rules are those of cef2911, six of them respelled (U-1 C).

        Git makes the hashes.
        """
        copy = self.check_built()
        expected = {path: digest for digest, path in (line.split("  ") for line in AS_AT_CEF2911.splitlines())}
        folder = self.root / "copy" / "build-method" / "rules"
        paths = [path for path in sorted(files_in(folder)) if path in expected]
        made = subprocess.run(["git", "hash-object", "--no-filters", "--stdin-paths"], input="\n".join(paths), cwd=folder,
                              capture_output=True, text=True, check=True).stdout.split()
        self.assertEqual(expected, dict(zip(paths, made)))
        return copy

    def test_with_no_layer_every_rule_file_is_as_it_was_before_the_tokens(self):
        """T-2 A."""
        copy = self.check_default_copy()
        rules = {f"build-method/rules/{path}" for path in files_in(RULES)}
        self.assertEqual(39, len(rules))
        self.assertEqual({*rules, *CONTRACT_FILES, "copy.json"}, set(copy))
        self.assertEqual(contract_with(VALUES), copy["contract/contract.md"].decode())

    def test_with_other_values_the_names_change_and_nothing_else(self):
        """Assembly's criterion 8. The expected text is the confirmed copy, with the names replaced here.

        The contract's own values are in the contract only, until the rules point there.
        """
        default = self.check_default_copy()
        (self.root / "copy").rename(self.root / "default")
        copy = self.check_built(self.layer("organization", OTHERS))
        self.assertEqual(set(default), set(copy))
        self.assertEqual(contract_with(OTHERS), copy["contract/contract.md"].decode())
        for path in sorted(set(default) - {"copy.json", "contract/contract.md"}):
            with self.subTest(path):
                kept = default[path].decode().split(OWNER)
                for name in ("build-method-name", "build-docs-folder", "build-state-file"):
                    kept = [part.replace(VALUES[name], OTHERS[name]) for part in kept]
                self.assertEqual(OWNER.join(kept), copy[path].decode())

    def test_only_the_listed_names_stay_when_the_values_change(self):
        """Assembly's criterion 8: no token, and no name or path that should have been one."""
        copy = self.check_built(self.layer("organization", OTHERS))
        found = {path: Counter(LIKE_A_NAME.findall(data.decode())) for path, data in copy.items()
                 if path.startswith("build-method/")}
        self.assertEqual({f"build-method/rules/{path}": Counter({THIRD_PARTY: 1, **STAYS.get(path, {})})
                          for path in files_in(RULES)}, found)
        self.assertEqual([], [path for path, data in copy.items() if b"{{" in data])

    def test_the_rules_have_one_anchor_in_each_of_three_files(self):
        """T-3 A."""
        found = {}
        for path, data in files_in(RULES).items():
            lines = data.decode().splitlines()
            if places := [number for number, line in enumerate(lines) if "<!-- base:" in line]:
                found[path] = [lines[number] for number in places]
                with self.subTest(path):
                    self.assertIn(path, ANCHORS)
                    self.assertEqual(2, len(places))
                    first, last = places
                    around = [lines[number] for number in (first - 1, first + 1, last - 1, last + 1)]
                    for expected, line in zip(ANCHORS[path][1:], around):
                        self.assertEqual(expected, line[:len(expected)] if expected else line)
        self.assertEqual({path: [f"<!-- base:begin id={anchor} mode=default -->", f"<!-- base:end id={anchor} -->"]
                          for path, (anchor, *_) in ANCHORS.items()}, found)

    def test_the_anchors_leave_no_trace_in_a_copy(self):
        """The hashes say so for the copy with no layer, and this says it for both copies."""
        anchored = [path for path, data in files_in(RULES).items() if b"base:begin" in data]
        self.assertEqual(sorted(ANCHORS), sorted(anchored))
        plain = self.check_default_copy()
        (self.root / "copy").rename(self.root / "default")
        for name, copy in {"no layer": plain, "the organization's": self.check_built(ORGANIZATION)}.items():
            with self.subTest(copy=name):
                self.assertEqual([], [path for path, data in copy.items() if re.search(rb"base:\s*(begin|end)", data)])

    def test_the_organizations_deltas_have_the_decided_texts(self):
        """Q-1 A. The name in the greeting is a token, so that it follows the organization's own value."""
        texts = {"dates": DATES, "opening": OPENING, "test-first": TESTS_FIRST}
        files = files_in(ORGANIZATION)
        self.assertEqual({"layer.json", *(f"deltas/{name}.md" for name in texts)}, set(files))
        for name, text in texts.items():
            with self.subTest(delta=name):
                self.assertEqual(text, files[f"deltas/{name}.md"].decode().split("---\n", 2)[2])

    def test_each_delta_stands_in_its_place_and_all_other_text_is_as_without_the_layer(self):
        """The expected text is the confirmed copy with no layer. The names and the deltas are put in here, by hand."""
        def delta(name, operation, target, text):
            return (f"<!-- delta:begin layer=example-org name={name} operation={operation} target={target} -->\n{text}"
                    f"<!-- delta:end layer=example-org name={name} -->\n")

        def put(path, place, new):
            path = f"build-method/rules/{path}"
            self.assertEqual(1, expected[path].count(place), f"{path} doesn't have this place once: {place}")
            expected[path] = expected[path].replace(place, new)

        default = self.check_default_copy()
        (self.root / "copy").rename(self.root / "default")
        expected = {}
        for path in set(default) - {"copy.json"}:
            parts = default[path].decode().split(OWNER)
            for name in ("build-method-name", "build-docs-folder", "build-state-file"):
                parts = [part.replace(VALUES[name], OTHERS[name]) for part in parts]
            expected[path] = OWNER.join(parts)
        put("construction/code-generation.md", "\n\n## Step 3: Include Unit Generation Context\n",
            "\n" + delta("test-first", "tighten", "code-plan-steps", TESTS_FIRST)
            + "\n## Step 3: Include Unit Generation Context\n")
        put("common/welcome-message.md", "I'll guide you through an adaptive software development workflow that intelligently "
            "tailors itself to your specific needs.\n",
            delta("opening", "replace", "welcome-opening", OPENING.replace("{{build-method-name}}", "Example Flow")))
        rule = "4. **Test syntax**: Validate complex content structures\n"
        put("common/content-validation.md", rule, rule + delta("dates", "add", "error-prevention", DATES))
        copy = self.check_built(ORGANIZATION)
        self.assertEqual({*expected, "copy.json"}, set(copy))
        for path in sorted(expected):
            with self.subTest(path):
                self.assertEqual(expected[path], copy[path].decode())

    def test_the_record_lists_the_replacement_and_the_organizations_four_values(self):
        """Q-2 A and Q-4 A: the layer leaves every other value alone, so the package's own defaults hold."""
        record = json.loads(self.check_built(ORGANIZATION)["copy.json"])
        self.assertEqual([{"layer": "example-org", "name": "opening", "target": "welcome-opening"}], record["replacements"])
        theirs = {"build-method-name": "Example Flow", "build-docs-folder": "build-notes",
                  "build-state-file": "progress.md", "base-source": "../base"}
        self.assertEqual({**{name: {"value": value, "from": "methods-spike"} for name, value in VALUES.items()},
                          **{name: {"value": value, "from": "example-org"} for name, value in theirs.items()}},
                         record["values"])
        layer = json.loads((ORGANIZATION / "layer.json").read_text(encoding="utf-8"))
        self.assertEqual({name: {"value": value, "lock": False} for name, value in theirs.items()}, layer["values"])
        self.assertNotIn("locks", layer)  # No layer comes below this one, so it has nothing to lock.
        self.assertEqual({"kind": "organization", "name": "example-org", "version": "1.0.0",
                          "sha256": shasum_of(shasum(ORGANIZATION, files_in(ORGANIZATION)))}, record["inputs"][1])

    def test_the_record_gives_the_package_the_contract_and_the_hashes(self):
        copy = self.check_built()
        record = json.loads(copy.pop("copy.json"))
        listed = shasum(self.root / "copy", copy)
        read = [".claude-plugin/plugin.json", "base.json", *CONTRACT_FILES,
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

    def test_an_organization_can_set_every_value(self):
        """D8g: the method's folder and state file are among them."""
        record = json.loads(self.check_built(self.layer("organization", OTHERS))["copy.json"])
        self.assertEqual({name: {"value": value, "from": "example-organization"} for name, value in OTHERS.items()},
                         record["values"])

    def check_refused(self, kind, values, problems):
        done = self.build(self.layer(kind, values))
        self.assertEqual((1, [f"layer example-{kind}: sets {problem}" for problem in problems]),
                         (done.returncode, done.stderr.splitlines()))

    def test_a_team_can_set_only_the_methods_name_and_the_stop(self):
        """D8g keeps folders and state files from teams. D8p lets a team relax the stop."""
        only = "which only these kinds of layer may set: organization"
        self.check_refused("team", OTHERS, [
            f'"build-docs-folder", {only}', f'"build-state-file", {only}', f'"base-source", {only}', f'"prd-path", {only}',
            f'"prd-tag", {only}', f'"prd-kinds", {only}, architecture', f'"brief-folder", {only}',
            f'"build-sequence", {only}', f'"engineering-name", {only}', f'"gap-label", {only}', f'"gap-title", {only}',
            f'"global-ids", {only}, architecture'])

    def test_an_architecture_can_set_only_the_stop_the_kinds_and_the_global_ids(self):
        """D8b takes a PRD's kinds and the global IDs from architecture deltas."""
        only = "which only these kinds of layer may set: organization"
        self.check_refused("architecture", OTHERS, [
            f'"build-method-name", {only}, team', f'"build-docs-folder", {only}', f'"build-state-file", {only}',
            f'"base-source", {only}', f'"prd-path", {only}', f'"prd-tag", {only}', f'"brief-folder", {only}',
            f'"build-sequence", {only}', f'"engineering-name", {only}', f'"gap-label", {only}', f'"gap-title", {only}'])

    def test_the_stop_can_only_stop_or_continue(self):
        self.check_refused("organization", {"missing-base": "wait"}, [
            '"missing-base" to "wait", which isn\'t one of its allowed values: stop, continue'])

    def test_the_contract_gives_the_records_form_field_by_field(self):
        """ST7 A, in HC-4's fixed form: name, values, required or optional, writer, reader."""
        place = PACKAGE / "contract" / "contract.md"
        self.assertTrue(place.is_file(), "the package has no contract")
        text = place.read_text(encoding="utf-8").partition("\n## The provenance record\n")[2].partition("\n## ")[0]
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
