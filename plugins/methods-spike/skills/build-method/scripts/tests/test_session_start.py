# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for the plugin's SessionStart hook, on the real package.

The hook is in the plugin's hooks/ folder because it belongs to neither method. Its
tests are here because this is where tools/run_tests.py looks. A copy of the real rules is
released in throwaway repositories. What the record says in each case is tested in
spikes/methods-machinery, on a smaller base.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[4]
SOURCES = ("startup", "resume", "clear", "compact", "fork")
CAP = 10_000  # characters per hook output string (code.claude.com/docs, hooks)
FULL_CACHE = 10  # seconds that a start with everything in the cache may take (ST5 A)
QUIET = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
root = None  # the throwaway repositories, and the plugin's data folder with a full cache


def git(folder, *arguments):
    subprocess.run(["git", "-c", "user.name=Example", "-c", "user.email=person@localhost", *arguments], cwd=folder,
                   env={**os.environ, **QUIET}, capture_output=True, check=True)


def release(folder, tag):
    git(folder, "init", "-q")
    git(folder, "add", "-A")
    git(folder, "commit", "-q", "-m", "A release")
    git(folder, "tag", tag)


def setUpModule():
    """Release the real package as a base, and an organization's copy of it."""
    global root
    folder = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(folder.cleanup)
    root = Path(folder.name).resolve()
    base, methods = root / "methods-base", root / "example-methods"
    shutil.copytree(PLUGIN, base / "plugins" / PLUGIN.name, ignore=shutil.ignore_patterns("__pycache__"))
    version = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    release(base, f"{PLUGIN.name}-v{version}")
    layer = methods / "methods" / "layers" / "example-org"
    layer.mkdir(parents=True)
    (layer / "layer.json").write_text(json.dumps({
        "kind": "organization", "name": "example-org", "version": "1.0.0", "base": f"{PLUGIN.name} {version}",
        "values": {"base-source": {"value": "../methods-base", "lock": False}}}), encoding="utf-8")
    subprocess.run([sys.executable, "-I", str(PLUGIN / "machinery" / "assemble.py"), "--base", str(PLUGIN),
                    "--layer", str(layer), "--out", str(methods / "methods" / "copy")], capture_output=True, check=True)
    release(methods, "v1.0.0")
    (root / "refused").mkdir()
    (root / "service").mkdir()
    (root / "service" / ".methods.json").write_text(
        '{"source": "../example-methods", "tag": "v1.0.0", "copy": "methods/copy"}\n', encoding="utf-8")
    run_hook()


def run_hook(source="startup", session="session-1", plugin=PLUGIN, stdin=None, project="service", data="data"):
    """The hook's process. In the folder "refused", no copy is named, so no method can run."""
    payload = json.dumps({"session_id": session, "source": source}) if stdin is None else stdin
    env = {**os.environ, **QUIET, "CLAUDE_PLUGIN_ROOT": str(plugin), "CLAUDE_PLUGIN_DATA": str(root / data),
           "CLAUDE_PROJECT_DIR": str(root / project)}
    return subprocess.run([sys.executable, "-I", str(plugin / "hooks" / "session_start.py")], input=payload, env=env,
                          capture_output=True, text=True)


def index_id(text):
    return re.search(r"index id: ([0-9a-f]{10})\b", text).group(1)


