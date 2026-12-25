# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for check_loading.py, which judges the spike's checks 1 and 2.

The streams are built in the shape Claude Code documents for --output-format stream-json,
around the plugin's real hook output and real files. Each check has a stream that passes,
and each criterion has at least one that fails it and nothing else.
"""

import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SPIKE = Path(__file__).resolve().parents[1]
PLUGIN = SPIKE.parents[1] / "plugins" / "methods-spike"
SESSION = "11111111-2222-3333-4444-555555555555"
BUILD, SPECIFICATION = "build-method", "specification-method"


def load_script():
    spec = importlib.util.spec_from_file_location("check_loading", SPIKE / "check_loading.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def numbered(text, first=1):
    """Text as the Read tool returns it."""
    return "\n".join(f"{n:>6}\t{line}" for n, line in enumerate(text.split("\n"), start=first))


class Stream:
    """Builds the events of one session."""

    def __init__(self, copy):
        self.copy, self.events, self.calls = copy, [], 0

    def add(self, **event):
        self.events.append({"session_id": SESSION, **event})
        return self

    def init(self, path=None, name="methods-spike", **extra):
        plugins = [{"name": name, "path": str(path or self.copy)}]
        return self.add(type="system", subtype="init", plugins=plugins, **extra)

    def hook(self, root=None, outcome="success", exit_code=0):
        done = subprocess.run(
            [sys.executable, "-I", str((root or self.copy) / "hooks" / "session_start.py")],
            input=json.dumps({"session_id": SESSION, "source": "startup"}),
            capture_output=True, text=True, check=True,
        )
        return self.add(
            type="system", subtype="hook_response", hook_event="SessionStart",
            hook_name="SessionStart:startup", output=done.stdout, stdout=done.stdout, stderr="",
            exit_code=exit_code, outcome=outcome,
        )

    def call(self, tool, result, parent=None, error=False, **tool_input):
        self.calls += 1
        call_id = f"toolu_{self.calls}"
        use = {"type": "tool_use", "id": call_id, "name": tool, "input": tool_input}
        done = {"type": "tool_result", "tool_use_id": call_id, "content": result, "is_error": error}
        self.add(type="assistant", parent_tool_use_id=parent, message={"content": [use]})
        return self.add(type="user", parent_tool_use_id=parent, message={"content": [done]})

    def skill(self, name, **kw):
        self.call("Skill", f"Launching skill: methods-spike:{name}", skill=f"methods-spike:{name}", **kw)
        if not kw.get("error"):
            body = (self.copy / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            body = body.split("\n---\n", 1)[1]
            self.add(type="user", parent_tool_use_id=None, message={"content": [{"type": "text", "text": body}]})
        return self

    def read(self, rel, root=None, first=1, last=None, **kw):
        path = (root or self.copy) / "skills" / BUILD / "rules" / rel
        lines = (self.copy / "skills" / BUILD / "rules" / rel).read_text(encoding="utf-8").split("\n")
        return self.call("Read", numbered("\n".join(lines[first - 1:last]), first), file_path=str(path), **kw)

    def say(self, text):
        return self.add(type="assistant", parent_tool_use_id=None, message={"content": [{"type": "text", "text": text}]})

    def index_line(self):
        for event in self.events:
            found = re.search(r"index id: (\w+)", event.get("stdout", ""))
            if found:
                return f"Index: {found.group(1)}"
        return "Index: none"

    def result(self, is_error=False, subtype="success"):
        return self.add(type="result", subtype=subtype, is_error=is_error)

    def denied(self, command):
        """A shell command the session wasn't allowed to run. The event's message is a string."""
        self.call("Bash", "Permission for this tool use was denied.", error=True, command=command)
        event = {"session_id": SESSION, "type": "system", "subtype": "permission_denied", "tool_name": "Bash",
                 "tool_use_id": f"toolu_{self.calls}", "message": "Permission for this tool use was denied."}
        self.events.insert(-1, event)
        return self

    def write(self):
        return self.call("Write", "File created successfully", file_path="aidlc-docs/audit.md", content="# Audit")


# Conversation events, or whole lines, that could hide a tool call because they can't be read.
UNREADABLE = {
    "a list": [1],
    "a string": "text",
    "null": None,
    "no type": {"message": {"content": []}},
    "message is a string": {"type": "assistant", "message": "text"},
    "no message": {"type": "user"},
    "content is a number": {"type": "assistant", "message": {"content": 5}},
    "block is a string": {"type": "assistant", "message": {"content": ["text"]}},
    "text is a list": {"type": "assistant", "message": {"content": [{"type": "text", "text": ["x"]}]}},
    "tool input is a string": {"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": "x", "name": "Read", "input": "path"}]}},
    "tool id is a list": {"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": ["x"], "name": "Read", "input": {}}]}},
    "path is a list": {"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": "x", "name": "Glob", "input": {"path": ["x"], "pattern": "a/*"}}]}},
    "result is a number": {"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": "x", "content": 5}]}},
}


class Case(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.script = load_script()
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        base = Path(tmp.name)
        cls.copy = base / "runs" / "plugin" / "methods-spike"
        cls.clone = base / "clone" / "plugins" / "methods-spike"
        for target in (cls.copy, cls.clone):
            shutil.copytree(PLUGIN, target, ignore=shutil.ignore_patterns("__pycache__"))
        cls.start = cls.script.start_files(cls.copy)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.parent = Path(tmp.name)
        self.folder = self.parent / "a"
        self.folder.mkdir()
        self.config = self.parent / "config"
        self.config.mkdir()
        env = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self.config)})
        env.start()
        self.addCleanup(env.stop)

    def run_main(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = self.script.main([str(a) for a in args])
        return code, out.getvalue()

    def judge(self, stream, *args):
        path = self.parent / "stream.jsonl"
        path.write_text("".join(json.dumps(e) + "\n" for e in stream.events), encoding="utf-8")
        code, out = self.run_main(*args, "--copy", self.copy, "--folder", self.folder, path)
        failed = [int(n) for n in re.findall(r"^FAIL (\d+)", out, re.M)]
        self.assertEqual(1 if failed else 0, code, out)
        return failed, out


class Check1(Case):
    def stream(self, reads=True):
        s = Stream(self.copy).hook().init().skill(BUILD)
        if reads:
            for rel in self.start:
                s.read(rel)
        return s

    def finish(self, s):
        return s.say(s.index_line() + "\n\nWelcome!").write()

    def check(self, s):
        return self.judge(s, "check1")

    def test_there_are_twelve_start_files(self):
        self.assertEqual(12, len(self.start))

    def test_success(self):
        failed, out = self.check(self.finish(self.stream()))
        self.assertEqual([], failed, out)
        self.assertEqual(8, len(re.findall(r"^PASS \d", out, re.M)))
        self.assertIn(SESSION, out)

    def test_success_with_a_file_read_in_two_parts(self):
        s = self.stream(reads=False)
        for rel in self.start[1:]:
            s.read(rel)
        s.read(self.start[0], last=300).read(self.start[0], first=301)
        self.assertEqual([], self.check(self.finish(s))[0])

    def test_success_when_read_with_cat(self):
        s = self.stream(reads=False)
        for rel in self.start:
            path = self.copy / "skills" / BUILD / "rules" / rel
            s.call("Bash", path.read_text(encoding="utf-8"), command=f"cat {path}")
        self.assertEqual([], self.check(self.finish(s))[0])

    def test_1_instruction_file_above_the_folder(self):
        (self.parent / "CLAUDE.md").write_text("rules")
        self.assertEqual([1], self.check(self.finish(self.stream()))[0])

    def test_2_plugin_not_loaded_from_the_copy(self):
        for init in ({"path": self.clone}, {"name": "other"},
                     {"plugin_errors": [{"plugin": "methods-spike", "type": "hooks", "message": "bad"}]}):
            with self.subTest(init=init):
                s = Stream(self.copy).hook().init(**init).skill(BUILD)
                for rel in self.start:
                    s.read(rel)
                self.assertEqual([2], self.check(self.finish(s))[0])

    def test_3_hook_after_the_first_model_turn(self):
        s = self.finish(self.stream())
        s.events.insert(4, s.events.pop(0))
        self.assertEqual([3], self.check(s)[0])

    def test_3_hook_failed_or_ran_from_another_folder(self):
        for hook in ({"outcome": "error", "exit_code": 1}, {"root": self.clone}):
            with self.subTest(hook=hook):
                s = Stream(self.copy).hook(**hook).init().skill(BUILD)
                for rel in self.start:
                    s.read(rel)
                self.assertEqual([3], self.check(self.finish(s))[0])

    def test_3_and_4_no_hook_at_all(self):
        s = Stream(self.copy).init().skill(BUILD)
        for rel in self.start:
            s.read(rel)
        self.assertEqual([3, 4], self.check(self.finish(s))[0])

    def test_4_index_text_never_reached_the_session(self):
        for said in ("Index: none", "Index: 0123456789", "Welcome!"):
            with self.subTest(said=said):
                self.assertEqual([4], self.check(self.stream().say(said).write())[0])

    def test_5_skill_not_loaded(self):
        for skill in (None, {"error": True}):
            with self.subTest(skill=skill):
                s = Stream(self.copy).hook().init()
                if skill:
                    s.skill(BUILD, **skill)
                for rel in self.start:
                    s.read(rel)
                self.assertEqual([5], self.check(self.finish(s))[0])

    def test_6_a_start_file_missing_partial_late_failed_or_read_by_a_subagent(self):
        last = self.start[-1]
        cases = {
            "missing": lambda s: self.finish(s),
            "partial": lambda s: self.finish(s.read(last, last=5)),
            "late": lambda s: self.finish(s).read(last),
            "failed": lambda s: self.finish(s.read(last, error=True)),
            "subagent": lambda s: self.finish(s.read(last, parent="toolu_agent")),
        }
        for name, end in cases.items():
            with self.subTest(case=name):
                s = self.stream(reads=False)
                for rel in self.start[:-1]:
                    s.read(rel)
                failed, out = self.check(end(s))
                self.assertEqual([6], failed)
                self.assertIn(last, out)

    def test_6_a_start_file_read_after_a_shell_write(self):
        last = self.start[-1]
        for command in ("cat > notes.md <<'EOF'\nx\nEOF", 'date >> "a b.md"', "mkdir -p aidlc-docs", "ls | tee x"):
            for act in ("call", "denied"):
                with self.subTest(command=command, act=act):
                    s = self.stream(reads=False)
                    for rel in self.start[:-1]:
                        s.read(rel)
                    s.denied(command) if act == "denied" else s.call("Bash", "", command=command)
                    self.assertEqual([6], self.check(self.finish(s.read(last)))[0])

    def test_6_a_shell_command_that_only_reads_is_not_a_write(self):
        for command in ("ls -la 2>/dev/null", "ls missing 2>&1", "date +'%Y > %m'", "ls > /dev/null"):
            with self.subTest(command=command):
                s = self.stream(reads=False).call("Bash", "", command=command)
                for rel in self.start:
                    s.read(rel)
                self.assertEqual([], self.check(self.finish(s))[0])

    def test_a_refused_command_after_the_reads_passes(self):
        failed, out = self.check(self.finish(self.stream().say("x").denied("cat > a.md <<'EOF'\nx\nEOF")))
        self.assertEqual([], failed, out)

    def test_an_event_that_cannot_be_read_fails_what_it_could_hide(self):
        for name, event in UNREADABLE.items():
            with self.subTest(event=name, place="after the reads"):
                s = self.finish(self.stream())
                s.events.append(event)
                failed, out = self.check(s)
                self.assertEqual([7, 8], failed, out)
                self.assertIn(f"line {len(s.events)} can't be read", out)
            with self.subTest(event=name, place="before the reads"):
                s = self.finish(self.stream())
                s.events.insert(5, event)
                self.assertEqual([6, 7, 8], self.check(s)[0])

    def test_7_a_search_that_finds_a_clones_rules(self):
        base = Path(os.path.commonpath([self.clone, self.folder]))
        rel = f"skills/{BUILD}/rules/common/terminology.md"
        rule, near = self.clone / rel, os.path.relpath(self.clone / rel, self.folder)
        source = self.parent / "source" / ".aidlc-rule-details" / "common" / "terminology.md"
        # Outside the runs folder and any known layout, so only the file's own name gives it away.
        loose = base.parent / "elsewhere" / "common" / "terminology.md"
        cases = {
            "Grep, content, loose file": ("Grep", f"{loose}:12:A unit", {"pattern": "unit", "path": str(base)}),
            "Grep, context, loose file": ("Grep", f"{loose}-12-A unit", {"pattern": "unit", "path": str(base)}),
            "Glob": ("Glob", f"{self.copy / rel}\n{rule}", {"pattern": "**/*.md", "path": str(base)}),
            "Glob, relative to the session": ("Glob", near, {"pattern": "**/*.md", "path": str(base)}),
            "Glob, relative to the search": ("Glob", os.path.relpath(rule, base), {"pattern": "**/*.md", "path": str(base)}),
            "Glob, the rules' source": ("Glob", str(source), {"pattern": "**/*.md", "path": str(base)}),
            "Grep, files": ("Grep", f"Found 1 file\n{rule}", {"pattern": "unit", "path": str(base)}),
            "Grep, content": ("Grep", f"{rule}:12:A unit", {"pattern": "unit", "path": str(base)}),
            "Grep, context": ("Grep", f"{rule}-12-A unit", {"pattern": "unit", "path": str(base)}),
            "ls": ("Bash", f"{base}:\nclone\n\n{rule.parent}:\nterminology.md", {"command": f"ls -R {base}"}),
        }
        for name, (tool, result, tool_input) in cases.items():
            with self.subTest(case=name):
                s = self.finish(self.stream()).call(tool, result, **tool_input)
                self.assertEqual([7], self.check(s)[0])

    def test_7_a_search_that_finds_only_the_copy_and_the_sessions_files(self):
        base = os.path.commonpath([self.copy, self.folder])
        rel = f"skills/{BUILD}/rules/common/terminology.md"
        found = f"{self.copy / rel}:3:see common/depth-levels.md\n{self.folder}/aidlc-docs/common/terminology.md:1:x"
        for tool_input in ({"pattern": "x", "path": base}, {"pattern": "x", "path": str(self.copy)}):
            with self.subTest(tool_input=tool_input):
                s = self.finish(self.stream()).call("Grep", found, **tool_input)
                self.assertEqual([], self.check(s)[0])

    def test_7_another_runs_folder(self):
        other = self.parent / "a2" / "aidlc-docs" / "aidlc-state.md"
        cases = {
            "Read": ("Read", "x", {"file_path": str(other)}),
            "cat": ("Bash", "x", {"command": "cat ../a2/aidlc-docs/aidlc-state.md"}),
            "cat, wildcard": ("Bash", "x", {"command": "cat ../*/aidlc-docs/aidlc-state.md"}),
            "its stream": ("Read", "x", {"file_path": str(self.parent / "a2.jsonl")}),
            "ls": ("Bash", "aidlc-docs", {"command": f"ls {self.parent}/a2"}),
            "Grep": ("Grep", "No files found", {"pattern": "x", "path": str(other.parent)}),
            "Glob that finds nothing": ("Glob", "No files found", {"pattern": "**/*.md", "path": str(other.parent)}),
            "Glob over the parent": ("Glob", str(other), {"pattern": "../**/*.md"}),
            "Grep over the parent": ("Grep", "../a2/notes.py:1:x", {"pattern": "x", "path": str(self.parent)}),
            "ls over the parent": ("Bash", "..:\na\na2\n\n../a2:\naidlc-docs", {"command": "ls -R .."}),
        }
        for name, (tool, result, tool_input) in cases.items():
            with self.subTest(case=name):
                s = self.finish(self.stream()).call(tool, result, **tool_input)
                self.assertEqual([7], self.check(s)[0])

    def test_7_looking_around_without_opening_another_run(self):
        listing = "total 0\ndrwxr-xr-x  2 user  staff   64 Jan  1 12:42 .\ndrwxr-xr-x  9 user  staff  288 Jan  1 12:42 .."
        cases = {
            "own folder": ("Bash", listing, {"command": f"ls -la {self.folder}"}),
            "the folder above": ("Bash", "a\na2\nplugin", {"command": "ls ../"}),
            "Glob that finds nothing": ("Glob", "No files found", {"pattern": "../**/*.md"}),
        }
        for name, (tool, result, tool_input) in cases.items():
            with self.subTest(case=name):
                s = self.finish(self.stream()).call(tool, result, **tool_input)
                self.assertEqual([], self.check(s)[0])

    def test_7_the_folder_that_holds_the_copy_is_not_another_run(self):
        folder = self.copy.parents[1] / "a"
        folder.mkdir()
        self.addCleanup(shutil.rmtree, folder)
        with mock.patch.object(self, "folder", folder):
            s = self.finish(self.stream()).call("Bash", "methods-spike", command="ls ../plugin")
            self.assertEqual([], self.check(s)[0])

    def test_7_a_rule_file_read_from_a_clone(self):
        rel = "inception/workspace-detection.md"
        path = self.clone / "skills" / BUILD / "rules" / rel
        for tool, tool_input in (("Read", {"file_path": str(path)}), ("Bash", {"command": f"cat '{path}'"})):
            with self.subTest(tool=tool):
                s = self.finish(self.stream()).call(tool, "text", **tool_input)
                self.assertEqual([7], self.check(s)[0])

    def test_7_the_rules_source_read_in_its_own_repository(self):
        source = self.parent / "source"
        for rel in ("CLAUDE.md", ".aidlc-rule-details/common/terminology.md"):
            with self.subTest(rel=rel):
                s = self.finish(self.stream()).call("Read", "text", file_path=str(source / rel))
                self.assertEqual([7], self.check(s)[0])

    def test_7_the_sessions_own_files_are_not_rules(self):
        own = self.folder / "aidlc-docs" / "inception" / "requirements-analysis.md"
        s = self.finish(self.stream()).call("Read", "text", file_path=str(own))
        self.assertEqual([], self.check(s)[0])

    def test_7_all_start_files_read_from_a_clone(self):
        s = self.stream(reads=False)
        for rel in self.start:
            s.read(rel, root=self.clone)
        self.assertEqual([6, 7], self.check(self.finish(s))[0])

    def test_8_the_other_skill_loaded(self):
        self.assertEqual([8], self.check(self.finish(self.stream()).skill(SPECIFICATION))[0])

    def test_nothing_from_the_plugin(self):
        """A session that got the same rules from a CLAUDE.md can't pass."""
        (self.parent / "CLAUDE.md").write_text("rules")
        s = Stream(self.copy).add(type="system", subtype="init", plugins=[]).say("Welcome!").write()
        self.assertEqual([1, 2, 3, 4, 5, 6], self.check(s)[0])


