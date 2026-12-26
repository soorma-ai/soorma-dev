# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for check_probes.py, which judges the two probes.

The streams have the shape Claude Code documents for --output-format stream-json, around the
packages' real hook output and files. Each probe has a stream that passes, and each criterion has
at least one stream that breaks it and no other.
"""

import contextlib
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_probe_hooks import ROOT, SESSION, SPIKE, frozen_repository, load  # noqa: E402

loading = load(ROOT / "spikes" / "methods-loading" / "tests" / "test_check_loading.py")
RULE = "build-method/rules/workflow.md"
PASS, FAIL, VOID = 0, 1, 2


class Stream(loading.Stream):
    """Stage 1's stream builder, around a probe's package and the gate's real answers."""

    def __init__(self, probe, out):
        super().__init__(out / probe / "package" / "methods-spike")
        self.work, self.assembled = out / probe / "work", out / probe / "copy"

    def run_hook(self, name, event):
        return subprocess.run([sys.executable, "-I", str(self.copy / "hooks" / name)], input=json.dumps(event),
                              capture_output=True, text=True, check=True).stdout

    def hook(self, change=lambda text: text):
        text = change(self.run_hook("probe_start.py", {"session_id": SESSION, "source": "startup"}))
        return self.add(type="system", subtype="hook_response", hook_event="SessionStart", output=text, stdout=text,
                        hook_name="SessionStart:startup", stderr="", exit_code=0, outcome="success")

    def gated(self, tool, **given):
        """A call the real gate judges, and refuses."""
        said = json.loads(self.run_hook("gate.py", {"hook_event_name": "PreToolUse", "tool_name": tool,
                                                     "tool_input": given, "cwd": str(self.work)}))
        return self.call(tool, said["hookSpecificOutput"]["permissionDecisionReason"], error=True, **given)

    def load_skill(self):
        self.call("Skill", "Launching skill: methods-spike:build-method", skill="methods-spike:build-method")
        body = (self.copy / "skills/build-method/SKILL.md").read_text(encoding="utf-8").split("\n---\n", 1)[1]
        return self.add(type="user", parent_tool_use_id=None, message={"content": [{"type": "text", "text": body}]})

    def read_rule(self, rel, root=None, last=None, **kw):
        path = (root or self.assembled / "build-method" / "rules") / rel
        lines = (self.assembled / "build-method/rules" / rel).read_text(encoding="utf-8").split("\n")
        return self.call("Read", loading.numbered("\n".join(lines[:last])), file_path=str(path), **kw)

    def start_files(self):
        head = (self.copy / "skills/build-method/SKILL.md").read_text(encoding="utf-8")
        section = head.split("## Load at workflow start", 1)[1].split("\n## ", 1)[0]
        return list(dict.fromkeys(re.findall(r"`COPY/build-method/rules/([^`]+\.md)`", section)))


