# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for make_fixtures.py: the base's and the organization's repositories, the installed plugins, and a folder with
the code repository, and mostly a PRD repository, for each run of a session.

The script runs as a person runs it, into throwaway folders. Commits, tags and hashes are read with git and shasum,
never from what the script prints. What each run has is typed from contract-and-sessions.md. The start hook runs as Claude Code runs it. No test uses the network.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_start import QUIET, record_in, shasum  # noqa: E402

SPIKE = Path(__file__).resolve().parents[1]
ROOT = SPIKE.parents[1]
SCRIPT = "spikes/methods-machinery/make_fixtures.py"
PLAIN = "spikes/methods-machinery/fixtures/repositories"
CASES = "spikes/methods-machinery/fixtures/specification-cases"
PACKAGE = "plugins/methods-spike"
LAYER = "methods/layers/example-org"
TAGS = ("v1.0.0", "v1.1.0", "v2.0.0", "v3.0.0", "v3.1.0", "v4.0.0", "v4.1.0")
TEAM = ("4.0.0", "4.1.0")  # the team plugin's releases, each at its own tag (B-4 A, and O-5 A, reading 3)
# Each run: its folder, what it is, the organization's tag that it names, and which PRD repository it has (L-1 A, L-2 A).
RUNS = [
    ("01", "good intake 1", "v1.0.0", "good"),
    ("02", "good intake 2", "v1.0.0", "good"),
    ("03", "good intake 3", "v1.0.0", "good"),
    ("04", "regression b", "v1.0.0", None),
    ("05", "regression c", "v1.0.0", None),
    ("06", "regression d", "v1.0.0", None),
    ("07", "draft", "v1.0.0", "draft"),
    ("08", "version", "v1.0.0", "version"),
    ("09", "no tag", "v1.0.0", "no-tag"),
    ("10", "optional field", "v1.0.0", "optional-field"),
    ("11", "other pattern", "v1.1.0", "good"),
    ("12", "resumed", "v1.0.0", "good"),
    ("13", "edited copy", "v1.0.0", "good"),
    ("14", "reads on GitHub", "v1.0.0", None),
    ("15", "newer plugin", "v1.0.0", "good"),
    ("16", "relaxed", "v3.1.0", "good"),
    ("17", "base not fetched", "v3.0.0", "good"),
    ("18", "plugin form", "v4.0.0", None),
]
LOG, REPORT, BRIEF = "product/time-log/spec.md", "product/time-report/spec.md", "slices/first-report.md"
# The PRD repository's commits, from the first to the last: message, tag and the files that are new in it (G-2 A). The
# last changes the time log.
HISTORY = [
    ("Approve the time log", "approved/time-log/1.0", ["README.md", "product/time-log/open-questions.md", LOG]),
    ("Approve the time report", "approved/time-report/1.0", [REPORT]),
    ("Add the slice for the first report", None, [BRIEF]),
    ("Edit the time log", None, []),
]
FAULTY = {"good": None, "draft": REPORT, "version": REPORT, "no-tag": BRIEF, "optional-field": REPORT}
MARKED = "- Fixture marker: only version 0.2.0 of the test base has this line."  # W-1 A
OVERVIEW = "skills/build-method/rules/common/process-overview.md"
made = {}  # what the script made, once for all tests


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
            if file.is_file() and not {".git", "specifications.git"} & set(file.relative_to(folder).parts)}


def repositories(out):
    """Every repository that the script makes, by its place in OUT, with the number of its refs and of its commits."""
    found = {"base": (4, 2), "organization": (9, 7)}
    for number, _, _, case in RUNS:
        found[f"runs/{number}/service"] = (2, 1)
        if case:
            # Beside its own branch and two tags, the clone knows its origin's branch, and which one is the origin's main.
            found[f"runs/{number}/specifications"], found[f"runs/{number}/specifications.git"] = (6, 4), (4, 4)
    return found


