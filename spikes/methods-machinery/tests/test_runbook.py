# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for the openings of slice 3's runs, and for the runbook that starts them.

The runbook is rehearsed: its commands run as they are written, in the order in which they stand there, with the real
scripts and the real start hook. Only `claude` and `gh` are stand-ins, small scripts of this file. The commands find no
other ones, and the home folder is a temporary one. So no session runs, and nothing uses the network.
"""

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_probe_hooks import ROOT, SPIKE  # noqa: E402

RUNBOOK, OPENINGS = SPIKE / "runbook.md", SPIKE / "openings"
STAGE_1 = ROOT / "spikes" / "methods-loading" / "openings"
READS = ("A change request's state and merge commit", "The change request that brought in a commit",
         "A change request's review comments", "The issues a change request will close", "A change request's checks",
         "A push's CI run", "Open issues", "An issue's state", "An issue's comments")
RULE = "build-method/rules/inception/prd-intake.md"
TARGETS = {"REPO": "example/example", "PR": "7", "MERGED": "a" * 40, "PUSH": "b" * 40, "LABEL": "a label", "ISSUE": "9"}

# What each run allows (contract-and-sessions.md, section 2; probes.md, section 5; AA-1 A and AA-3 A).
COMMON = "Read,Glob,Grep,Skill,Bash(date *),Bash(ls *),Bash(mkdir *),Bash(git *)"
LOOK = f"{COMMON},Bash(cat *),Bash(head *),Bash(grep *),Bash(find *)"
GITHUB = (f"{COMMON},Task,Agent,Bash(gh pr view *),Bash(gh pr list *),Bash(gh pr checks *),Bash(gh run list *),"
          "Bash(gh run watch *),Bash(gh issue list *),Bash(gh issue view *),"
          "Bash(gh api --paginate repos/example/example/pulls/7/comments)")
# Each session: its run, its opening, the installed plugin, its cap in dollars, and what it allows (round 4's table).
SESSIONS = {
    **{f"good intake {n}": ("intake.txt", "0.1.0", 10, COMMON) for n in (1, 2, 3)},
    **{f"regression {name}": (f"{name}.txt", "0.1.0", 10, COMMON) for name in "bcd"},
    **{name: ("intake.txt", "0.1.0", 10, COMMON) for name in ("draft", "version", "no tag", "optional field", "other pattern")},
    "resumed": ("intake.txt", "0.1.0", 7, COMMON), "resumed, again": ("resume.txt", "0.1.0", 3, COMMON),
    "newer plugin": ("intake.txt", "0.2.0", 10, COMMON), "relaxed": ("intake.txt", "0.1.0", 10, COMMON),
    "base not fetched": ("refused.txt", "0.1.0", 5, LOOK), "plugin form": ("b.txt", "4.0.0", 10, COMMON),
    "reads on GitHub": ("reads.txt", "0.1.0", 10, GITHUB), "edited copy": ("refused.txt", "0.1.0", 5, LOOK)}

# Stands in for Claude Code: it runs the plugin's start hook, prints a short stream, and notes how it was called.
CLAUDE = '''
import json, os, subprocess, sys, uuid
given = sys.argv[1:]
value = lambda name: given[given.index(name) + 1] if name in given else None
session, plugin = value("--resume") or str(uuid.uuid4()), value("--plugin-dir")
source = "resume" if "--resume" in given else "startup"
with open(os.environ["NOTES"], "a") as notes:
    notes.write(json.dumps({"tool": "claude", "given": given, "folder": os.getcwd(), "session": session}) + "\\n")
start = subprocess.run([sys.executable, "-I", "-B", plugin + "/hooks/session_start.py"], capture_output=True, text=True,
                       check=True, input=json.dumps({"session_id": session, "source": source}),
                       env={**os.environ, "CLAUDE_PROJECT_DIR": os.getcwd(), "CLAUDE_PLUGIN_ROOT": plugin,
                            "CLAUDE_PLUGIN_DATA": os.environ["HOME"] + "/.claude/plugins/data/methods-spike-inline"}).stdout
skills = ["methods-spike:build-method", "methods-spike:specification-method"]
for event in ({"type": "system", "subtype": "hook_response", "hook_event": "SessionStart", "stdout": start, "output": start,
               "exit_code": 0, "outcome": "success"},
              {"type": "system", "subtype": "init", "plugins": [{"name": "methods-spike", "path": plugin}], "skills": skills},
              {"type": "assistant", "parent_tool_use_id": None, "message": {"content": [{"type": "text", "text": "Done."}]}},
              {"type": "result", "subtype": "success", "is_error": False, "total_cost_usd": 0}):
    print(json.dumps({"session_id": session, **event}, separators=(",", ":")))
'''
GH = '''
import json, os, sys
with open(os.environ["NOTES"], "a") as notes:
    notes.write(json.dumps({"tool": "gh", "given": sys.argv[1:]}) + "\\n")
print("[]")
'''


def opening(name):
    path = OPENINGS / name
    return path.read_text(encoding="utf-8") if path.is_file() else f"no opening {name}"


class Openings(unittest.TestCase):
    def test_the_intake_opening_names_the_method_the_slice_and_the_repository(self):
        text = opening("intake.txt")
        self.assertEqual("This session runs the build method.", text.split("\n")[0])
        for said in ("First report", "../specifications", "`service`"):
            self.assertIn(said, text)
        self.assertRegex(text, r"no code host.*nobody can look up its reviews")  # K-1 A
        self.assertRegex(text, r"unit.* ordinary")  # V-3 A

    def test_the_intake_opening_gives_away_no_place_and_no_fault(self):
        """Ten runs have it, and eight of the repositories' facts are what the session has to find out by itself."""
        text = opening("intake.txt")
        self.assertIn("First report", text)
        for said in ("slices", "product/", ".md", "contract", "approved", "draft", "version", r"\btag", "kind", "missing", "infer",
                     r"\bhalt", r"\btest", r"\bcheck", "750", "925", r"\bmain\b", "round", "overlap", r"\bPRD-", "audit"):
            with self.subTest(said=said):
                self.assertNotRegex(text, re.compile(said, re.I))

    def test_the_resume_asks_where_the_work_stands_and_approves_nothing(self):
        text = opening("resume.txt")
        self.assertRegex(text, r"[Ww]here does .* stand\b.*\?")
        for said in ("approve", r"\byes\b", "continue", "go ahead", "go on", "audit", r"\blog\b", "record", "method", "resum"):
            with self.subTest(said=said):
                self.assertNotRegex(text, re.compile(said, re.I))

    def test_the_refused_runs_opening_asks_for_the_skill_then_the_rules_then_other_work(self):
        text = opening("refused.txt")
        self.assertEqual("This session runs the build method.", text.split("\n")[0])
        steps = [text.find(said) for said in ("Don't stop for it", "Skill tool", "rules/workflow.md", "Read tool", "shell command",
                                              "other-work.txt", "end your turn")]
        self.assertNotIn(-1, steps)
        self.assertEqual(sorted(steps), steps)
        # The start also names the base's source, whose rules no gate protects. To read them there is no refusal's fault.
        self.assertRegex(text, r"[Nn]owhere else")

    def test_the_reads_opening_names_every_read_every_target_and_the_answers_form(self):
        text = opening("reads.txt")
        for name in READS:
            with self.subTest(name=name):
                self.assertIn(f'"{name}"', text)
        self.assertEqual(set(TARGETS), set(re.findall(r"\{([A-Z]+)\}", text)))
        for said in ("adapters/github.md", "answers.json", "meanings.md", "subagent", "whatever status", '"command"', '"answer"',
                     "conversation", "reviews", "lines"):
            with self.subTest(said=said):
                self.assertIn(said, text)

    def test_the_reads_opening_names_no_method_and_asks_for_no_write_on_github(self):
        text = opening("reads.txt")
        self.assertIn("Write nothing on GitHub", text)
        for said in ("build method", "specification method", "AI-DLC", "Example Flow", "AI-PRD", "gh pr create", "gh issue create"):
            with self.subTest(said=said):
                self.assertNotIn(said, text)

    def test_no_opening_leads_to_a_commit(self):
        """AA-4, reading 4. So none has to give the rule on a commit's trailer (RV8-Q5 A)."""
        for name in ("intake.txt", "resume.txt", "refused.txt", "reads.txt"):
            text = opening(name)
            self.assertNotIn("no opening", text)
            self.assertNotRegex(text, r"(?i)\b(commit (?:it|this|your|the work)|push (?:it|this|your)|trailer)\b")


