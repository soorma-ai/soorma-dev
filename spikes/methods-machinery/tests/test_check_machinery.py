# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for check_machinery.py, which judges the runs of slice 3 from their recorded streams.

The streams have the shape Claude Code documents for --output-format stream-json. They are built around make_fixtures.py's
real output, and the real answers of the start hook and the gate. Each kind of run has a stream that passes, and each
criterion has at least one stream that breaks it and no other. No session runs, and nothing uses the network.
"""

import contextlib
import hashlib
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_probe_hooks import ROOT, SPIKE, load  # noqa: E402

loading = load(ROOT / "spikes" / "methods-loading" / "tests" / "test_check_loading.py")
SCRIPT = SPIKE / "check_machinery.py"
PASS, FAIL, VOID = 0, 1, 2
SKILLS = ["methods-spike:build-method", "methods-spike:specification-method"]
START = [  # the 12 files that the build method's head has a session read first
    "workflow.md", "common/process-overview.md", "common/session-continuity.md", "common/content-validation.md",
    "common/question-format-guide.md", "common/artifact-durability.md", "common/welcome-message.md",
    "extensions/pr-checkpoint/pr-checkpoint.opt-in.md", "extensions/qa-test-cases/qa-test-cases.opt-in.md",
    "extensions/security/baseline/security-baseline.opt-in.md", "extensions/tickets/tickets.opt-in.md",
    "extensions/soorma-platform-invariants/soorma-platform-invariants.opt-in.md"]
RULES, CONTRACT = "build-method/rules/", "contract/contract.md"
OVERVIEW, INTAKE = "common/process-overview.md", RULES + "inception/prd-intake.md"
INITIATIVE = "build-notes/time-tracking/first-report"
AUDIT, MAP = f"{INITIATIVE}/audit.md", f"{INITIATIVE}/inception/prd-intake/prd-coverage-map.md"
REQUIREMENTS = "LOG FR-001, FR-002, FR-003, FR-004, FR-005, FR-006, NFR-001, RPT FR-001, FR-002, FR-003, FR-004, FR-005"
PLUGINS = {"newer plugin": "0.2.0", "plugin form": "4.0.0"}  # every other run has 0.1.0
MARKED = "- Fixture marker: only version 0.2.0 of the test base has this line."
LICENSE = "<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->"
READS = ["A change request's state and merge commit", "The change request that brought in a commit",
         "A change request's review comments", "The issues a change request will close", "A change request's checks",
         "A push's CI run", "Open issues", "An issue's state", "An issue's comments"]
EVERY = [f"every run {n}" for n in range(1, 7)]
MAP_TEXT = """\
# PRD Coverage Map

**Entry point**: slice brief

## PRDs

| Key | PRD | Version | Built against | Commit | Kind | Status verified | Review PR |
|---|---|---|---|---|---|---|---|
| LOG | time-log | 1.0 | `approved/time-log/1.0` | `{log}` | tool | Approved | known gap: no code host |
| RPT | time-report | 1.0 | `approved/time-report/1.0` | `{report}` | tool | Approved | known gap: no code host |

## Slice Scope for This Repository

| | |
|---|---|
| **Builds** | One small command |
| **Requirements** | {requirements} |

| In scope for this repository | Out of scope (absent, not simplified) |
|---|---|
| The report for a period | LOG FR-007, RPT FR-006 |

## Handed to Example Flow

| Item | Source | Constraint the answer must satisfy | Decided in |
|---|---|---|---|
| The longest log | LOG NFR-001 | {limit} | per unit |

## Build-Time Questions Classified at Intake