class Registration(unittest.TestCase):
    def test_registered_for_each_source_and_runs_the_script(self):
        config = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))
        matched = set()
        for group in config["hooks"]["SessionStart"]:
            matched |= set(group["matcher"].split("|"))
            for hook in group["hooks"]:
                self.assertIn('"${CLAUDE_PLUGIN_ROOT}/hooks/session_start.py"', hook["command"])
                self.assertFalse(hook.get("async"), "an async hook can miss the first prompt")
        self.assertEqual(set(SOURCES), matched)

    def test_the_hook_may_run_longer_than_all_fetching(self):
        """ST5 A: 60 seconds for the hook and 45 for fetching, so that a verdict is always printed."""
        config = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))
        self.assertEqual([60], [hook["timeout"] for group in config["hooks"]["SessionStart"] for hook in group["hooks"]])


    def test_the_gate_is_registered_and_blocks_when_it_fails(self):
        """RV9-Q4 A. On a session's start there is nothing to block, so onFailure isn't used there."""
        events = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
        self.assertEqual({"SessionStart", "PreToolUse", "UserPromptExpansion"}, set(events))
        for event in ("PreToolUse", "UserPromptExpansion"):
            with self.subTest(event=event):
                self.assertEqual(1, len(events[event]))
                (hook,) = events[event][0]["hooks"]
                self.assertEqual('python3 -I "${CLAUDE_PLUGIN_ROOT}/hooks/gate.py"', hook["command"])
                self.assertEqual("block", hook["onFailure"])
                self.assertFalse(hook.get("async"), "an async hook can't block")
        self.assertEqual({"Skill", "Read", "Grep", "Glob", "Bash", "PowerShell", "Monitor", "Edit", "Write", "NotebookEdit"},
                         set(events["PreToolUse"][0]["matcher"].split("|")))
        self.assertNotIn("matcher", events["UserPromptExpansion"][0])