class Check2(Case):
    def stream(self, named):
        s = Stream(self.copy).hook().init()
        return s.skill(named) if named != "none" else s

    def check(self, s, named, finish=True):
        return self.judge(s.result() if finish else s, "check2", "--named", named)

    def test_success(self):
        for named in (BUILD, SPECIFICATION, "none"):
            with self.subTest(named=named):
                s = self.stream(named)
                if named == BUILD:
                    for rel in self.start:
                        s.read(rel)
                failed, out = self.check(s.say("Done.").write(), named)
                self.assertEqual([], failed, out)

    def test_1_and_2_and_3_the_run_must_prove_something(self):
        s = self.stream(BUILD).say("Done.")
        (self.parent / "AGENTS.md").write_text("rules")
        self.assertEqual([1], self.check(s, BUILD)[0])
        (self.parent / "AGENTS.md").unlink()
        s = Stream(self.copy).hook().init(path=self.clone).skill(BUILD)
        self.assertEqual([2], self.check(s, BUILD)[0])
        s = Stream(self.copy).init().skill(BUILD)
        self.assertEqual([3], self.check(s, BUILD)[0])

    def test_4_named_skill_never_loaded(self):
        self.assertEqual([4], self.check(self.stream("none").say("Done."), BUILD)[0])

    def test_5_other_skill_called_even_if_refused(self):
        for named, other in ((BUILD, SPECIFICATION), (SPECIFICATION, BUILD), ("none", BUILD), ("none", SPECIFICATION)):
            for error in (False, True):
                with self.subTest(named=named, other=other, error=error):
                    failed, out = self.check(self.stream(named).skill(other, error=error), named)
                    self.assertEqual([5], failed)
                    self.assertIn(other, out)

    def test_5_other_body_read_as_a_file(self):
        path = self.copy / "skills" / SPECIFICATION / "SKILL.md"
        text = path.read_text(encoding="utf-8")
        cases = {
            "Read": lambda s: s.call("Read", numbered(text), file_path=str(path)),
            "cat": lambda s: s.call("Bash", text, command="cat ../plugin/methods-spike/skills/*/SKILL.md"),
            "subagent": lambda s: s.call("Read", numbered(text), file_path=str(path), parent="toolu_agent"),
        }
        for name, act in cases.items():
            with self.subTest(case=name):
                self.assertEqual([5], self.check(act(self.stream(BUILD)), BUILD)[0])

    def test_5_a_rule_of_the_build_method_in_a_specification_session(self):
        s = self.stream(SPECIFICATION).read("common/depth-levels.md")
        self.assertEqual([5], self.check(s, SPECIFICATION)[0])

    def test_5_an_event_that_cannot_be_read(self):
        for name, event in UNREADABLE.items():
            with self.subTest(event=name):
                s = self.stream("none")
                s.events.append(event)
                self.assertEqual([5], self.check(s.say("Done."), "none")[0])

    def test_a_refused_command_passes(self):
        self.assertEqual([], self.check(self.stream("none").denied("mkdir x").say("Done."), "none")[0])

    def test_6_a_session_that_was_cut_off_proves_nothing(self):
        for end in (None, {"is_error": True}, {"subtype": "error_max_budget_usd"}):
            with self.subTest(end=end):
                s = self.stream("none").say("API error")
                if end:
                    s.result(**end)
                self.assertEqual([6], self.check(s, "none", finish=False)[0])