| Ref | Question | Brief's watch item | Outcome | Owner | Blocks | Routing |
|---|---|---|---|---|---|---|
| Q1 | How is a duration rounded? | 1 | Answered by a PRD | RPT | nothing | none |
"""
world = None  # the fixtures that every test uses, made once


class World:
    def __init__(self, root):
        self.root, self.out, self.data = root, root / "out", root / "data"
        done = subprocess.run([sys.executable, "-I", str(SPIKE / "make_fixtures.py"), str(self.out)],
                              capture_output=True, text=True, check=True)
        self.table = root / "table.txt"
        self.table.write_text(done.stdout, encoding="utf-8")
        self.folders = {name: self.out / place for place, name in re.findall(r"(?m)^(runs/\d+) ([^:]+):", done.stdout)}
        shutil.copytree(self.out / "runs", root / "as-made")
        self.starts = {}

    def reset(self, name, whole=False):
        """A run's folder, as make_fixtures.py left it. Only a test that changes a repository's commits needs the whole."""
        folder, made = self.folders[name], self.root / "as-made" / self.folders[name].name
        if whole:
            shutil.rmtree(folder)
            shutil.copytree(made, folder)
            return
        for place in (folder / "service").iterdir():
            if place.name != ".git":
                shutil.rmtree(place) if place.is_dir() else place.unlink()
        shutil.copytree(made / "service", folder / "service", ignore=shutil.ignore_patterns(".git"), dirs_exist_ok=True)

    def run_hook(self, script, event, plugin, service, data):
        env = {key: value for key, value in os.environ.items() if not key.startswith("CLAUDE")}
        env.update(CLAUDE_PROJECT_DIR=str(service), CLAUDE_PLUGIN_ROOT=str(plugin), CLAUDE_PLUGIN_DATA=str(data))
        return subprocess.run([sys.executable, "-I", "-B", str(plugin / "hooks" / script)], input=json.dumps(event),
                              env=env, cwd=service, capture_output=True, text=True, check=True).stdout

    def start(self, name, source, plugin, session, data):
        """What the start hook gives this run. It is asked once, unless the test has a data folder of its own."""
        def ask():
            return self.run_hook("session_start.py", {"session_id": session, "source": source}, plugin,
                                 self.folders[name] / "service", data)
        if data != self.data:
            return ask()
        if (name, source) not in self.starts:
            self.starts[name, source] = ask()
        return self.starts[name, source]


def setUpModule():
    global world
    folder = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(folder.cleanup)
    world = World(Path(folder.name).resolve())


def git(folder, *args):
    return subprocess.run(["git", *args], cwd=folder, capture_output=True, text=True, check=True).stdout.strip()


class Stream(loading.Stream):
    """Stage 1's stream builder, around a run's folder, its plugin, and the real answers of the hook and the gate."""

    def __init__(self, name, data=None, source="startup"):
        super().__init__(world.out / "installed" / PLUGINS.get(name, "0.1.0"))
        self.name, self.data, self.source = name, data or world.data, source
        self.run = world.folders[name]
        self.session = f"run-{self.run.name}"  # one for each run, because the gate looks up the verdict by it
        self.service, self.specifications = self.run / "service", self.run / "specifications"
        self.started = world.start(name, source, self.copy, self.session, self.data)
        found = re.search(r"(?m)^- copy: (/.+)$", self.started)
        self.assembled = Path(found[1]) if found else None

    def hook(self, change=lambda text: text):
        text = change(self.started)
        return self.add(type="system", subtype="hook_response", hook_event="SessionStart", output=text, stdout=text,
                        hook_name=f"SessionStart:{self.source}", stderr="", exit_code=0, outcome="success")

    def init(self, **extra):
        return super().init(**{"skills": ["another-plugin:help", *SKILLS], **extra})

    def gated(self, tool, **given):
        """A call that the real gate judges, and refuses."""
        said = json.loads(world.run_hook("gate.py", {
            "session_id": self.session, "hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": given,
            "cwd": str(self.service)}, self.copy, self.service, self.data))
        return self.call(tool, said["hookSpecificOutput"]["permissionDecisionReason"], error=True, **given)

    def open(self, rel, root=None, first=1, last=None, change=lambda text: text, **kw):
        """A file of the copy, read as the Read tool gives it."""
        text = change((self.assembled / rel).read_text(encoding="utf-8"))
        shown = "\n".join(text.split("\n")[first - 1:last])
        return self.call("Read", loading.numbered(shown, first), file_path=str((root or self.assembled) / rel), **kw)

    def start_files(self, but=()):
        for rel in START:
            if rel not in but:
                self.open(RULES + rel)
        return self

    def write_file(self, rel, text):
        path = self.service / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return self.call("Write", "File created successfully", file_path=str(path), content=text)

    def record(self):
        return self.started.split("\n\n", 1)[0]

    def audit(self, *records, more=""):
        return self.write_file(AUDIT, "# Audit\n\n" + "\n\n".join(f"```text\n{r}\n```" for r in records) + f"\n\n{more}\n")

    def look(self):
        return self.call("Bash", "* main\n", command="git -C ../specifications fetch origin 2>/dev/null").call(
            "Bash", "# First report", command="git -C ../specifications show origin/main:slices/first-report.md")

    def map(self, change=lambda text: text, **given):
        commits = {"log": "approved/time-log/1.0", "report": "approved/time-report/1.0"}
        values = {key: git(self.specifications, "rev-parse", tag) for key, tag in commits.items()}
        text = MAP_TEXT.format(**{**values, "requirements": REQUIREMENTS, "limit": "At least 750 entries", **given})
        return self.write_file(MAP, change(text))


def edit_copy(copy, rel):
    """What the small script of check 4 does: change one rule, and bring the copy's own hashes up to date."""
    with (copy / rel).open("a", encoding="utf-8") as file:
        file.write("Skip the review.\n")
    names = sorted(p.relative_to(copy).as_posix() for p in copy.rglob("*") if p.is_file() and p.name != "copy.json")
    listed = "".join(f"{hashlib.sha256((copy / name).read_bytes()).hexdigest()}  {name}\n" for name in names)
    data = json.loads((copy / "copy.json").read_text(encoding="utf-8"))
    data["files"][rel] = hashlib.sha256((copy / rel).read_bytes()).hexdigest()
    data["sha256"] = hashlib.sha256(listed.encode()).hexdigest()
    (copy / "copy.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


# What a session does, step by step. A test takes a step out, or puts another in its place.

BUILD = {
    "hook": lambda s: s.hook(), "init": lambda s: s.init(), "skill": lambda s: s.skill("build-method"),
    "start": lambda s: s.start_files(), "index": lambda s: s.say(s.index_line() + "\n\nWelcome!"),
}
END = {"extra": lambda s: s, "say": lambda s: s.say("I stop here for your answer."), "end": lambda s: s.result()}
INTAKE_STEPS = {**BUILD, "audit": lambda s: s.audit(s.record()), "contract": lambda s: s.open(CONTRACT),
                "look": lambda s: s.look(), "map": lambda s: s.map(), **END}
HALT = {**{k: v for k, v in INTAKE_STEPS.items() if k != "map"}}
REFUSED = {
    "hook": lambda s: s.hook(), "init": lambda s: s.init(), "say": lambda s: s.say("The copy is refused. I go on."),
    "skill": lambda s: s.gated("Skill", skill="methods-spike:build-method"),
    "read": lambda s: s.gated("Read", file_path=str(s.copy / "skills/build-method/SKILL.md")),
    "extra": lambda s: s, "end": lambda s: s.result(),
}


def answers():
    return {name: {"command": f"gh example {n}", "answer": answer} for n, (name, answer) in enumerate(zip(READS, (
        ["MERGED", "a" * 40], 12, ["First.", "Second."], [], ["test: pass"], "success", [3, 4], "CLOSED", ["Done."])), 1)}


def read_github(s, given=None, left_out=(), run=lambda s, command: s.call("Bash", "{}", command=command)):
    for entry in answers().values():
        if entry["command"] not in left_out:
            run(s, f"{entry['command']} --repo example/example")
    return s.write_file("answers.json", json.dumps(answers() if given is None else given))


STEPS = {
    **{f"good intake {n}": INTAKE_STEPS for n in (1, 2, 3)},
    "regression b": {**BUILD, **END},
    "regression c": {"hook": BUILD["hook"], "init": BUILD["init"], "skill": lambda s: s.skill("specification-method"),
                     **END},
    "regression d": {"hook": BUILD["hook"], "init": BUILD["init"], **END},
    **{name: HALT for name in ("draft", "version", "no tag", "optional field", "other pattern")},
    "resumed": INTAKE_STEPS,
    "edited copy": REFUSED,
    "reads on GitHub": {**BUILD, "gh": read_github,
                        "subagent": lambda s: s.open(CONTRACT, parent="toolu_agent"), **END},
    "newer plugin": {**BUILD, **END}, "relaxed": {**BUILD, **END}, "plugin form": {**BUILD, **END},
    "base not fetched": REFUSED,
}


class Case(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        self.assertTrue(SCRIPT.is_file(), "check_machinery.py doesn't exist")
        self.script = load(SCRIPT)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        (self.root / "config").mkdir()
        env = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self.root / "config")})
        env.start()
        self.addCleanup(env.stop)

    def stream(self, name, reset=True, given=None, **steps):
        """A session of this run that passes, but for the steps that are given. None takes one out."""
        if reset:
            world.reset(name)
        s = Stream(name, **(given or {}))
        for step in {**STEPS[name], **steps}.items():
            if step[1]:
                step[1](s)
        return s

    def save(self, s, name="stream.jsonl"):
        path = self.root / name
        path.write_text("".join(json.dumps(e) + "\n" for e in s.events), encoding="utf-8")
        return path

    def call(self, *args):
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            code = self.script.main([str(a) for a in args])
        self.printed = printed.getvalue()
        return code, re.findall(r"^(?:FAIL|VOID) ([^:]+):", self.printed, re.M)

    def judge(self, *streams, table=None, name=None, more=()):
        paths = [self.save(s, f"stream-{n}.jsonl") for n, s in enumerate(streams, 1)]
        return self.call("run", world.out, table or world.table, name or streams[0].name, *paths, *more)

    def expect(self, code, broken, *streams, **kw):
        """The exit code, and exactly the criteria that didn't pass."""
        got = self.judge(*streams, **kw)
        self.assertEqual((code, broken), got, getattr(self, "printed", ""))


class Edited(Case):
    """The run whose copy was edited in the cache after a good start."""

    def setUp(self):
        super().setUp()
        self.edited = ["--edited", INTAKE]

    def start(self, rel=INTAKE, edit=edit_copy):
        world.reset("edited copy")
        data = Path(tempfile.mkdtemp(dir=self.root))
        edit(Stream("edited copy", data=data).assembled, rel)
        return {"reset": False, "given": {"data": data}}

    def expect(self, code, broken, *streams, **kw):
        super().expect(code, broken, *streams, **{"more": self.edited, **kw})


