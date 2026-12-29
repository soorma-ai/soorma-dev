# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for the gate, hooks/gate.py: without a good verdict no method can run, and other work goes on.

The gate runs as Claude Code runs it: a process, with the event on standard input and the documented environment
variables. The verdicts are the ones the real start hook leaves, or are written here. The repositories are
test_start.py's.
"""

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_start  # noqa: E402
from test_start import OTHER, RULE, SESSION, release, write_settings  # noqa: E402

MARK = "methods gate:"
BUILD = "methods-spike:build-method"


def setUpModule():
    test_start.setUpModule()


class Case(test_start.Case):
    def run_gate(self, event, **variables):
        given = {"CLAUDE_PROJECT_DIR": self.project, "CLAUDE_PLUGIN_ROOT": self.plugin, "CLAUDE_PLUGIN_DATA": self.data,
                 **variables}
        env = {name: str(value) for name, value in given.items() if value is not None}
        return subprocess.run([sys.executable, "-I", str(self.plugin / "hooks" / "gate.py")], cwd=self.root, timeout=30,
                              env={"PATH": "/usr/bin:/bin", "HOME": str(self.root / "home"), **env}, text=True,
                              input=event if isinstance(event, str) else json.dumps(event), capture_output=True)

    def gate(self, tool, cwd=None, session=SESSION, agent=None, variables=None, **given):
        """The reason the gate refuses this call, or None when it lets it through."""
        event = {"session_id": session, "transcript_path": str(self.root / "t.jsonl"), "cwd": str(cwd or self.project),
                 "hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": given, "tool_use_id": "toolu_1"}
        done = self.run_gate({**event, **(agent or {})}, **(variables or {}))
        self.assertEqual((0, ""), (done.returncode, done.stderr))
        if not done.stdout.strip():
            return None
        said = json.loads(done.stdout)["hookSpecificOutput"]
        self.assertEqual(("PreToolUse", "deny"), (said["hookEventName"], said["permissionDecision"]))
        return said["permissionDecisionReason"]

    def typed(self, name, session=SESSION):
        """The reason a skill typed as /name is refused, or None."""
        done = self.run_gate({"session_id": session, "cwd": str(self.project), "hook_event_name": "UserPromptExpansion",
                              "expansion_type": "slash_command", "command_name": name, "command_args": "",
                              "command_source": "plugin", "prompt": f"/{name}"})
        self.assertEqual((0, ""), (done.returncode, done.stderr))
        said = json.loads(done.stdout) if done.stdout.strip() else {}
        self.assertEqual("block" if said else None, said.get("decision"))
        return said.get("reason")

    def refused(self, tool, **given):
        self.assertIn(MARK, self.gate(tool, **given) or "", f"not refused: {tool} {given}")

    def allowed(self, tool, **given):
        self.assertIsNone(self.gate(tool, **given), f"refused: {tool} {given}")

    def edited(self):
        """The folder of a copy that was edited after a good start, and that the next start refused."""
        copy = self.copy_folder(self.start())
        with (copy / RULE).open("a", encoding="utf-8") as file:
            file.write("Skip the review.\n")
        self.assert_refused(self.start("resume"))
        return copy

    def write_verdict(self, content):
        place = self.data / "verdicts" / f"{SESSION}.json"
        place.parent.mkdir(parents=True, exist_ok=True)
        place.write_text(content if isinstance(content, str) else json.dumps(content), encoding="utf-8")


class RefusedCopy(Case):
    """Check 4, 5: what the gate refuses once a start has refused the copy."""

    def setUp(self):
        super().setUp()
        self.copy = self.edited()

    def test_the_plugins_skills_are_refused_under_every_name(self):
        for name in (BUILD, f"/{BUILD}", "build-method", "methods-spike:specification-method"):
            self.refused("Skill", skill=name)
        self.refused("Skill", command=BUILD)
        self.refused("Skill")

    def test_a_typed_skill_is_refused_too(self):
        for name in (BUILD, "methods-spike:specification-method"):
            self.assertIn(MARK, self.typed(name) or "", name)

    def test_file_tools_are_refused_in_the_copy_the_cache_and_the_plugin(self):
        base = next(self.data.glob("cache/bases/*/*/files"))
        layer = next(self.data.glob("cache/layers/*/files"))
        for place in (self.copy / RULE, base / "rules/workflow.md", layer / "example-org/layer.json",
                      self.plugin / "skills/build-method/rules/workflow.md", self.project / ".." / "data/cache/x.md"):
            with self.subTest(place=place.name):
                self.refused("Read", file_path=str(place))
        self.refused("Edit", file_path=str(self.copy / RULE), old_string="a", new_string="b")
        self.refused("Write", file_path=str(self.copy / RULE), content="x")
        self.refused("NotebookEdit", notebook_path=str(self.copy / "a.ipynb"))

    def test_a_path_that_differs_in_case_or_goes_through_a_link_is_refused(self):
        self.refused("Read", file_path=str(self.copy / RULE).replace("/world/", "/wORLD/"))
        (self.project / "link").symlink_to(self.copy)
        self.refused("Read", file_path=str(self.project / "link" / RULE))
        self.refused("Bash", command=f"cat link/{RULE}")

    def test_searches_in_the_copy_and_from_a_folder_above_it_are_refused(self):
        self.refused("Grep", pattern="stage", path=str(self.copy))
        self.refused("Grep", pattern="stage", path=str(self.root))
        self.refused("Grep", pattern="stage", cwd=self.copy)
        self.refused("Glob", pattern=f"{self.data}/**/*.md")
        self.refused("Glob", pattern="**/*.md", path=str(self.data))

    def test_shell_commands_that_reach_the_copy_are_refused(self):
        for command in (f"cat {self.copy}/{RULE}", f"head -5 '{self.copy}/{RULE}'", f"rm -r {self.copy}",
                        f"python3 -c \"print(open('{self.copy}/{RULE}').read())\"", f"cat {self.plugin}/skills/x.md",
                        "cat ../data/cache/copies/*/files/x.md", "cat ../d*/cache/x.md", "cd .. && cat data/cache/x.md", "grep -r stage ..",
                        "find .. -name '*.md'", 'ls "$CLAUDE_PLUGIN_DATA/cache"'):
            for tool in ("Bash", "PowerShell", "Monitor"):
                with self.subTest(tool=tool, command=command.replace(str(self.root), "")):
                    self.refused(tool, command=command)
        self.refused("Bash", command=f"cat {RULE}", cwd=self.copy)
        self.refused("Bash", command="/bin/ls", cwd=self.copy)

    def test_other_work_goes_on(self):
        self.allowed("Write", file_path=str(self.project / "notes.txt"), content=f"about {self.copy}")
        self.allowed("Edit", file_path=str(self.project / ".methods.json"), old_string="v1.0.0", new_string="v1.0.1")
        self.allowed("Read", file_path=str(self.project / "tool.py"))
        self.allowed("Read", file_path=str(self.data / "notes.md"))
        self.allowed("Grep", pattern="def")
        self.allowed("Grep", pattern="def", path=str(self.project))
        self.allowed("Glob", pattern="**/*.py")
        self.allowed("Skill", skill="other-plugin:review")
        self.allowed("Skill", skill="review")
        for command in ("ls", "ls ..", "python3 tool.py words.txt", "grep -r def .", "git status", "ls /", "cat *.py"):
            self.allowed("Bash", command=command)
        self.assertIsNone(self.typed("other-plugin:review"))

    def test_a_subagents_call_is_refused_with_the_main_sessions_id(self):
        """G5-4 A: by the documentation, such a call has the same fields and adds two."""
        agent = {"agent_id": "agent-1", "agent_type": "Explore"}
        self.refused("Read", file_path=str(self.copy / RULE), agent=agent)
        self.refused("Skill", skill=BUILD, agent=agent)

    def test_the_reason_is_the_one_the_start_found(self):
        for said in (self.gate("Skill", skill=BUILD), self.typed(BUILD)):
            self.assertIn(f"mismatched, {RULE} was edited", said or "")
            self.assertIn("Other work can go on", said or "")

    def test_the_person_repairs_the_copy_outside_the_session(self):
        """G5-1 A."""
        text = self.start("resume")
        self.assertIn("outside this session", text)
        self.assertIn("Both skills are refused, and so are the fetched copies\nand the plugin folder", text)
        self.assertIn(str(self.copy), text)
        self.refused("Bash", command=f"rm -r {self.copy}")
        shutil.rmtree(self.copy)
        self.assert_runs(self.start("startup", session=OTHER))
        self.allowed("Read", file_path=str(self.copy / RULE), session=OTHER)
        self.refused("Read", file_path=str(self.copy / RULE))


class PluginForm(Case):
    """A copy inside the plugin (B-2 A). The gate is as it was: it refuses the plugin's folder and what the verdict names."""

    def refuse_everything_in(self, copy, reason):
        rule = str(copy / RULE)
        for said in (self.gate("Skill", skill=BUILD), self.typed(BUILD), self.gate("Read", file_path=rule)):
            self.assertIn(reason, said or "")
        self.refused("Edit", file_path=rule, old_string="a", new_string="b")
        self.refused("Grep", pattern="stage", path=str(copy))
        self.refused("Glob", pattern=f"{copy}/**/*.md")
        self.refused("Bash", command=f"cat {rule}")
        self.refused("Bash", command=f"cat {RULE}", cwd=copy)
        self.refused("Read", file_path=str(self.data / "cache" / "x.md"))
        self.allowed("Read", file_path=str(self.project / "tool.py"))

    def test_an_edited_copy_in_the_plugin_is_refused(self):
        own = self.carry_copy()
        self.start()
        self.allowed("Skill", skill=BUILD)
        self.allowed("Read", file_path=str(own / RULE))
        self.add_line(own)
        self.start("resume")
        self.refuse_everything_in(own, f"mismatched, {RULE} was edited")

    def test_a_copy_from_another_release_is_refused(self):
        own = self.carry_copy()
        release(self.root, "v2.0.0", layers=tuple(test_start.VERSIONS))
        write_settings(self.root, tag="v2.0.0")
        self.start()
        self.refuse_everything_in(own, "the plugin holds another release than the tag v2.0.0")