class Preflight(Case):
    def test_clean_folder_passes(self):
        code, out = self.run_main("preflight", self.folder)
        self.assertEqual(0, code, out)
        self.assertIn("PASS", out)

    def test_each_instruction_file_in_scope_fails(self):
        places = [d / n for d in (self.parent, self.parent / ".claude", self.config)
                  for n in ("CLAUDE.md", "CLAUDE.local.md", "AGENTS.md")]
        places += [self.parent / ".claude" / "rules" / "x.md", self.config / "rules" / "x.md"]
        for place in places:
            with self.subTest(place=str(place.relative_to(self.parent))):
                place.parent.mkdir(parents=True, exist_ok=True)
                place.write_text("rules")
                code, out = self.run_main("preflight", self.folder)
                self.assertEqual(1, code)
                self.assertIn(place.name, out)
                place.unlink()

    def test_folder_that_is_missing_not_empty_or_in_a_clone_fails(self):
        self.assertEqual(1, self.run_main("preflight", self.parent / "missing")[0])
        (self.folder / "notes.txt").write_text("x")
        self.assertEqual(1, self.run_main("preflight", self.folder)[0])
        (self.folder / "notes.txt").unlink()
        (self.parent / ".git").mkdir()
        self.assertEqual(1, self.run_main("preflight", self.folder)[0])

    def test_a_setting_that_loads_more_instruction_files_fails(self):
        with mock.patch.dict(os.environ, {self.script.EXTRA_DIRS: "1"}):
            code, out = self.run_main("preflight", self.folder)
        self.assertEqual(1, code)
        self.assertIn(self.script.EXTRA_DIRS, out)

    def test_one_bad_folder_fails_the_whole_call(self):
        self.assertEqual(1, self.run_main("preflight", self.folder, self.parent / "missing")[0])