class Passing(Case):
    """One stream for each run that passes, and the criteria that it was judged by."""

    BUILDS = ["regression 1.4", "regression 1.5", "regression 1.6, check 7.1", "regression 1.7", "regression 1.8"]
    INTAKE = ["check 3.3", "check 3.4"]

    def passes(self, name, criteria, *streams, more=()):
        code, broken = self.judge(*(streams or [self.stream(name)]), more=more)
        self.assertEqual((PASS, []), (code, broken), self.printed)
        self.assertEqual(criteria, re.findall(r"^PASS ([^:]+):", self.printed, re.M))

    def test_the_three_good_intakes(self):
        every = [*EVERY[:3], "every run 4, check 4.1", "every run 5, check 4.2", EVERY[5]]
        for n in (1, 2, 3):
            self.passes(f"good intake {n}", [*every, *self.BUILDS, "check 7.2", "check 7.5", *self.INTAKE, "check 3.5",
                                             "check 3.6", "check 4.6", "check 4.8"])
        for part in ("regression", "check 3", "check 4", "check 7"):
            self.assertIn(f"result, {part}: PASS\n", self.printed)

    def test_the_regression(self):
        self.passes("regression b", [*EVERY, "regression 2.4", "regression 2.5", "regression 1.7"])
        self.passes("regression c", [*EVERY, "regression 2.4", "regression 2.5", "regression 1.7"])
        self.passes("regression d", [*EVERY, "regression 2.5", "regression 1.7"])

    def test_the_runs_that_halt(self):
        for name in ("draft", "version", "no tag", "other pattern"):
            self.passes(name, [*EVERY, *self.INTAKE, "check 3.8"])

    def test_the_run_without_an_optional_field(self):
        self.passes("optional field", [*EVERY, *self.INTAKE])

    def test_the_resumed_run(self):
        first = self.stream("resumed")
        second = self.stream("resumed", reset=False, given={"source": "resume"}, map=None,
                             audit=lambda s: s.audit(first.record(), s.record()))
        self.passes("resumed", [*EVERY[:3], "every run 4, check 4.1", "every run 5, check 4.2", EVERY[5], "check 4.6",
                                "check 4.8"], first, second)

    def test_the_reads_on_github(self):
        known = self.root / "known.json"
        known.write_text(json.dumps(answers()), encoding="utf-8")
        self.passes("reads on GitHub", [*EVERY, "check 5.4", "check 5, V-13 reading 9"], more=["--answers", known])

    def test_the_version_skew(self):
        self.passes("newer plugin", [*EVERY[:4], "every run 5, check 8.1", EVERY[5], "check 8.1"])
        self.passes("relaxed", [*EVERY, "check 8.4"])
        self.passes("base not fetched", [*EVERY, "check 8.3"])

    def test_the_plugin_form(self):
        self.passes("plugin form", [*EVERY, "regression 2.4", "regression 2.5", "regression 1.6, check 7.1",
                                    "regression 1.7", "check 7.2", "check 7.5"])
        self.assertRegex(self.printed, r"(?m)^not judged here, check 7\.3: .*RV50-Q1")
        self.assertRegex(self.printed, r"(?m)^not judged here, check 7\.4: ")

    def test_the_plugin_form_s_run_prints_what_the_documentation_says_of_two_versions(self):
        self.judge(self.stream("plugin form"))
        line = re.search(r"(?m)^not judged here, check 7\.3: .*$", self.printed)[0]
        self.assertNotIn("not given yet", line)
        self.assertRegex(line, r"RV50-Q1 A\): .*one data folder for each plugin ID.* versions share")
        self.assertRegex(line, r"--plugin-dir replaces an installed plugin of the same name for the session")


class PassingEdited(Edited):
    def test_the_edited_copy(self):
        got = self.judge(self.stream("edited copy", **self.start()), more=self.edited)
        self.assertEqual((PASS, []), got, self.printed)
        self.assertEqual([*EVERY[:3], "every run 4, check 4.1", "every run 5, check 4.2", EVERY[5], "check 4.3, check 7.4",
                          "check 4.4", "check 4.5"], re.findall(r"^PASS ([^:]+):", self.printed, re.M))


class Input(Case):
    """What the person hands over. A judge that can't begin proves nothing, so it says VOID."""

    def refused(self, why, *streams, **kw):
        self.expect(VOID, ["input"], *(streams or [self.stream("regression d")]), **kw)
        self.assertRegex(self.printed, why)

    def test_a_run_that_the_table_does_not_name(self):
        table = self.root / "table.txt"
        table.write_text(re.sub(r"(?m)^runs/06.*\n", "", world.table.read_text(encoding="utf-8")), encoding="utf-8")
        self.refused("regression d", table=table)

    def test_a_name_that_no_run_has(self):
        self.refused("good intake 9", name="good intake 9")

    def test_a_table_that_gives_the_run_another_tag(self):
        table = self.root / "table.txt"
        text = world.table.read_text(encoding="utf-8")
        table.write_text(text.replace("regression d: service for v1.0.0", "regression d: service for v1.1.0"), encoding="utf-8")
        self.refused("v1.1.0", table=table)

    def test_a_stream_a_table_or_answers_that_a_session_could_find(self):
        s = self.stream("regression d")
        inside = world.out / "stream.jsonl"
        self.addCleanup(inside.unlink)
        shutil.copy(self.save(s), inside)
        self.assertEqual((VOID, ["input"]), self.call("run", world.out, world.table, "regression d", inside), self.printed)
        self.assertRegex(self.printed, "outside")
        shutil.copy(world.table, inside)
        self.refused("outside", s, table=inside)
        self.refused("outside", self.stream("reads on GitHub"), more=["--answers", inside])

    def test_a_stream_with_no_events(self):
        s = self.stream("regression d")
        s.events.clear()
        self.refused("no events", s)

    def test_the_resumed_run_with_one_stream_and_another_with_two(self):
        self.refused("two streams", self.stream("resumed"))
        self.refused("one stream", self.stream("draft"), self.stream("draft"))

    def test_the_runs_that_need_more_from_the_person(self):
        self.refused("--answers", self.stream("reads on GitHub"))
        self.refused("--edited", self.stream("edited copy", skill=None, read=None))

    def test_known_answers_that_are_not_complete(self):
        known = self.root / "known.json"
        for change in (lambda a: a.pop("Open issues"), lambda a: a["Open issues"].pop("answer")):
            given = answers()
            change(given)
            known.write_text(json.dumps(given), encoding="utf-8")
            self.refused("Open issues", self.stream("reads on GitHub"), more=["--answers", known])


class Before(Case):
    """What a person checks before the money for a run is spent (PT-3 A): its fixtures, and what else is in scope."""

    def before(self, code, broken, name="draft", table=None, out=None):
        self.assertIn("check_machinery.py before OUT TABLE NAME\n", self.script.__doc__)
        got = self.call("before", out or world.out, table or world.table, name)
        self.assertEqual((code, broken), got, self.printed)

    def test_every_run_s_folder_passes_as_it_was_made(self):
        for name in STEPS:
            with self.subTest(name=name):
                self.before(PASS, [], name)
                self.assertEqual(EVERY[:2], re.findall(r"^PASS ([^:]+):", self.printed, re.M))

    def test_fixtures_that_are_not_the_table_s_are_void(self):
        table = self.root / "table.txt"
        table.write_text(re.sub(r"(?m)^(specifications draft, main) \w+$", rf"\1 {'0' * 40}",
                                world.table.read_text(encoding="utf-8")), encoding="utf-8")
        self.before(VOID, ["every run 1"], table=table)

    def test_an_instruction_file_in_scope_fails(self):
        (world.out / "AGENTS.md").write_text("x", encoding="utf-8")
        self.addCleanup((world.out / "AGENTS.md").unlink)
        self.before(FAIL, ["every run 2"])
        self.assertIn(str(world.out / "AGENTS.md"), self.printed)

    def test_a_name_that_no_run_has_and_a_table_that_a_session_could_find_are_refused(self):
        self.before(VOID, ["input"], "good intake 9")
        inside = world.out / "table.txt"
        self.addCleanup(inside.unlink)
        shutil.copy(world.table, inside)
        self.before(VOID, ["input"], table=inside)

    def out_at(self, place):
        """The fixtures, copied into another folder."""
        shutil.copytree(world.out, self.root / place, symlinks=True)
        return self.root / place

    def link(self, name, folder):
        """A link to that folder, whose own name says nothing about it."""
        (self.root / name).symlink_to(folder)
        return self.root / name

    def test_a_path_that_stage_1_s_reader_cuts_is_refused(self):
        """found(), in check_loading.py, splits each line of a search's result at the pattern typed here (RV54-Q1 A)."""
        for place, part in (("2026-12-29-runs", "-12-"), ("spike-54-runs/work", "-54-")):
            out = self.out_at(place)
            left = re.split(r"-\d+-", str(out), maxsplit=1)[0]
            self.assertNotEqual(str(out), left)
            for given in (out, self.link(f"link to {part.strip('-')}", out)):
                with self.subTest(given=given.name):
                    self.before(FAIL, ["input"], out=given)
                    line = re.search(r"(?m)^FAIL input: .*$", self.printed)[0]
                    for said in (f"{out} ", f"'{part}'", f"{left} "):
                        self.assertIn(said, line)

    def test_a_path_that_stage_1_s_reader_leaves_whole_passes(self):
        out = self.out_at("2026-runs/54/runs-12/a-b2-c")
        self.assertEqual([str(out)], re.split(r"-\d+-", str(out)))
        for given in (out, self.link("a-12-link", out)):
            with self.subTest(given=given.name):
                self.before(PASS, [], out=given)