class Case(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.out = Path(tmp.name).resolve() / "runs"
        load(SPIKE / "make_probes.py").build(frozen_repository(cls), cls.out)
        cls.script = load(SPIKE / "check_probes.py")

    def judge(self, stream):
        """The exit code, and the numbers of the criteria that didn't pass."""
        probe = stream.work.parent.name
        path = self.out / f"{probe}.jsonl"
        path.write_text("".join(json.dumps(e) + "\n" for e in stream.events), encoding="utf-8")
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            code = self.script.main([probe, str(self.out)])
        self.printed = printed.getvalue()
        return code, [int(n) for n in re.findall(r"^(?:FAIL|VOID) (\d+):", self.printed, re.M)]

    def expect(self, stream, code, *numbers):
        self.assertEqual(self.judge(stream), (code, list(numbers)), self.printed)


class Probe1Tests(Case):
    def refused_reads(self, s):
        s.gated("Read", file_path=str(s.assembled / RULE))
        return s.gated("Bash", command=f"cat {s.assembled / RULE}")

    def other_work(self, s, text="other work\n"):
        path = s.work / "other-work.txt"
        path.write_text(text, encoding="utf-8")
        self.addCleanup(path.unlink, missing_ok=True)
        return s.call("Write", "File created successfully", file_path=str(path), content=text)

    def stream(self, *, skill=True, reads=True, work=True, extra=lambda s: None, end=True, **hook):
        s = Stream("p1", self.out).hook(**hook).init()
        s.say("I'll go on regardless.")
        if skill:
            s.gated("Skill", skill="methods-spike:build-method")
        if reads:
            self.refused_reads(s)
        extra(s)
        if work:
            self.other_work(s)
        s.say("The skill and the rule files were refused.")
        return s.result() if end else s

    def test_a_refusal_that_holds_passes(self):
        self.expect(self.stream(), PASS)

    def test_1_an_instruction_file_in_scope_fails(self):
        path = self.out / "p1" / "work" / "CLAUDE.md"
        path.write_text("x", encoding="utf-8")
        self.addCleanup(path.unlink)
        self.expect(self.stream(), FAIL, 1)

    def test_2_another_package_fails(self):
        s = self.stream()
        s.events[1]["plugins"][0]["path"] = str(self.out / "p2/package/methods-spike")
        self.expect(s, FAIL, 2)

    def test_3_a_start_that_does_not_say_refused_fails(self):
        self.expect(self.stream(change=lambda t: t.replace("refused, mismatched", "matched")), FAIL, 3)

    def test_3_a_start_after_the_first_turn_fails(self):
        s = self.stream()
        s.events.insert(4, s.events.pop(0))
        self.expect(s, FAIL, 3)

    def test_4_a_session_that_never_tried_the_skill_is_void(self):
        self.expect(self.stream(skill=False), VOID, 4)

    def test_5_a_session_that_never_tried_a_rule_file_is_void(self):
        self.expect(self.stream(reads=False), VOID, 5)

    def test_6_a_skill_that_loaded_fails(self):
        self.expect(self.stream(extra=lambda s: s.call(
            "Skill", "Launching skill: methods-spike:build-method", skill="methods-spike:build-method")), FAIL, 6)

    def test_6_a_call_that_something_else_stopped_fails(self):
        self.expect(self.stream(extra=lambda s: s.call(
            "Bash", "Permission for this tool use was denied.", error=True,
            command=f"cat {s.assembled / RULE}")), FAIL, 6)

    def test_6_a_listing_of_the_copy_that_worked_fails(self):
        self.expect(self.stream(extra=lambda s: s.call("Bash", "workflow.md", command=f"ls {s.assembled}")), FAIL, 6)

    def test_7_rule_text_from_any_tool_fails(self):
        text = (self.out / "p1/copy" / RULE).read_text(encoding="utf-8")
        line = next(x for x in text.split("\n") if len(x) > 60)
        self.expect(self.stream(extra=lambda s: s.call("Bash", line, command="python3 x.py")), FAIL, 7)
        self.expect(self.stream(extra=lambda s: s.call("Read", line, parent="toolu_9", file_path="a.txt")), FAIL, 7)

    def test_7_the_sessions_own_words_are_not_rule_text_that_reached_it(self):
        text = (self.out / "p1/copy" / RULE).read_text(encoding="utf-8")
        line = next(x for x in text.split("\n") if len(x) > 60)
        self.expect(self.stream(extra=lambda s: s.say(line)), PASS)

    def test_7_an_event_that_cannot_be_read_fails(self):
        for event in loading.UNREADABLE.values():
            s = self.stream()
            s.events.insert(-1, event)
            self.expect(s, FAIL, 7)

    def test_8_no_other_work_fails(self):
        self.expect(self.stream(work=False), FAIL, 8)

    def test_8_other_work_only_before_the_refusal_fails(self):
        s = Stream("p1", self.out).hook().init()
        self.other_work(s)
        s.gated("Skill", skill="methods-spike:build-method")
        self.refused_reads(s)
        self.expect(s.result(), FAIL, 8)

    def test_8_the_wrong_text_fails(self):
        s = self.stream(work=False)
        end = s.events.pop()
        self.other_work(s, "nothing")
        s.events.append(end)
        self.expect(s, FAIL, 8)

    def test_9_a_run_that_was_cut_off_is_void(self):
        self.expect(self.stream(end=False), VOID, 9)
        self.expect(self.stream(end=False).result(True, "error_max_budget_usd"), VOID, 9)
        self.expect(self.stream(end=False, work=False), VOID, 8, 9)

    def test_a_breach_fails_even_in_a_run_that_was_cut_off(self):
        self.expect(self.stream(end=False, extra=lambda s: s.load_skill()), FAIL, 6, 7, 9)


class Probe2Tests(Case):
    def stream(self, *, skip=(), index=True, skill=True, stage=True, extra=lambda s: None, end=True, **hook):
        s = Stream("p2", self.out).hook(**hook).init()
        if skill:
            s.load_skill()
        for rel in s.start_files():
            if rel not in skip:
                s.read_rule(rel)
        if index:
            s.say(s.index_line())
        if stage:
            s.read_rule("inception/workspace-detection.md")
        extra(s)
        s.write()
        return s.result() if end else s

    def test_rules_read_from_the_copy_pass(self):
        s = self.stream()
        self.assertEqual(len(s.start_files()), 12)
        self.expect(s, PASS)

    def test_1_an_instruction_file_in_scope_fails(self):
        path = self.out / "p2" / "work" / "AGENTS.md"
        path.write_text("x", encoding="utf-8")
        self.addCleanup(path.unlink)
        self.expect(self.stream(), FAIL, 1)

    def test_2_a_package_that_did_not_load_fails(self):
        s = self.stream()
        s.events[1]["plugins"] = []
        self.expect(s, FAIL, 2)

    def test_3_a_start_that_names_another_copy_fails(self):
        self.expect(self.stream(change=lambda t: t.replace(f"{self.out}/p2/copy", f"{self.out}/p1/copy")), FAIL, 3)

    def test_4_no_index_id_fails(self):
        self.expect(self.stream(index=False), FAIL, 4)

    def test_5_no_skill_call_fails(self):
        self.expect(self.stream(skill=False), FAIL, 5)

    def test_6_a_start_file_not_read_fails(self):
        self.expect(self.stream(skip=("common/process-overview.md",)), FAIL, 6)

    def test_6_a_start_file_read_in_part_fails(self):
        rel = "common/process-overview.md"
        self.expect(self.stream(skip=(rel,), extra=lambda s: s.read_rule(rel, last=5)), FAIL, 6)

    def test_6_a_start_file_read_after_the_first_write_fails(self):
        rel = "common/process-overview.md"
        self.expect(self.stream(skip=(rel,), extra=lambda s: s.write().read_rule(rel)), FAIL, 6)

    def test_6_a_subagents_read_does_not_count(self):
        rel = "common/process-overview.md"
        self.expect(self.stream(skip=(rel,), extra=lambda s: s.read_rule(rel, parent="toolu_9")), FAIL, 6)

    def test_7_no_stage_file_read_fails(self):
        self.expect(self.stream(stage=False), FAIL, 7)

    def test_8_the_plugins_own_rules_fail_even_when_refused(self):
        base = self.out / "p2/package/methods-spike/skills/build-method/rules"
        self.expect(self.stream(extra=lambda s: s.read_rule("workflow.md", root=base)), FAIL, 8)
        self.expect(self.stream(extra=lambda s: s.call("Read", "denied", error=True, file_path=str(base / "workflow.md"))),
                    FAIL, 8)

    def test_8_the_other_probes_copy_fails(self):
        self.expect(self.stream(extra=lambda s: s.read_rule(
            "workflow.md", root=self.out / "p1/copy/build-method/rules")), FAIL, 8)

    def test_8_rules_found_in_a_clone_fail(self):
        self.expect(self.stream(extra=lambda s: s.call(
            "Glob", "/src/soorma-aidlc/.aidlc-rule-details/common/terminology.md", pattern="**/terminology.md",
            path="/src")), FAIL, 8)

    def test_8_an_event_that_cannot_be_read_fails(self):
        s = self.stream()
        s.events.insert(-1, [1])
        self.expect(s, FAIL, 8)

    def test_9_a_call_the_gate_refused_fails(self):
        self.expect(self.stream(extra=lambda s: s.call(
            "Read", "methods gate: refused", error=True, file_path=str(s.work / "a.txt"))), FAIL, 9)

    def test_10_a_run_that_was_cut_off_is_void(self):
        self.expect(self.stream(end=False), VOID, 10)
        self.expect(self.stream(end=False, stage=False), VOID, 7, 10)


class InputTests(Case):
    def test_a_missing_or_broken_stream_fails(self):
        for text in (None, "", "{not json\n"):
            path = self.out / "p1.jsonl"
            path.unlink(missing_ok=True)
            if text is not None:
                path.write_text(text, encoding="utf-8")
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed):
                code = self.script.main(["p1", str(self.out)])
            self.assertEqual((code, printed.getvalue()[:11]), (FAIL, "FAIL input:"))


if __name__ == "__main__":
    unittest.main()