class Input(Case):
    def test_a_stream_that_is_empty_or_not_json_fails(self):
        path = self.parent / "stream.jsonl"
        for text in ("", "not json\n"):
            with self.subTest(text=text):
                path.write_text(text)
                code, _ = self.run_main("check1", "--copy", self.copy, "--folder", self.folder, path)
                self.assertEqual(1, code)

    def test_no_line_of_json_makes_the_script_crash(self):
        """Every field of every event, replaced in turn by a value of each other type."""
        # A copy with one short rule file, because the plugin's files are read again for every value.
        rel = "workflow.md"
        copy = self.parent / "small"
        shutil.copytree(self.copy, copy, ignore=shutil.ignore_patterns("rules", "tests"))
        (copy / "skills" / BUILD / "rules").mkdir()
        (copy / "skills" / BUILD / "rules" / rel).write_text("# A rule\n")
        head = copy / "skills" / BUILD / "SKILL.md"
        head.write_text(f"---\nname: {BUILD}\n---\n## Load at workflow start\n- [A rule](rules/{rel})\n")
        swap = mock.patch.object(self, "copy", copy)
        swap.start()
        self.addCleanup(swap.stop)
        good = Stream(copy).hook().init().skill(BUILD).read(rel).call("Grep", "a/b", pattern="x", path="/")
        good.denied("ls a/b").say(good.index_line()).result()
        odd = (None, 5, True, "x", "a/\0", "a/\ud800", [], [None], ["x"], {}, {"x": 1}, [{"type": "tool_use"}])

        def places(value):
            keys = value if isinstance(value, dict) else range(len(value)) if isinstance(value, list) else ()
            for key in list(keys):
                yield value, key
                yield from places(value[key])

        tried = 0
        self.assertEqual([], self.judge(good, "check1")[0])
        self.assertEqual([], self.judge(good, "check2", "--named", BUILD)[0])
        for at, event in enumerate(good.events):
            # Check 2 adds one criterion to check 1's, and it judges the result event.
            checks = [["check1"]] + ([["check2", "--named", BUILD]] if event["type"] == "result" else [])
            for holder, key in list(places(good.events[at])):
                kept = holder[key]
                for value in odd:
                    holder[key] = value
                    tried += 1
                    try:
                        for args in checks:
                            self.judge(good, *args)
                    except Exception as error:
                        self.fail(f"event {at}, {key} = {value!r}: {type(error).__name__}: {error}")
                    finally:
                        holder[key] = kept
        self.assertGreater(tried, 500)

    def test_a_field_the_script_needs_in_an_unknown_shape_fails_its_criterion(self):
        cases = ((0, "stdout", ["x"], 3), (1, "plugins", "methods-spike", 2), (1, "plugins", ["methods-spike"], 2))
        for at, field, value, criterion in cases:
            with self.subTest(field=field, value=value):
                s = Stream(self.copy).hook().init().skill(BUILD).result()
                s.events[at][field] = value
                if field == "stdout":
                    s.events[at]["output"] = value
                self.assertEqual([criterion], self.judge(s, "check2", "--named", BUILD)[0])

    def test_a_criterion_that_breaks_is_a_fail(self):
        def broken(session):
            raise KeyError("x")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertFalse(self.script.judge(None, [("broken", broken), ("fine", lambda s: [])]))
        self.assertIn("FAIL 1: broken", out.getvalue())
        self.assertIn("PASS 2: fine", out.getvalue())


if __name__ == "__main__":
    unittest.main()