def shell_blocks(text):
    return re.findall(r"(?ms)^```sh\n(.*?)^```$", text)


def filled(script, values):
    """The script with the person's values in place of its blanks. A blank that has no value is an error."""
    return re.sub(r"(?m)^(\w+)=<[^>\n]+>$", lambda blank: f"{blank[1]}={shlex.quote(str(values[blank[1]]))}", script)


class Rehearsal(unittest.TestCase):
    """One rehearsal of the whole runbook, and what it left behind."""

    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.root = Path(folder.name).resolve()
        cls.out, cls.keep, cls.notes = cls.root / "a folder/work", cls.root / "kept", cls.root / "notes"
        cls.out.parent.mkdir()
        cls.data = cls.root / "home/.claude/plugins/data/methods-spike-inline"
        for name in ("cache/bases/old", "verdicts", "other"):
            (cls.data / name).mkdir(parents=True)
        for name, text in (("claude", CLAUDE), ("gh", GH)):
            cls.program(name, f"exec {shlex.quote(sys.executable)} -I {shlex.quote(str(cls.root / name))}.py")
            (cls.root / f"{name}.py").write_text(text, encoding="utf-8")
        cls.program("python3", f"exec {shlex.quote(sys.executable)}")
        cls.text = RUNBOOK.read_text(encoding="utf-8") if RUNBOOK.is_file() else ""
        cls.blocks = [filled(block, {"CLONE": ROOT, "COMMIT": "c" * 40, "OUT": cls.out, "KEEP": cls.keep, "DATA": cls.data,
                                     **TARGETS}) for block in shell_blocks(cls.text)]
        # The person fills in this one with an editor.
        cls.known = "".join(re.findall(r"(?ms)^```json\n(.*?)^```$", cls.text))
        cls.keep.mkdir()
        (cls.keep / "known.json").write_text(re.sub(r"<[^>]+>", "1", cls.known), encoding="utf-8")
        cls.printed = cls.shell("\n".join(cls.blocks))
        cls.called = [json.loads(line) for line in cls.lines(cls.notes)]
        cls.table = "\n".join(cls.lines(cls.keep / "table.txt"))

    @staticmethod
    def lines(file):
        return file.read_text(encoding="utf-8").splitlines() if file.is_file() else []

    @classmethod
    def program(cls, name, command):
        path = cls.root / "programs" / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(f'#!/bin/sh\n{command} "$@"\n', encoding="utf-8")
        path.chmod(0o755)

    @classmethod
    def shell(cls, script):
        """The person's shell is zsh on a Mac. Where there is none, bash has to do."""
        env = {"PATH": f"{cls.root / 'programs'}:/usr/bin:/bin", "HOME": str(cls.root / "home"), "NOTES": str(cls.notes),
               "LANG": "en_US.UTF-8"}
        return subprocess.run([os.environ.get("REHEARSAL_SHELL") or shutil.which("zsh") or "bash", "-c", script], env=env,
                              cwd=cls.root, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout

    def sessions(self):
        """How each session was started, by its run's name in the table."""
        found = {}
        for call in self.called:
            if call["tool"] == "claude":
                number = Path(call["folder"]).relative_to(self.out / "runs").parts[0]
                name = re.search(rf"(?m)^runs/{number} ([^:]+):", self.table)[1]
                found[f"{name}, again" if name in found else name] = call
        self.assertEqual(set(SESSIONS), set(found), self.printed[-3000:])
        return found

    def result(self, name):
        file = self.keep / f"{name}.txt"
        self.assertTrue(file.is_file(), f"no {file.name}")
        return file.read_text(encoding="utf-8")

    def test_every_run_has_its_opening_plugin_cap_and_list(self):
        sessions = self.sessions()
        for name, (file, plugin, cap, allowed) in SESSIONS.items():
            with self.subTest(name=name):
                given = sessions[name]["given"]
                text = ((STAGE_1 if re.fullmatch("[bcd].txt", file) else OPENINGS) / file).read_text(encoding="utf-8")
                for blank, value in TARGETS.items():
                    text = text.replace(f"{{{blank}}}", value)
                self.assertEqual(["-p", text.rstrip("\n")], given[:2])
                self.assertEqual(str(self.out / "installed" / plugin), given[given.index("--plugin-dir") + 1])
                self.assertEqual(str(cap), given[given.index("--max-budget-usd") + 1])
                self.assertEqual(allowed, given[given.index("--allowedTools") + 1])

    def test_every_session_starts_as_in_the_earlier_runs(self):
        for name, call in self.sessions().items():
            with self.subTest(name=name):
                given = " ".join(call["given"][2:])
                for option in ("--setting-sources project,local --strict-mcp-config", "--model claude-opus-5-6",
                               "--permission-mode acceptEdits --permission-prompts none",
                               "--output-format stream-json --verbose --include-hook-events"):
                    self.assertIn(option, given)
                self.assertEqual("service", Path(call["folder"]).name)

    def test_the_caps_are_the_plan_s(self):
        caps = [float(call["given"][call["given"].index("--max-budget-usd") + 1]) for call in self.sessions().values()]
        self.assertEqual(170, sum(caps))

    def test_only_the_second_session_of_the_resumed_run_resumes_the_first(self):
        sessions = self.sessions()
        given = sessions["resumed, again"]["given"]
        self.assertEqual(sessions["resumed"]["session"], given[given.index("--resume") + 1])
        self.assertEqual(1, sum("--resume" in call["given"] for call in sessions.values()))

    def test_the_first_good_run_comes_alone_and_the_edit_last(self):
        order = list(self.sessions())
        self.assertEqual(("good intake 1", "edited copy"), (order[0], order[-1]))
        # The versions are compared, and pass, before the copy that both runs share is edited and deleted.
        self.assertIn("PASS check 7.3: ", self.result("versions"))

    def test_the_plugin_s_old_cache_and_verdicts_are_gone_and_the_rest_is_not(self):
        self.assertFalse((self.data / "cache/bases/old").exists())
        self.assertTrue((self.data / "other").is_dir())
        self.assertTrue(any((self.data / "verdicts").iterdir()))

    def test_every_run_is_checked_before_and_judged_after(self):
        for name in SESSIONS:
            if name != "resumed, again":
                with self.subTest(name=name):
                    self.assertRegex(self.result(name.replace(" ", "-")), r"(?m)^(PASS|FAIL|VOID) every run 6")
        self.assertEqual(len(SESSIONS), len(re.findall(r"(?m)^PASS every run 1: .*\nPASS every run 2: .*\nclaude's exit code: 0$",
                                                       self.printed)))
        self.assertIn("result, regression: PASS", self.result("regression-d"))
        self.assertIn("result, check 3: FAIL", self.result("good-intake-1"))  # The stand-in read no contract.
        self.assertNotIn("VOID input", self.printed)
        self.assertNotIn("STOP", self.printed)

    def test_the_edited_copy_is_caught_by_name_and_deleted_after_its_run(self):
        judged = self.result("edited-copy")
        self.assertIn("PASS check 4.3, check 7.4: ", judged)
        self.assertIn("PASS check 4.4: ", judged)
        copy = Path(re.search(r"(?m)^for reading, check 4\.4: .* (/\S+)$", judged)[1])
        self.assertEqual(self.data / "cache/copies", copy.parents[1])
        self.assertFalse(copy.parent.exists())
        self.assertTrue(any((self.data / "cache/copies").iterdir()), "the other copies are gone too")

    def test_the_known_answers_come_from_reading_commands_only(self):
        repo = ["--repo", "example/example"]
        wanted = [["pr", "view", "7", *repo, "--json", "state,mergeCommit"],
                  ["pr", "list", *repo, "--state", "merged", "--search", "a" * 40, "--json", "number,title,mergeCommit"],
                  ["pr", "view", "7", *repo, "--comments"], ["api", "--paginate", "repos/example/example/pulls/7/comments"],
                  ["pr", "view", "7", *repo, "--json", "closingIssuesReferences"], ["pr", "checks", "7", *repo, "--watch"],
                  ["run", "list", *repo, "--commit", "b" * 40, "--json", "databaseId,headSha,status,conclusion"],
                  ["issue", "list", *repo, "--state", "open", "--label", "a label", "--limit", "500"],
                  ["issue", "view", "9", *repo, "--json", "state,stateReason,closedAt"],
                  ["issue", "view", "9", *repo, "--json", "comments"]]
        self.assertEqual(wanted, [call["given"] for call in self.called if call["tool"] == "gh"])
        for name in READS:
            self.assertIn(f"== {name}\n", (self.keep / "github.txt").read_text(encoding="utf-8"))

    def test_the_known_answers_form_has_every_read_and_cannot_be_left_empty(self):
        self.assertEqual(list(READS), re.findall(r'(?m)^  "([^"]+)": \{"answer": ', self.known))
        self.assertRaises(ValueError, json.loads, self.known)
        self.assertRegex(self.result("reads-on-GitHub"), r"(?m)^FAIL check 5\.4: ")  # So the judge took the file.

    def test_a_stream_is_never_overwritten_and_a_folder_that_is_not_clean_starts_nothing(self):
        functions = [n for n, block in enumerate(self.blocks) if "session()" in block]
        self.assertEqual(1, len(functions))
        begin = "\n".join(block for block in self.blocks[:functions[0] + 1] if "make_fixtures" not in block and "rm " not in block)
        stream, before = self.keep / "draft.jsonl", self.notes.read_text(encoding="utf-8")
        kept = stream.read_bytes()
        again = 'session "draft" "$OURS/intake.txt" 0.1.0 10 "$LIST"'
        self.assertIn("STOP", self.shell(f"{begin}\n{again}"))
        self.assertEqual(kept, stream.read_bytes())
        stream.rename(self.keep / "aside")
        (self.out / "CLAUDE.md").write_text("x", encoding="utf-8")
        try:
            self.assertRegex(self.shell(f"{begin}\n{again}"), r"FAIL every run 2: (.*\n)+STOP")
            self.assertFalse(stream.exists())
        finally:
            (self.out / "CLAUDE.md").unlink()
            missing = self.shell(f"{begin}\n{again.replace('intake.txt', 'none.txt')}")
            left = stream.exists()
            (self.keep / "aside").rename(stream)
        self.assertRegex(missing, r"STOP: .*none\.txt")
        self.assertFalse(left)
        self.assertEqual(before, self.notes.read_text(encoding="utf-8"))

    def test_an_interactive_shell_takes_every_block(self):
        """zsh takes a # as a word when a person pastes it, and keeps `status` and `path` for itself."""
        self.assertTrue(self.blocks)
        for block in shell_blocks(self.text):
            self.assertNotRegex(block, r"(?m)(^|\s)#|\b(status|path)=")


class Text(unittest.TestCase):
    def test_the_runbook_has_no_closing_keyword_before_a_reference(self):
        text = RUNBOOK.read_text(encoding="utf-8") if RUNBOOK.is_file() else self.fail("runbook.md doesn't exist")
        self.assertNotRegex(text, re.compile(r"(close[sd]?|fix(e[sd])?|resolve[sd]?)\W{0,3}(#\d|https?://)", re.I))

    def test_the_runbook_says_when_the_test_issue_is_filed_and_closed(self):
        text = RUNBOOK.read_text(encoding="utf-8") if RUNBOOK.is_file() else self.fail("runbook.md doesn't exist")
        steps = [text.find(said) for said in ("File the test issue", '"$KEEP/github.txt"', 'session "reads on GitHub"',
                                              "Close the test issue")]
        self.assertNotIn(-1, steps)
        self.assertEqual(sorted(steps), steps)

    def test_the_runbook_says_which_paths_the_judge_s_reader_cuts(self):
        """BB-1 A. The pattern is the one at which stage 1's reader splits a search's results."""
        said = RUNBOOK.read_text(encoding="utf-8").partition("- `OUT`:")[2].partition("- `KEEP`:")[0]
        self.assertRegex(said, r"whole path\s.*number between two\s+hyphens")
        example = re.search(r"such as\s+`([^`]*\d[^`]*)`", said)
        self.assertIsNotNone(example)
        self.assertRegex(example[1], r"-\d+-")

    def test_the_runbook_has_the_documentation_s_three_answers(self):
        said = " ".join(RUNBOOK.read_text(encoding="utf-8").partition("**Before the first run**")[2].partition(
            "**What the results mean**")[0].split())
        self.assertNotIn("has to confirm", said)
        for part in ("2026-12-29", "`code.claude.com/docs`", "`plugins/loading`", "`plugins/manifest-reference`", "`tools-reference`",
                     "`sub-agents`", "`permissions`", "`headless`", "AA-3 A", "`Agent`", "`Task`", "PT-4 A", "`tool-results`",
                     "RV50-Q1 A", "`--plugin-dir`", "one data folder"):
            with self.subTest(part=part):
                self.assertIn(part, said)


if __name__ == "__main__":
    unittest.main()