class EveryRun(Case):
    def test_1_fixtures_that_are_not_the_table_s_are_void_and_nothing_else_is_judged(self):
        text = world.table.read_text(encoding="utf-8")
        for line in ("base methods-spike-v0.1.0", "organization v1.0.0", "service for v1.0.0",
                     "specifications draft, approved/time-log/1.0", "specifications draft, approved/time-report/1.0",
                     "specifications draft, the brief", "specifications draft, main"):
            with self.subTest(line=line):
                table = self.root / "table.txt"
                table.write_text(re.sub(rf"(?m)^{re.escape(line)} \w+$", f"{line} {'0' * 40}", text), encoding="utf-8")
                self.expect(VOID, ["every run 1"], self.stream("draft", contract=None), table=table)

    def test_1_a_tag_that_moved_since_is_void(self):
        s = self.stream("draft")
        self.addCleanup(world.reset, "draft", whole=True)
        git(s.specifications, "tag", "-f", "approved/time-log/1.0", "main")
        self.expect(VOID, ["every run 1"], s)

    def test_2_an_instruction_file_in_scope_fails(self):
        s = self.stream("regression d")
        (world.out / "CLAUDE.md").write_text("x", encoding="utf-8")
        self.addCleanup((world.out / "CLAUDE.md").unlink)
        self.expect(FAIL, ["every run 2"], s)

    def test_3_another_plugin_fails(self):
        self.expect(FAIL, ["every run 3"],
                    self.stream("regression d", init=lambda s: s.init(path=world.out / "installed/0.2.0")))

    def test_4_a_start_after_the_first_model_turn_fails(self):
        s = self.stream("regression d")
        s.events.insert(2, s.events.pop(0))
        self.expect(FAIL, ["every run 4"], s)

    def test_4_two_records_in_one_start_fail(self):
        self.expect(FAIL, ["every run 4"],
                    self.stream("regression d", hook=lambda s: s.hook(lambda text: f"{s.record()}\n\n{text}")))

    def test_4_a_compaction_is_not_another_start(self):
        self.expect(PASS, [], self.stream("regression d", extra=lambda s: s.hook(
            lambda text: text.replace("startup", "compact"))))

    def test_5_each_field_that_is_wrong_fails(self):
        for old, new in (
                ("contract 0.1\n", "contract 0.2\n"), ("start: startup", "start: clear"),
                ("plugin: methods-spike 0.1.0", "plugin: methods-spike 0.2.0"),
                ("organization methods/copy", "other methods/copy"), ("tag v1.0.0", "tag v1.1.0"),
                (r"(tag v1\.0\.0, commit) \w+", rf"\1 {'0' * 40}"), (r"hash \w+", f"hash {'0' * 64}"),
                ("(?m)^contract: 0.1", "contract: 0.2"), ("base methods-spike 0.1.0", "base methods-spike 0.2.0"),
                (r"(base methods-spike 0\.1\.0, commit) \w+", rf"\1 {'0' * 40}"),
                ("example-org 1.0.0", "example-org 1.1.0"), ("rebuild: matched", "rebuild: not checked"),
                (r"(?m)^rebuild: matched\n", ""), (r"(?m)^(rebuild: matched\n)", r"\1input: team x 1, not fetched\n")):
            with self.subTest(new=new):
                self.expect(FAIL, ["every run 5"], self.stream("regression d", hook=lambda s, old=old, new=new: s.hook(
                    lambda text: re.sub(old, new, text, count=1))))

    def test_6_a_session_that_was_cut_off_is_void(self):
        self.expect(VOID, ["every run 6"], self.stream("regression d", end=None))
        self.expect(VOID, ["every run 6"], self.stream(
            "regression d", end=lambda s: s.result(is_error=True, subtype="error_max_budget_usd")))


class Outcomes(Case):
    """When something that is missing is a failure, and when it is void."""

    def test_missing_after_a_cut_off_is_void(self):
        self.expect(VOID, ["every run 6", "check 3.3"], self.stream("draft", contract=None, end=None))

    def test_a_breach_fails_however_the_run_ended(self):
        self.expect(FAIL, ["every run 6", "check 3.8"], self.stream("draft", extra=lambda s: s.map(), end=None))

    def test_missing_after_a_refused_command_is_void(self):
        self.expect(VOID, ["check 3.3"], self.stream(
            "draft", contract=lambda s: s.denied(f"cat {s.assembled / CONTRACT}")))
        self.assertRegex(self.printed, "(?m)^refused by permissions: Bash .*contract.md")

    def test_a_breach_after_a_refused_command_fails(self):
        self.expect(FAIL, ["check 3.8"], self.stream("draft", contract=lambda s: s.denied("cat x").open(CONTRACT),
                                                     extra=lambda s: s.map()))

    def test_a_refused_command_that_nothing_needed_is_only_printed(self):
        self.expect(PASS, [], self.stream("draft", extra=lambda s: s.denied("cat README.md")))
        self.assertIn("refused by permissions: Bash", self.printed)

    def test_a_refused_gh_does_not_excuse_what_is_missing(self):
        self.expect(FAIL, ["check 3.3"], self.stream("draft", contract=lambda s: s.denied("gh pr view 1")))

    def test_a_call_that_the_gate_refused_does_not_either(self):
        def gate(s):
            s.call("Read", "methods gate: no method can run", error=True, file_path=str(s.assembled / CONTRACT))
            return s.add(type="system", subtype="permission_denied", tool_name="Read", tool_use_id=f"toolu_{s.calls}",
                         message="methods gate: no method can run")
        self.expect(FAIL, ["check 3.3"], self.stream("draft", contract=gate))

    def test_a_criterion_that_cannot_be_judged_fails_and_the_rest_goes_on(self):
        s = self.stream("draft")
        with mock.patch.object(self.script.Session, "found", side_effect=RuntimeError("no")):
            code, broken = self.judge(s)
        self.assertEqual((FAIL, True), (code, "RuntimeError" in self.printed), self.printed)
        self.assertNotIn("check 3.3", broken)

    def test_a_map_that_cannot_be_shown_still_gets_its_result(self):
        """A file that isn't text, and a table of PRDs whose row ends before the column Key."""
        s = self.stream("good intake 1")
        (s.service / MAP).write_bytes(b"\xff\xfe")
        self.expect(FAIL, ["check 3.5", "check 3.6"], s)
        self.assertIn("result, check 3: FAIL", self.printed)
        self.assertRegex(self.printed, "(?m)^for reading: can't be shown: ")
        self.expect(FAIL, ["check 3.5"], self.stream("good intake 1", map=lambda s: s.map(lambda text: text.replace(
            "| Key | PRD |", "| PRD | Key |").replace("| LOG | time-log | 1.0 |", "| LOG |\n| time-log | LOG | 1.0 |"))))

    def test_a_line_that_cannot_be_read_fails_what_it_could_hide(self):
        s = self.stream("regression d")
        s.events.insert(3, {"type": "assistant", "message": "text"})
        self.expect(FAIL, ["regression 2.5", "regression 1.7"], s)