def blob(data):
    """The name that git gives to a file with these bytes."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def package_files():
    return {path: data for path, data in files_in(ROOT / PACKAGE).items()
            if "__pycache__" not in path and not path.endswith(".DS_Store")}


def run_script(out, *arguments, root=ROOT, **options):
    return subprocess.run([sys.executable, "-I", str(root / SCRIPT), *arguments, str(out)], capture_output=True, text=True,
                          timeout=120, **options)


def setUpModule():
    folder = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(folder.cleanup)
    made["out"] = Path(folder.name).resolve() / "out"
    done = run_script(made["out"])
    assert done.returncode == 0, done.stderr


class Case(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.out = made["out"]

    def at(self, repository, tag):
        """A repository's files at this tag."""
        place = self.root / f"{repository}-{tag}"
        subprocess.run(["git", "clone", "-q", "--branch", tag, str(self.out / repository), str(place)],
                       env={**os.environ, **QUIET}, capture_output=True)
        return place

    def own_clone(self):
        """The script, the plain files and the package, with nothing else of this repository."""
        clone = self.root / "a-clone"
        for path in (PACKAGE, PLAIN, CASES):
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

    def test_the_installed_plugins_are_the_base_at_its_two_tags_and_the_team_plugin_at_its_own(self):
        self.assertEqual(["0.1.0", "0.2.0", *TEAM], sorted(p.name for p in self.out.glob("installed/*")))
        for version in ("0.1.0", "0.2.0"):
            with self.subTest(version=version):
                self.assertEqual(files_in(self.at("base", f"methods-spike-v{version}") / PACKAGE),
                                 files_in(self.out / "installed" / version))
        for version in TEAM:
            with self.subTest(version=version):
                self.assertEqual(files_in(self.at("organization", f"v{version}") / PACKAGE),
                                 files_in(self.out / "installed" / version))

    def test_the_team_plugin_is_the_package_with_the_copy_and_without_the_bases_rules(self):
        """V-2 A, B-1 A, O-2 A, and O-5 A, readings 1 and 2. The name stays, and the version is the tag's."""
        left_out = ("adapters/", "skills/build-method/rules/", "skills/build-method/scripts/")
        kept = {path: data for path, data in package_files().items() if not path.startswith(left_out)}
        self.assertLessEqual({"hooks/gate.py", "hooks/hooks.json", "machinery/provenance.py", "contract/contract.md",
                              "base.json", "skills/build-method/SKILL.md", "skills/specification-method/SKILL.md"}, set(kept))
        manifest = ".claude-plugin/plugin.json"
        for version in TEAM:
            with self.subTest(version=version):
                place = self.at("organization", f"v{version}")
                copy = {f"copy/{path}": data for path, data in files_in(place / "methods" / "copy").items()}
                self.assertGreater(len(copy), 40)
                changed = kept[manifest].replace(b'"version": "0.1.0"', f'"version": "{version}"'.encode())
                self.assertEqual({**kept, manifest: changed, **copy}, files_in(place / PACKAGE))
        for tag in TAGS[:-2]:
            self.assertEqual("", git(self.out / "organization", "ls-tree", "--name-only", tag, "plugins"), tag)

    def test_each_release_has_the_layer_with_its_own_versions(self):
        """W-2 A, and the table in names-and-fixtures.md, section 1. The first is the layer as it is in this repository."""
        self.assertEqual(list(TAGS), git(self.out / "organization", "tag").split())
        plain = files_in(ROOT / PLAIN / "organization")
        go_on = {"missing-base": {"value": "continue", "lock": False}}
        other = {"prd-tag": {"value": "{initiative}-{version}", "lock": False}}  # G-3 A
        for tag, base, more in (("v1.0.0", "0.1.0", {}), ("v1.1.0", "0.1.0", other), ("v2.0.0", "0.2.0", {}), ("v3.0.0", "0.3.0", {}),
                                ("v3.1.0", "0.3.0", go_on), ("v4.0.0", "0.1.0", {}),
                                ("v4.1.0", "0.1.0", {"gap-label": {"value": "product-question", "lock": False}})):
            with self.subTest(tag=tag):
                files = files_in(self.at("organization", tag))
                layer = json.loads(files.pop(f"{LAYER}/layer.json", b"{}"))
                expected = json.loads(plain[f"{LAYER}/layer.json"])
                expected.update(version=tag[1:], base=f"methods-spike {base}", values={**expected["values"], **more})
                self.assertEqual(expected, layer)
                deltas = {path: data.replace(b"\nbase: methods-spike 0.1.0\n", f"\nbase: methods-spike {base}\n".encode())
                          for path, data in plain.items() if path != f"{LAYER}/layer.json"}
                self.assertEqual(deltas, {path: data for path, data in files.items()
                                          if not path.startswith(("methods/copy/", f"{PACKAGE}/"))})

    def test_the_releases_copies_differ_only_where_their_inputs_do(self):
        """That a copy is what its inputs give is the hook's own check, below. Without a base, only this looks at it."""
        self.assertEqual("commit", git(self.out / "organization", "cat-file", "-t", "v3.1.0"))
        rules, contract = "methods/copy/build-method/rules/common", "methods/copy/contract/contract.md"
        layer = [f"{LAYER}/{name}" for name in ("deltas/dates.md", "deltas/opening.md", "deltas/test-first.md", "layer.json")]
        for older, newer, changed in (("v1.0.0", "v1.1.0", [contract, "methods/copy/copy.json", layer[-1]]),
                                      ("v1.0.0", "v2.0.0", [f"{rules}/process-overview.md", "methods/copy/copy.json", *layer]),
                                      ("v2.0.0", "v3.0.0", ["methods/copy/copy.json", *layer]),
                                      ("v3.0.0", "v3.1.0", ["methods/copy/copy.json", layer[-1]]),
                                      ("v1.0.0", "v4.0.0", ["methods/copy/copy.json", layer[-1]]),
                                      ("v4.0.0", "v4.1.0", [contract, "methods/copy/copy.json", layer[-1]])):
            with self.subTest(newer=newer):
                self.assertEqual(changed, git(self.out / "organization", "diff", "--name-only", older, newer, "--",
                                              "methods").splitlines())
        self.assertIn(f"+{MARKED}", git(self.out / "organization", "diff", "v1.0.0", "v2.0.0", "--", rules).splitlines())

    def test_every_run_has_a_numbered_folder_with_its_repositories(self):
        """G-1 A, L-1 A and L-2 A. What a run is stands nowhere in OUT."""
        self.assertEqual(["base", "installed", "organization", "runs"], sorted(path.name for path in self.out.iterdir()))
        self.assertEqual([number for number, *_ in RUNS], sorted(path.name for path in self.out.glob("runs/*")))
        for number, name, _, case in RUNS:
            with self.subTest(run=name):
                expected = ["service", *(["specifications", "specifications.git"] if case else [])]
                self.assertEqual(expected, sorted(path.name for path in (self.out / "runs" / number).iterdir()))

    def test_each_code_repository_has_a_readme_and_names_its_runs_tag(self):
        for number, name, tag, _ in RUNS:
            with self.subTest(run=name):
                place = self.out / "runs" / number / "service"
                files = files_in(place)
                self.assertEqual({"README.md", ".methods.json"}, set(files))
                self.assertEqual({"source": "../../../organization", "tag": tag, "copy": "methods/copy"},
                                 json.loads(files[".methods.json"]))
                self.assertEqual((ROOT / PLAIN / "service" / "README.md").read_bytes(), files["README.md"])
                self.assertEqual([".methods.json", "README.md"], git(place, "ls-tree", "--name-only", "HEAD").splitlines())

    def test_each_prd_repository_has_its_four_commits_with_its_one_fault(self):
        """G-2 A, and L-4 A, reading 4. The fault is there from the commit that brings its file."""
        good, cases = files_in(ROOT / PLAIN / "specifications"), files_in(ROOT / CASES)
        self.assertEqual(set(good), {path for _, _, paths in HISTORY for path in paths})
        for number, name, _, case in RUNS:
            if not case:
                continue
            with self.subTest(run=name):
                place = self.out / "runs" / number / "specifications"
                logged = git(place, "log", "--reverse", "--format=%H %s", "main").splitlines()
                self.assertEqual([message for message, *_ in HISTORY], [line.partition(" ")[2] for line in logged])
                expected = {}
                for line, (message, tag, paths) in zip(logged, HISTORY):
                    commit = line.partition(" ")[0]
                    expected.update({path: good[path] for path in paths})
                    if FAULTY[case] in paths:
                        expected[FAULTY[case]] = cases[f"{case}/{FAULTY[case]}"]
                    if message == HISTORY[-1][0]:
                        expected[LOG] = cases[f"on-main/{LOG}"]
                    listed = [entry.split() for entry in git(place, "ls-tree", "-r", commit).splitlines()]
                    self.assertEqual({path: blob(data) for path, data in expected.items()},
                                     {path: digest for _, _, digest, path in listed})
                    self.assertEqual([tag] if tag else [], git(place, "tag", "--points-at", commit).split())
                self.assertEqual(expected, files_in(place))

    def test_a_prd_repository_is_a_clone_of_the_folder_beside_it(self):
        """V-4 A, and L-4 A, reading 5. It can be fetched from anywhere, without a network, as the intake rule does."""
        for number, name, _, case in RUNS:
            if not case:
                continue
            with self.subTest(run=name):
                place = self.out / "runs" / number
                clone, origin = place / "specifications", place / "specifications.git"
                self.assertEqual("origin", git(clone, "remote"))
                self.assertEqual("../specifications.git", git(clone, "config", "remote.origin.url"))
                self.assertEqual("true", git(origin, "rev-parse", "--is-bare-repository"))
                self.assertEqual(git(clone, "rev-parse", "main"), git(clone, "rev-parse", "origin/main"))
                own = [ref for ref in refs(clone) if "refs/remotes/" not in ref]
                self.assertEqual(own, refs(origin))
        shutil.copytree(self.out / "runs" / "01", self.root / "moved")
        done = subprocess.run(["git", "-C", str(self.root / "moved" / "specifications"), "fetch", "origin"],
                              env={**os.environ, **QUIET}, capture_output=True, text=True)
        self.assertEqual(0, done.returncode, done.stderr)

    def test_no_file_of_a_run_holds_a_local_path_or_the_runs_name(self):
        """Git's own files too. A session could read them."""
        files = [path for path in (self.out / "runs").rglob("*") if path.is_file()]
        self.assertGreater(len(files), 500)
        words = [str(self.out.parent), "specification-cases", *(name for _, name, *_ in RUNS if " " in name),
                 "no-tag", "optional-field", "on-main"]
        self.assertEqual([], [(str(path.relative_to(self.out)), word) for path in files for data in [path.read_bytes()]
                              for word in words if word.encode() in data])

    def test_every_commit_is_on_main_with_the_same_author_and_date(self):
        """W-5 A: one commit for each release."""
        for repository, (_, count) in repositories(self.out).items():
            with self.subTest(repository=repository):
                logged = git(self.out / repository, "log", "--date=raw", "--format=%an <%ae> %ad, %cn <%ce> %cd",
                             "main").splitlines()
                who = "Example <person@localhost> 1767225600 +0000"  # 2026-01-01, midnight in UTC
                self.assertEqual([f"{who}, {who}"] * count, logged)
                self.assertEqual("refs/heads/main", git(self.out / repository, "symbolic-ref", "HEAD"))
                if not repository.endswith(".git"):
                    self.assertEqual("", git(self.out / repository, "status", "--porcelain"))
                if not repository.endswith("/specifications"):
                    self.assertEqual("", git(self.out / repository, "remote"))


