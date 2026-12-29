# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for the session's start: hooks/session_start.py, with machinery/provenance.py behind it.

The hook runs as Claude Code runs it: a process, with the event on standard input and the documented environment
variables. Every repository is made in a throwaway folder, and no test uses the network. The expected records are
worked out here, from git and shasum. The base is the small one, under this plugin's name.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SPIKE = Path(__file__).resolve().parents[1]
PACKAGE = SPIKE.parents[1] / "plugins" / "methods-spike"
FIXTURES = SPIKE / "fixtures" / "assembly"
STARTS = ("startup", "resume", "clear", "compact", "fork")
SESSION = "11111111-2222-3333-4444-555555555555"
OTHER = "66666666-7777-8888-9999-000000000000"
CAP = 10_000  # characters that Claude Code takes from a hook (code.claude.com/docs, hooks)
QUIET = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
LAYERS = {"organization": "example-org", "architecture": "example-services", "team": "example-team"}
VERSIONS = {"example-org": "1.0.0", "example-services": "2.1.0", "example-team": "0.3.0"}
RULE = "small-method/rules/workflow.md"
OFFER = "methods-spike:build-method"
NO_METHOD = "No method can run in this session"
world = None  # the repositories that every test starts from, made once


def git(folder, *arguments):
    """Git's output, with none of the person's own settings."""
    return subprocess.run(
        ["git", "-c", "user.name=Example", "-c", "user.email=person@localhost", *arguments], cwd=folder,
        env={**os.environ, **QUIET}, capture_output=True, text=True, check=True).stdout.strip()


def commit(folder, *tags):
    if not (folder / ".git").exists():
        git(folder, "init", "-q")
    git(folder, "add", "-A")
    git(folder, "commit", "-q", "--allow-empty", "-m", "A change")
    for tag in tags:
        git(folder, "tag", tag)


def shasum(folder):
    """The hash that a copy's copy.json should give: shasum's, of what shasum prints for every other file."""
    paths = sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file() and p.name != "copy.json")
    listed = subprocess.run(["shasum", "-a", "256", *paths], cwd=folder, capture_output=True, check=True).stdout
    return subprocess.run(["shasum", "-a", "256"], input=listed, capture_output=True, check=True).stdout.split()[0].decode()


def replace_in(place, old, new):
    text = place.read_text(encoding="utf-8")
    assert old in text, f"{place.name} has no {old!r}"
    place.write_text(text.replace(old, new), encoding="utf-8")


def change_json(place, change):
    data = json.loads(place.read_text(encoding="utf-8"))
    change(data)
    place.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def make_world(root):
    """The base's repository, an organization's with a copy, the installed plugin, and a team's code repository."""
    base = root / "methods-base" / "plugins" / "methods-spike"
    shutil.copytree(FIXTURES / "base", base)
    replace_in(base / ".claude-plugin" / "plugin.json", "small-methods", "methods-spike")
    replace_in(base / "contract" / "contract.md", "version: 0.1", "version: 0.7")
    change_json(base / "base.json", lambda data: data["values"].update(
        {"base-source": {"default": "../methods-base", "lock": False, "set-by": ["organization"]}}))
    commit(root / "methods-base", "methods-spike-v1.0.0")
    for kind, name in LAYERS.items():
        shutil.copytree(FIXTURES / "layers" / kind, root / "all-layers" / name)
        for place in (root / "all-layers" / name).rglob("*"):
            if place.is_file():
                place.write_text(place.read_text(encoding="utf-8").replace("small-methods", "methods-spike"),
                                 encoding="utf-8")
    shutil.copytree(PACKAGE, root / "installed" / "methods-spike",
                    ignore=shutil.ignore_patterns("__pycache__", "rules", "tests"))
    release(root, "v1.0.0")
    (root / "service").mkdir()
    write_settings(root)
    commit(root / "service")


def release(root, *tags, layers=("example-org",), values=None, change=lambda methods: None):
    """Build a copy with these layers and release it. `values` gives each layer's missing-base and its lock."""
    methods = root / "example-methods" / "methods"
    shutil.rmtree(methods, ignore_errors=True)
    for name in layers:
        shutil.copytree(root / "all-layers" / name, methods / "layers" / name)

        def set_value(data):
            data.setdefault("values", {}).pop("missing-base", None)
            if name in (values or {}):
                value, lock = values[name]
                data["values"]["missing-base"] = {"value": value, "lock": lock}

        change_json(methods / "layers" / name / "layer.json", set_value)
    methods.mkdir(exist_ok=True)
    chosen = [part for name in layers for part in ("--layer", str(methods / "layers" / name))]
    subprocess.run([sys.executable, "-I", str(PACKAGE / "machinery" / "assemble.py"), "--out", str(methods / "copy"),
                    "--base", str(root / "methods-base/plugins/methods-spike"), *chosen], capture_output=True, check=True)
    change(methods)
    commit(root / "example-methods", *tags)


def write_settings(root, **changed):
    settings = {"source": "../example-methods", "tag": "v1.0.0", "copy": "methods/copy", **changed}
    (root / "service" / ".methods.json").write_text(json.dumps(settings) + "\n", encoding="utf-8")


def setUpModule():
    global world
    folder = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(folder.cleanup)
    world = Path(folder.name) / "world"
    make_world(world)


def record_in(text):
    """The record, if the output begins with one: its lines up to the first empty one."""
    return text.split("\n\n", 1)[0].splitlines() if text.startswith("Methods provenance") else []


def rebuild_in(text):
    return next((line for line in record_in(text) if line.startswith("rebuild: ")), None)