class Output(unittest.TestCase):
    def test_every_source_is_under_the_cap_even_at_long_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            long, data = Path(tmp).resolve(), Path(tmp).resolve() / "data"
            while len(str(long)) < 900:  # near macOS's 1,024-character path limit
                long = long / ("p" * 90)
            while len(str(data)) < 600:
                data = data / ("d" * 90)
            for folder in ("hooks", "machinery", "contract", ".claude-plugin"):
                shutil.copytree(PLUGIN / folder, long / folder, ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copy(PLUGIN / "base.json", long / "base.json")
            for project in ("service", "refused"):
                for source in SOURCES:
                    with self.subTest(project=project, source=source):
                        done = run_hook(source, plugin=long, project=project, data=data)
                        self.assertEqual((0, ""), (done.returncode, done.stderr))
                        self.assertIn(str(long), done.stdout)
                        self.assertEqual(project == "service", str(data) in done.stdout)
                        self.assertLess(len(done.stdout), CAP)

    def test_names_the_plugin_folder_the_source_and_both_skills(self):
        for source in SOURCES:
            with self.subTest(source=source):
                out = run_hook(source).stdout
                self.assertIn(f"source: {source}", out)
                self.assertIn(str(PLUGIN), out)
                self.assertIn("methods-spike:build-method", out)
                self.assertIn("methods-spike:specification-method", out)

    def test_the_real_rules_match_and_the_index_sends_the_session_to_the_copy(self):
        out = run_hook().stdout
        self.assertRegex(out, r"(?m)^rebuild: matched$")
        self.assertIn("Read rule files only from the copy named above, never from anywhere else, the plugin's other folders "
                      "included.", " ".join(out.split()))
        self.assertNotIn("from the plugin folder", out)

    def test_every_file_the_head_names_is_in_the_copy_that_the_index_names(self):
        copy = re.search(r"(?m)^- copy: (.+)$", run_hook().stdout)
        self.assertTrue(copy, "the index names no copy")
        head = (PLUGIN / "skills" / "build-method" / "SKILL.md").read_text(encoding="utf-8")
        named = set(re.findall(r"`COPY/([^`]+\.md)`", head))
        self.assertGreater(len(named), 30)
        self.assertEqual([], [name for name in sorted(named) if not (Path(copy[1]) / name).is_file()])

    def test_a_start_with_a_full_cache_is_quick(self):
        began = time.monotonic()
        self.assertIn("rebuild: matched", run_hook().stdout)
        self.assertLess(time.monotonic() - began, FULL_CACHE)

    def test_the_index_id_belongs_to_one_session_and_source(self):
        ids = {index_id(run_hook(src, ses).stdout) for src in SOURCES for ses in ("one", "two")}
        self.assertEqual(10, len(ids))
        self.assertEqual(index_id(run_hook().stdout), index_id(run_hook().stdout))

    def test_only_compact_asks_for_the_rules_to_be_read_again(self):
        for project in ("service", "refused"):
            for source in SOURCES:
                with self.subTest(project=project, source=source):
                    asked = "read again" in run_hook(source, project=project).stdout.lower()
                    self.assertEqual((project, source) == ("service", "compact"), asked)

    def test_holds_no_line_of_either_method(self):
        out = "".join(run_hook(source, project=project).stdout for source in SOURCES for project in ("service", "refused"))
        for skill in ("build-method", "specification-method"):
            text = (PLUGIN / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
            for line in text.splitlines():
                if len(line.strip()) >= 40:
                    self.assertNotIn(line.strip(), out)

    def test_unreadable_input_still_gives_the_index_and_offers_no_method(self):
        for stdin in ("", "not json", "[]"):
            with self.subTest(stdin=stdin):
                done = run_hook(stdin=stdin)
                self.assertEqual(0, done.returncode, done.stderr)
                self.assertIn("source: unknown", done.stdout)
                self.assertNotIn("methods-spike:", done.stdout)


class Names(unittest.TestCase):
    """The names that an organization sets reach the session, in the index (T-1 A)."""

    @classmethod
    def setUpClass(cls):
        """A second organization's copy of the real rules, with its own name, folder and state file."""
        methods, project = root / "renamed-methods", root / "renamed"
        shutil.copytree(root / "example-methods" / "methods" / "layers", methods / "methods" / "layers")
        layer = methods / "methods" / "layers" / "example-org"
        data = json.loads((layer / "layer.json").read_text(encoding="utf-8"))
        for name, value in (("build-method-name", "Example Flow"), ("build-docs-folder", "build-notes"),
                            ("build-state-file", "progress.md")):
            data["values"][name] = {"value": value, "lock": False}
        (layer / "layer.json").write_text(json.dumps(data), encoding="utf-8")
        subprocess.run([sys.executable, "-I", str(PLUGIN / "machinery" / "assemble.py"), "--base", str(PLUGIN),
                        "--layer", str(layer), "--out", str(methods / "methods" / "copy")], capture_output=True, check=True)
        release(methods, "v1.0.0")
        project.mkdir()
        (project / ".methods.json").write_text(
            '{"source": "../renamed-methods", "tag": "v1.0.0", "copy": "methods/copy"}\n', encoding="utf-8")

    def check_names(self, project, *lines):
        for source in SOURCES:
            with self.subTest(source=source):
                out = run_hook(source, project=project).stdout
                self.assertRegex(out, r"(?m)^rebuild: matched$")
                self.assertEqual(list(lines), re.findall(r"(?m)^- build method .*$", out))
                self.assertLess(len(out), CAP)

    def test_an_organizations_three_values_reach_the_session_at_all_five_starts(self):
        self.check_names("renamed", "- build method name: Example Flow", "- build method folder: build-notes",
                         "- build method state file: progress.md")

    def test_todays_names_reach_the_session_where_no_layer_sets_them(self):
        self.check_names("service", "- build method name: AI-DLC", "- build method folder: aidlc-docs",
                         "- build method state file: aidlc-state.md")

    def test_every_line_of_the_index_that_the_head_names_is_there(self):
        head = (PLUGIN / "skills" / "build-method" / "SKILL.md").read_text(encoding="utf-8")
        named = set(re.findall(r"`(- [a-z ]+:)`", head))
        self.assertEqual({"- copy:", "- build method name:", "- build method folder:", "- build method state file:"}, named)
        out = run_hook(project="renamed").stdout
        self.assertEqual([], [line for line in sorted(named) if not re.search(rf"(?m)^{line} \S", out)])


if __name__ == "__main__":
    unittest.main()
