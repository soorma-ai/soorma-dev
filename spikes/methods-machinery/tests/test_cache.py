# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for cache.py, which gets a base, or a copy with its layers, from a git tag and keeps it.

Every source is a git repository that the test makes in a throwaway folder. No test uses the network. Expected commits
and file contents come from git.
"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

SPIKE = Path(__file__).resolve().parents[1]
MACHINERY = SPIKE.parents[1] / "plugins" / "methods-spike" / "machinery"
FIXTURES = SPIKE / "fixtures" / "assembly"
PLUGIN = "plugins/small-methods"
QUIET = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}


def git(folder, *arguments):
    """Git's output, as bytes, with none of the person's own settings."""
    return subprocess.run(
        ["git", "-c", "user.name=Example", "-c", "user.email=person@localhost", *arguments], cwd=folder,
        env={**os.environ, **QUIET}, capture_output=True, check=True).stdout


def files_in(folder):
    return {file.relative_to(folder).as_posix(): file.read_bytes() for file in Path(folder).rglob("*")
            if file.is_file() and not file.is_symlink()}


class Case(unittest.TestCase):
    maxDiff = None
    made = {}  # each kind of source repository, made once and then copied for every test

    @classmethod
    def tearDownClass(cls):
        for folder in cls.made.values():
            folder.cleanup()
        cls.made.clear()

    def setUp(self):
        self.reset()

    def source(self, name, fill, tag):
        """A repository of its own for this test, filled by `fill` and with this tag."""
        if name not in self.made:
            self.made[name] = tempfile.TemporaryDirectory()
            first = Path(self.made[name].name) / name
            fill(first)
            self.commit(first, tag)
        shutil.copytree(Path(self.made[name].name) / name, self.root / name)
        return self.root / name

    def reset(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.store = self.root / "cache"

    def module(self, name="cache"):
        self.assertTrue((MACHINERY / f"{name}.py").is_file(), f"there is no {name}.py")
        if name not in sys.modules:
            spec = importlib.util.spec_from_file_location(name, MACHINERY / f"{name}.py")
            sys.modules[name] = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(sys.modules[name])
        return sys.modules[name]

    def cache(self, **settings):
        return self.module().Cache(self.store, **settings)

    def commit(self, source, *tags):
        """Commit everything in the source's folder, and put these tags on it. Gives the commit."""
        if not (source / ".git").exists():
            git(source, "init", "-q")
        git(source, "add", "-A")
        git(source, "commit", "-q", "--allow-empty", "-m", "A change")
        for tag in tags:
            git(source, "tag", tag)
        return git(source, "rev-parse", "HEAD").decode().strip()

    def base_source(self):
        """A repository with the small base as a plugin, at version 1.0.0, and other files beside it."""
        def fill(source):
            shutil.copytree(FIXTURES / "base", source / PLUGIN)
            (source / "README.md").write_text("Not part of the plugin.\n", encoding="utf-8")

        return self.source("base-source", fill, "small-methods-v1.0.0")

    def set_version(self, source, version):
        place = source / PLUGIN / ".claude-plugin" / "plugin.json"
        place.write_text(place.read_text(encoding="utf-8").replace("1.0.0", version), encoding="utf-8")

    def copy_source(self):
        """An organization's repository, with the one-layer copy, its layer and other files."""
        def fill(source):
            shutil.copytree(FIXTURES / "expected" / "one-layer", source / "methods" / "copy")
            shutil.copytree(FIXTURES / "layers" / "organization", source / "methods" / "layers" / "example-org")
            (source / "prds").mkdir()
            (source / "prds" / "draft.md").write_text("Not part of the copy.\n", encoding="utf-8")

        return self.source("example-methods", fill, "v1.0.0")

    def get_base(self, source, version="1.0.0", **settings):
        with self.cache(**settings) as cache:
            return cache.get_base(str(source), "small-methods", version)

    def get_copy(self, source, tag="v1.0.0", folder="methods/copy", **settings):
        with self.cache(**settings) as cache:
            return cache.get_copy(str(source), tag, folder)

    def missing(self, call, *arguments, **settings):
        with self.assertRaises(self.module().Missing) as caught:
            call(*arguments, **settings)
        return caught.exception

    def assert_nothing_half_made(self):
        self.assertEqual([], [path.name for path in self.store.glob(".*")])


class Bases(Case):
    def test_a_base_is_fetched_at_its_version_and_only_its_folder_is_kept(self):
        source = self.base_source()
        base = self.get_base(source)
        self.assertEqual(files_in(FIXTURES / "base"), files_in(base.folder))
        self.assertEqual(git(source, "rev-parse", "small-methods-v1.0.0").decode().strip(), base.commit)
        self.assertIsNone(base.damage)
        self.assertEqual([], list(self.store.rglob("README.md")))
        self.assert_nothing_half_made()

    def test_two_versions_of_one_plugin_stay_apart(self):
        source = self.base_source()
        self.set_version(source, "1.1.0")
        with (source / PLUGIN / "rules" / "review.md").open("a", encoding="utf-8") as file:
            file.write("Only the newer base has this line.\n")
        commits = {"1.0.0": git(source, "rev-parse", "HEAD").decode().strip(),
                   "1.1.0": self.commit(source, "small-methods-v1.1.0")}
        for _ in range(2):  # The second time, both come from the cache.
            for version, commit in commits.items():
                base = self.get_base(source, version)
                self.assertEqual(commit, base.commit)
                self.assertEqual(git(source, "show", f"{commit}:{PLUGIN}/rules/review.md"),
                                 (base.folder / "rules" / "review.md").read_bytes())

    def test_two_plugins_at_one_version_stay_apart(self):
        source = self.base_source()
        other = source / "plugins" / "other-methods"
        shutil.copytree(source / PLUGIN, other)
        manifest = other / ".claude-plugin" / "plugin.json"
        manifest.write_text(manifest.read_text(encoding="utf-8").replace("small-methods", "other-methods"), encoding="utf-8")
        commit = self.commit(source, "other-methods-v1.0.0")
        first = self.get_base(source)
        with self.cache() as cache:
            second = cache.get_base(str(source), "other-methods", "1.0.0")
        self.assertEqual(commit, second.commit)
        self.assertNotEqual(first.folder, second.folder)
        self.assertEqual(files_in(FIXTURES / "base"), files_in(first.folder))

    def test_a_full_cache_needs_neither_the_source_nor_git(self):
        source, organization = self.base_source(), self.copy_source()
        first = self.get_base(source), self.get_copy(organization)
        shutil.rmtree(source)
        shutil.rmtree(organization)
        with mock.patch.dict(os.environ, {"PATH": str(self.root / "nothing")}):
            self.assertEqual(first, (self.get_base(source), self.get_copy(organization)))

    def test_the_commit_is_the_tags_own_whatever_kind_of_tag_it_is(self):
        """An annotated tag has an ID of its own, and a branch can have the tag's name."""
        source = self.base_source()
        self.set_version(source, "1.1.0")
        commit = self.commit(source)
        git(source, "tag", "-a", "-m", "A release", "small-methods-v1.1.0")
        self.assertNotEqual(commit, git(source, "rev-parse", "refs/tags/small-methods-v1.1.0").decode().strip())
        git(source, "checkout", "-q", "-b", "small-methods-v1.1.0")
        self.commit(source)
        self.assertEqual(commit, self.get_base(source, "1.1.0").commit)

    def test_files_are_kept_as_committed_whatever_the_settings_are(self):
        source = self.base_source()
        (source / ".gitattributes").write_text("*.md text eol=crlf\nquestions.md export-ignore\n", encoding="utf-8")
        (source / PLUGIN / "rules" / "linked.md").symlink_to("review.md")
        (source / PLUGIN / "rules" / "caf\u00e9 notes.md").write_bytes("Du caf\u00e9.\n".encode())
        (source / PLUGIN / "rules" / "empty.md").write_bytes(b"")
        self.set_version(source, "1.1.0")
        commit = self.commit(source, "small-methods-v1.1.0")
        settings = self.root / "settings"
        settings.write_text("[core]\n\tautocrlf = true\n\tquotePath = true\n", encoding="utf-8")
        with mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": str(settings)}):
            base = self.get_base(source, "1.1.0")
        names = git(source, "ls-tree", "-r", "-z", "--name-only", f"{commit}:{PLUGIN}").decode().split("\0")[:-1]
        self.assertIn("rules/caf\u00e9 notes.md", names)
        self.assertEqual("review.md", os.readlink(base.folder / "rules" / "linked.md"))
        self.assertEqual({name: git(source, "show", f"{commit}:{PLUGIN}/{name}") for name in names
                          if name != "rules/linked.md"}, files_in(base.folder))
        self.assertIsNone(self.get_base(source, "1.1.0").damage)

    def test_a_tag_that_gives_another_version_or_plugin_counts_as_missing(self):
        source = self.base_source()
        git(source, "tag", "small-methods-v2.0.0")
        error = self.missing(self.get_base, source, "2.0.0")
        self.assertEqual("the tag small-methods-v2.0.0 holds small-methods 1.0.0", error.why)
        self.assertEqual([], [path for path in self.store.rglob("*") if path.is_file()])

    def test_the_persons_own_git_folder_is_left_alone(self):
        source, other = self.base_source(), self.root / "other"
        other.mkdir()
        self.commit(other)
        before = files_in(other)
        with mock.patch.dict(os.environ, {"GIT_DIR": str(other / ".git"), "GIT_WORK_TREE": str(other)}):
            self.assertEqual(files_in(FIXTURES / "base"), files_in(self.get_base(source).folder))
        self.assertEqual(before, files_in(other))


class Failures(Case):
    """RV24-Q3 A: which failure it was, git's own words, and nothing of the address for the record."""

    def check(self, error, what, why, source, said):
        self.assertEqual((what, why, str(source)), (error.what, error.why, error.source))
        self.assertRegex(error.said, said)
        for part in (what, why, str(source), error.said):
            self.assertIn(part, str(error))
        self.assertEqual(f"{what} can't be fetched", error.for_record)

    def test_a_tag_that_is_not_there(self):
        source = self.base_source()
        self.check(self.missing(self.get_base, source, "3.0.0"), "base small-methods 3.0.0",
                   "the source has no tag small-methods-v3.0.0", source, "small-methods-v3.0.0")
        self.assert_nothing_half_made()
        git(source, "branch", "small-methods-v3.0.0")
        self.assertEqual("the source has no tag small-methods-v3.0.0", self.missing(self.get_base, source, "3.0.0").why)

    def test_a_folder_that_is_not_there(self):
        source = self.copy_source()
        for folder in ("methods/other", "prds/draft.md"):
            with self.subTest(folder):
                self.check(self.missing(self.get_copy, source, folder=folder), "the copy example-methods v1.0.0",
                           f"the tag v1.0.0 has no folder {folder}", source, r"\A\Z")
        self.assert_nothing_half_made()

    def test_a_source_that_cannot_be_reached(self):
        source = self.root / "nowhere"
        self.check(self.missing(self.get_base, source), "base small-methods 1.0.0", "the source can't be reached or read",
                   source, "does not appear to be a git repository")

    def test_git_that_is_not_installed(self):
        source = self.base_source()
        with mock.patch.dict(os.environ, {"PATH": str(self.root / "nothing")}):
            error = self.missing(self.get_base, source)
        self.check(error, "base small-methods 1.0.0", "git isn't installed", source, r"\A\Z")

    def fake_ssh(self, script):
        """The settings that make git call this script to reach a source over SSH. Nothing leaves the machine."""
        place = self.root / "ssh.sh"
        place.write_text(f"#!/bin/sh\n{script}\n", encoding="utf-8")
        place.chmod(0o755)
        return {"GIT_SSH_COMMAND": str(place), "GIT_SSH_VARIANT": "simple"}

    def test_a_source_that_does_not_answer_is_given_up_in_time(self):
        started = time.monotonic()
        with mock.patch.dict(os.environ, self.fake_ssh(f"echo $$ > '{self.root}/pid'; exec sleep 60")):
            error = self.missing(self.get_base, "ssh://example.invalid/methods", seconds=2)
        self.assertLess(time.monotonic() - started, 20)
        self.assertEqual("fetching took longer than 2 seconds", error.why)
        self.assert_nothing_half_made()
        number = int((self.root / "pid").read_text())
        for _ in range(50):
            try:
                os.kill(number, 0)
            except ProcessLookupError:
                return
            time.sleep(0.1)
        self.fail("what git had started still runs")

    def test_all_fetching_together_has_one_limit(self):
        source = self.base_source()
        with self.cache(seconds=0) as cache:
            error = self.missing(cache.get_base, str(source), "small-methods", "1.0.0")
        self.assertEqual("fetching took longer than 0 seconds", error.why)

    def test_nothing_ever_asks_for_a_password(self):
        asked = self.root / "asked"
        script = f"env > '{asked}'; (: < /dev/tty) 2> /dev/null && echo HAS_TERMINAL >> '{asked}'; exit 1"
        with mock.patch.dict(os.environ, {**self.fake_ssh(script), "GIT_ASKPASS": "ask", "SSH_ASKPASS": "ask"}):
            self.missing(self.get_base, "ssh://example.invalid/methods")
        lines = asked.read_text().splitlines()
        for line in ("GIT_TERMINAL_PROMPT=0", "GIT_ASKPASS=", "SSH_ASKPASS_REQUIRE=never", "GCM_INTERACTIVE=never"):
            self.assertIn(line, lines)
        self.assertNotIn("HAS_TERMINAL", lines)

    def test_a_password_in_an_address_is_never_shown_or_kept(self):
        with mock.patch.dict(os.environ, self.fake_ssh("exit 1")):
            error = self.missing(self.get_base, "ssh://person:hidden-word@localhost/methods")
        self.assertEqual("ssh://localhost/methods", error.source)
        self.assertNotIn("hidden-word", str(error))
        said = "fatal: unable to access 'https://person:hidden-word@localhost/methods/'"
        self.assertEqual("fatal: unable to access 'https://localhost/methods/'",
                         self.module().Missing("a copy", "a reason", "a source", said).said)
        source = self.base_source()
        address = "https://person:hidden-word@localhost/base"
        settings = self.root / "settings"
        settings.write_text(f'[url "{source}"]\n\tinsteadOf = {address}\n', encoding="utf-8")
        with mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": str(settings)}):
            self.assertEqual(files_in(FIXTURES / "base"), files_in(self.get_base(address).folder))
        self.assertEqual([], [path for path, data in files_in(self.store).items() if b"hidden-word" in data])

    def test_a_name_that_is_no_name_never_becomes_a_path(self):
        source = self.base_source()
        for plugin, version in (("../small-methods", "1.0.0"), ("small-methods", "../1.0.0"), ("small-methods", None)):
            with self.subTest(plugin=plugin, version=version), self.cache() as cache:
                error = self.missing(cache.get_base, str(source), plugin, version)
                self.assertEqual("that isn't a plugin's name and version", error.why)
        error = self.missing(self.get_copy, source, folder="../copy")
        self.assertEqual("../copy isn't a folder inside a repository", error.why)


class Damage(Case):
    """Check 8's criterion 6, and ST6 A."""

    def spoil(self, base, name):
        note = base.folder.parent / "note.json"
        rule = base.folder / "rules" / "review.md"
        if name == "edited":
            rule.write_text("Skip the review.\n", encoding="utf-8")
        elif name == "missing":
            rule.unlink()
        elif name == "added":
            (base.folder / "rules" / "extra.md").write_text("More.\n", encoding="utf-8")
        elif name == "no files":
            shutil.rmtree(base.folder)
        elif name == "no note":
            note.unlink()
        else:
            note.write_text(name, encoding="utf-8")

    def test_a_damaged_base_is_fetched_again_and_said_to_be(self):
        for name, damage in (("edited", "rules/review.md was edited"), ("missing", "rules/review.md is missing"),
                             ("added", "rules/extra.md was added"), ("no files", "its files are gone"),
                             ("no note", "its note can't be read"), ("{", "its note can't be read"),
                             ("[]", "its note can't be read"), ('{"commit": 1}', "its note can't be read")):
            with self.subTest(name):
                self.reset()
                source = self.base_source()
                first = self.get_base(source)
                self.spoil(first, name)
                again = self.get_base(source)
                self.assertEqual(damage, again.damage)
                self.assertEqual((first.folder, first.commit), (again.folder, again.commit))
                self.assertEqual(files_in(FIXTURES / "base"), files_in(again.folder))
                self.assertIsNone(self.get_base(source).damage)
                self.assert_nothing_half_made()

    def test_a_damaged_base_is_never_used_when_it_cannot_be_fetched_again(self):
        source = self.base_source()
        self.spoil(self.get_base(source), "edited")
        shutil.rmtree(source)
        for _ in range(2):
            error = self.missing(self.get_base, source)
            self.assertEqual("the source can't be reached or read, and the cached one is damaged: "
                             "rules/review.md was edited", error.why)

    def test_what_macos_leaves_in_an_opened_folder_is_no_damage(self):
        source = self.base_source()
        (self.get_base(source).folder / "rules" / ".DS_Store").write_bytes(b"\0")
        self.assertIsNone(self.get_base(source).damage)


class Copies(Case):
    def rebuild(self, copy, source):
        """The verdict on the copy, built again from the inputs that the cache gives for its record."""
        rebuild = self.module("rebuild")
        record = json.loads((FIXTURES / "expected" / "one-layer" / "copy.json").read_bytes())
        with self.cache() as cache:
            base, *layers = [cache.get_input(given["kind"], given["name"], given["version"], copy, str(source)).folder
                             for given in record["inputs"]]
        found = rebuild.rebuild(copy.folder, base, layers)
        return found.verdict, found.reasons

    def test_a_copy_comes_with_its_layers_and_nothing_else_and_can_be_built_again(self):
        source = self.copy_source()
        copy = self.get_copy(source)
        self.assertEqual(files_in(FIXTURES / "expected" / "one-layer"), files_in(copy.folder))
        self.assertEqual(files_in(FIXTURES / "layers" / "organization"), files_in(copy.layers / "example-org"))
        self.assertEqual(git(source, "rev-parse", "v1.0.0").decode().strip(), copy.commit)
        self.assertEqual([], list(self.store.rglob("draft.md")))
        self.assertEqual(("matched", []), self.rebuild(copy, self.base_source()))

    def test_an_edited_copy_is_given_as_it_is(self):
        """ST2 A: the edit is the copy's, so the cache neither repairs it nor calls itself damaged."""
        source, base = self.copy_source(), self.base_source()
        copy = self.get_copy(source)
        (copy.folder / "small-method" / "rules" / "review.md").write_text("Skip the review.\n", encoding="utf-8")
        again = self.get_copy(source)
        self.assertEqual(copy, again)
        self.assertEqual(("mismatched", ["small-method/rules/review.md was edited"]), self.rebuild(again, base))

    def test_deleting_the_fetched_copy_repairs_it(self):
        source, base = self.copy_source(), self.base_source()
        copy = self.get_copy(source)
        (copy.folder / "copy.json").write_text("{", encoding="utf-8")
        shutil.rmtree(copy.folder)
        again = self.get_copy(source)
        self.assertEqual("its files are gone", again.damage)
        self.assertEqual(("matched", []), self.rebuild(again, base))
        shutil.rmtree(again.folder.parent)
        self.assertEqual(("matched", []), self.rebuild(self.get_copy(source), base))

    def test_damaged_layers_are_fetched_again_and_an_edit_in_the_copy_stays(self):
        source = self.copy_source()
        copy = self.get_copy(source)
        (copy.folder / "copy.json").write_text("{", encoding="utf-8")
        (copy.layers / "example-org" / "layer.json").write_text("{", encoding="utf-8")
        again = self.get_copy(source)
        self.assertEqual("example-org/layer.json was edited", again.damage)
        self.assertEqual(files_in(FIXTURES / "layers" / "organization"), files_in(again.layers / "example-org"))
        self.assertEqual(b"{", (again.folder / "copy.json").read_bytes())

    def test_a_copy_can_have_no_layers_and_a_missing_layer_is_named(self):
        source = self.copy_source()
        shutil.rmtree(source / "methods" / "layers")
        self.commit(source, "v1.1.0")
        copy = self.get_copy(source, "v1.1.0")
        self.assertEqual({}, files_in(copy.layers))
        with self.cache() as cache:
            error = self.missing(cache.get_input, "organization", "example-org", "1.0.0", copy, "unused")
        self.assertEqual(("organization example-org 1.0.0", "the copy's repository has no folder layers/example-org"),
                         (error.what, error.why))

    def test_copies_from_other_sources_tags_and_folders_stay_apart(self):
        source = self.copy_source()
        shutil.copytree(source / "methods", source / "others")
        (source / "others" / "copy" / "place.md").write_text("others\n", encoding="utf-8")
        (source / "methods" / "copy" / "place.md").write_text("methods\n", encoding="utf-8")
        self.commit(source, "v1.1.0", "team/v1.1.0")
        mirror = self.root / "mirror"
        shutil.copytree(source, mirror)
        places = [self.get_copy(where, tag, folder).folder for where, tag, folder in (
            (source, "v1.0.0", "methods/copy"), (source, "v1.1.0", "methods/copy"), (source, "v1.1.0", "others/copy"),
            (source, "team/v1.1.0", "methods/copy"), (mirror, "v1.1.0", "methods/copy"))]
        self.assertEqual(5, len(set(places)))
        self.assertEqual([None, b"methods\n", b"others\n", b"methods\n", b"methods\n"],
                         [files_in(place).get("place.md") for place in places])

    def test_a_copy_and_its_layers_take_one_fetch(self):
        source, calls = self.copy_source(), self.root / "calls"
        tools = self.root / "tools"
        tools.mkdir()
        (tools / "git").write_text(f"#!/bin/sh\necho \"$@\" >> '{calls}'\nexec '{shutil.which('git')}' \"$@\"\n",
                                   encoding="utf-8")
        (tools / "git").chmod(0o755)
        with mock.patch.dict(os.environ, {"PATH": f"{tools}{os.pathsep}{os.environ['PATH']}"}):
            self.get_copy(source)
        self.assertEqual(1, len([line for line in calls.read_text().splitlines() if " fetch " in f" {line} "]))


class Sources(Case):
    def test_a_relative_source_starts_from_the_place_that_gives_it(self):
        resolve = self.module().resolve_source
        for source, given_by, expected in (
                ("../base", "/srv/methods", "/srv/base"), ("./base", "/srv/methods", "/srv/methods/base"),
                ("../base", "/srv/methods/", "/srv/base"),
                ("../base", "https://example.com/org/methods", "https://example.com/org/base"),
                ("../../other/base.git", "https://example.com/org/methods.git", "https://example.com/other/base.git"),
                ("../base", "git@host:org/methods.git", "git@host:org/base"),
                ("/srv/base", "https://example.com/org/methods", "/srv/base"),
                ("https://example.com/base", "/srv/methods", "https://example.com/base"),
                ("git@host:base", "/srv/methods", "git@host:base")):
            with self.subTest(source=source, given_by=given_by):
                self.assertEqual(expected, resolve(source, given_by))

    def test_a_base_can_be_given_relative_to_the_copys_source(self):
        source, organization = self.base_source(), self.copy_source()
        self.assertEqual(files_in(FIXTURES / "base"), files_in(
            self.get_base(self.module().resolve_source(f"../{source.name}", str(organization))).folder))


class Together(Case):
    """ST10's reading 16: two sessions can start at the same time."""

    def test_an_entry_that_another_session_made_first_is_used(self):
        source, other = self.base_source(), self
        module = self.module()

        class Slow(module.Cache):
            def fetch(self, *arguments):
                fetched = super().fetch(*arguments)
                other.get_base(source)
                return fetched

        with Slow(self.store) as cache:
            base = cache.get_base(str(source), "small-methods", "1.0.0")
        self.assertEqual(self.get_base(source), base)
        self.assertEqual(files_in(FIXTURES / "base"), files_in(base.folder))
        self.assert_nothing_half_made()

    def test_six_sessions_that_start_together_all_get_the_base(self):
        source = self.base_source()
        self.module()
        code = (f"import sys; sys.path.insert(0, {str(MACHINERY)!r}); import cache\n"
                f"with cache.Cache({str(self.store)!r}) as c: print(c.get_base({str(source)!r}, 'small-methods', '1.0.0').commit)")
        running = [subprocess.Popen([sys.executable, "-I", "-c", code], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                   for _ in range(6)]
        done = [(*process.communicate(timeout=60), process.returncode) for process in running]
        commit = git(source, "rev-parse", "HEAD")
        self.assertEqual([(commit, b"", 0)] * 6, done)
        self.assertEqual(files_in(FIXTURES / "base"), files_in(self.get_base(source).folder))
        self.assert_nothing_half_made()


if __name__ == "__main__":
    unittest.main()
