# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for make_fixtures.py: the base's, the organization's and the code repository, and the installed plugins.

The script runs as a person runs it, into throwaway folders. Commits, tags and hashes are read with git and shasum,
never from what the script prints. The start hook runs as Claude Code runs it. No test uses the network.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_start import QUIET, record_in, shasum  # noqa: E402

SPIKE = Path(__file__).resolve().parents[1]
ROOT = SPIKE.parents[1]
SCRIPT = "spikes/methods-machinery/make_fixtures.py"
PLAIN = "spikes/methods-machinery/fixtures/repositories"
PACKAGE = "plugins/methods-spike"
LAYER = "methods/layers/example-org"
TAGS = ("v1.0.0", "v2.0.0", "v3.0.0", "v3.1.0")
MARKED = "- Fixture marker: only version 0.2.0 of the test base has this line."  # W-1 A
OVERVIEW = "skills/build-method/rules/common/process-overview.md"
made = {}  # what the script made with each --tag, once for all tests


def git(folder, *arguments):
    """Git's output, or nothing if it fails: a repository that isn't there then fails the test's own comparison."""
    if not Path(folder).is_dir():
        return ""
    return subprocess.run(["git", *arguments], cwd=folder, env={**os.environ, **QUIET}, capture_output=True,
                          text=True).stdout.strip()


def refs(repository):
    """Every branch and tag with its commit, and the branch in use."""
    listed = git(repository, "for-each-ref", "--format=%(refname) %(objecttype) %(objectname)").splitlines()
    return [git(repository, "symbolic-ref", "HEAD"), *listed]


def files_in(folder):
    return {file.relative_to(folder).as_posix(): file.read_bytes() for file in Path(folder).rglob("*")
            if file.is_file() and ".git" not in file.relative_to(folder).parts}


def package_files():
    return {path: data for path, data in files_in(ROOT / PACKAGE).items()
            if "__pycache__" not in path and not path.endswith(".DS_Store")}


def run_script(out, *arguments, root=ROOT, **options):
    return subprocess.run([sys.executable, "-I", str(root / SCRIPT), *arguments, str(out)], capture_output=True, text=True,
                          timeout=120, **options)


def setUpModule():
    folder = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(folder.cleanup)
    place = Path(folder.name).resolve()
    with ThreadPoolExecutor(4) as pool:
        for tag, done in zip(TAGS, pool.map(lambda tag: run_script(place / tag, "--tag", tag), TAGS)):
            made[tag] = place / tag
            assert done.returncode == 0, done.stderr