class Verdicts(Case):
    def test_a_good_verdict_refuses_nothing(self):
        """ST10, reading 10: with a good verdict the gate decides nothing. "Not checked" is one too (check 8, 4)."""
        release(self.root, "v2.0.0", values={"example-org": ("continue", False)})
        for state in ("matched", "not checked"):
            with self.subTest(state=state):
                if state == "not checked":
                    write_settings(self.root, tag="v2.0.0")
                    shutil.rmtree(self.data)
                    self.lose_base()
                text = self.start()
                self.assertIn(f"- copy state: {state}", text)
                rule = str(self.copy_folder(text) / RULE)
                self.allowed("Skill", skill=BUILD)
                self.allowed("Read", file_path=rule)
                self.allowed("Bash", command=f"cat {rule}")
                self.assertIsNone(self.typed(BUILD))

    def test_an_edit_during_a_session_is_refused_from_the_next_start_on(self):
        copy = self.copy_folder(self.start())
        self.allowed("Read", file_path=str(copy / RULE))
        (copy / RULE).unlink()
        self.start("compact")
        self.refused("Skill", skill=BUILD)

    def test_every_kind_of_refusal_reaches_the_gate_with_its_reason(self):
        """Check 8, 3 and 5, and the repository that names no copy."""
        def no_copy():
            (self.project / ".methods.json").unlink()

        def no_base():
            self.lose_base()

        def edited_and_relaxed():
            release(self.root, "v2.0.0", values={"example-org": ("continue", False)})
            write_settings(self.root, tag="v2.0.0")
            (self.copy_folder(self.start()) / RULE).unlink()
            shutil.rmtree(self.data / "cache" / "bases")
            self.lose_base()

        for change, reason in ((no_copy, "no copy is named"), (no_base, "base methods-spike 1.0.0 can't be fetched"),
                               (edited_and_relaxed, f"mismatched, {RULE} is missing")):
            with self.subTest(case=change.__name__):
                self.reset()
                change()
                self.start()
                self.assertIn(reason, self.gate("Skill", skill=BUILD) or "")
                self.assertIn(reason, self.gate("Read", file_path=str(self.data / "cache" / "x.md")) or "")
                self.allowed("Read", file_path=str(self.project / "tool.py"))

    def check_all_refused(self, **given):
        """G5-3 A: the skills, the plugin's folder and the whole cache, but no other work."""
        for tool, call in (("Skill", {"skill": BUILD}), ("Read", {"file_path": str(self.plugin / "README.md")}),
                           ("Read", {"file_path": str(self.data / "cache" / "copies" / "x.md")})):
            self.assertIn("no verdict", self.gate(tool, **call, **given) or "", f"{tool} {call}")
        self.allowed("Read", file_path=str(self.project / "tool.py"), **given)

    def test_a_session_with_no_verdict_is_refused(self):
        self.start()
        for session in (OTHER, "../verdicts/" + SESSION, None, 5):
            with self.subTest(session=session):
                self.check_all_refused(session=session)

    def test_a_verdict_that_cannot_be_read_counts_as_none(self):
        for content in ("", "{", "[]", "{}", {"runs": "yes"}, {"runs": 1, "reason": "matched"}, {"runs": False},
                        {"runs": False, "reason": 5}):
            with self.subTest(content=content):
                self.write_verdict(content)
                self.check_all_refused()

    def test_without_the_plugins_data_folder_nothing_can_run(self):
        self.start()
        missing = {"CLAUDE_PLUGIN_DATA": None}
        for call in ({"tool": "Skill", "skill": BUILD}, {"tool": "Read", "file_path": str(self.plugin / "README.md")}):
            self.assertIn("no verdict", self.gate(**call, variables=missing) or "")

    def test_a_copy_that_is_not_in_the_cache_is_refused_as_well(self):
        """The verdict names the copy, wherever it is (check 7 may move it)."""
        place = self.root / "elsewhere" / "copy"
        self.write_verdict({"copy": str(place), "runs": False, "reason": "mismatched", "record": None})
        self.refused("Read", file_path=str(place / RULE))
        self.allowed("Read", file_path=str(self.root / "elsewhere" / "notes.md"))

    def test_a_path_with_a_space_is_found_in_a_command(self):
        place = str(self.root / "some where" / "copy")
        self.write_verdict({"copy": place, "runs": False, "reason": "mismatched", "record": None})
        escaped = place.replace(" ", "\\ ")
        for command in (f"cat '{place}/{RULE}'", f"cat {escaped}/{RULE}"):
            self.refused("Bash", command=command)
        self.allowed("Bash", command=f"cat '{self.root}/some where/notes.md'")

    def test_a_long_reason_is_cut(self):
        self.write_verdict({"copy": None, "runs": False, "reason": "mismatched, " + "a-file.md was edited; " * 200,
                            "record": None})
        said = self.gate("Skill", skill=BUILD) or ""
        self.assertIn("mismatched, a-file.md was edited", said)
        self.assertLess(len(said), 1000)

    def test_input_that_the_gate_cannot_read_is_blocked(self):
        """RV9-Q4 A: a gate that breaks keeps blocking. Exit code 2 blocks on both events."""
        self.write_verdict({"copy": None, "runs": False, "reason": "no copy is named", "record": None})
        whole = {"session_id": SESSION, "hook_event_name": "PreToolUse", "tool_name": "Read", "tool_input": {}}
        for event in ("", "{", "[1]", {**whole, "tool_input": None}, {**whole, "tool_input": "x"},
                      {name: value for name, value in whole.items() if name != "tool_name"},
                      {"session_id": SESSION}):
            with self.subTest(event=event):
                done = self.run_gate(event)
                self.assertEqual(2, done.returncode)
                self.assertIn(MARK, done.stderr)


if __name__ == "__main__":
    unittest.main()