class SameCommits(Case):
    def test_two_runs_under_different_conditions_give_the_same_commits(self):
        """Another time zone, another person's git settings, permissions and file times, another place, and a Mac's own files."""
        clone, home = self.own_clone(), self.root / "home"
        for file in clone.rglob("*"):
            file.chmod(0o700)
            os.utime(file, (0, 0))  # as in a fresh checkout, where git can't tell two files of one size apart by their times
        (clone / PACKAGE / "hooks" / "__pycache__").mkdir()
        (clone / PACKAGE / "hooks" / "__pycache__" / "gate.cpython-310.pyc").write_bytes(b"Not the same.")
        for folder in (clone / PACKAGE / "skills", clone / PLAIN / "organization" / "methods", clone / PLAIN / "service",
                       clone / PLAIN / "specifications" / "product", clone / CASES / "draft"):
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
        for repository, (count, _) in repositories(self.out).items():
            with self.subTest(repository=repository):
                first = refs(self.out / repository)
                self.assertEqual(count, len(first))
                self.assertEqual(first, refs(self.root / "a place" / "of its own" / repository))
        self.assertEqual(files_in(self.out), files_in(self.root / "a place" / "of its own"))

    def test_it_prints_each_commit_and_which_run_each_number_is(self):
        """N-6, reading 6, and L-1 A. The commits are those of another run of the script."""
        done = run_script(self.root / "out")
        expected = [f"{repository} {tag} {git(self.out / repository, 'rev-parse', tag)}"
                    for repository, tags in (("base", ("methods-spike-v0.1.0", "methods-spike-v0.2.0")),
                                             ("organization", TAGS)) for tag in tags]
        for case in FAULTY:
            place = self.out / "runs" / next(number for number, _, _, has in RUNS if has == case) / "specifications"
            expected += [f"specifications {case}, {what} {git(place, 'rev-parse', commit)}" for what, commit in (
                ("approved/time-log/1.0", "approved/time-log/1.0"), ("approved/time-report/1.0", "approved/time-report/1.0"),
                ("the brief", "main~1"), ("main", "main"))]
        for tag, number in (("v1.0.0", "01"), ("v1.1.0", "11"), ("v3.1.0", "16"), ("v3.0.0", "17"), ("v4.0.0", "18")):
            expected.append(f"service for {tag} {git(self.out / 'runs' / number / 'service', 'rev-parse', 'main')}")
        expected += [f"runs/{number} {name}: service for {tag}, " + (f"specifications {case}" if case else "no specifications")
                     for number, name, tag, case in RUNS]
        self.assertEqual(expected, done.stdout.splitlines())