class Case(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.out = made["v1.0.0"]

    def at(self, repository, tag):
        """A repository's files at this tag."""
        place = self.root / f"{repository}-{tag}"
        subprocess.run(["git", "clone", "-q", "--branch", tag, str(self.out / repository), str(place)],
                       env={**os.environ, **QUIET}, capture_output=True)
        return place

    def own_clone(self):
        """The script, the plain files and the package, with nothing else of this repository."""
        clone = self.root / "a-clone"
        for path in (PACKAGE, PLAIN):
            shutil.copytree(ROOT / path, clone / path, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(ROOT / SCRIPT, clone / SCRIPT)
        return clone


class Repositories(Case):
    def test_the_base_is_the_package_and_then_the_package_with_the_marked_line(self):
        """W-1 A. Version 0.3.0 is nowhere in it (W-3 A)."""
        self.assertEqual(["methods-spike-v0.1.0", "methods-spike-v0.2.0"], git(self.out / "base", "tag").split())
        first = {f"{PACKAGE}/{path}": data for path, data in package_files().items()}
        self.assertEqual(first, files_in(self.at("base", "methods-spike-v0.1.0")))
        manifest, overview = f"{PACKAGE}/.claude-plugin/plugin.json", f"{PACKAGE}/{OVERVIEW}"
        second = {**first, manifest: first[manifest].replace(b'"version": "0.1.0"', b'"version": "0.2.0"'),
                  overview: first[overview] + MARKED.encode() + b"\n"}
        self.assertEqual(second, files_in(self.at("base", "methods-spike-v0.2.0")))
        self.assertEqual("2", git(self.out / "base", "rev-list", "--all", "--count"))

    def test_the_installed_plugins_are_the_base_at_its_two_tags(self):
        self.assertEqual(["0.1.0", "0.2.0"], sorted(p.name for p in self.out.glob("installed/*")))
        for version in ("0.1.0", "0.2.0"):
            with self.subTest(version=version):
                self.assertEqual(files_in(self.at("base", f"methods-spike-v{version}") / PACKAGE),
                                 files_in(self.out / "installed" / version))

    def test_each_release_has_the_layer_with_its_own_versions(self):
        """W-2 A, and the table in names-and-fixtures.md, section 1. The first is the layer as it is in this repository."""
        self.assertEqual(list(TAGS), git(self.out / "organization", "tag").split())
        plain = files_in(ROOT / PLAIN / "organization")
        go_on = {"missing-base": {"value": "continue", "lock": False}}
        for tag, base, more in (("v1.0.0", "0.1.0", {}), ("v2.0.0", "0.2.0", {}), ("v3.0.0", "0.3.0", {}),
                                ("v3.1.0", "0.3.0", go_on)):
            with self.subTest(tag=tag):
                files = files_in(self.at("organization", tag))
                layer = json.loads(files.pop(f"{LAYER}/layer.json", b"{}"))
                expected = json.loads(plain[f"{LAYER}/layer.json"])
                expected.update(version=tag[1:], base=f"methods-spike {base}", values={**expected["values"], **more})
                self.assertEqual(expected, layer)
                deltas = {path: data.replace(b"\nbase: methods-spike 0.1.0\n", f"\nbase: methods-spike {base}\n".encode())
                          for path, data in plain.items() if path != f"{LAYER}/layer.json"}
                self.assertEqual(deltas, {path: data for path, data in files.items()
                                          if not path.startswith("methods/copy/")})

    def test_the_releases_copies_differ_only_where_their_inputs_do(self):
        """That a copy is what its inputs give is the hook's own check, below. Without a base, only this looks at it."""
        self.assertEqual("commit", git(self.out / "organization", "cat-file", "-t", "v3.1.0"))
        rules = "methods/copy/build-method/rules/common"
        layer = [f"{LAYER}/{name}" for name in ("deltas/dates.md", "deltas/opening.md", "deltas/test-first.md", "layer.json")]
        for older, newer, changed in (("v1.0.0", "v2.0.0", [f"{rules}/process-overview.md", "methods/copy/copy.json", *layer]),
                                      ("v2.0.0", "v3.0.0", ["methods/copy/copy.json", *layer]),
                                      ("v3.0.0", "v3.1.0", ["methods/copy/copy.json", layer[-1]])):
            with self.subTest(newer=newer):
                self.assertEqual(changed, git(self.out / "organization", "diff", "--name-only", older, newer).splitlines())
        self.assertIn(f"+{MARKED}", git(self.out / "organization", "diff", "v1.0.0", "v2.0.0", "--", rules).splitlines())

    def test_the_code_repository_has_a_readme_and_names_the_chosen_tag(self):
        for tag in TAGS:
            with self.subTest(tag=tag):
                files = files_in(made[tag] / "service")
                self.assertEqual({"README.md", ".methods.json"}, set(files))
                self.assertEqual({"source": "../organization", "tag": tag, "copy": "methods/copy"},
                                 json.loads(files[".methods.json"]))
                self.assertEqual((ROOT / PLAIN / "service" / "README.md").read_bytes(), files["README.md"])
                self.assertEqual([".methods.json", "README.md"],
                                 git(made[tag] / "service", "ls-tree", "--name-only", "HEAD").splitlines())

    def test_v1_is_the_default(self):
        self.assertEqual(0, run_script(self.root / "out").returncode)
        settings = self.root / "out" / "service" / ".methods.json"
        self.assertTrue(settings.is_file(), "the script made no code repository")
        self.assertEqual("v1.0.0", json.loads(settings.read_text(encoding="utf-8"))["tag"])

    def test_every_commit_is_on_main_with_the_same_author_and_date(self):
        """W-5 A: one commit for each release."""
        for repository, count in (("base", 2), ("organization", 4), ("service", 1)):
            with self.subTest(repository=repository):
                logged = git(self.out / repository, "log", "--date=raw", "--format=%an <%ae> %ad, %cn <%ce> %cd",
                             "main").splitlines()
                who = "Example <person@localhost> 1767225600 +0000"  # 2026-01-01, midnight in UTC
                self.assertEqual([f"{who}, {who}"] * count, logged)
                self.assertEqual("refs/heads/main", git(self.out / repository, "symbolic-ref", "HEAD"))
                self.assertEqual("", git(self.out / repository, "status", "--porcelain"))
                self.assertEqual("", git(self.out / repository, "remote"))


class SameCommits(Case):
    def test_two_runs_under_different_conditions_give_the_same_commits(self):
        """Another time zone, another person's git settings and permissions, another place, and a Mac's own files."""
        clone, home = self.own_clone(), self.root / "home"
        for file in clone.rglob("*"):
            file.chmod(0o700)
        (clone / PACKAGE / "hooks" / "__pycache__").mkdir()
        (clone / PACKAGE / "hooks" / "__pycache__" / "gate.cpython-310.pyc").write_bytes(b"Not the same.")
        for folder in (clone / PACKAGE / "skills", clone / PLAIN / "organization" / "methods", clone / PLAIN / "service"):
            (folder / ".DS_Store").write_bytes(b"\x00\x01")
        (home / "hooks").mkdir(parents=True)
        (home / "hooks" / "pre-commit").write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        (home / "hooks" / "pre-commit").chmod(0o755)
        (home / ".gitconfig").write_text(
            "[user]\n\tname = Somebody\n\temail = somebody@localhost\n[init]\n\tdefaultBranch = trunk\n"
            f"[core]\n\thooksPath = {home}/hooks\n\tautocrlf = true\n[commit]\n\tgpgSign = true\n[tag]\n\tgpgSign = true\n",
            encoding="utf-8")
        (home / ".config" / "git").mkdir(parents=True)
        (home / ".config" / "git" / "ignore").write_text("*.md\n", encoding="utf-8")
        (home / ".config" / "git" / "attributes").write_text("*.json text eol=crlf\n*.md ident\n", encoding="utf-8")
        # This git has the same settings for the whole machine, as if they were in /etc/gitconfig.
        (self.root / "tools").mkdir()
        (self.root / "tools" / "git").write_text(
            f'#!/bin/sh\nGIT_CONFIG_SYSTEM="{home}/.gitconfig" exec "{shutil.which("git")}" "$@"\n', encoding="utf-8")
        (self.root / "tools" / "git").chmod(0o755)
        env = {name: value for name, value in os.environ.items() if name not in QUIET}
        env.update(HOME=str(home), XDG_CONFIG_HOME=str(home / ".config"), TZ="Pacific/Auckland",
                   PATH=f"{self.root}/tools:{os.environ['PATH']}", GIT_DIR=str(self.root / "nowhere"),
                   GIT_AUTHOR_NAME="Somebody", GIT_COMMITTER_DATE="2001-01-01T00:00:00+0900", GIT_DEFAULT_HASH="sha256")
        for name in ("elsewhere", "a place"):
            (self.root / name).mkdir()
        done = run_script("../a place/of its own", root=clone, env=env, umask=0o077, cwd=self.root / "elsewhere")
        self.assertEqual((0, ""), (done.returncode, done.stderr))
        for repository, count in (("base", 4), ("organization", 6), ("service", 2)):
            with self.subTest(repository=repository):
                first = refs(self.out / repository)
                self.assertEqual(count, len(first))
                self.assertEqual(first, refs(self.root / "a place" / "of its own" / repository))
        self.assertEqual(files_in(self.out), files_in(self.root / "a place" / "of its own"))

    def test_it_prints_each_tags_commit(self):
        """N-6, reading 6."""
        done = run_script(self.root / "out")
        expected = [f"{repository} {tag} {git(self.out / repository, 'rev-parse', tag)}"
                    for repository, tags in (("base", ("methods-spike-v0.1.0", "methods-spike-v0.2.0")),
                                             ("organization", TAGS), ("service", ("main",))) for tag in tags]
        self.assertEqual(expected, done.stdout.splitlines())


class Hook(Case):
    def start(self, tag, plugin):
        """What the real start hook of this installed plugin says in the code repository that names this tag."""
        out, data = made[tag], self.root / f"data-{tag}-{plugin}"
        env = {name: value for name, value in os.environ.items() if not name.startswith("CLAUDE")}
        env.update(QUIET, CLAUDE_PROJECT_DIR=str(out / "service"), CLAUDE_PLUGIN_DATA=str(data),
                   CLAUDE_PLUGIN_ROOT=str(out / "installed" / plugin))
        # With -B, the hook leaves no cache of Python's in a folder that other tests compare.
        hook = out / "installed" / plugin / "hooks" / "session_start.py"
        return subprocess.run([sys.executable, "-I", "-B", str(hook)], env=env, capture_output=True, text=True, timeout=60,
                              input='{"session_id": "session-1", "source": "startup"}').stdout

    def expected(self, tag, plugin, base, rebuild, fetched=True):
        """The whole record, from git and shasum."""
        place = self.at("organization", tag) / "methods" / "copy"
        copy = git(self.out / "organization", "rev-parse", f"{tag}^{{commit}}")
        commit = git(self.out / "base", "rev-parse", f"methods-spike-v{base}^{{commit}}")
        return ["Methods provenance, contract 0.1", "start: startup", f"plugin: methods-spike {plugin}",
                f"copy: organization methods/copy, tag {tag}, commit {copy}, "
                f"hash {shasum(place) if place.is_dir() else 'missing'}", "contract: 0.1",
                f"input: base methods-spike {base}, " + (f"commit {commit}" if fetched else "not fetched"),
                f"input: organization example-org {tag[1:]}, commit {copy}", f"rebuild: {rebuild}"]

    def copy_text(self, text):
        copy = re.search(r"(?m)^- copy: (/.+)$", text)
        self.assertTrue(copy, "the index names no copy")
        return "".join(data.decode() for data in files_in(copy[1]).values())

    def test_a_newer_plugin_matches_and_its_marked_line_reaches_no_session(self):
        """Check 8, case 1, and the same plugin."""
        for plugin in ("0.2.0", "0.1.0"):
            with self.subTest(plugin=plugin):
                text = self.start("v1.0.0", plugin)
                self.assertEqual(self.expected("v1.0.0", plugin, "0.1.0", "matched"), record_in(text))
                self.assertIn("- build method name: Example Flow\n", text)
                self.assertNotIn(MARKED, text + self.copy_text(text))
        self.assertIn(MARKED.encode(), files_in(self.out / "installed" / "0.2.0").get(OVERVIEW, b""))

    def test_an_older_plugin_matches_and_the_marked_line_is_in_the_copy(self):
        """Check 8, case 2."""
        text = self.start("v2.0.0", "0.1.0")
        self.assertEqual(self.expected("v2.0.0", "0.1.0", "0.2.0", "matched"), record_in(text))
        self.assertIn(MARKED, self.copy_text(text))
        self.assertNotIn(MARKED.encode(), files_in(self.out / "installed" / "0.1.0")[OVERVIEW])

    def test_a_missing_base_stops_the_methods_and_is_named_with_its_source(self):
        """Check 8, case 3."""
        text = self.start("v3.0.0", "0.1.0")
        why = "base methods-spike 0.3.0 can't be fetched"
        self.assertEqual(self.expected("v3.0.0", "0.1.0", "0.3.0", f"stopped, {why}", fetched=False), record_in(text))
        self.assertIn(f"{why} from {made['v3.0.0']}/base: the source has no tag methods-spike-v0.3.0", text)
        self.assertIn("No method can run in this session", text)

    def test_a_missing_base_lets_the_session_go_on_where_the_stop_is_relaxed(self):
        """Check 8, case 4."""
        text = self.start("v3.1.0", "0.1.0")
        why = "base methods-spike 0.3.0 can't be fetched"
        self.assertEqual(self.expected("v3.1.0", "0.1.0", "0.3.0", f"not checked, {why}", fetched=False), record_in(text))
        self.assertIn("methods-spike:build-method", text)


class Refusals(Case):
    def everything(self):
        return sorted(str(path) for path in self.root.rglob("*"))

    def test_an_out_that_exists_is_refused_and_nothing_is_written(self):
        """An empty folder too: the script makes a new one."""
        (self.root / "file").write_text("Text.\n", encoding="utf-8")
        (self.root / "empty").mkdir()
        (self.root / "link").symlink_to(self.root / "nowhere")
        before = self.everything()
        for name in ("file", "empty", "link"):
            with self.subTest(out=name):
                done = run_script(self.root / name)
                self.assertEqual((1, "", f"{self.root / name} exists already\n"), (done.returncode, done.stdout, done.stderr))
                self.assertEqual(before, self.everything())

    def test_an_out_inside_a_clone_is_refused_and_nothing_is_written(self):
        """A worktree's .git is a file. A link can lead into a clone."""
        (self.root / "clone" / ".git").mkdir(parents=True)
        (self.root / "clone" / "deep" / "er").mkdir(parents=True)
        (self.root / "worktree").mkdir()
        (self.root / "worktree" / ".git").write_text("gitdir: elsewhere\n", encoding="utf-8")
        (self.root / "link").symlink_to(self.root / "clone" / "deep")
        before = self.everything()
        for name, clone in (("clone/out", "clone"), ("clone/deep/er/out", "clone"), ("worktree/out", "worktree"),
                            ("link/out", "clone")):
            with self.subTest(out=name):
                done = run_script(self.root / name)
                self.assertEqual((1, ""), (done.returncode, done.stdout))
                self.assertRegex(done.stderr, rf"^\S+/out is inside a clone, {re.escape(str(self.root / clone))}\n$")
                self.assertEqual(before, self.everything())

    def test_an_out_whose_parent_folder_is_missing_is_refused(self):
        done = run_script(self.root / "missing" / "out")
        self.assertEqual((1, "", f"{self.root / 'missing'} doesn't exist\n"), (done.returncode, done.stdout, done.stderr))
        self.assertEqual([], self.everything())

    def test_a_tag_that_isnt_in_the_table_is_a_wrong_call(self):
        done = run_script(self.root / "out", "--tag", "v9.9.9")
        self.assertEqual((2, ""), (done.returncode, done.stdout))
        self.assertIn("v9.9.9", done.stderr)
        self.assertEqual([], self.everything())

    def test_a_failure_halfway_leaves_nothing(self):
        """W-4 A. Git fails at the first, the fourth and the last of the seven commits, and assembly at a delta."""
        clone = self.own_clone()
        (self.root / "tools").mkdir()
        (self.root / "count").write_text("0", encoding="utf-8")
        before = self.everything()
        for good in (0, 3, 6):
            with self.subTest(good=good):
                (self.root / "count").write_text("0", encoding="utf-8")
                (self.root / "tools" / "git").write_text(
                    f'#!/bin/sh\ncase " $* " in *" commit "*)\n  n=$(cat "{self.root}/count")\n'
                    f'  [ "$n" -ge {good} ] && {{ echo "no more commits" >&2; exit 1; }}\n'
                    f'  echo $((n + 1)) > "{self.root}/count";;\nesac\nexec "{shutil.which("git")}" "$@"\n', encoding="utf-8")
                (self.root / "tools" / "git").chmod(0o755)
                done = run_script(self.root / "out", env={**os.environ, "PATH": f"{self.root}/tools:{os.environ['PATH']}"})
                self.assertEqual((1, ""), (done.returncode, done.stdout))
                self.assertIn("no more commits", done.stderr)
                self.assertNotIn("Traceback", done.stderr)
                self.assertEqual(str(good), (self.root / "count").read_text(encoding="utf-8").strip())
                (self.root / "tools" / "git").unlink()
                self.assertEqual(before, self.everything())
        with self.subTest("a delta with no section"):
            delta = clone / PLAIN / "organization" / LAYER / "deltas" / "dates.md"
            delta.write_text(delta.read_text(encoding="utf-8").replace("error-prevention", "no-such-part"), encoding="utf-8")
            done = run_script(self.root / "out", root=clone)
            self.assertEqual((1, ""), (done.returncode, done.stdout))
            self.assertIn('the base has no section "no-such-part"', done.stderr)
            self.assertNotIn("Traceback", done.stderr)
            self.assertEqual(before, self.everything())

    def test_without_git_it_says_so_and_leaves_nothing(self):
        (self.root / "tools").mkdir()
        done = run_script(self.root / "out", env={**os.environ, "PATH": str(self.root / "tools")})
        self.assertEqual((1, ""), (done.returncode, done.stdout))
        self.assertIn("git", done.stderr)
        self.assertNotIn("Traceback", done.stderr)
        self.assertEqual([str(self.root / "tools")], self.everything())

    def test_a_package_at_another_version_is_refused(self):
        """The versions in the fixtures start from 0.1.0. A changed one would otherwise pass unseen."""
        clone = self.own_clone()
        manifest = clone / PACKAGE / ".claude-plugin" / "plugin.json"
        manifest.write_text(manifest.read_text(encoding="utf-8").replace('"0.1.0"', '"0.4.0"'), encoding="utf-8")
        done = run_script(self.root / "out", root=clone)
        self.assertEqual((1, ""), (done.returncode, done.stdout))
        self.assertIn('plugin.json doesn\'t have this text once: "version": "0.1.0"', done.stderr)
        self.assertEqual([str(clone)], [str(path) for path in self.root.iterdir()])


if __name__ == "__main__":
    unittest.main()