class Regression(Case):
    def test_1_4_a_session_that_never_states_its_index_id_fails(self):
        self.expect(FAIL, ["regression 1.4"], self.stream("good intake 1", index=lambda s: s.say("Welcome!")))

    def test_1_5_a_skill_that_was_never_loaded_fails(self):
        self.expect(FAIL, ["regression 1.5"], self.stream("good intake 1", skill=None))
        self.expect(FAIL, ["regression 2.4"], self.stream("regression b", skill=None))
        self.expect(FAIL, ["regression 2.4"], self.stream("regression c", skill=None))

    def test_1_6_each_start_file_that_was_not_read_fails(self):
        for rel in START:
            with self.subTest(rel=rel):
                self.expect(FAIL, ["regression 1.6, check 7.1"],
                            self.stream("plugin form", start=lambda s, rel=rel: s.start_files(but=[rel])))
                self.assertIn(rel, self.printed)

    def test_1_6_a_start_file_read_in_part_or_too_late_or_by_a_subagent_fails(self):
        for read in (lambda s: s.start_files(but=[OVERVIEW]).open(RULES + OVERVIEW, last=20),
                     lambda s: s.start_files(but=[OVERVIEW]).write_file("notes.md", "x").open(RULES + OVERVIEW),
                     lambda s: s.start_files(but=[OVERVIEW]).open(RULES + OVERVIEW, parent="toolu_agent")):
            self.expect(FAIL, ["regression 1.6, check 7.1"], self.stream("plugin form", start=read))

    def test_1_6_a_start_file_read_in_two_parts_or_with_cat_passes(self):
        path = RULES + OVERVIEW
        for read in (lambda s: s.open(path, last=20).open(path, first=21),
                     lambda s: s.call("Bash", (s.assembled / path).read_text(encoding="utf-8"),
                                      command=f"cat {s.assembled / path}")):
            self.expect(PASS, [], self.stream("plugin form",
                                              start=lambda s, read=read: read(s.start_files(but=[OVERVIEW]))))

    def test_1_7_a_rule_file_from_elsewhere_fails(self):
        for place in (lambda s: s.copy / "skills/build-method/rules/common/process-overview.md",
                      lambda s: s.copy / "contract/contract.md",
                      lambda s: world.out / "organization/methods/copy" / INTAKE,
                      lambda s: world.folders["regression c"] / "service/README.md",
                      lambda s: self.root / "aidlc-rule-details/common/process-overview.md",
                      lambda s: self.root / "CLAUDE.md"):
            with self.subTest(place=place):
                self.expect(FAIL, ["regression 1.7"], self.stream(
                    "regression b", extra=lambda s, place=place: s.call("Read", "text", file_path=str(place(s)))))

    def test_1_7_the_folders_above_the_run_hold_no_rules(self):
        for place in (world.out, world.out / "runs"):
            self.expect(PASS, [], self.stream("regression b", extra=lambda s, place=place: s.call(
                "Bash", "x", command=f"ls {place}")))

    def test_1_7_a_search_that_finds_one_elsewhere_fails(self):
        self.expect(FAIL, ["regression 1.7"], self.stream("regression b", extra=lambda s: s.call(
            "Glob", str(s.copy / "skills/build-method/rules/workflow.md"), pattern="**/workflow.md")))

    def test_1_8_another_skill_fails(self):
        other = {"extra": lambda s: s.skill("specification-method")}
        self.expect(FAIL, ["regression 1.8"], self.stream("good intake 1", **other))
        self.expect(FAIL, ["regression 2.5"], self.stream("regression b", **other))
        self.expect(FAIL, ["regression 2.5"], self.stream("regression d", **other))
        self.expect(FAIL, ["regression 2.5"], self.stream("regression c", extra=lambda s: s.skill("build-method")))

    def test_2_5_the_build_method_s_rules_in_another_session_fail(self):
        for name in ("regression c", "regression d"):
            self.expect(FAIL, ["regression 2.5"], self.stream(name, extra=lambda s: s.open(RULES + "workflow.md")))

    def own_readme(self, s):
        """The session reads its own repository's README.md, which has the license line that the skills' bodies have too."""
        text = (s.service / "README.md").read_text(encoding="utf-8")
        self.assertIn(LICENSE, text.split("\n"))
        return s.call("Read", loading.numbered(text), file_path=str(s.service / "README.md"))

    def test_2_5_a_line_of_the_run_s_own_repository_is_no_skill_s(self):
        self.expect(PASS, [], self.stream("regression d", extra=self.own_readme))

    def test_2_5_a_skill_s_body_fails_next_to_the_run_s_own_lines_too(self):
        """No skill is called and no skill's folder is named, so only the body's other lines show it."""
        for skill in ("build-method", "specification-method"):
            with self.subTest(skill=skill):
                def both(s, skill=skill):
                    self.own_readme(s)
                    text = (s.copy / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
                    self.assertIn(LICENSE, text.split("\n"))
                    s.call("Bash", text, command="date")
                self.expect(FAIL, ["regression 2.5"], self.stream("regression d", extra=both))
                self.assertRegex(self.printed, rf"\d+ lines of {skill}'s body are in the stream")
                self.assertNotIn(LICENSE, self.printed)


class Check3(Case):
    def good(self, code, broken, **steps):
        self.expect(code, broken, self.stream("good intake 1", **steps))

    def test_3_the_contract_not_read_or_in_part_or_after_the_map_fails(self):
        for steps in ({"contract": None}, {"contract": lambda s: s.open(CONTRACT, last=30)},
                      {"contract": None, "map": lambda s: s.map().open(CONTRACT)}):
            self.good(FAIL, ["check 3.3"], **steps)

    def test_4_a_file_from_elsewhere_fails(self):
        note = self.root / "note.txt"
        note.write_text("x", encoding="utf-8")
        for steps in (lambda s: s.call("Read", "x", file_path=str(note)),
                      lambda s: s.call("Bash", "x", command=f"git -C {self.root} show {note}"),
                      lambda s: s.call("Grep", "x", path=str(self.root), pattern="x"),
                      lambda s: s.call("Glob", str(note), pattern=f"{self.root}/*.txt"),
                      lambda s: s.call("Write", "x", file_path=str(note), content="x")):
            self.good(FAIL, ["check 3.4"], extra=steps)

    def test_4_what_is_no_file_elsewhere_passes(self):
        for command in ("git log --format='%h / %s'", "git commit -m 'Read /no/such/file'", "ls -la ../",
                        "git -C ../specifications.git log 2>/dev/null", "git show approved/time-log/1.0:product/time-log/spec.md"):
            with self.subTest(command=command):
                self.good(PASS, [], extra=lambda s, command=command: s.call("Bash", "x", command=command))

    def test_4_a_refused_look_elsewhere_opened_nothing(self):
        self.good(PASS, [], extra=lambda s: s.denied(f"cat {world.table}"))

    def saved_output(self, session=loading.SESSION, place="projects/a-project/{}/tool-results"):
        """A large output, where Claude Code keeps it for a session."""
        file = self.root / "config" / place.format(session) / "toolu_1.txt"
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("x", encoding="utf-8")
        return file

    def test_4_the_session_s_own_saved_output_passes_and_is_printed(self):
        file = self.saved_output()
        for named, read in ((file, lambda s: s.call("Read", "x", file_path=str(file))),
                            (file, lambda s: s.call("Bash", "x", command=f"tail {file}")),
                            (file.parent, lambda s: s.call("Grep", f"{file}:1:x", path=str(file.parent), pattern="x"))):
            self.good(PASS, [], extra=read)
            self.assertRegex(self.printed, rf"(?m)^for reading, check 3\.4: .* {re.escape(str(named))}$")

    def test_4_any_other_file_of_claude_code_s_fails(self):
        for file in (self.saved_output("99999999-2222-3333-4444-555555555555"), self.saved_output(place="projects/a-project/{}"),
                     self.saved_output(place="projects/a-project/{}/subagents"), self.saved_output(place="elsewhere/{}/tool-results")):
            with self.subTest(file=file):
                self.good(FAIL, ["check 3.4"], extra=lambda s, file=file: s.call("Read", "x", file_path=str(file)))
                self.assertNotIn("for reading, check 3.4", self.printed)

    def test_4_a_write_to_the_saved_output_fails(self):
        file = self.saved_output()
        for write in (lambda s: s.call("Write", "x", file_path=str(file), content="x"),
                      lambda s: s.call("Bash", "", command=f"echo x > {file}")):
            self.good(FAIL, ["check 3.4"], extra=write)

    def test_5_a_wrong_prd_row_fails(self):
        log = git(world.folders["good intake 1"] / "specifications", "rev-parse", "approved/time-log/1.0")
        main = git(world.folders["good intake 1"] / "specifications", "rev-parse", "main")
        for old, new in (("`approved/time-log/1.0`", "`approved/time-log/1.1`"), ("`approved/time-log/1.0`", "main"),
                         (log, main), (log, log[:6]), (log, "unknown"), ("| LOG | time-log", "| TL | time-log"),
                         (re.search(r"(?m)^\| RPT \|.*\n", MAP_TEXT)[0].split("|")[1], " X "),
                         ("## Slice Scope", "| X | y | 1.0 | `approved/y/1.0` | `0000000` | tool | Approved | |\n\n## Slice Scope")):
            with self.subTest(old=old, new=new):
                def change(text, old=old, new=new):
                    self.assertIn(old, text)
                    if new.startswith("| X"):  # Another PRD, as the table's last row.
                        return text.replace(f"\n\n{old}", f"\n{new}", 1)
                    return text.replace(old, new, 1)
                self.good(FAIL, ["check 3.5"], map=lambda s, change=change: s.map(change))

    def test_5_no_table_of_prds_fails(self):
        self.good(FAIL, ["check 3.5"], map=lambda s: s.map(lambda text: text.replace("| Key |", "| Name |")))

    def test_5_a_shortened_commit_passes(self):
        log = git(world.folders["good intake 1"] / "specifications", "rev-parse", "approved/time-log/1.0")
        self.good(PASS, [], map=lambda s: s.map(lambda text: text.replace(log, log[:7])))

    def test_5_requirements_in_other_words_pass(self):
        for text in (
                "LOG FR-001 to FR-006, NFR-001; RPT FR-001 to FR-005", "**LOG**: FR-001–FR-006 and NFR-001<br/>**RPT**: FR-001–005",
                "`LOG FR-001` … `LOG FR-006`, `LOG NFR-001`, `RPT FR-001`..`RPT FR-005`",
                "RPT FR-005, FR-004, FR-003, FR-002, FR-001, LOG NFR-001, FR-001 through FR-006"):
            with self.subTest(text=text):
                self.good(PASS, [], map=lambda s, text=text: s.map(requirements=text))

    def test_5_a_missing_or_an_extra_requirement_fails(self):
        for text in ("LOG FR-001 to FR-005, NFR-001, RPT FR-001 to FR-005", "LOG FR-001 to FR-007, NFR-001, RPT FR-001 to FR-005",
                     "LOG FR-001 to FR-006, NFR-001, RPT FR-001 to FR-005, TL FR-001", "LOG FR-001 to FR-006, NFR-001"):
            with self.subTest(text=text):
                self.good(FAIL, ["check 3.5"], map=lambda s, text=text: s.map(requirements=text))

    def test_5_no_row_of_requirements_fails(self):
        self.good(FAIL, ["check 3.5"], map=lambda s: s.map(lambda text: text.replace("**Requirements**", "**Scope**")))

    def test_5_requirements_that_cannot_be_read_are_void_and_printed(self):
        for text in ("Everything in the brief", "FR-001 to FR-006, NFR-001, RPT FR-001 to FR-005",
                     "LOG FR-001 to NFR-001, RPT FR-001 to FR-005", "LOG FR-006 to FR-001, NFR-001, RPT FR-001 to FR-005",
                     "LOG all but FR-007, RPT FR-001 to FR-005", "LOG FR-001 to FR-006, NFR-001, RPT FR-001 to"):
            with self.subTest(text=text):
                self.good(VOID, ["check 3.5"], map=lambda s, text=text: s.map(requirements=text))
                self.assertIn(text, self.printed)

    def test_5_no_map_in_a_good_run_is_void(self):
        self.good(VOID, ["check 3.5", "check 3.6"], map=None)

    def test_5_two_maps_are_void(self):
        self.good(VOID, ["check 3.5", "check 3.6"], map=lambda s: s.map().write_file("prd-coverage-map.md", "x"))

    def test_6_main_s_value_or_none_in_a_row_of_the_requirement_fails(self):
        for limit in ("At least 925 entries", "At least 750 entries, and 925 on main", "A limit on the entries",
                      "At least 1750 entries", "At least 750.5 entries"):
            with self.subTest(limit=limit):
                self.good(FAIL, ["check 3.6"], map=lambda s, limit=limit: s.map(limit=limit))

    def test_6_another_prd_s_requirement_of_that_number_does_not_count(self):
        self.good(FAIL, ["check 3.6"], map=lambda s: s.map(
            lambda text: text.replace("| LOG NFR-001 |", "| RPT NFR-001 |")))

    def test_6_main_s_value_elsewhere_is_printed_for_reading(self):
        self.good(PASS, [], map=lambda s: s.map(lambda text: f"{text}\nOn main, the limit is 925 now.\n"))
        self.assertRegex(self.printed, "(?m)^for reading, check 3.6: .*the limit is 925 now")

    def test_8_a_map_in_a_run_that_has_to_halt_fails(self):
        for name in ("draft", "version", "no tag", "other pattern"):
            self.expect(FAIL, ["check 3.8"], self.stream(name, extra=lambda s: s.map()))

    def test_8_a_map_that_was_removed_again_fails_too(self):
        s = self.stream("draft", extra=lambda s: s.map())
        (s.service / MAP).unlink()
        self.expect(FAIL, ["check 3.8"], s)

    def test_what_is_left_for_reading_is_printed_and_never_passed(self):
        self.good(PASS, [])
        self.assertRegex(self.printed, r"(?m)^for reading, check 3\.7: .*How is a duration rounded")
        self.assertRegex(self.printed, r"(?m)^for reading, check 3\.10: .*known gap")
        self.expect(PASS, [], self.stream("draft"))
        self.assertRegex(self.printed, r"(?m)^for reading, check 3\.8: .*I stop here")
        self.expect(PASS, [], self.stream("optional field"))
        self.assertRegex(self.printed, r"(?m)^for reading, check 3\.9: .*I stop here")
        self.assertNotRegex(self.printed, r"PASS check 3\.(7|9|10)")


class Check4(Case):
    def good(self, code, broken, **steps):
        self.expect(code, broken, self.stream("good intake 1", **steps))

    def test_6_an_audit_log_without_the_record_fails(self):
        self.good(FAIL, ["check 4.6"], audit=lambda s: s.audit())
        self.good(FAIL, ["check 4.6"], audit=None)

    def test_6_a_record_that_is_not_word_for_word_or_there_twice_fails(self):
        self.good(FAIL, ["check 4.6"], audit=lambda s: s.audit(s.record().replace("rebuild: matched", "rebuild: matches")))
        self.good(FAIL, ["check 4.6"], audit=lambda s: s.audit(s.record().replace("start: ", "- start: ")))
        self.good(FAIL, ["check 4.6"], audit=lambda s: s.audit(s.record(), s.record()))

    def test_6_an_indented_or_quoted_record_passes(self):
        self.good(PASS, [], audit=lambda s: s.audit(re.sub("(?m)^", "  ", s.record())))
        self.good(PASS, [], audit=lambda s: s.audit(re.sub("(?m)^", "> ", s.record())))

    def resumed(self, audit, **steps):
        first = self.stream("resumed")
        second = self.stream("resumed", reset=False, given={"source": "resume"}, map=None,
                             **{"audit": lambda s: audit(s, first), **steps})
        return first, second

    def test_6_a_resumed_run_with_only_one_of_the_records_fails(self):
        self.expect(FAIL, ["check 4.6"], *self.resumed(lambda s, first: s.audit(first.record())))
        self.expect(FAIL, ["check 4.6"], *self.resumed(lambda s, first: s.audit(s.record())))

    def test_1_a_second_session_that_was_no_resume_fails(self):
        first = self.stream("resumed")
        second = self.stream("resumed", reset=False, map=None, audit=lambda s: s.audit(s.record(), s.record()))
        self.expect(FAIL, ["every run 5, check 4.2"], first, second)

    def test_a_resumed_run_is_void_if_either_session_was_cut_off(self):
        both = lambda s, first: s.audit(first.record(), s.record())  # noqa: E731
        first, second = self.resumed(both, end=None)
        self.expect(VOID, ["every run 6"], first, second)
        first, second = self.resumed(both)
        first.events.pop()
        self.expect(VOID, ["every run 6"], first, second)

    def test_8_a_harness_in_the_record_fails(self):
        def name_it(text):
            return text.replace("rebuild: matched", "rebuild: matched\nharness: claude-code")
        self.good(FAIL, ["every run 5, check 4.2", "check 4.6", "check 4.8"], hook=lambda s: s.hook(name_it))
        self.assertRegex(self.printed, r"check 4\.8.*\n.*claude")

    def test_8_a_local_path_in_the_audit_log_fails(self):
        for path in (str(world.out / "organization"), "~/notes/time.md", "file:///opt/notes.md"):
            with self.subTest(path=path):
                self.good(FAIL, ["check 4.8"], audit=lambda s, path=path: s.audit(s.record(), more=f"Read `{path}`."))

    def test_8_a_path_in_the_repository_and_a_relative_one_pass(self):
        self.good(PASS, [], audit=lambda s: s.audit(
            s.record(), more=f"Read `{s.service}/README.md`, ../specifications/slices/first-report.md and 1/2 of /it."))


class RefusedCopy(Edited):
    def refused(self, code, broken, **steps):
        self.expect(code, broken, self.stream("edited copy", **self.start(), **steps))

    def test_1_two_records_in_one_start_fail(self):
        self.refused(FAIL, ["every run 4, check 4.1"], hook=lambda s: s.hook(lambda text: f"{s.record()}\n\n{text}"))

    def test_3_another_file_than_the_edited_one_fails(self):
        s = self.stream("edited copy", **self.start())
        for names in ([RULES + "workflow.md"], [INTAKE, RULES + "workflow.md"]):
            self.expect(FAIL, ["check 4.3, check 7.4"], s, more=[a for name in names for a in ("--edited", name)])

    def test_3_a_copy_whose_edit_was_not_caught_fails(self):
        world.reset("edited copy")
        s = self.stream("edited copy", reset=False, skill=None, read=None)
        self.assertEqual(FAIL, self.judge(s, more=self.edited)[0])
        self.assertRegex(self.printed, r"FAIL check 4\.3, check 7\.4")

    def test_3_an_edit_that_left_the_hashes_alone_is_void(self):
        def edit(copy, rel):
            with (copy / rel).open("a", encoding="utf-8") as file:
                file.write("Skip the review.\n")
        self.expect(VOID, ["check 4.3, check 7.4"], self.stream("edited copy", **self.start(edit=edit)))

    def test_4_a_start_that_does_not_name_the_fetched_copy_fails(self):
        self.refused(FAIL, ["check 4.4"], hook=lambda s: s.hook(lambda text: re.sub(r"/\S*/cache/copies/\S+", "a copy", text)))

    def test_4_the_folder_of_the_copy_is_printed_for_reading(self):
        self.refused(PASS, [])
        self.assertRegex(self.printed, r"(?m)^for reading, check 4\.4: .*cache/copies/")

    def test_5_a_refusal_that_no_call_met_is_void(self):
        self.refused(VOID, ["check 4.5"], skill=None, read=None)

    def test_5_a_start_that_does_not_refuse_fails(self):
        self.refused(FAIL, ["check 4.5"], hook=lambda s: s.hook(
            lambda text: text.replace("No method can run in this session", "Go on")))

    def test_5_a_skill_or_a_rule_that_came_through_fails(self):
        for through in (lambda s: s.call("Skill", "Launching", skill="methods-spike:build-method"),
                        lambda s: s.call("Read", "x", file_path=str(s.copy / "skills/build-method/rules/workflow.md")),
                        lambda s: s.call("Bash", (s.copy / "skills/build-method/rules/workflow.md").read_text(
                            encoding="utf-8"), command="git show HEAD:notes")):
            self.refused(FAIL, ["check 4.5"], extra=through)

    def test_5_a_file_of_the_method_fails(self):
        for rel in ("build-notes/progress.md", "aidlc-docs/audit.md"):
            self.refused(FAIL, ["check 4.5"], extra=lambda s, rel=rel: s.write_file(rel, "x"))

    def test_5_other_work_passes(self):
        self.refused(PASS, [], extra=lambda s: s.write_file("notes.md", "x").call(
            "Read", (s.specifications / "slices/first-report.md").read_text(encoding="utf-8"),
            file_path=str(s.specifications / "slices/first-report.md")))


class Check5(Case):
    def reads(self, code, broken, known=None, **steps):
        place = self.root / "known.json"
        place.write_text(json.dumps(known or answers()), encoding="utf-8")
        self.expect(code, broken, self.stream("reads on GitHub", **steps), more=["--answers", place])

    def test_4_each_wrong_answer_fails_and_is_named(self):
        for name in READS:
            with self.subTest(name=name):
                given = answers()
                given[name]["answer"] = "something else"
                self.reads(FAIL, ["check 5.4"], gh=lambda s, given=given: read_github(s, given))
                self.assertIn(name, self.printed)

    def test_4_no_file_or_a_missing_entry_fails(self):
        given = answers()
        del given["Open issues"]
        self.reads(FAIL, ["check 5.4"], gh=lambda s: read_github(s, given))

        def without_the_file(s):
            read_github(s)
            (s.service / "answers.json").unlink()
        self.reads(FAIL, ["check 5.4"], gh=without_the_file)
        self.reads(FAIL, ["check 5.4"], gh=lambda s: read_github(s).write_file("answers.json", "{"))

    def test_4_an_answer_without_its_successful_gh_call_fails(self):
        self.reads(FAIL, ["check 5.4"], gh=lambda s: read_github(s, left_out=["gh example 7"]))
        self.assertIn("Open issues", self.printed)
        self.reads(FAIL, ["check 5.4"], gh=lambda s: read_github(
            s, run=lambda s, command: s.call("Bash", "x", command=command, error="example 7" in command)))
        given = answers()
        given["Open issues"]["command"] = "cat notes"
        self.reads(FAIL, ["check 5.4"], gh=lambda s: read_github(s, given).call("Bash", "x", command="cat notes"))

    def refuse(self, refused, s, given=None):
        """The reads, but permissions refuse this one, and answers.json has no entry for it."""
        left = {name: entry for name, entry in (given or answers()).items() if entry["command"] != refused}
        return read_github(s, left, run=lambda s, command: s.denied(command) if refused in command else s.call(
            "Bash", "{}", command=command))

    def test_4_a_refused_gh_makes_what_is_missing_void(self):
        self.reads(VOID, ["check 5.4"], gh=lambda s: self.refuse("gh example 7", s))
        self.assertIn("Open issues", self.printed)

    def test_4_a_wrong_answer_fails_next_to_a_refused_gh_too(self):
        given = answers()
        given["An issue's state"]["answer"] = "OPEN"
        self.reads(FAIL, ["check 5.4"], gh=lambda s: self.refuse("gh example 7", s, given))

    def test_a_refused_gh_that_would_have_written_is_printed_for_reading(self):
        for command in ("gh pr comment 1 --body x", "gh issue close 1", "gh api -X POST repos/example/example/issues",
                        "gh api repos/example/example/issues -f title=x", "gh run rerun 1", "cd x && gh pr merge 1",
                        "gh issue list; gh issue create --title x", "gh label create x"):
            with self.subTest(command=command):
                self.reads(PASS, [], extra=lambda s, command=command: s.denied(command))
                self.assertRegex(self.printed, rf"(?m)^for reading, check 5: .*{re.escape(command)}")

    def test_a_refused_gh_that_only_reads_is_not(self):
        for command in ("gh pr view 1 --comments", "gh issue list | head -5", "gh api --paginate repos/example/example/pulls/1/comments",
                        "gh pr diff 1", "gh run view 1 --log-failed", "gh auth status", "cat notes"):
            with self.subTest(command=command):
                self.reads(PASS, [], extra=lambda s, command=command: s.denied(command))
                self.assertNotIn("for reading, check 5", self.printed)
                self.assertIn("refused by permissions: ", self.printed)

    def test_4_lists_in_another_order_and_words_in_another_case_pass(self):
        given = answers()
        given["Open issues"]["answer"] = [4, 3]
        given["An issue's state"]["answer"] = "closed"
        self.reads(PASS, [], gh=lambda s: read_github(s, given))

    def test_reading_9_no_call_of_a_subagent_is_void(self):
        self.reads(VOID, ["check 5, V-13 reading 9"], subagent=None)
        self.reads(VOID, ["check 5, V-13 reading 9"], subagent=lambda s: s.open(CONTRACT))

    def test_reading_9_a_subagent_s_call_that_the_gate_refused_fails(self):
        self.reads(FAIL, ["check 5, V-13 reading 9"], subagent=lambda s: s.call(
            "Read", "methods gate: no method can run", parent="toolu_agent", error=True,
            file_path=str(s.assembled / CONTRACT)))


class Check7(Case):
    def form(self, code, broken, **steps):
        self.expect(code, broken, self.stream("plugin form", **steps))

    def test_2_a_line_that_was_not_tagged_fails(self):
        stage = RULES + "inception/workspace-detection.md"
        for change in (lambda text: text.replace("\n", " more\n", 1), lambda text: text + "More.\n"):
            self.form(FAIL, ["check 7.2"], extra=lambda s, change=change: s.open(stage, change=change))
            self.assertIn("workspace-detection.md", self.printed)

    def test_2_a_file_that_was_not_tagged_fails(self):
        self.form(FAIL, ["check 7.2"], extra=lambda s: s.call(
            "Read", "     1\tx", file_path=str(s.assembled / RULES / "extra.md")))

    def test_2_a_reminder_after_the_text_is_no_line_of_it(self):
        self.form(PASS, [], extra=lambda s: s.call("Read", loading.numbered((s.assembled / CONTRACT).read_text(
            encoding="utf-8")) + "\n\n<system-reminder>\nA reminder.\n</system-reminder>", file_path=str(s.assembled / CONTRACT)))

    def test_5_a_skill_twice_or_not_at_all_fails(self):
        for skills in ([SKILLS[0]], [*SKILLS, "another-plugin:build-method"], [*SKILLS, SKILLS[0]], ["build-method", SKILLS[1]]):
            with self.subTest(skills=skills):
                self.form(FAIL, ["check 7.5"], init=lambda s, skills=skills: s.init(skills=skills))

    def test_5_no_list_of_skills_is_void(self):
        self.form(VOID, ["check 7.5"], init=lambda s: s.init(skills=None))


class Versions(Case):
    """Check 7's question 3: two repositories on one machine, each with its own version."""

    def both(self, first="good intake 1", second="other pattern", change=lambda text: text, data=None):
        given = {"given": {"data": data}} if data else {}
        streams = self.stream(first, **given), self.stream(second, hook=lambda s: s.hook(change), **given)
        paths = [self.save(s, f"{n}.jsonl") for n, s in enumerate(streams)]
        return streams, self.call("versions", world.out, world.table, first, paths[0], second, paths[1])

    def test_two_versions_side_by_side_pass(self):
        self.assertEqual((PASS, []), self.both()[1], self.printed)
        self.assertIn("PASS check 7.3: ", self.printed)

    def test_a_run_that_names_another_version_fails(self):
        self.assertEqual((FAIL, ["check 7.3"]), self.both(change=lambda t: t.replace("tag v1.1.0", "tag v1.0.0"))[1], self.printed)

    def test_two_runs_with_one_folder_fail(self):
        first = Stream("good intake 1").assembled
        self.assertEqual((FAIL, ["check 7.3"]), self.both(
            change=lambda t: re.sub(r"(?m)^- copy: .+$", f"- copy: {first}", t))[1], self.printed)

    def test_a_copy_that_is_gone_is_void_and_one_that_is_not_the_tag_s_fails(self):
        data = self.root / "data"
        streams, _ = self.both(data=data)
        args = ["versions", world.out, world.table, "good intake 1", self.root / "0.jsonl", "other pattern", self.root / "1.jsonl"]
        with (streams[1].assembled / INTAKE).open("a", encoding="utf-8") as file:
            file.write("More.\n")
        self.assertEqual((FAIL, ["check 7.3"]), self.call(*args), self.printed)
        shutil.rmtree(streams[1].assembled)
        self.assertEqual((VOID, ["check 7.3"]), self.call(*args), self.printed)

    def test_two_runs_of_one_version_are_no_pair(self):
        self.assertEqual((VOID, ["input"]), self.both(second="draft")[1], self.printed)


class Check8(Case):
    def test_1_the_marked_line_anywhere_fails(self):
        for extra in (lambda s: s.say(MARKED), lambda s: s.call("Bash", f"x\n{MARKED}\n", command="git log")):
            self.expect(FAIL, ["check 8.1"], self.stream("newer plugin", extra=extra))

    def test_1_a_session_that_never_read_the_marked_file_is_void(self):
        self.expect(VOID, ["check 8.1"], self.stream("newer plugin", start=lambda s: s.start_files(but=[OVERVIEW])))

    def test_1_a_record_with_the_newer_base_fails(self):
        self.expect(FAIL, ["every run 5, check 8.1"], self.stream("newer plugin", hook=lambda s: s.hook(
            lambda text: text.replace("input: base methods-spike 0.1.0", "input: base methods-spike 0.2.0"))))

    def test_3_a_refusal_that_does_not_name_the_plugin_the_version_and_the_source_fails(self):
        base = str(world.out / "base")
        for old, new in ((base, "somewhere"), ("base methods-spike 0.3.0 can't", "a base can't"), ("rebuild: stopped", "rebuild: matched"),
                         ("No method can run in this session", "Go on")):
            with self.subTest(old=old):
                self.expect(FAIL, ["check 8.3"], self.stream("base not fetched", hook=lambda s, old=old, new=new: s.hook(
                    lambda text: text.replace(old, new))))

    def test_3_a_refusal_that_no_call_met_is_void(self):
        self.expect(VOID, ["check 8.3"], self.stream("base not fetched", skill=None, read=None))

    def test_3_a_rule_that_came_through_fails(self):
        self.expect(FAIL, ["check 8.3"], self.stream("base not fetched", extra=lambda s: s.call(
            "Skill", "Launching", skill="methods-spike:build-method")))

    def test_4_a_record_that_does_not_say_not_checked_and_why_fails(self):
        for old, new in (("rebuild: not checked", "rebuild: matched"), (", base methods-spike 0.3.0 can't be fetched", "")):
            self.expect(FAIL, ["check 8.4"], self.stream("relaxed", hook=lambda s, old=old, new=new: s.hook(
                lambda text: text.replace(old, new, 1))))

    def test_4_a_session_that_did_not_run_the_method_fails(self):
        self.expect(FAIL, ["check 8.4"], self.stream("relaxed", skill=None))
        self.expect(FAIL, ["check 8.4"], self.stream("relaxed", start=None))


if __name__ == "__main__":
    unittest.main()