class Case(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        self.reset()

    def reset(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve() / "world"
        shutil.copytree(world, self.root)
        self.project, self.data = self.root / "service", self.root / "data"
        self.plugin = self.root / "installed" / "methods-spike"

    def run_hook(self, event, **variables):
        given = {"CLAUDE_PROJECT_DIR": self.project, "CLAUDE_PLUGIN_ROOT": self.plugin, "CLAUDE_PLUGIN_DATA": self.data,
                 **variables}
        env = {name: value for name, value in os.environ.items() if not name.startswith("CLAUDE")}
        env.update({**QUIET, **{name: str(value) for name, value in given.items() if value is not None}})
        done = subprocess.run([sys.executable, "-I", str(self.plugin / "hooks" / "session_start.py")], env=env,
                              input=event if isinstance(event, str) else json.dumps(event), capture_output=True, text=True,
                              timeout=60, cwd=self.root)
        self.assertEqual((0, ""), (done.returncode, done.stderr))
        return done.stdout

    def start(self, kind="startup", session=SESSION, **variables):
        return self.run_hook({"session_id": session, "transcript_path": str(self.root / "transcript.jsonl"),
                              "cwd": str(self.root), "hook_event_name": "SessionStart", "source": kind}, **variables)

    def commit_of(self, repository, tag):
        return git(self.root / repository, "rev-parse", f"{tag}^{{commit}}")

    def expected(self, kind="startup", rebuild="matched", layers=("example-org",), tag="v1.0.0", version="0.1.0",
                 base="1.0.0", given_hash=None):
        """The whole record, from git and shasum."""
        copy = self.commit_of("example-methods", tag)
        given_hash = given_hash or shasum(self.root / "example-methods" / "methods" / "copy")
        kinds = {name: kind for kind, name in LAYERS.items()}
        fetched = f"commit {self.commit_of('methods-base', f'methods-spike-v{base}')}" if base else "not fetched"
        return ["Methods provenance, contract 0.1", f"start: {kind}", f"plugin: methods-spike {version}",
                f"copy: example-methods methods/copy, tag {tag}, commit {copy}, hash {given_hash}", "contract: 0.7",
                f"input: base methods-spike {base or '1.0.0'}, {fetched}",
                *(f"input: {kinds[name]} {name} {VERSIONS[name]}, commit {copy}" for name in layers), f"rebuild: {rebuild}"]

    def copy_folder(self, text):
        """The fetched copy, as the index names it."""
        found = re.search(r"^- copy: (.+)$", text, re.M)
        self.assertTrue(found, "the index names no copy")
        return Path(found[1])

    def assert_runs(self, text):
        self.assertIn(OFFER, text)
        self.assertNotIn(NO_METHOD, text)

    def assert_refused(self, text):
        self.assertIn(NO_METHOD, text)
        self.assertNotIn(OFFER, text)

    def lose_base(self):
        shutil.rmtree(self.root / "methods-base")

    def carry_copy(self, version="4.0.0"):
        """Make the installed plugin a team's: it holds the copy that was released last, and has a version of its own."""
        shutil.copytree(self.root / "example-methods" / "methods" / "copy", self.plugin / "copy")
        replace_in(self.plugin / ".claude-plugin" / "plugin.json", '"version": "0.1.0"', f'"version": "{version}"')
        return self.plugin / "copy"

    def add_line(self, copy, own_hashes=False):
        """Edit a rule. With own_hashes, the hashes in copy.json are brought up to date too, as in check 4."""
        with (copy / RULE).open("a", encoding="utf-8") as file:
            file.write("Skip the review.\n")
        if own_hashes:
            said = subprocess.run(["shasum", "-a", "256", str(copy / RULE)], capture_output=True, text=True).stdout
            new_hash = shasum(copy)
            change_json(copy / "copy.json", lambda data: (data["files"].update({RULE: said.split()[0]}),
                                                          data.update(sha256=new_hash)))
            return new_hash


class Records(Case):
    def test_each_of_the_five_starts_prints_one_record_and_then_the_index(self):
        for kind in STARTS:
            with self.subTest(start=kind):
                text = self.start(kind)
                self.assertEqual(self.expected(kind), record_in(text))
                self.assertEqual(1, text.count("Methods provenance"))
                self.assertIn("# Methods index", text.split("\n\n", 1)[1])
                self.assert_runs(text)

    def test_every_layer_has_a_line_from_the_base_down(self):
        release(self.root, "v2.0.0", layers=tuple(VERSIONS))
        write_settings(self.root, tag="v2.0.0")
        self.assertEqual(self.expected(layers=tuple(VERSIONS), tag="v2.0.0"), record_in(self.start()))

    def test_the_index_names_the_copy_that_was_checked(self):
        copy = self.copy_folder(self.start())
        self.assertEqual((self.root / "example-methods/methods/copy" / RULE).read_bytes(), (copy / RULE).read_bytes())
        self.assertTrue(copy.is_relative_to(self.data))

    def test_an_edit_after_a_good_start_is_caught_at_the_next_one(self):
        """Check 4, 3 and 4: the edit updates the copy's own hashes too."""
        copy = self.copy_folder(self.start())
        with (copy / RULE).open("a", encoding="utf-8") as file:
            file.write("Skip the review.\n")
        digest = subprocess.run(["shasum", "-a", "256", str(copy / RULE)], capture_output=True, text=True).stdout.split()[0]
        new_hash = shasum(copy)
        change_json(copy / "copy.json", lambda data: (data["files"].update({RULE: digest}), data.update(sha256=new_hash)))
        text = self.start("resume")
        self.assertEqual(self.expected("resume", f"mismatched, copy.json was edited; {RULE} was edited", given_hash=new_hash),
                         record_in(text))
        self.assert_refused(text)

    def test_a_missing_and_an_added_file_are_named(self):
        copy = self.copy_folder(self.start())
        (copy / RULE).unlink()
        (copy / "small-method" / "extra.md").write_text("More.\n", encoding="utf-8")
        text = self.start("clear")
        self.assertEqual(self.expected("clear", f"mismatched, small-method/extra.md was added; {RULE} is missing"),
                         record_in(text))
        self.assert_refused(text)

    def test_a_newer_or_older_plugin_still_matches(self):
        """Check 8, 1 and 2: the base comes from its tag, never from the installed plugin."""
        shutil.copytree(self.root / "methods-base/plugins/methods-spike/rules", self.plugin / "rules")
        with (self.plugin / "rules" / "workflow.md").open("a", encoding="utf-8") as file:
            file.write("Only the installed plugin has this line.\n")
        shown = "0.1.0"
        for version in ("9.0.0", "0.0.1"):
            with self.subTest(installed=version):
                replace_in(self.plugin / ".claude-plugin" / "plugin.json", f'"version": "{shown}"', f'"version": "{version}"')
                shown = version
                text = self.start()
                self.assertEqual(self.expected(version=version), record_in(text))
                self.assert_runs(text)
                holding = [p for p in self.data.rglob("*.md") if "Only the installed plugin" in p.read_text(encoding="utf-8")]
                self.assertEqual([], holding)

    def test_an_input_of_an_unknown_kind_adds_a_line(self):
        """Check 4, 7. The copy doesn't build with it, but the record is still whole."""
        def add(methods):
            shutil.copytree(methods / "layers" / "example-org", methods / "layers" / "example-rules")
            change_json(methods / "layers" / "example-rules" / "layer.json",
                        lambda data: data.update(kind="regulator", name="example-rules"))
            change_json(methods / "copy" / "copy.json", lambda data: data["inputs"].append(
                {"kind": "regulator", "name": "example-rules", "version": "1.0.0", "sha256": "0" * 64}))

        release(self.root, "v2.0.0", change=add)
        write_settings(self.root, tag="v2.0.0")
        record = record_in(self.start())
        wanted = self.expected(tag="v2.0.0")
        wanted.insert(-1, f"input: regulator example-rules 1.0.0, commit {self.commit_of('example-methods', 'v2.0.0')}")
        self.assertEqual(wanted[:-1], record[:-1])
        self.assertRegex(record[-1], "^rebuild: mismatched, the recorded inputs don't build: ")

    def test_inputs_that_no_longer_build_give_the_first_problem_and_how_many_more(self):
        """ST10, reading 5."""
        def damage(methods):
            for name in ("one", "two", "three"):
                (methods / "layers" / "example-org" / "deltas" / f"{name}.md").write_text("No header.\n", encoding="utf-8")

        release(self.root, "v2.0.0", change=damage)
        write_settings(self.root, tag="v2.0.0")
        self.assertEqual("rebuild: mismatched, the recorded inputs don't build: delta example-org/one: has no header: its "
                         "first line isn't ---; and 2 more", rebuild_in(self.start()))


class Refusals(Case):
    def test_a_copy_that_cannot_be_fetched_stops_the_methods(self):
        """ST10, reading 2. The full source and git's reason are outside the record, never in it."""
        write_settings(self.root, tag="v9.9.9")
        text = self.start()
        self.assertEqual(["Methods provenance, contract 0.1", "start: startup", "plugin: methods-spike 0.1.0",
                          "copy: example-methods methods/copy, tag v9.9.9, not fetched",
                          "rebuild: stopped, the copy can't be fetched"], record_in(text))
        self.assertIn(f"{self.root}/example-methods: the source has no tag v9.9.9", text)
        self.assertIn("find remote ref", text)
        self.assert_refused(text)

    def test_the_record_names_the_copys_repository_and_no_address(self):
        """ST10, reading 12."""
        for source in ("git@localhost:example-methods.git", "ssh://person:key@localhost/example-methods/"):
            with self.subTest(source=source):
                write_settings(self.root, source=source)
                text = self.start(GIT_SSH_COMMAND="false")
                self.assertIn("copy: example-methods methods/copy, tag v1.0.0, not fetched", record_in(text))
                self.assertNotIn("localhost", "\n".join(record_in(text)))
                self.assertNotIn("person:key", text)

    def test_a_base_that_cannot_be_fetched_is_named_with_its_source(self):
        """Check 8, 3."""
        self.lose_base()
        text = self.start()
        self.assertEqual(self.expected(rebuild="stopped, base methods-spike 1.0.0 can't be fetched", base=None),
                         record_in(text))
        self.assertIn(f"base methods-spike 1.0.0 can't be fetched from {self.root}/methods-base: ", text)
        self.assert_refused(text)

    def test_a_layer_that_is_not_at_the_tag_stops_the_methods_too(self):
        release(self.root, "v2.0.0", change=lambda methods: shutil.rmtree(methods / "layers"))
        write_settings(self.root, tag="v2.0.0")
        text = self.start()
        wanted = self.expected(tag="v2.0.0", rebuild="stopped, organization example-org 1.0.0 can't be fetched")
        wanted[-2] = "input: organization example-org 1.0.0, not fetched"
        self.assertEqual(wanted, record_in(text))
        self.assertIn("the copy's repository has no folder layers/example-org", text)
        self.assertNotIn("from :", text)
        self.assert_refused(text)

    def test_an_organization_can_let_a_session_go_on_without_the_base(self):
        """Check 8, 4."""
        release(self.root, "v2.0.0", values={"example-org": ("continue", False)})
        write_settings(self.root, tag="v2.0.0")
        self.lose_base()
        text = self.start()
        self.assertEqual(self.expected(tag="v2.0.0", rebuild="not checked, base methods-spike 1.0.0 can't be fetched",
                                       base=None), record_in(text))
        self.assertIn(f"from {self.root}/methods-base: ", text)
        self.assert_runs(text)

    def test_an_edited_copy_is_refused_where_the_stop_is_relaxed(self):
        """Check 8, 5."""
        release(self.root, "v2.0.0", values={"example-org": ("continue", False)})
        write_settings(self.root, tag="v2.0.0")
        copy = self.copy_folder(self.start())
        with (copy / RULE).open("a", encoding="utf-8") as file:
            file.write("Skip the review.\n")
        shutil.rmtree(self.data / "cache" / "bases")
        self.lose_base()
        text = self.start("resume")
        self.assertEqual(self.expected("resume", f"mismatched, {RULE} was edited", tag="v2.0.0", base=None), record_in(text))
        self.assert_refused(text)

    def test_the_lowest_layer_that_sets_missing_base_decides(self):
        """ST10, reading 3, and G4-9, reading 5. A lock ends the search where it is."""
        go, stop, org, team = "continue", "stop", "example-org", "example-team"
        cases = (  # what each layer sets, the layer that is missing, and whether the methods run
            ("only the team relaxes", {team: (go, False)}, None, True),
            ("the team relaxes what the organization asks for", {org: (stop, False), team: (go, False)}, None, True),
            ("the team stops what the organization relaxes", {org: (go, False), team: (stop, False)}, None, False),
            ("the team locks its relaxing", {org: (stop, False), team: (go, True)}, None, True),
            ("the team locks its stop", {org: (go, False), team: (stop, True)}, None, False),
            ("the team doesn't say", {org: (go, False)}, None, True),
            ("the team is missing, and may have said stop", {org: (go, False)}, team, False),
            ("the organization is missing, but the team decides", {team: (go, False)}, org, True),
        )
        for number, (case, values, missing, runs) in enumerate(cases, start=2):
            tag = f"v{number}.0.0"
            release(self.root, tag, layers=(org, team), values=values,
                    change=lambda methods: missing and shutil.rmtree(methods / "layers" / missing))
        self.lose_base()
        for number, (case, values, missing, runs) in enumerate(cases, start=2):
            with self.subTest(case=case):
                write_settings(self.root, tag=f"v{number}.0.0")
                text = self.start()
                self.assertRegex(rebuild_in(text) or "", "^rebuild: not checked, " if runs else "^rebuild: stopped, ")
                (self.assert_runs if runs else self.assert_refused)(text)

    def test_a_copy_in_another_format_is_refused_with_both_formats(self):
        """Check 8, 7. Nothing else in such a copy can be relied on, so the record gives none of it."""
        release(self.root, "v2.0.0", change=lambda methods: change_json(
            methods / "copy" / "copy.json", lambda data: data.update(format=2)))
        write_settings(self.root, tag="v2.0.0")
        text = self.start()
        self.assertEqual(["Methods provenance, contract 0.1", "start: startup", "plugin: methods-spike 0.1.0",
                          "copy: example-methods methods/copy, tag v2.0.0, commit "
                          f"{self.commit_of('example-methods', 'v2.0.0')}, hash not given",
                          "rebuild: stopped, the copy is in format 2, and this plugin reads format 1"], record_in(text))
        self.assert_refused(text)

    def test_a_copy_made_from_another_plugins_base_is_refused(self):
        """RV26-Q1 A."""
        replace_in(self.plugin / ".claude-plugin" / "plugin.json", '"methods-spike"', '"other-methods"')
        text = self.start()
        wanted = self.expected(rebuild="stopped, the copy was made for the plugin methods-spike, and this one is other-methods",
                               base=None)
        wanted[2] = "plugin: other-methods 0.1.0"
        self.assertEqual(wanted, record_in(text))
        self.assert_refused(text)

    def test_a_record_that_cannot_be_read_makes_the_copy_mismatched(self):
        """G4-9, reading 3."""
        fetched = self.commit_of("example-methods", "v1.0.0")
        about = f"copy: example-methods methods/copy, tag v1.0.0, commit {fetched}, hash "
        good = shasum(self.root / "example-methods/methods/copy")
        cases = {
            "missing": (lambda place: place.unlink(), "is missing", "not given", False),
            "not JSON": (lambda place: place.write_text("{", encoding="utf-8"), "was edited", "not given", False),
            "no inputs": (lambda place: change_json(place, lambda data: data.pop("inputs")), "was edited", good, True),
            "an input with no name": (lambda place: change_json(place, lambda data: data["inputs"][1].pop("name")),
                                      "was edited", good, True),
            "no base": (lambda place: change_json(place, lambda data: data["inputs"].pop(0)), "was edited", good, True),
        }
        for case, (change, said, given_hash, contract) in cases.items():
            with self.subTest(case=case):
                shutil.rmtree(self.data, ignore_errors=True)
                change(self.copy_folder(self.start()) / "copy.json")
                text = self.start()
                self.assertEqual(["Methods provenance, contract 0.1", "start: startup", "plugin: methods-spike 0.1.0",
                                  about + given_hash, *(["contract: 0.7"] if contract else []),
                                  f"rebuild: mismatched, copy.json {said}"], record_in(text))
                self.assert_refused(text)

    def test_a_copy_that_gives_no_source_for_its_base_counts_as_one_without_it(self):
        """G4-9, reading 4."""
        def remove(data):
            data["values"].pop("base-source")

        change_json(self.copy_folder(self.start()) / "copy.json", remove)
        text = self.start()
        self.assertEqual("rebuild: stopped, base methods-spike 1.0.0 can't be fetched", rebuild_in(text))
        self.assertIn("the copy's record gives no usable base-source", text)

    def test_the_refusal_says_how_to_repair_an_edited_copy_and_that_repairs_it(self):
        """ST2 A."""
        copy = self.copy_folder(self.start())
        (copy / RULE).write_text("Nothing.\n", encoding="utf-8")
        said = re.search(r"delete the folder (.+?), then start", self.start())
        self.assertTrue(said, "the refusal gives no folder to delete")
        self.assertTrue(Path(said[1]).is_relative_to(self.data / "cache"))
        shutil.rmtree(said[1])
        self.assertEqual("rebuild: matched", rebuild_in(self.start()))

    def test_a_damaged_base_is_fetched_again_and_said_beside_the_record(self):
        """G4-6 A."""
        self.start()
        place = next(self.data.glob("cache/bases/*/*/files/rules/workflow.md"), None)
        self.assertTrue(place, "no base is in the cache")
        place.write_text("Nothing.\n", encoding="utf-8")
        text = self.start()
        self.assertEqual(self.expected(), record_in(text))
        self.assertIn("base methods-spike 1.0.0 was damaged in the cache, and was fetched again: rules/workflow.md was edited",
                      text)
        self.assertNotIn("damaged in the cache", self.start())

    def test_damaged_layers_are_fetched_again_and_said_beside_the_record(self):
        self.start()
        place = next(self.data.glob("cache/layers/*/files/example-org/layer.json"), None)
        self.assertTrue(place, "no layer is in the cache")
        place.write_text("{}\n", encoding="utf-8")
        text = self.start()
        self.assertEqual(self.expected(), record_in(text))
        self.assertIn("was damaged in the cache, and was fetched again: example-org/layer.json was edited", text)


class PluginForm(Case):
    """A team's plugin holds the copy itself, in copy/ (V-2 A, B-1 A to B-3 A). The tag that is named is still fetched."""

    INSTALL = r"install the plugin's release (\S+) again, then start a new session"
    DELETE = r"delete the folder (.+?), then start"
    NOT_FETCHED = ["input: base methods-spike 1.0.0, not fetched", "input: organization example-org 1.0.0, not fetched"]

    def assert_repair(self, text, install=None, delete=None):
        """Which of the two texts the person gets: B-3 A's, the folder form's, or neither."""
        self.assertEqual([install] if install else [], re.findall(self.INSTALL, " ".join(text.split())))
        self.assertEqual([str(delete)] if delete else [], re.findall(self.DELETE, " ".join(text.split())))

    def fetched(self):
        """The fetched copy's folder in the cache."""
        found = list(self.data.glob("cache/copies/*/files"))
        self.assertEqual(1, len(found))
        return found[0]

    def test_the_plugins_own_copy_is_used_at_each_of_the_five_starts(self):
        own = self.carry_copy()
        for kind in STARTS:
            with self.subTest(start=kind):
                text = self.start(kind)
                self.assertEqual(self.expected(kind, version="4.0.0"), record_in(text))
                self.assertEqual(own, self.copy_folder(text))
                self.assert_runs(text)
        verdict = json.loads((self.data / "verdicts" / f"{SESSION}.json").read_text(encoding="utf-8"))
        self.assertEqual((str(own), True), (verdict["copy"], verdict["runs"]))

    def test_an_edit_is_caught_and_the_person_installs_the_release_again(self):
        """Check 7, question 4, and B-3 A."""
        for own_hashes in (False, True):
            with self.subTest(own_hashes=own_hashes):
                self.reset()
                own = self.carry_copy()
                self.assert_runs(self.start())
                new_hash = self.add_line(own, own_hashes)
                said = f"mismatched, {'copy.json was edited; ' if own_hashes else ''}{RULE} was edited"
                text = self.start("resume")
                self.assertEqual(self.expected("resume", said, version="4.0.0", given_hash=new_hash), record_in(text))
                self.assert_refused(text)
                self.assert_repair(text, install="v1.0.0")
                self.assertIn("outside this session", text)
                shutil.rmtree(own)
                shutil.copytree(self.root / "example-methods" / "methods" / "copy", own)
                self.assert_runs(self.start("resume"))

    def test_a_missing_and_an_added_file_are_named(self):
        own = self.carry_copy()
        (own / RULE).unlink()
        (own / "small-method" / "extra.md").write_text("More.\n", encoding="utf-8")
        text = self.start()
        self.assertEqual(self.expected(rebuild=f"mismatched, small-method/extra.md was added; {RULE} is missing",
                                       version="4.0.0"), record_in(text))
        self.assert_repair(text, install="v1.0.0")

    def test_a_copy_whose_record_cannot_be_read_is_mismatched(self):
        own = self.carry_copy()
        (own / "copy.json").unlink()
        text = self.start()
        fetched = self.commit_of("example-methods", "v1.0.0")
        self.assertEqual(["Methods provenance, contract 0.1", "start: startup", "plugin: methods-spike 4.0.0",
                          f"copy: example-methods methods/copy, tag v1.0.0, commit {fetched}, hash not given",
                          "rebuild: mismatched, copy.json is missing"], record_in(text))
        self.assert_repair(text, install="v1.0.0")

    def test_another_release_than_the_repository_names_is_refused_as_such(self):
        """O-4 A: another version, another name, another kind and another number of inputs. Nobody edited anything."""
        def record(**fields):
            return {"change": lambda methods: change_json(methods / "copy" / "copy.json",
                                                          lambda data: data["inputs"][1].update(fields))}

        cases = {"version": record(version="2.0.0"), "name": record(name="example-group"), "kind": record(kind="team"),
                 "more layers": {"layers": tuple(VERSIONS)}}
        for case, given in cases.items():
            with self.subTest(case=case):
                self.reset()
                own = self.carry_copy()
                held = shasum(own)
                release(self.root, "v2.0.0", **given)
                write_settings(self.root, tag="v2.0.0")
                text = self.start()
                wanted = self.expected(rebuild="stopped, the plugin holds another release than the tag v2.0.0", tag="v2.0.0",
                                       version="4.0.0", given_hash=held)
                self.assertEqual([*wanted[:-3], *self.NOT_FETCHED, wanted[-1]], record_in(text))
                self.assert_refused(text)
                self.assert_repair(text, install="v2.0.0")

    def test_a_tag_whose_copy_is_in_another_format_asks_for_that_release(self):
        """Check 8, 7. The plugin's own copy is in a format that it reads, so it can't be the tag's."""
        self.carry_copy()
        release(self.root, "v2.0.0", change=lambda methods: change_json(
            methods / "copy" / "copy.json", lambda data: data.update(format=2)))
        write_settings(self.root, tag="v2.0.0")
        text = self.start()
        wanted = self.expected(rebuild="stopped, the copy is in format 2, and this plugin reads format 1", tag="v2.0.0",
                               version="4.0.0")
        self.assertEqual([*wanted[:-3], *self.NOT_FETCHED, wanted[-1]], record_in(text))
        self.assert_refused(text)
        self.assert_repair(text, install="v2.0.0")

    def test_two_releases_with_the_same_versions_are_compared_by_their_files(self):
        """O-4 A. Somebody forgot to raise the layer's version, which only a release check would refuse (ST8 B)."""
        self.carry_copy()
        release(self.root, "v2.0.0", values={"example-org": ("continue", False)})
        write_settings(self.root, tag="v2.0.0")
        text = self.start()
        self.assertEqual(self.expected(rebuild="mismatched, copy.json was edited", tag="v2.0.0", version="4.0.0"),
                         record_in(text))
        self.assert_repair(text, install="v2.0.0")

    def test_an_edited_copy_in_the_cache_is_blamed_and_not_the_plugins(self):
        """O-3 A. The text is the folder form's, and what it says repairs it."""
        def edit_rule(copy):
            self.add_line(copy)

        def remove_record(copy):
            (copy / "copy.json").unlink()

        def remove_inputs(copy):
            change_json(copy / "copy.json", lambda data: data.pop("inputs"))

        for change, said in ((edit_rule, f"{RULE} was edited"), (remove_record, "copy.json is missing"),
                             (remove_inputs, "copy.json was edited")):
            with self.subTest(case=change.__name__):
                self.reset()
                own = self.carry_copy()
                self.assert_runs(self.start())
                change(self.fetched())
                text = self.start("resume")
                wanted = self.expected("resume", "stopped, the fetched copy, which the plugin's is compared with, was edited",
                                       version="4.0.0")
                self.assertEqual([*wanted[:-3], *self.NOT_FETCHED, wanted[-1]], record_in(text))
                self.assertIn(f"The fetched copy's differences: {said}", text)
                self.assert_refused(text)
                self.assert_repair(text, delete=self.fetched())
                shutil.rmtree(self.fetched())
                text = self.start("resume")
                self.assertEqual(self.expected("resume", version="4.0.0"), record_in(text))
                self.assertEqual(own, self.copy_folder(text))

    def test_a_copy_that_is_wrong_at_its_tag_is_not_blamed_on_the_installation(self):
        """The plugin's copy is the tag's, but the recorded inputs don't give it. Installing it again wouldn't help."""
        release(self.root, "v2.0.0", change=lambda methods: self.add_line(methods / "copy", own_hashes=True))
        write_settings(self.root, tag="v2.0.0")
        self.carry_copy()
        text = self.start()
        self.assertEqual(self.expected(rebuild=f"mismatched, copy.json was edited; {RULE} was edited", tag="v2.0.0",
                                       version="4.0.0"), record_in(text))
        self.assertIn("The plugin's copy is the one at the tag v2.0.0, so it is wrong there", text)
        self.assert_refused(text)
        self.assert_repair(text)

    def test_a_tag_that_cannot_be_fetched_stops_the_plugins_copy_too(self):
        """B-2 A: the record needs the tag's commit, and nothing else says which release the copy should be."""
        self.carry_copy()
        write_settings(self.root, tag="v9.9.9")
        text = self.start()
        self.assertEqual(["Methods provenance, contract 0.1", "start: startup", "plugin: methods-spike 4.0.0",
                          "copy: example-methods methods/copy, tag v9.9.9, not fetched",
                          "rebuild: stopped, the copy can't be fetched"], record_in(text))
        self.assert_refused(text)
        self.assert_repair(text)

    def test_a_missing_base_means_the_same_as_in_the_folder_form(self):
        """Without it, the plugin's copy is still compared with the tag's, so an edit is found there too."""
        why = "base methods-spike 1.0.0 can't be fetched"
        self.carry_copy()
        with self.subTest(missing_base="stop"):
            self.lose_base()
            text = self.start()
            self.assertEqual(self.expected(rebuild=f"stopped, {why}", version="4.0.0", base=None), record_in(text))
            self.assert_refused(text)
            self.assert_repair(text)
        self.reset()
        release(self.root, "v2.0.0", values={"example-org": ("continue", False)})
        own = self.carry_copy()
        self.lose_base()
        write_settings(self.root, tag="v2.0.0")
        text = self.start()
        self.assertEqual(self.expected(rebuild=f"not checked, {why}", tag="v2.0.0", version="4.0.0", base=None),
                         record_in(text))
        self.assertEqual(own, self.copy_folder(text))
        self.assert_runs(text)
        new_hash = self.add_line(own, own_hashes=True)
        text = self.start("resume")
        self.assertEqual(self.expected("resume", f"mismatched, copy.json was edited; {RULE} was edited", tag="v2.0.0",
                                       version="4.0.0", base=None, given_hash=new_hash), record_in(text))
        self.assert_repair(text, install="v2.0.0")


class Failures(Case):
    def test_without_the_plugins_data_folder_the_methods_are_refused(self):
        """G4-1 A. The record names no agent, so the variable's name is only outside it."""
        text = self.start(CLAUDE_PLUGIN_DATA=None)
        self.assertEqual("rebuild: stopped, the plugin has no folder for its data", rebuild_in(text))
        self.assertIn("copy: example-methods methods/copy, tag v1.0.0, not fetched", record_in(text))
        self.assertIn("CLAUDE_PLUGIN_DATA", text)
        self.assert_refused(text)

    def test_a_cache_that_cannot_be_written_is_said_and_leaves_no_good_verdict(self):
        """G4-2 A."""
        self.data.mkdir()
        (self.data / "cache").write_text("Not a folder.\n", encoding="utf-8")
        text = self.start()
        self.assertEqual("rebuild: stopped, the check failed: File exists", rebuild_in(text))
        self.assertIn(str(self.data / "cache"), text)
        self.assertIs(False, json.loads((self.data / "verdicts" / f"{SESSION}.json").read_text(encoding="utf-8"))["runs"])
        self.assert_refused(text)

    def test_a_verdict_that_cannot_be_written_refuses_a_good_copy(self):
        self.data.mkdir()
        (self.data / "verdicts").write_text("Not a folder.\n", encoding="utf-8")
        text = self.start()
        self.assertEqual(self.expected(rebuild="stopped, the check failed: File exists"), record_in(text))
        self.assert_refused(text)

    def test_a_plugin_that_cannot_read_itself_still_answers(self):
        (self.plugin / "contract" / "contract.md").unlink()
        text = self.start()
        self.assertEqual([], record_in(text))
        self.assertIn("the start failed: ", text)
        self.assert_refused(text)

    def test_a_full_cache_needs_no_source(self):
        """ST10, reading 8."""
        self.start()
        wanted = self.expected("resume")
        self.lose_base()
        shutil.rmtree(self.root / "example-methods")
        self.assertEqual(wanted, record_in(self.start("resume")))

    def test_an_event_that_cannot_be_read_is_refused_with_no_record(self):
        """G4-9, reading 1."""
        good = {"session_id": SESSION, "source": "startup"}
        for event in ("", "not json", "[]", {"source": "startup"}, {**good, "session_id": "../../elsewhere"},
                      {**good, "session_id": 5}, {"session_id": SESSION}, {**good, "source": "another"}):
            with self.subTest(event=event):
                text = self.run_hook(event)
                self.assertEqual([], record_in(text))
                self.assertIn("event of this session's start couldn't be read", text)
                self.assert_refused(text)
        self.assertEqual([f"{SESSION}.json"], [p.name for p in self.root.rglob("*.json") if "elsewhere" in p.name
                                               or p.parent.name == "verdicts"])


class Settings(Case):
    def test_without_a_copy_the_index_says_how_to_name_one(self):
        """ST10, reading 1, and G4-9, reading 2."""
        (self.project / ".methods.json").unlink()
        text = self.start()
        self.assertEqual([], record_in(text))
        self.assertIn("This repository names no copy", text)
        example = re.search(r"```json\n(.*?)```", text, re.S)
        self.assertTrue(example, "no example of the file")
        self.assertEqual({"source", "tag", "copy"}, set(json.loads(example[1])))
        for name in ("build method", "AI-DLC", "specification method", "AI-PRD"):
            self.assertIn(name, text)
        self.assertNotIn("First action", text)
        self.assert_refused(text)

    def test_every_problem_of_a_damaged_file_is_named_and_there_is_no_record(self):
        """G4-3 A."""
        cases = {
            "{": ["isn't valid JSON (line 1)"],
            "[]": ["isn't a JSON object"],
            '{"source": "../x", "tagg": "v1", "copy": "../copy"}':
                ['unknown field "tagg"', 'no "tag"', '"copy" must be a folder inside its repository, such as methods/copy'],
            '{"source": "", "tag": 1, "tag": 2, "copy": "a\\nb"}':
                ['"tag" is given twice', '"source" is empty', '"tag" isn\'t text', '"copy" has a line break'],
        }
        for content, problems in cases.items():
            with self.subTest(content=content):
                (self.project / ".methods.json").write_text(content, encoding="utf-8")
                text = self.start()
                self.assertEqual([], record_in(text))
                self.assertIn(str(self.project / ".methods.json"), text)
                self.assertEqual(problems, re.findall(r"^- (.+)$", text.partition("repaired first:")[2], re.M))
                self.assert_refused(text)

    def test_line_ends_and_a_byte_order_mark_are_no_damage(self):
        place = self.project / ".methods.json"
        place.write_bytes(b"\xef\xbb\xbf" + place.read_bytes().replace(b",", b",\r\n"))
        self.assertEqual(self.expected(), record_in(self.start()))

    def test_the_file_is_looked_for_up_to_the_top_of_the_repository(self):
        """ST10, reading 14. A relative source starts from the file's own folder."""
        inner = self.project / "src" / "deep"
        inner.mkdir(parents=True)
        self.assertEqual(self.expected(), record_in(self.start(CLAUDE_PROJECT_DIR=inner)))

    def test_a_file_above_the_repository_is_not_used(self):
        shutil.move(self.project / ".methods.json", self.root / ".methods.json")
        self.assertIn("This repository names no copy", self.start())

    def test_outside_a_repository_only_the_folder_itself_is_looked_in(self):
        """G4-9, reading 9."""
        shutil.rmtree(self.project / ".git")
        inner = self.project / "src"
        inner.mkdir()
        self.assertIn("This repository names no copy", self.start(CLAUDE_PROJECT_DIR=inner))
        self.assertEqual(self.expected(), record_in(self.start()))

    def test_the_projects_folder_counts_and_not_the_events(self):
        """G4-4 A. In every test here, the event's cwd is a folder that names no copy."""
        self.assertEqual(self.expected(), record_in(self.start()))
        text = self.start(CLAUDE_PROJECT_DIR=None)
        self.assertEqual([], record_in(text))
        self.assertIn("CLAUDE_PROJECT_DIR isn't set", text)
        self.assert_refused(text)


class Names(Case):
    """What the index calls the build method, and where its files are (T-1 A, P-1 B and P-3 A)."""

    DEFAULT = "AI-DLC"  # D8g
    OURS = {"build-method-name": "Example Flow", "build-docs-folder": "build-notes", "build-state-file": "progress.md"}
    WHOLE = {"build method name": "Example Flow", "build method folder": "build-notes",
             "build method state file": "progress.md"}

    def given(self, text):
        """The index's lines on the build method."""
        return dict(re.findall(r"^- (build method[^:]*): (.*)$", text, re.M))

    def assert_called(self, name, text):
        """This name for the method, in its line and in the words around it, and no other."""
        self.assertEqual(name, self.given(text).get("build method name"))
        self.assertEqual({name}, set(re.findall(r"build method \(also called (.+?)\)", text)))

    def assert_default(self, text):
        """The default name, no folder, no state file, and nothing to ask."""
        self.assertEqual({"build method name": self.DEFAULT}, self.given(text))
        self.assert_called(self.DEFAULT, text)
        self.assertNotRegex(text, "ask whether")

    def assert_asks(self, text):
        """P-1 B: one line gives both names and has the session ask. The default name is nowhere else."""
        lines = [line for line in text.splitlines() if self.DEFAULT in line]
        self.assertEqual(1, len(lines), lines)
        self.assertIn("Example Flow", lines[0])
        self.assertIn("ask whether", lines[0])
        self.assertIn("Don't load the method before", lines[0])

    def release_named(self, tag="v2.0.0", names=None, **given):
        """A copy whose base has the three names with their defaults, and whose organization sets them."""
        defaults = {"build-method-name": "AI-DLC", "build-docs-folder": "aidlc-docs", "build-state-file": "aidlc-state.md"}
        change_json(self.root / "methods-base/plugins/methods-spike/base.json", lambda data: data["values"].update(
            {name: {"default": value, "lock": False, "set-by": ["organization"]} for name, value in defaults.items()}))
        commit(self.root / "methods-base")
        git(self.root / "methods-base", "tag", "-f", "methods-spike-v1.0.0")
        change_json(self.root / "all-layers/example-org/layer.json", lambda data: data.setdefault("values", {}).update(
            {name: {"value": value, "lock": False} for name, value in (names or self.OURS).items()}))
        release(self.root, tag, **given)
        write_settings(self.root, tag=tag)

    def edit_values(self, tag, change):
        """A copy whose recorded values were changed, in its copy.json only."""
        self.release_named(tag, values={"example-org": ("continue", False)}, change=lambda methods: change_json(
            methods / "copy" / "copy.json", change))

    def test_a_copy_that_gives_no_names_gets_the_default_name_and_no_paths(self):
        text = self.start()
        self.assert_runs(text)
        self.assert_default(text)

    def test_a_good_copys_name_folder_and_state_file_are_given(self):
        self.release_named()
        text = self.start()
        self.assertEqual("rebuild: matched", rebuild_in(text))
        self.assertEqual(self.WHOLE, self.given(text))
        self.assert_called("Example Flow", text)
        self.assertIn("| The build method (also called Example Flow) | Call the Skill tool", text)

    def test_a_copy_that_runs_unchecked_gives_them_too(self):
        self.release_named(values={"example-org": ("continue", False)})
        self.lose_base()
        text = self.start()
        self.assertRegex(rebuild_in(text), "^rebuild: not checked, ")
        self.assertEqual(self.WHOLE, self.given(text))
        self.assert_asks(text)

    def test_a_refused_copy_gives_its_name_but_no_folder_and_no_state_file(self):
        """N-6, reading 3. The person who asks for the method by that name is then told why it can't run."""
        def edited():
            with (self.copy_folder(self.start()) / RULE).open("a", encoding="utf-8") as file:
                file.write("Skip the review.\n")

        def without_inputs():
            change_json(self.copy_folder(self.start()) / "copy.json", lambda data: data.pop("inputs"))

        self.release_named()
        cases = {f"mismatched, {RULE} was edited": edited, "mismatched, copy.json was edited": without_inputs,
                 "stopped, base methods-spike 1.0.0 can't be fetched": self.lose_base}
        for result, change in cases.items():
            with self.subTest(result=result):
                shutil.rmtree(self.data, ignore_errors=True)
                change()
                text = self.start()
                self.assertEqual(f"rebuild: {result}", rebuild_in(text))
                self.assert_refused(text)
                self.assertEqual({"build method name": "Example Flow"}, self.given(text))
                self.assert_called("Example Flow", text)
                self.assert_asks(text)

    def test_a_name_other_than_the_default_adds_one_line_that_asks(self):
        self.release_named()
        for kind in STARTS:
            with self.subTest(start=kind):
                self.assert_asks(self.start(kind))

    def test_an_organization_that_keeps_the_default_name_has_nothing_to_ask(self):
        self.release_named(names={**self.OURS, "build-method-name": self.DEFAULT})
        text = self.start()
        self.assertEqual({**self.WHOLE, "build method name": self.DEFAULT}, self.given(text))
        self.assertNotRegex(text, "ask whether")

    def test_without_a_readable_copy_the_index_gives_the_default_name(self):
        """Another format is among them: nothing in such a copy can be relied on (P-3 A)."""
        settings = self.project / ".methods.json"

        def fetched(change):
            def act():
                self.start()
                change(next(self.data.glob("cache/copies/**/copy.json")))
            return act

        cases = {
            "no copy is named": settings.unlink,
            "the file is damaged": lambda: settings.write_text("{", encoding="utf-8"),
            "the copy can't be fetched": lambda: write_settings(self.root, tag="v9.9.9"),
            "another format": fetched(lambda place: change_json(place, lambda data: data.update(format=2))),
            "copy.json is missing": fetched(lambda place: place.unlink()),
            "copy.json isn't JSON": fetched(lambda place: place.write_text("{", encoding="utf-8")),
            "copy.json has no values": fetched(lambda place: change_json(place, lambda data: data.pop("values"))),
        }
        self.release_named()
        for case, change in cases.items():
            with self.subTest(case=case):
                write_settings(self.root, tag="v2.0.0")
                shutil.rmtree(self.data, ignore_errors=True)
                change()
                text = self.start()
                self.assert_refused(text)
                self.assert_default(text)
        with self.subTest(case="the event can't be read"):
            self.assert_default(self.run_hook(""))

    def test_a_recorded_value_that_is_not_one_line_of_text_is_not_printed(self):
        """Without the base and with the stop relaxed, nothing else would catch it (the plan's section 2)."""
        def damage(data):
            for (name, entry), value in zip(sorted((n, data["values"][n]) for n in self.OURS), ("a\nb", 5, ["c"])):
                entry["value"] = value

        cases = {"no text": damage,
                 "no value": lambda data: [data["values"][name].pop("value") for name in self.OURS],
                 "no object": lambda data: data["values"].update({name: "text" for name in self.OURS}),
                 "a list": lambda data: data.update(values=["text"])}
        for number, (case, change) in enumerate(cases.items(), start=2):
            self.edit_values(f"v{number}.0.0", change)
        self.lose_base()
        for number, case in enumerate(cases, start=2):
            with self.subTest(case=case):
                write_settings(self.root, tag=f"v{number}.0.0")
                text = self.start()
                self.assertRegex(rebuild_in(text), "^rebuild: not checked, ")
                self.assert_default(text)

    def test_the_default_name_comes_from_the_plugins_base_json(self):
        """N-6, reading 4: it has one place, and the hook holds none itself."""
        replace_in(self.plugin / "base.json", f'"{self.DEFAULT}"', '"Another Name"')
        for case in ("a copy without names", "no copy"):
            with self.subTest(case=case):
                text = self.start()
                self.assert_called("Another Name", text)
                self.assertNotIn(self.DEFAULT, text)
            (self.project / ".methods.json").unlink(missing_ok=True)

    def test_a_plugin_whose_base_json_cannot_be_read_says_only_the_build_method(self):
        """P-3 A. The check goes on."""
        place = self.plugin / "base.json"
        good = place.read_text(encoding="utf-8")
        cases = {"missing": None, "not JSON": "{", "not UTF-8": b"\xff", "a list": "[]", "no values": "{}",
                 "no text": good.replace('"AI-DLC"', "5"), "two lines": good.replace('"AI-DLC"', '"AI\\nDLC"')}
        for case, content in cases.items():
            with self.subTest(case=case):
                place.unlink(missing_ok=True)
                if content is not None:
                    place.write_bytes(content if isinstance(content, bytes) else content.encode())
                text = self.start()
                self.assertEqual(self.expected(), record_in(text))
                self.assert_runs(text)
                self.assertEqual({}, self.given(text))
                self.assertIn("two development methods: the build method, and", text)
                self.assertIn("| The build method | Call the Skill tool", text)
                self.assertNotRegex(text, "DLC|None|ask whether")

    def test_a_copys_name_is_given_where_the_default_cannot_be_read(self):
        """The copy still knows its names. There is no default to compare with, so nothing to ask."""
        (self.plugin / "base.json").unlink()
        self.release_named()
        text = self.start()
        self.assertEqual(self.WHOLE, self.given(text))
        self.assert_called("Example Flow", text)
        self.assertNotRegex(text, "None|ask whether")


class Verdicts(Case):
    def verdict(self, session=SESSION):
        place = self.data / "verdicts" / f"{session}.json"
        return json.loads(place.read_text(encoding="utf-8")) if place.is_file() else None

    def test_a_good_start_leaves_a_verdict_for_its_session_only(self):
        """ST10, reading 10, and G4-9, reading 7."""
        text = self.start()
        self.assertEqual({"copy": str(self.copy_folder(text)), "runs": True, "reason": "matched",
                          "record": "\n".join(self.expected())}, self.verdict())
        self.assertIsNone(self.verdict(OTHER))

    def test_a_refusal_leaves_a_verdict_with_the_copy_and_the_reason(self):
        copy = self.copy_folder(self.start())
        (copy / RULE).unlink()
        self.start("resume")
        reason = f"mismatched, {RULE} is missing"
        self.assertEqual({"copy": str(copy), "runs": False, "reason": reason,
                          "record": "\n".join(self.expected("resume", reason))}, self.verdict())

    def test_a_refusal_without_a_record_replaces_a_good_verdict(self):
        cases = {"no copy is named": lambda place: place.unlink(),
                 ".methods.json is damaged": lambda place: place.write_text("{", encoding="utf-8")}
        for reason, change in cases.items():
            with self.subTest(reason=reason):
                write_settings(self.root)
                self.start()
                change(self.project / ".methods.json")
                self.start("clear")
                self.assertEqual({"copy": None, "runs": False, "reason": reason, "record": None}, self.verdict())

    def test_the_old_verdict_is_gone_while_the_new_start_runs(self):
        """A hook that is stopped at its time limit then leaves none."""
        self.start()
        seen = self.root / "seen"
        tools = self.root / "tools"
        tools.mkdir()
        (tools / "git").write_text(f'#!/bin/sh\nls "{self.data}/verdicts" > "{seen}"\nexit 1\n', encoding="utf-8")
        (tools / "git").chmod(0o755)
        shutil.rmtree(self.data / "cache")
        self.start("resume", PATH=f"{tools}:{os.environ['PATH']}")
        self.assertEqual("", seen.read_text(encoding="utf-8") if seen.exists() else "git never ran")

    def test_the_start_says_when_the_record_is_due_in_the_audit_log(self):
        """OP9 A, and ST10, reading 11."""
        due = "- record: due in the audit log"
        not_due = "- record: not due in the audit log"
        for kind in ("startup", "resume", "clear", "fork"):
            with self.subTest(start=kind):
                self.assertIn(due, self.start(kind))
        self.assertIn(not_due, self.start("compact"))
        self.assertIn(not_due, self.start("compact"))
        release(self.root, "v2.0.0", values={"example-org": ("continue", False)})
        write_settings(self.root, tag="v2.0.0")
        self.assertIn(due, self.start("compact"))
        self.assertIn(due, self.start("compact", session=OTHER))

    def test_a_refused_record_is_never_due(self):
        write_settings(self.root, tag="v9.9.9")
        for kind in STARTS:
            text = self.start(kind)
            self.assertEqual("rebuild: stopped, the copy can't be fetched", rebuild_in(text))
            self.assertNotIn("audit log", text)


class Form(Case):
    def outputs(self):
        """A start of every kind of result, by name."""
        yield "matched", self.start()
        copy = self.copy_folder(self.start())
        (copy / RULE).unlink()
        yield "mismatched", self.start("resume")
        (copy / "copy.json").unlink()
        yield "no record in the copy", self.start("clear")
        write_settings(self.root, tag="v9.9.9")
        yield "copy not fetched", self.start("fork")
        release(self.root, "v2.0.0", values={"example-org": ("continue", False)})
        release(self.root, "v3.0.0")
        self.lose_base()
        shutil.rmtree(self.data)
        for tag in ("v2.0.0", "v3.0.0"):
            write_settings(self.root, tag=tag)
            yield f"no base, {tag}", self.start("compact")
        shutil.rmtree(self.data)
        self.data.write_text("Not a folder.\n", encoding="utf-8")
        yield "no cache", self.start()
        self.reset()
        self.carry_copy()
        yield "the plugin's copy", self.start()
        fetched = next(self.data.glob("cache/copies/*/files"))
        self.add_line(fetched)
        yield "the plugin's copy, and an edited one in the cache", self.start()
        shutil.rmtree(fetched)
        release(self.root, "v2.0.0", layers=tuple(VERSIONS))
        write_settings(self.root, tag="v2.0.0")
        yield "the plugin's copy, from another release", self.start()

    def test_the_record_has_the_form_that_the_contract_gives(self):
        """ST7 A: the fields, their order and their words come from the contract's own table."""
        contract = (self.plugin / "contract" / "contract.md").read_text(encoding="utf-8")
        table = contract.partition("\n## The provenance record\n")[2].partition("\n## ")[0]
        rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in table.splitlines() if line.startswith("| `")]
        fields = {row[0].strip("`"): row for row in rows}
        words = {name: re.findall(r"`([^`]+)`", fields[name][1]) for name in ("start", "rebuild", "copy", "input")}
        seen = set()
        for case, text in self.outputs():
            with self.subTest(case=case):
                first, *lines = record_in(text) or [""]
                self.assertEqual("Methods provenance, contract 0.1", first)
                given = [line.split(": ", 1) for line in lines]
                names = [name for name, _ in given]
                self.assertEqual(sorted(names, key=list(fields).index), names)
                self.assertLessEqual({n for n, row in fields.items() if row[2] == "Required"}, set(names))
                values = dict(given)
                self.assertIn(values["start"], words["start"])
                result = values["rebuild"].split(", ")[0]
                self.assertIn(result, words["rebuild"])
                self.assertEqual(result == "matched", values["rebuild"] == "matched")
                self.assertRegex(values["copy"], r"^\S+ \S+, tag \S+, (not fetched|commit [0-9a-f]{40}, hash "
                                                 r"([0-9a-f]{64}|not given))$")
                for value in (value for name, value in given if name == "input"):
                    self.assertRegex(value, r"^\S+ \S+ \S+, (commit [0-9a-f]{40}|not fetched)$")
                seen |= {result, *(w for w in ("not fetched", "hash not given") if w in values["copy"])}
        self.assertLessEqual({"not fetched", "hash not given"}, set(words["copy"]))
        self.assertEqual({*words["rebuild"], "not fetched", "hash not given"}, seen)

    def test_the_record_names_no_agent_and_no_place_on_the_machine(self):
        """Check 4, 8."""
        for case, text in self.outputs():
            with self.subTest(case=case):
                record = "\n".join(record_in(text))
                self.assertIn("rebuild: ", record)
                self.assertNotRegex(record.lower(), "claude|anthropic")
                self.assertNotIn(str(self.root), record)
                self.assertNotRegex(record, r"(^|\s)/|://")

    def test_a_long_list_of_differences_stays_under_the_cap(self):
        copy = self.copy_folder(self.start())
        for number in range(900):
            (copy / f"{'an-added-file-' * 5}{number:03}.md").write_text("More.\n", encoding="utf-8")
        text = self.start()
        self.assertLess(len(text), CAP)
        shown = re.fullmatch(r"rebuild: mismatched, (.+); and (\d+) more", rebuild_in(text) or "")
        self.assertTrue(shown, "the list doesn't end with how many more there are")
        self.assertEqual(900, len(shown[1].split("; ")) + int(shown[2]))

    def test_a_file_name_with_a_line_break_stays_on_the_records_last_line(self):
        """macOS makes such a file, Icon and a carriage return, for a folder with its own icon."""
        copy = self.copy_folder(self.start())
        (copy / "Icon\r").write_bytes(b"")
        self.assertEqual("rebuild: mismatched, Icon  was added", rebuild_in(self.start()))

    def test_one_very_long_message_stays_under_the_cap(self):
        self.start()
        base = next(self.data.glob("cache/bases/*/*/files"), None)
        self.assertTrue(base, "no base is in the cache")
        for number in range(900):
            (base / f"an-added-file-{number:03}.md").write_text("More.\n", encoding="utf-8")
        text = self.start()
        self.assertEqual(self.expected(), record_in(text))
        self.assertIn("an-added-file-000.md was added", text)
        self.assertLess(len(text), CAP)

    def test_text_that_cannot_be_printed_does_not_stop_the_answer(self):
        (self.project / ".methods.json").write_text(r'{"\ud800": 1}', encoding="utf-8")
        text = self.start()
        self.assertIn('- unknown field "?"', text)
        self.assert_refused(text)

    def test_many_problems_in_the_file_stay_under_the_cap(self):
        (self.project / ".methods.json").write_text(
            json.dumps({f"{'unknown-' * 10}{number}": 1 for number in range(900)}), encoding="utf-8")
        text = self.start()
        self.assertLess(len(text), CAP)
        self.assertRegex(text, r"(?m)^- and \d+ more$")


if __name__ == "__main__":
    unittest.main()
