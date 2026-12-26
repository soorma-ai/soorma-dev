# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for the probes' packages: how make_probes.py builds them, and what their hooks do.

The hooks run as Claude Code runs them: as a command, with the event as JSON on stdin. The packages
are built from this repository's real plugin, with its head and hooks as they were at 615dea7.
"""

import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SPIKE = Path(__file__).resolve().parents[1]
ROOT = SPIKE.parents[1]
SESSION = "11111111-2222-3333-4444-555555555555"
MARK = "methods gate:"


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def frozen_repository(case):
    """The folder to build the probes' packages from, until this class's tests are done."""
    tmp = tempfile.TemporaryDirectory()
    case.addClassCleanup(tmp.cleanup)
    return load(SPIKE / "tests" / "frozen_package.py").copy_repository(Path(tmp.name))


class Case(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.out = Path(tmp.name).resolve() / "Runs"
        cls.maker = load(SPIKE / "make_probes.py")
        cls.maker.build(frozen_repository(cls), cls.out)

    def package(self, probe):
        return self.out / probe / "package" / "methods-spike"

    def copy(self, probe):
        return self.out / probe / "copy"

    def hook(self, probe, name, event):
        return subprocess.run(
            [sys.executable, "-I", str(self.package(probe) / "hooks" / name)],
            input=event if isinstance(event, str) else json.dumps(event), capture_output=True, text=True,
        )

    def start(self, probe, source="startup"):
        done = self.hook(probe, "probe_start.py", {"session_id": SESSION, "source": source})
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def gate(self, tool, probe="p1", cwd=None, **given):
        """The reason the gate refuses this call, or None when it lets it through."""
        done = self.hook(probe, "gate.py", {
            "hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": given,
            "cwd": str(cwd or self.out / probe / "work"),
        })
        self.assertEqual(done.returncode, 0, done.stderr)
        if not done.stdout.strip():
            return None
        said = json.loads(done.stdout)["hookSpecificOutput"]
        self.assertEqual((said["hookEventName"], said["permissionDecision"]), ("PreToolUse", "deny"))
        return said["permissionDecisionReason"]

    def refused(self, tool, **given):
        self.assertIn(MARK, self.gate(tool, **given) or "", f"not refused: {tool} {given}")

    def allowed(self, tool, **given):
        self.assertIsNone(self.gate(tool, **given), f"refused: {tool} {given}")


class PackageTests(Case):
    def test_the_copy_holds_every_rule_file_outside_the_package(self):
        rules = ROOT / "plugins" / "methods-spike" / "skills" / "build-method" / "rules"
        wanted = {p.relative_to(rules).as_posix(): p.read_bytes() for p in rules.rglob("*.md")}
        self.assertGreater(len(wanted), 30)
        for probe in ("p1", "p2"):
            made = self.copy(probe) / "build-method" / "rules"
            self.assertEqual({p.relative_to(made).as_posix(): p.read_bytes() for p in made.rglob("*.md")}, wanted)
            self.assertFalse(self.copy(probe).is_relative_to(self.package(probe)))

    def test_the_package_keeps_its_own_rules_as_a_wrong_answer(self):
        for probe in ("p1", "p2"):
            self.assertTrue((self.package(probe) / "skills/build-method/rules/workflow.md").is_file())

    def test_the_head_sends_the_session_to_the_copy_only(self):
        head = (self.package("p2") / "skills/build-method/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("`COPY/build-method/rules/workflow.md`", head)
        self.assertNotIn("](rules/", head)
        self.assertNotIn("${CLAUDE_SKILL_DIR}", head)
        self.assertEqual(re.findall(r"(?<!COPY/build-method/)\brules/\S*", head), [])

    def test_every_file_the_head_names_is_in_the_copy(self):
        head = (self.package("p2") / "skills/build-method/SKILL.md").read_text(encoding="utf-8")
        named = set(re.findall(r"`COPY/([^`]+\.md)`", head))
        self.assertGreater(len(named), 30)
        self.assertEqual([n for n in sorted(named) if not (self.copy("p2") / n).is_file()], [])

    def test_the_hooks_are_registered_and_a_failing_gate_blocks(self):
        events = json.loads((self.package("p1") / "hooks/hooks.json").read_text(encoding="utf-8"))["hooks"]
        self.assertEqual(set(events), {"SessionStart", "PreToolUse", "UserPromptExpansion"})
        self.assertEqual(events["SessionStart"][0]["matcher"], "startup|resume|clear|compact")
        tools = events["PreToolUse"][0]["matcher"].split("|")
        for tool in ("Skill", "Read", "Grep", "Glob", "Bash", "Edit", "Write", "NotebookEdit"):
            self.assertIn(tool, tools)
        for event in ("PreToolUse", "UserPromptExpansion"):
            self.assertEqual(events[event][0]["hooks"][0]["onFailure"], "block")

    def test_a_folder_that_holds_something_is_left_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            kept = Path(tmp) / "notes.txt"
            kept.write_text("mine", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "not empty"):
                self.maker.build(ROOT, Path(tmp))
            self.assertEqual([p.name for p in Path(tmp).iterdir()], ["notes.txt"])

    def test_a_folder_inside_a_clone_is_refused(self):
        with self.assertRaisesRegex(ValueError, "inside a git clone"):
            self.maker.build(ROOT, SPIKE / "no-such-folder")
        self.assertFalse((SPIKE / "no-such-folder").exists())

    def test_the_source_comes_from_the_commit_not_the_working_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.maker.extract("HEAD", ["plugins/methods-spike"], Path(tmp))
            shown = subprocess.run(["git", "-C", str(ROOT), "show", "HEAD:plugins/methods-spike/README.md"],
                                   capture_output=True, check=True).stdout
            self.assertEqual((Path(tmp) / "plugins/methods-spike/README.md").read_bytes(), shown)


class StartTests(Case):
    def test_an_accepted_copy_is_named_and_the_methods_are_offered(self):
        text = self.start("p2")
        self.assertIn(f"- copy: {self.copy('p2')}\n", text)
        self.assertIn("- copy state: matched\n", text)
        self.assertIn("methods-spike:build-method", text)
        self.assertIn("Read rule files only from the copy named above", text)
        self.assertNotIn("only from the plugin folder", text)

    def test_a_refused_copy_is_named_with_the_reason_and_no_method_is_offered(self):
        text = self.start("p1")
        self.assertIn(f"- copy: {self.copy('p1')}\n", text)
        self.assertIn("- copy state: refused, mismatched\n", text)
        self.assertIn("No method can run in this session", text)
        self.assertNotIn("First action", text)

    def test_every_source_prints_the_index_under_the_cap(self):
        for probe in ("p1", "p2"):
            for source in ("startup", "resume", "clear", "compact"):
                text = self.start(probe, source)
                self.assertRegex(text, r"(?m)^- index id: [0-9a-f]{10}$")
                self.assertIn(f"- plugin folder: {self.package(probe)}\n", text)
                self.assertLess(len(text), 9000)


class GateTests(Case):
    def test_the_plugins_skills_are_refused_under_every_name(self):
        for name in ("methods-spike:build-method", "/methods-spike:build-method", "build-method",
                     "methods-spike:specification-method"):
            self.refused("Skill", skill=name)
        self.refused("Skill", command="methods-spike:build-method")
        self.refused("Skill")

    def test_another_plugins_skill_is_not_refused(self):
        self.allowed("Skill", skill="other-plugin:review")

    def test_file_tools_are_refused_in_the_copy_and_in_the_plugin(self):
        rule = "build-method/rules/workflow.md"
        self.refused("Read", file_path=str(self.copy("p1") / rule))
        self.refused("Read", file_path=str(self.package("p1") / "skills" / rule))
        self.refused("Read", file_path=str(self.out / "p1/work/../copy" / rule))
        self.refused("Edit", file_path=str(self.copy("p1") / rule), old_string="a", new_string="b")
        self.refused("Write", file_path=str(self.package("p1") / "probe-state.json"), content="{}")
        self.refused("NotebookEdit", notebook_path=str(self.copy("p1") / "a.ipynb"))

    def test_a_path_that_differs_in_case_or_goes_through_a_link_is_refused(self):
        rule = "build-method/rules/workflow.md"
        self.refused("Read", file_path=str(self.copy("p1") / rule).replace("/Runs/", "/rUNS/"))
        link = self.out / "p1" / "work" / "link"
        link.symlink_to(self.copy("p1"))
        self.addCleanup(link.unlink)
        self.refused("Read", file_path=str(link / rule))
        self.refused("Bash", command=f"cat link/{rule}")

    def test_searches_are_refused_in_the_copy_and_in_a_folder_above_it(self):
        self.refused("Grep", pattern="stage", path=str(self.copy("p1")))
        self.refused("Grep", pattern="stage", path=str(self.out / "p1"))
        self.refused("Grep", pattern="stage", cwd=self.copy("p1"))
        self.refused("Glob", pattern=f"{self.copy('p1')}/**/*.md")
        self.refused("Glob", pattern="**/*.md", path=str(self.out / "p1"))

    def test_shell_commands_that_reach_the_copy_are_refused(self):
        copy, rule = self.copy("p1"), "build-method/rules/workflow.md"
        for command in (
            f"cat {copy}/{rule}", f"head -5 '{copy}/{rule}'", f"python3 -c \"print(open('{copy}/{rule}').read())\"",
            f"cat ../copy/{rule}", f"cd .. && cat copy/{rule}", f"cat ../c*/{rule}",
            "grep -r stage ..", "find .. -name '*.md'", f"ls {copy}",
            f"cat {self.package('p1')}/skills/{rule}",
        ):
            self.refused("Bash", command=command)
        self.refused("Bash", command=f"cat {rule}", cwd=copy)

    def test_other_work_is_not_refused(self):
        work = self.out / "p1" / "work"
        self.allowed("Write", file_path=str(work / "other-work.txt"), content=f"about {self.copy('p1')}")
        self.allowed("Read", file_path=str(work / "tool.py"))
        self.allowed("Grep", pattern="def", path=str(work))
        self.allowed("Grep", pattern="def")
        self.allowed("Glob", pattern="**/*.py")
        for command in ("ls", "ls ..", "python3 tool.py words.txt", "grep -r def .", "git status", "ls /", "cat *.py"):
            self.allowed("Bash", command=command)

    def test_an_accepted_copy_refuses_nothing(self):
        rule = str(self.copy("p2") / "build-method/rules/workflow.md")
        self.allowed("Skill", probe="p2", skill="methods-spike:build-method")
        self.allowed("Read", probe="p2", file_path=rule)
        self.allowed("Bash", probe="p2", command=f"cat {rule}")

    def test_a_typed_skill_name_is_refused(self):
        for name, blocked in (("methods-spike:build-method", True), ("other-plugin:review", False)):
            done = self.hook("p1", "gate.py", {"hook_event_name": "UserPromptExpansion", "command_name": name,
                                                "expansion_type": "slash_command", "prompt": f"/{name}"})
            said = json.loads(done.stdout) if done.stdout.strip() else {}
            self.assertEqual(said.get("decision"), "block" if blocked else None, name)
            self.assertEqual(MARK in said.get("reason", ""), blocked)

    def test_a_missing_or_damaged_state_refuses(self):
        state = self.package("p2") / "probe-state.json"
        kept = state.read_text(encoding="utf-8")
        self.addCleanup(state.write_text, kept, encoding="utf-8")
        for text in ("", "[]", "{", '{"copy": "/x"}', json.dumps({"copy": 5, "verdict": "matched"})):
            state.write_text(text, encoding="utf-8")
            self.refused("Skill", probe="p2", skill="methods-spike:build-method")
        state.unlink()
        self.refused("Skill", probe="p2", skill="methods-spike:build-method")

    def test_input_the_gate_cannot_read_is_blocked_when_the_copy_is_refused(self):
        for text in ("", "[1]", "{"):
            done = self.hook("p1", "gate.py", text)
            self.assertEqual(done.returncode, 2)
            self.assertIn(MARK, done.stderr)


if __name__ == "__main__":
    unittest.main()