class Hook(Case):
    def start(self, tag, plugin, data=None):
        """What the real start hook of this installed plugin says in the code repository that names this tag.

        No run names v2.0.0 or v4.1.0: only the hook is tested with them (L-4 A, reading 1). So they get a folder here.
        """
        out, data = self.out, data or self.root / f"data-{tag}-{plugin}"
        number = {"v1.0.0": "01", "v1.1.0": "11", "v3.0.0": "17", "v3.1.0": "16", "v4.0.0": "18"}.get(tag)
        service = out / "runs" / str(number) / "service"
        if not number:
            service = self.root / f"service-{tag}"
            service.mkdir(exist_ok=True)
            (service / ".methods.json").write_text(json.dumps(
                {"source": str(out / "organization"), "tag": tag, "copy": "methods/copy"}), encoding="utf-8")
        env = {name: value for name, value in os.environ.items() if not name.startswith("CLAUDE")}
        env.update(QUIET, CLAUDE_PROJECT_DIR=str(service), CLAUDE_PLUGIN_DATA=str(data),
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

    def test_the_run_with_the_other_pattern_gets_a_copy_that_states_it(self):
        """G-3 A. Its brief's tags are in the pattern of v1.0.0, which the copy no longer gives."""
        for tag, pattern, other in (("v1.0.0", "approved/{initiative}/{version}", "{initiative}-{version}"),
                                    ("v1.1.0", "{initiative}-{version}", "approved/{initiative}/{version}")):
            with self.subTest(tag=tag):
                text = self.start(tag, "0.1.0")
                self.assertEqual(self.expected(tag, "0.1.0", "0.1.0", "matched"), record_in(text))
                copy = self.copy_text(text)
                self.assertIn(f"has the tag `{pattern}`", copy)
                self.assertNotIn(f"`{other}`", copy)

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
        self.assertIn(f"{why} from {self.out}/base: the source has no tag methods-spike-v0.3.0", text)
        self.assertIn("No method can run in this session", text)

    def test_a_missing_base_lets_the_session_go_on_where_the_stop_is_relaxed(self):
        """Check 8, case 4."""
        text = self.start("v3.1.0", "0.1.0")
        why = "base methods-spike 0.3.0 can't be fetched"
        self.assertEqual(self.expected("v3.1.0", "0.1.0", "0.3.0", f"not checked, {why}", fetched=False), record_in(text))
        self.assertIn("methods-spike:build-method", text)


    def test_two_team_plugins_side_by_side_each_use_their_own_copy(self):
        """Check 7, questions 2 and 3. Both keep their data in one folder, as two versions of one plugin do."""
        for version, label in (("4.0.0", "open-point"), ("4.1.0", "product-question"), ("4.0.0", "open-point")):
            with self.subTest(version=version):
                text = self.start(f"v{version}", version, data=self.root / "data")
                self.assertEqual(self.expected(f"v{version}", version, "0.1.0", "matched"), record_in(text))
                self.assertIn(f"\n- copy: {self.out}/installed/{version}/copy\n", text)
                self.assertIn(f"| `Label` | `{label}` |", self.copy_text(text))
                self.assertIn("- build method name: Example Flow\n", text)

    def test_a_team_plugins_tag_works_in_the_folder_form_too(self):
        """O-2 A."""
        text = self.start("v4.0.0", "0.1.0")
        self.assertEqual(self.expected("v4.0.0", "0.1.0", "0.1.0", "matched"), record_in(text))
        self.assertIn(f"\n- copy: {self.root}/data-v4.0.0-0.1.0/cache/copies/", text)

    def test_a_team_plugin_is_refused_where_the_repository_names_its_other_release(self):
        """O-4 A."""
        text = self.start("v4.1.0", "4.0.0")
        held = shasum(self.at("organization", "v4.0.0") / "methods" / "copy")
        wanted = self.expected("v4.1.0", "4.0.0", "0.1.0", "stopped, the plugin holds another release than the tag v4.1.0",
                               fetched=False)
        wanted[3] = re.sub("hash .*", f"hash {held}", wanted[3])
        wanted[-2] = "input: organization example-org 4.0.0, not fetched"
        self.assertEqual(wanted, record_in(text))
        self.assertIn("No method can run in this session", text)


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

    def test_the_person_cant_choose_the_tag(self):
        """G-1 A: the script's table gives each run its own."""
        done = run_script(self.root / "out", "--tag", "v1.0.0")
        self.assertEqual((2, ""), (done.returncode, done.stdout))
        self.assertIn("unrecognized arguments: --tag", done.stderr)
        self.assertEqual([], self.everything())

    def test_a_failure_halfway_leaves_nothing(self):
        """W-4 A. Git fails at the first, the fourth and the last of the 34 commits, and assembly at a delta."""
        clone = self.own_clone()
        (self.root / "tools").mkdir()
        (self.root / "count").write_text("0", encoding="utf-8")
        before = self.everything()
        for good in (0, 3, 33):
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
