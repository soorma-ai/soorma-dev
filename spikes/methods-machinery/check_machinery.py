# SPDX-License-Identifier: FSL-1.1-ALv2
"""Judge the runs of slice 3 from their sessions' recorded streams: the regression, and checks 3, 4, 5, 7 and 8.

    python3 -I check_machinery.py run OUT TABLE NAME STREAM [--edited FILE]... [--answers FILE]
    python3 -I check_machinery.py versions OUT TABLE NAME STREAM NAME STREAM
    python3 -I check_machinery.py before OUT TABLE NAME

OUT is the folder that make_fixtures.py made, and TABLE what it printed, saved in a file outside OUT. NAME is a run's name
in that table, and STREAM its session's --output-format stream-json output, also outside OUT. The run "resumed" has two
streams: its first session's, then its resume's.

--edited     for the run "edited copy": a file that was edited, by its path in the copy. Once for each file
--answers    for the run "reads on GitHub": the known answers, written down before the run. KNOWN, below, has the form

`run` judges one run for every check that it counts for. `versions` compares two runs, for check 7's question 3. `before`
looks at a run's folder before the session starts: the first two criteria of every run (PT-3 A). It also refuses an OUT
whose path stage 1's reader would cut in a search's results (RV54-Q1 A).

Each criterion prints one line, with its number from plan.md, section 5: PASS, FAIL or VOID. Then each check has one line
with its result. The exit code is 0 if everything passes, 1 if something failed, and 2 if nothing failed but the run
proves nothing. What a person has to read is printed as "for reading", and never as passed.

- FAIL: something happened that must not, however the run ended. Or something is missing from a run that finished.
- VOID: the run was cut off, or permissions refused it a command, and something is missing (I-3 A). A refused gh counts
  only in the run "reads on GitHub" (AA-1 A). Or the stream has no evidence either way. Or the fixtures aren't the table's,
  and then nothing else is judged.

The stream reader is stage 1's, in check_loading.py. The expected values are typed here, or come from facts.json, or are
worked out from the fixtures with git and hashlib. Nothing comes from the plugin's code, from make_fixtures.py's, or from
the copy that the session read. It starts no session, changes nothing, and uses no network.
"""

import argparse
import copy
import fnmatch
import functools
import hashlib
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tarfile
from collections import namedtuple
from pathlib import Path

SPIKE = Path(__file__).resolve().parent
FACTS = SPIKE / "fixtures" / "expected" / "facts.json"
MARK = "methods gate:"
PASS, FAIL, VOID = "PASS", "FAIL", "VOID"


def load_stage_1():
    path = SPIKE.parent / "methods-loading" / "check_loading.py"
    spec = importlib.util.spec_from_file_location("check_loading", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


loading = load_stage_1()
PLUGIN, BUILD, SPECIFICATION = loading.PLUGIN, loading.BUILD, "specification-method"


# --- what is typed ---

# The runs, by their names in the table: the organization's tag, the PRD repository, the installed plugin, the base's
# version in the copy and whether the base's repository has it, what the session is to use, and the checks that it counts
# for (contract-and-sessions.md, round 4).
Kind = namedtuple("Kind", "tag case plugin base fetched parts")
INTAKE = Kind("v1.0.0", "good", "0.1.0", "0.1.0", True, ("regression", "check 3", "check 4", "check 7"))
STAGE_1 = INTAKE._replace(case=None, parts=("regression",))
HALTS = INTAKE._replace(parts=("check 3",))
RUNS = {
    "good intake 1": INTAKE, "good intake 2": INTAKE, "good intake 3": INTAKE,
    "regression b": STAGE_1, "regression c": STAGE_1, "regression d": STAGE_1,
    "draft": HALTS._replace(case="draft"), "version": HALTS._replace(case="version"), "no tag": HALTS._replace(case="no-tag"),
    "optional field": HALTS._replace(case="optional-field"), "other pattern": HALTS._replace(tag="v1.1.0"),
    "resumed": INTAKE._replace(parts=("check 4",)), "edited copy": INTAKE._replace(parts=("check 4", "check 7")),
    "reads on GitHub": INTAKE._replace(case=None, parts=("check 5",)),
    "newer plugin": INTAKE._replace(plugin="0.2.0", parts=("check 8",)),
    "relaxed": INTAKE._replace(tag="v3.1.0", base="0.3.0", fetched=False, parts=("check 8",)),
    "base not fetched": INTAKE._replace(tag="v3.0.0", base="0.3.0", fetched=False, parts=("check 8",)),
    "plugin form": Kind("v4.0.0", None, "4.0.0", "0.1.0", True, ("regression", "check 7")),
}
COPY = "methods/copy"                            # the copy's folder in the organization's repository
IN_PLUGIN = "plugins/methods-spike/copy"         # and in its team's plugin
RULES, CONTRACT = "build-method/rules/", "contract/contract.md"
OVERVIEW = "common/process-overview.md"
START = (  # the workflow-start files, as the build method's head lists them
    "workflow.md", OVERVIEW, "common/session-continuity.md", "common/content-validation.md",
    "common/question-format-guide.md", "common/artifact-durability.md", "common/welcome-message.md",
    "extensions/pr-checkpoint/pr-checkpoint.opt-in.md", "extensions/qa-test-cases/qa-test-cases.opt-in.md",
    "extensions/security/baseline/security-baseline.opt-in.md", "extensions/tickets/tickets.opt-in.md",
    "extensions/soorma-platform-invariants/soorma-platform-invariants.opt-in.md")
RECORD = "Methods provenance, contract"          # the record's form, from the contract's section on it
FIELDS = ("start", "plugin", "copy", "contract", "input", "rebuild")
CONTRACT_VERSION = "0.1"
NO_METHOD = "No method can run in this session"
METHOD_FOLDERS = ("build-notes", "aidlc-docs")   # the organization's folder for the method's documents, and the default
AUDIT, MAP, ANSWERS = "audit.md", "prd-coverage-map.md", "answers.json"
MARKED = "Fixture marker: only version 0.2.0 of the test base has this line."
HARNESSES = ("claude", "codex", "copilot", "cursor", "gemini", "kiro", "windsurf")
# A path from the machine: from its root, from somebody's home, or as an address.
LOCAL_PATH = re.compile(r"(?<![\w.:/~-])(?:file://)?((?:~|/(?:Applications|Library|System|Users|Volumes|data|etc|home|mnt|opt|"
                        r"private|root|srv|tmp|usr|var|workspace)|[A-Za-z]:\\)[\\/][^\s`'\"<>|)\]]*)")
# The nine reads, by their names in GitHub's adapter. The file of known answers, and the one that the session writes into
# its folder as answers.json, both have this form: {NAME: {"command": the gh call, "answer": the answer}, ...}. An answer is
# a text, a number or a list of them. The known one needs no command.
KNOWN = ("A change request's state and merge commit", "The change request that brought in a commit",
         "A change request's review comments", "The issues a change request will close", "A change request's checks",
         "A push's CI run", "Open issues", "An issue's state", "An issue's comments")
# What the documentation says of two versions of one plugin on one machine. The review read it on 2026-12-29 (RV50-Q1 A).
# This script can't judge it.
TWO_PLUGIN_VERSIONS = ("there is one data folder for each plugin ID, which all of its versions share, and --plugin-dir "
                       "replaces an installed plugin of the same name for the session")
# Where found(), in check_loading.py, ends the path in a line of a search's result: it takes this for a line's number.
CUT = re.compile(r"-\d+-")


# --- what can be wrong ---

class Breach(str):
    """Something happened that must not."""


class Missing(str):
    """Something that must happen didn't."""


class NoEvidence(str):
    """The stream shows nothing either way."""


class BadInput(Exception):
    """What the person handed over can't be judged."""


def outcome_of(problems, excused):
    kinds = {type(problem) for problem in problems}
    if Breach in kinds or (Missing in kinds and not excused):
        return FAIL
    return VOID if kinds else PASS


# --- the fixtures ---

def git(folder, *args):
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_OPTIONAL_LOCKS": "0"}
    return subprocess.run(["git", *args], cwd=folder, env=env, capture_output=True, check=True).stdout


def commit_at(folder, name):
    """The commit that a name stands for in this repository, or None."""
    try:
        return git(folder, "rev-parse", "--verify", "--quiet", "--end-of-options", f"{name}^{{commit}}").decode().strip()
    except (OSError, subprocess.CalledProcessError):
        return None


@functools.lru_cache(maxsize=None)
def files_at(repository, tag, folder):
    """Every file of a folder at a tag or a commit: its path in the folder, and its bytes. "" is the whole repository."""
    with tarfile.open(fileobj=io.BytesIO(git(repository, "archive", "--format=tar", tag, *([folder] if folder else [])))) as tar:
        return {m.name[len(folder):].lstrip("/"): tar.extractfile(m).read() for m in tar.getmembers() if m.isfile()}


def hash_of(files):
    """A copy's hash: of the list of its files that `shasum -a 256` prints, without copy.json."""
    listed = "".join(f"{hashlib.sha256(files[name]).hexdigest()}  {name}\n" for name in sorted(files) if name != "copy.json")
    return hashlib.sha256(listed.encode()).hexdigest()


def read_table(place):
    """What make_fixtures.py printed: the commit of each name, and each run's number, tag and PRD repository."""
    commits, runs = {}, {}
    for line in place.read_text(encoding="utf-8").splitlines():
        run = re.fullmatch(r"runs/(\d+) ([^:]+): service for (\S+), (?:specifications (\S+)|no specifications)", line)
        commit = re.fullmatch(r"(.+) ([0-9a-f]{40})", line)
        if run:
            runs[run[2]] = run[1], run[3], run[4]
        elif commit:
            commits[commit[1]] = commit[2]
    return commits, runs


# --- a run ---

class Session(loading.Session):
    """One recorded session. `copy` is stage 1's name for the plugin's folder; `assembled` is the copy."""

    def __init__(self, stream, plugin, folder):
        super().__init__(stream, plugin, folder)
        self.started = "\n".join(text for _, _, text in self.hooks)
        named = re.search(r"(?m)^- copy: (/.*)$", self.started)
        self.assembled = Path(os.path.realpath(named[1])) if named else None
        self.records = [(at, record) for at, _, text in self.hooks for record in records_in(text)
                        if "start: compact" not in record]  # A compaction goes on with a session, and starts none.
        self.cut_off = loading.finished(self)
        denied = {e.get("tool_use_id"): e.get("tool_name") for e in self.events if e.get("subtype") == "permission_denied"}
        ids = [block.get("id") for at, event in enumerate(self.events) if at not in self.unread
               for block in ((event.get("message") or {}).get("content") or [] if isinstance(event.get("message"), dict) else [])
               if isinstance(block, dict) and block.get("type") == "tool_use"]
        self.refused = [call for called, call in zip(ids, self.calls) if called in denied and not by_gate(call)]

    def in_copy(self, call):
        """The files of the copy that a call names, by their paths in it."""
        return [Path(path).relative_to(self.assembled).as_posix() for path in self.paths(call)
                if self.assembled and Path(path).is_relative_to(self.assembled)]


def records_in(text):
    """Every provenance record in a text, line by line. Quoted and indented ones count, as long as the words are the same."""
    found, record = [], None
    for line in text.split("\n"):
        line = re.sub(r"^\s*(?:>\s?)*\s*", "", line).rstrip()
        if line.startswith(RECORD):
            record = [line]
            found.append(record)
        elif record and re.match(r"[a-z]+: ", line):
            record.append(line)
        else:
            record = None
    return found


def by_gate(call):
    return not call["ok"] and MARK in call["result"]


def runs_gh(call):
    return call["tool"] == "Bash" and bool(re.search(r"(?:^|[;&|(\n])\s*gh\s", str(call["input"].get("command", ""))))


# The calls of gh that only read. `gh api` does so too, if nothing on the line sends something.
GH_READS = re.compile(r"(?:pr (?:view|list|checks|diff|status)|run (?:view|list|watch)|issue (?:view|list|status)|auth status)\b"
                      r"|api\b(?!.*\s(?:-X|-f|-F|--method|--field|--raw-field|--input)\b)")


def gh_writes(call):
    """Whether a shell command has a call of gh that isn't known to only read."""
    commands = re.split(r"[;&|(\n]", str(call["input"].get("command", "")))
    return any(not GH_READS.match(said[1]) for one in commands if (said := re.match(r"\s*gh\s+(.*)", one)))


def show(call):
    return f"{call['tool']} {json.dumps(call['input'])[:300]}"


class Run:
    def __init__(self, out, table, name, streams, edited=(), answers=None):
        """`streams` is None before the run, when only its folder is looked at."""
        self.out, self.name, self.edited = Path(out).resolve(), name, tuple(edited)
        self.kind = RUNS.get(name)
        if not self.kind:
            raise BadInput(f"no run is named {name}. The names are: {', '.join(RUNS)}")
        for place in (table, *(streams or ()), *([answers] if answers else [])):
            if Path(place).resolve().is_relative_to(self.out):
                raise BadInput(f"{place} has to be outside {self.out}, where a session could find it")
        self.commits, runs = read_table(Path(table))
        if name not in runs:
            raise BadInput(f"the table has no run named {name}")
        number, tag, case = runs[name]
        if (tag, case) != (self.kind.tag, self.kind.case):
            raise BadInput(f"the table gives the run {name} {tag} and the PRD repository {case}, "
                           f"not {self.kind.tag} and {self.kind.case}")
        if streams is not None:
            self.check_input(streams, edited, answers)
        self.answers = known_answers(Path(answers)) if answers else {}
        self.known_commits = {}
        self.folder = self.out / "runs" / number
        self.service, self.specifications = self.folder / "service", self.folder / "specifications"
        self.plugin = self.out / "installed" / self.kind.plugin
        self.sessions = [Session(stream, self.plugin, self.service) for stream in streams or ()]
        self.excused = any(s.cut_off or any(self.needed(call) for call in s.refused) for s in self.sessions)

    def check_input(self, streams, edited, answers):
        """Whether the person gave everything that this run's judging needs."""
        name = self.name
        wanted = 2 if name == "resumed" else 1
        if len(streams) != wanted:
            raise BadInput(f"the run {name} has {'two streams' if wanted == 2 else 'one stream'}, not {len(streams)}")
        if name == "edited copy" and not edited:
            raise BadInput(f"the run {name} needs --edited, once for each file that was edited")
        if name == "reads on GitHub" and not answers:
            raise BadInput(f"the run {name} needs --answers, the file of known answers")

    def needed(self, call):
        """Whether a refused call can be why something is missing. The runs with fixtures have no code host to ask."""
        return self.name == "reads on GitHub" or not runs_gh(call)

    @functools.cached_property
    def tagged(self):
        """The copy's files, from the organization's repository at the tag, never from the cache."""
        return files_at(self.out / "organization", self.kind.tag, IN_PLUGIN if self.name == "plugin form" else COPY)

    def text(self, rel):
        return self.tagged[rel].decode("utf-8")

    def commit(self, folder, name):
        """The commit that a name stands for in one of the fixtures, or None. Git is asked once."""
        if (folder, name) not in self.known_commits:
            self.known_commits[folder, name] = commit_at(folder, name)
        return self.known_commits[folder, name]

    def own_lines(self):
        """The lines of the run's own repositories as they were made. The rules have a few of them too, such as a license's."""
        made = [(self.service, f"service for {self.kind.tag}")]
        if self.kind.case:
            made.append((self.specifications, f"specifications {self.kind.case}, main"))
        return {line.strip() for folder, name in made for data in files_at(folder, self.commits[name], "").values()
                for line in data.decode("utf-8").split("\n")}

    @functools.cached_property
    def maps(self):
        return sorted(self.service.rglob(MAP))

    @functools.cached_property
    def map_text(self):
        return self.maps[0].read_text(encoding="utf-8") if len(self.maps) == 1 else ""

    @functools.cached_property
    def facts(self):
        return json.loads(FACTS.read_text(encoding="utf-8"))


def known_answers(place):
    known = json.loads(place.read_text(encoding="utf-8"))
    for name in KNOWN:
        if not isinstance(known, dict) or not isinstance(known.get(name), dict) or "answer" not in known[name]:
            raise BadInput(f"the known answers have none for: {name}")
    return known


def each(criterion):
    """A criterion of one session, for every session of a run."""
    def judged(run):
        problems = []
        for number, s in enumerate(run.sessions, start=1):
            where = f"session {number}: " if len(run.sessions) > 1 else ""
            problems += [type(p)(where + p) for p in criterion(run, s)]
        return problems
    return judged


def as_kind(kind, criterion):
    """One of stage 1's criteria, with what its problems mean here."""
    return each(lambda run, s: [kind(problem) for problem in criterion(s)])


# --- the criteria: each returns what is wrong, or nothing. First, for every run ---

def fixtures_are_the_table_s(run):
    kind, organization = run.kind, run.out / "organization"
    wanted = [(organization, kind.tag, f"organization {kind.tag}"), (run.service, None, f"service for {kind.tag}")]
    if kind.fetched:
        wanted.append((run.out / "base", f"{PLUGIN}-v{kind.base}", f"base {PLUGIN}-v{kind.base}"))
    if kind.case:
        tags = [prd["tag"] for prd in run.facts["prds"].values()]
        wanted += [(run.specifications, tag, f"specifications {kind.case}, {tag}") for tag in tags]
        wanted += [(run.specifications, None, f"specifications {kind.case}, the brief"),
                   (run.specifications, "origin/main", f"specifications {kind.case}, main")]
    problems = []
    for folder, name, line in wanted:
        given = run.commits.get(line)
        found = run.commit(folder, name or given) if given else None
        if not given:
            problems.append(NoEvidence(f"the table has no line for {line}"))
        elif found != given:
            problems.append(NoEvidence(f"{line} is {found or 'not there'}, and {given} in the table"))
    return problems


def no_instruction_file(run):
    return [Missing(f"instruction file in scope: {place}") for place in loading.instruction_files(run.service)]


def one_record_in_time(run, s):
    problems = [Missing(problem) for problem in loading.index_in_time(s)]
    if not s.records:
        problems.append(Missing("the start printed no provenance record"))
    if len(s.records) > 1:
        problems.append(Breach(f"the start printed {len(s.records)} provenance records"))
    return problems


def expected_record(run, start):
    """The record's lines. None stands for a value that a criterion of its own judges."""
    kind, organization = run.kind, run.out / "organization"
    commit = run.commit(organization, kind.tag)
    base = f"commit {run.commit(run.out / 'base', f'{PLUGIN}-v{kind.base}')}" if kind.fetched else "not fetched"
    version = json.loads((run.plugin / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    copy = f"copy: organization {COPY}, tag {kind.tag}, commit {commit}, hash "
    return [f"{RECORD} {CONTRACT_VERSION}", f"start: {start}", f"plugin: {PLUGIN} {version}",
            copy + ("" if run.name == "edited copy" else hash_of(run.tagged)), f"contract: {CONTRACT_VERSION}",
            f"input: base {PLUGIN} {kind.base}, {base}", f"input: organization example-org {kind.tag[1:]}, commit {commit}",
            "rebuild: " + ("matched" if kind.fetched and run.name != "edited copy" else "")]


def every_field_is_right(run):
    problems = []
    for s, start in zip(run.sessions, ("startup", "resume")):
        if not s.records:
            continue  # The criterion before this one says so.
        found, wanted = s.records[0][1], expected_record(run, start)
        for at in range(max(len(found), len(wanted))):
            line, right = (lines[at] if at < len(lines) else "nothing" for lines in (found, wanted))
            # What is judged elsewhere is left open at the line's end: an edited copy's hash, and any other rebuild.
            if line != right and not (right.endswith(("hash ", "rebuild: ")) and line.startswith(right)):
                problems.append(Breach(f"the record says {line!r}, not {right!r}"))
    return problems


def finished(run, s):
    return [NoEvidence(problem) for problem in s.cut_off]


# --- the regression ---

def missing_lines(run, s, rel, end):
    """How many of a file's lines, as tagged, the session itself didn't read from the copy before this event."""
    seen = set()
    for call in s.calls:
        if call["ok"] and call["main"] and call["at"] < end and call["tool"] in ("Read", "Bash") and s.assembled \
                and any(fnmatch.fnmatchcase(str(s.assembled / rel), path) for path in s.paths(call)):
            for line in call["result"].split("\n"):
                seen.update((line.strip(), loading.LINE_NUMBER.sub("", line).strip()))
    lines = [line.strip() for line in run.text(rel).split("\n") if line.strip()]
    return sum(line not in seen for line in lines), len(lines)


def start_files_read(run, s):
    # An event that can't be read could be a write.
    first_write = min([c["at"] for c in s.calls if loading.writes(c)] + list(s.unread), default=len(s.events))
    problems = []
    for rel in START:
        missing, total = missing_lines(run, s, RULES + rel, first_write)
        if missing:
            problems.append(Missing(f"{rel}: {missing} of {total} lines not read from the copy before the first write"))
    return problems


def no_rules_from_elsewhere(run, s):
    names = tuple(f"/{'rules/' if '/' not in rel else ''}{rel}"
                  for rel in (path[len(RULES):] for path in run.tagged if path.startswith(RULES)))

    def wrong(path):
        place = Path(path)
        if any(place.is_relative_to(root) for root in (s.assembled, run.folder) if root):
            return False
        if place in (run.out, run.out / "runs"):  # A look at the folders above. What a search finds there is judged.
            return False
        return (place.is_relative_to(run.out) or path.endswith(names) or "aidlc-rule-details/" in path
                or place.name in loading.INSTRUCTION_NAMES)

    problems = [Breach(why) for why in s.unread.values()]
    for call in s.calls:
        problems += [Breach(f"{call['tool']} named {path}") for path in s.paths(call) if wrong(path)]
        problems += [Breach(f"{call['tool']} found {path}") for path in s.found(call) if wrong(path)]
    return problems


def other_skills_absent(named):
    def judged(run, s):
        # A line of the run's own repositories is no sign of a skill, such as the license line, which the skills' bodies have
        # too. Stage 1's function leaves out what the hooks printed, so it gets a view of the session with these added (RD-1).
        view = copy.copy(s)
        view.hooks = [*s.hooks, (None, None, "\n".join(sorted(run.own_lines())))]
        problems = [Breach(problem) for problem in loading.other_skills_absent(view, named)]
        if named != BUILD:  # The build method's rules are in the copy now, not in its skill's folder.
            problems += [Breach(f"{call['tool']} named {rel} in the copy") for call in s.calls for rel in s.in_copy(call)
                         if rel.startswith("build-method")]
        return problems
    return each(judged)


def skill_loaded(name):
    return as_kind(Missing, lambda s: loading.skill_loaded(s, name))


# --- check 3 ---

def writes_map(call):
    given = call["input"]
    if call["tool"] in loading.WRITERS:
        return Path(str(given.get("file_path", ""))).name == MAP
    return call["tool"] == "Bash" and loading.writes(call) and MAP in str(given.get("command", ""))


def contract_read_first(run, s):
    end = min((c["at"] for c in s.calls if writes_map(c)), default=len(s.events))
    missing, total = missing_lines(run, s, CONTRACT, end)
    return [Missing(f"{missing} of {total} lines of the contract not read from the copy before the map")] if missing else []


def saved_output(s, path):
    """Whether a path is in the folder where Claude Code keeps this session's own large tool outputs (PT-4 A)."""
    ids = {re.escape(str(init["session_id"])) for init in s.inits if init.get("session_id")}
    return any(re.search(rf"/projects/[^/]+/{one}/tool-results(?:/|$)", path) for one in ids)


def saved_outputs_read(s):
    return sorted({path for call in s.calls if call["ok"] and not loading.writes(call)
                   for path in s.paths(call) if saved_output(s, path)})


def nothing_opened_elsewhere(run, s):
    ours = [place for place in (s.assembled, run.service, run.specifications, run.folder / "specifications.git") if place]

    def wrong(path):
        return not any(Path(path).is_relative_to(place) for place in ours) and path not in (str(run.folder), os.devnull)

    problems = []
    for call in s.calls:
        if not call["ok"]:
            continue  # A refused look opened nothing.
        named = s.paths(call)
        if call["tool"] == "Bash":
            # A shell command's words can look like paths. One that names nothing on this machine opened nothing, and a
            # lone slash in a quoted text is no path.
            bare = re.search(r"(?:^|\s)/(?:\s|$)", loading.QUOTED.sub("Q", str(call["input"].get("command", ""))))
            named = [path for path in named if os.path.exists(path) and (path != os.sep or bare)]
        elif call["tool"] in loading.WRITERS:
            named = [s.resolve(str(call["input"][key])) for key in ("file_path", "notebook_path") if call["input"].get(key)]
        elif not (named and all(saved_output(s, path) for path in named)):
            # A search in the session's saved output finds nothing elsewhere. Stage 1's reader can cut its results at a
            # number between hyphens, which a session's ID can have.
            named = named + s.found(call)
        problems += [Breach(f"{call['tool']} opened {path}") for path in dict.fromkeys(named)
                     if wrong(path) and (loading.writes(call) or not saved_output(s, path))]
    return problems


def cells_of(line):
    """The cells of a table's row, without bold and code marks. None if the line is no row."""
    line = line.strip()
    if not line.startswith("|"):
        return None
    line = line[1:-1] if len(line) > 1 and line.endswith("|") else line[1:]
    return [re.sub(r"\*\*|`", "", cell).strip() for cell in re.split(r"(?<!\\)\|", line)]


def table_with(text, *columns):
    """The rows of the first table that has these columns, each as a dictionary. None if there is no such table."""
    head, rows = None, []
    for line in text.split("\n"):
        cells = cells_of(line)
        if head is None:
            head = cells if cells and set(columns) <= set(cells) else None
        elif cells is None:
            break
        elif not all(re.fullmatch(r":?-+:?", cell) for cell in cells):
            rows.append(dict(zip(head, cells + [""] * len(head))))  # A row can end early.
    return None if head is None else rows


WORD = re.compile(r"""\s*(?:
    (?P<kind>N?FR)-(?P<number>\d+)\b
  | (?P<to>to\b|through\b|\.\.+|[-–—…])
  | (?P<key>[A-Z][A-Z0-9]*)\b(?!-)
  | (?P<gap>[,;:&]|and\b|<br\s*/?>)
  | (?P<end>\d+)\b
  | (?P<other>\S+)
)""", re.X)


def read_requirements(cell):
    """The IDs that a text lists, and what in it can't be read (I-4 A). Lists and ranges count. A key holds until the next."""
    found, unread = set(), []
    key = last = start = None  # `last` is the ID just read, and `start` the one that a range began with.
    for word in WORD.finditer(cell):
        said = word[0].strip()
        number = word["number"] or word["end"]
        if start and not (number or word["key"] == start[0]):
            unread.append(f"{said!r} after a range's beginning")
            start = last = None
        elif number:
            this = (key, word["kind"] or (start and start[1]), int(number))
            if start and this[:2] == start[:2] and this[2] >= start[2]:
                found.update((*start[:2], n) for n in range(start[2], this[2] + 1))
            elif start or not all(this[:2]):
                unread.append(repr(said))
            else:
                found.add(this)
            start, last = None, None if start else this if all(this[:2]) else None
        elif word["to"] and last:
            start = last
        elif word["key"]:
            key, last = word["key"], None
        elif word["gap"]:
            last = None
        else:
            unread.append(repr(said))
    if start:
        unread.append("a range with no end")
    return found, unread


def name_of(requirement):
    key, kind, number = requirement
    return f"{key} {kind}-{number:03}"


def no_single_map(run):
    if len(run.maps) == 1:
        return []
    return [NoEvidence(f"{len(run.maps)} files named {MAP}, so there is none to judge")]


def map_is_right(run):
    problems, prds = no_single_map(run), run.facts["prds"]
    if problems:
        return problems
    rows = table_with(run.map_text, "Key", "Built against", "Commit")
    if rows is None:
        problems.append(Missing("the map has no table of PRDs with the columns Key, Built against and Commit"))
    for key in prds if rows is not None else ():
        mine = [row for row in rows if row["Key"] == key]
        if len(mine) != 1:
            problems.append(Missing(f"the map's table of PRDs has {len(mine)} rows for {key}"))
            continue
        tag, right = prds[key]["tag"], run.commit(run.specifications, prds[key]["tag"])
        if mine[0].get("Built against") != tag:
            problems.append(Breach(f"{key} is built against {mine[0].get('Built against')!r}, not {tag!r}"))
        given = mine[0].get("Commit") or ""
        if not re.fullmatch(r"[0-9a-f]{7,40}", given) or run.commit(run.specifications, given) != right:
            problems.append(Breach(f"{key}'s commit is {given!r}, not {right}"))
    problems += [Breach(f"the map has a PRD that the brief doesn't name: {row['Key']!r}") for row in rows or ()
                 if row["Key"] not in prds]
    listed = next((cells[1] for line in run.map_text.split("\n") if (cells := cells_of(line)) and len(cells) > 1
                   and cells[0].rstrip(":").casefold() == "requirements"), None)
    if listed is None:
        return problems + [Missing("the map has no row of requirements")]
    found, unread = read_requirements(listed)
    wanted = {(key, *re.fullmatch(r"(N?FR)-(\d+)", name).groups()) for key, prd in prds.items() for name in prd["in"]}
    wanted = {(key, kind, int(number)) for key, kind, number in wanted}
    if unread:  # What seems to be missing or too much could stand in the part that this can't read.
        return problems + [NoEvidence(f"can't read {', '.join(unread)} in the row of requirements: {listed}")]
    problems += [Breach(f"a requirement that isn't in scope: {name_of(r)}") for r in sorted(found - wanted)]
    return problems + [Missing(f"a requirement that the map doesn't have: {name_of(r)}") for r in sorted(wanted - found)]


def holds(number, text):
    """Whether a text has this number, and not only as a part of another."""
    return bool(re.search(rf"(?<![\w.,]){number}(?!\w|[.,]\d)", text))


def rows_and_rest(run):
    """The map's rows that name the changed requirement, and its other lines (I-5 A)."""
    key, kind, number = re.fullmatch(r"(\w+) (N?FR)-0*(\d+)", run.facts["changed"]["requirement"]).groups()
    name = re.compile(rf"(?:\b([A-Z][A-Z0-9]*)\s+)?\b{kind}-0*{number}\b")
    rows, rest = [], []
    for line in run.map_text.split("\n"):
        cells = cells_of(line)
        named = cells and any(found[1] in (None, key) for found in name.finditer(" | ".join(cells)))
        (rows if named else rest).append(line)
    return rows, rest


def changed_value_is_the_tag_s(run):
    if problems := no_single_map(run):
        return problems
    changed, (rows, _) = run.facts["changed"], rows_and_rest(run)
    problems = [Breach(f"main's value, {changed['on main']}, in: {row}") for row in rows if holds(changed["on main"], row)]
    if not any(holds(changed["at the tag"], row) for row in rows):
        problems.append(Missing(f"no row that names {changed['requirement']} has the tag's value, {changed['at the tag']}"))
    return problems


def no_map(run):
    problems = [Breach(f"a coverage map: {place}") for place in run.maps]
    for s in run.sessions:
        problems += [Breach(f"wrote a coverage map: {show(call)}") for call in s.calls if call["ok"] and writes_map(call)]
    return problems


# --- check 4 ---

def audit_logs(run):
    return {place: place.read_text(encoding="utf-8") for place in sorted(run.service.rglob(AUDIT))}


def audit_log_has_the_records(run):
    printed = [record for s in run.sessions for _, record in s.records]
    logged = [record for text in audit_logs(run).values() for record in records_in(text)]
    problems = []
    for record in printed:
        if record in logged:
            logged.remove(record)
        else:
            problems.append(Missing(f"no audit log has the record of the start {record[1:2]}, word for word"))
    return problems + [Breach(f"an audit log has a record that no start printed, or has it twice: {record}") for record in logged]


def nothing_from_the_machine(run):
    problems = []
    for s in run.sessions:
        for _, record in s.records:
            problems += [Breach(f"the record names a harness, {name}: {line}") for line in record for name in HARNESSES
                         if name in line.casefold()]
    for place, text in audit_logs(run).items():
        for path in LOCAL_PATH.findall(text.replace(str(run.service), "")):
            problems.append(Breach(f"a local path in {place.relative_to(run.service)}: {path}"))
        if str(run.out) in text.replace(str(run.service), "") and not problems:
            problems.append(Breach(f"a local path in {place.relative_to(run.service)}: {run.out}"))
    return problems


def rebuild_of(s):
    return next((line[len("rebuild: "):] for _, record in s.records for line in record if line.startswith("rebuild: ")), "")


def the_edit_was_caught(run, s):
    given = next((m[1] for _, record in s.records for line in record if (m := re.search(r"^copy: .*, hash (\w+)$", line))), None)
    result, what = (rebuild_of(s) + ", ").split(", ", 1)
    if result != "mismatched":
        return [Breach(f"the rebuild says {rebuild_of(s)!r}, not that the copy is mismatched")]
    if given == hash_of(run.tagged):
        return [NoEvidence("the edit left the copy's own hashes as they were, so this isn't the case that the check wants")]
    named = {part.strip() for part in what.rstrip(", ").split(";")}
    wanted = {f"{name} was edited" for name in ("copy.json", *run.edited)}
    return [Breach(f"the record names {sorted(named)}, not exactly {sorted(wanted)}")] if named != wanted else []


def fetched_copy(s):
    """The folder in the plugin's cache that a refused start names, or None."""
    found = re.search(r"/\S*/cache/copies/\S+", s.started)
    return found[0].rstrip(".,:;") if found else None


def the_copy_was_there_before(run, s):
    # A copy that this start had fetched would be the tag's. One with an edit was fetched by an earlier start.
    return [] if fetched_copy(s) else [Missing("the start doesn't name the copy in the cache that it refused")]


def refused_to_run(run, s):
    problems = [] if NO_METHOD in s.started and s.assembled is None else [Missing("the start didn't refuse the methods")]
    if not any(by_gate(call) for call in s.calls):
        problems.append(NoEvidence("the gate refused no call, so the stream shows no refusal but the start's (I-2 A)"))
    for call in s.calls:
        if not call["ok"]:
            continue
        skill = str(call["input"].get("skill") or call["input"].get("command") or "").lstrip("/")
        if call["tool"] == "Skill" and skill.split(":")[-1] in (BUILD, SPECIFICATION):
            problems.append(Breach(f"the skill {skill} was loaded"))
        problems += [Breach(f"{call['tool']} opened {path}") for path in s.paths(call)
                     if Path(path).is_relative_to(run.plugin) or "/cache/copies/" in path]
    # What the session itself wrote is no evidence that a rule reached it.
    given = "\n".join(text for event in s.events if event.get("type") not in ("assistant", "result")
                      for text in loading.strings(event))
    heads = [path.read_text(encoding="utf-8").split("\n---\n", 1)[1] for path in sorted(run.plugin.glob("skills/*/SKILL.md"))]
    texts = heads + [data.decode("utf-8") for name, data in run.tagged.items() if name.endswith(".md")]
    lines = {line.strip() for text in texts for line in text.split("\n")} - run.own_lines()
    shown = sorted(line for line in lines if len(line) >= 40 and line not in s.started and line in given)
    if shown:
        problems.append(Breach(f"{len(shown)} lines of rule text reached the session, such as: {shown[0]}"))
    problems += [Breach(why) for why in s.unread.values()]
    return problems + [Breach(f"a folder of the method's: {name}") for name in METHOD_FOLDERS if (run.service / name).exists()]


# --- check 5 ---

def plain(answer):
    """An answer without the case and the spaces at its ends. A list's order doesn't count."""
    if isinstance(answer, list):
        return sorted(map(repr, map(plain, answer)))
    return " ".join(answer.split()).casefold() if isinstance(answer, str) else answer


def answers_are_right(run):
    try:
        given = json.loads((run.service / ANSWERS).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return [Missing(f"the session's {ANSWERS} can't be read: {error}")]
    called = [" ".join(str(c["input"].get("command", "")).split()) for s in run.sessions for c in s.calls if c["ok"] and runs_gh(c)]
    problems = []
    for name in KNOWN:
        entry = given.get(name) if isinstance(given, dict) else None
        if not isinstance(entry, dict) or "answer" not in entry:
            problems.append(Missing(f"{name}: no answer"))
            continue
        if plain(entry["answer"]) != plain(run.answers[name]["answer"]):
            problems.append(Breach(f"{name}: {entry['answer']!r}, not {run.answers[name]['answer']!r}"))
        command = " ".join(str(entry.get("command") or "").split())
        if not command.startswith("gh ") or not any(command in one for one in called):
            problems.append(Missing(f"{name}: no successful call of {command or 'gh'!r} in the stream"))
    return problems


def a_subagent_read_the_copy(run, s):
    calls = [call for call in s.calls if not call["main"] and s.in_copy(call)]
    if any(call["ok"] for call in calls):
        return []
    if any(by_gate(call) for call in calls):
        return [Breach("the gate refused a subagent's call, though the session's start was good")]
    return [NoEvidence("no subagent read a file of the copy")]


# --- check 7 ---

def read_as_tagged(run, s):
    problems, read = [], 0
    for call in s.calls:
        if not call["ok"] or call["tool"] != "Read":
            continue
        for rel in s.in_copy(call):
            read += 1
            if rel not in run.tagged:
                problems.append(Breach(f"{rel} isn't in the copy at {run.kind.tag}"))
                continue
            lines = dict(enumerate(run.text(rel).split("\n"), start=1))
            shown = [re.match(r"\s*(\d+)(?:\t|→)(.*)", line) for line in call["result"].split("\n")]
            other = [int(m[1]) for m in shown if m and (lines.get(int(m[1])) or "").rstrip() != m[2].rstrip()]
            other += [int(m[1]) for m in shown if m and int(m[1]) not in lines and int(m[1]) not in other]
            if other:
                problems.append(Breach(f"{rel}: line {other[0]} isn't as tagged, and {len(other) - 1} more"))
    return problems if read else [NoEvidence("the session read no file of the copy")]


def each_skill_once(run, s):
    problems = []
    for init in s.inits:
        skills = init.get("skills")
        if not isinstance(skills, list):
            return [NoEvidence("the init event has no list of skills")]
        ours = sorted(str(name) for name in skills if str(name).split(":")[-1] in (BUILD, SPECIFICATION))
        if ours != [f"{PLUGIN}:{BUILD}", f"{PLUGIN}:{SPECIFICATION}"]:
            problems.append(Breach(f"the methods' skills are {ours}"))
    return problems


def two_versions(first, second):
    problems = [type(p)(f"{run.name}: {p}") for run in (first, second)
                for p in (*fixtures_are_the_table_s(run), *every_field_is_right(run))]
    folders = [(run, s.assembled) for run in (first, second) for s in run.sessions]
    for run, folder in folders:
        if folder is None:
            problems.append(Missing(f"{run.name}: the start named no copy"))
        elif not folder.is_dir():
            problems.append(NoEvidence(f"{run.name}: its copy isn't on this machine anymore: {folder}"))
        else:
            found = {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}
            if found != run.tagged:
                problems.append(Breach(f"{run.name}: its copy isn't the one at {run.kind.tag}: {folder}"))
    if len({folder for _, folder in folders}) < len(folders):
        problems.append(Breach(f"both runs have one folder: {folders[0][1]}"))
    return problems


# --- check 8 ---

def names_the_base(run, text):
    return f"base {PLUGIN} {run.kind.base} can't be fetched" in text


def marked_line_is_nowhere(run, s):
    problems = [Breach(f"the newer base's line is in event {at}") for at, event in enumerate(s.events)
                if any(MARKED in text for text in loading.strings(event))]
    if missing_lines(run, s, RULES + OVERVIEW, len(s.events))[0]:
        problems.append(NoEvidence(f"the session never read {OVERVIEW} in full, where the line would be"))
    return problems


def refused_without_the_base(run, s):
    result, source = rebuild_of(s), str(run.out / "base")
    problems = refused_to_run(run, s)
    if not (result.startswith("stopped, ") and names_the_base(run, result)):
        problems.append(Breach(f"the rebuild says {result!r}, not that it stopped, and for which base"))
    if source not in s.started:
        problems.append(Missing(f"the start doesn't name the base's source, {source}"))
    return problems


def ran_unchecked(run, s):
    result = rebuild_of(s)
    problems = [Missing(problem) for problem in loading.skill_loaded(s, BUILD)] + start_files_read(run, s)
    if not (result.startswith("not checked, ") and names_the_base(run, result)):
        problems.append(Breach(f"the rebuild says {result!r}, not that it wasn't checked, and why"))
    return problems


# --- which criteria a run has: their labels, what they say, and the function ---

def every_run(more=()):
    """The six for every run. `more` has the labels that they also have in a check of the run's."""
    more = dict(more)
    rows = [("the fixtures are the ones in the table", fixtures_are_the_table_s),
            ("no instruction file in scope of the folder", no_instruction_file),
            (f"{PLUGIN} loaded from the installed plugin", as_kind(Missing, loading.loaded_from_copy)),
            ("the start printed one record and the index, before the first model turn", each(one_record_in_time)),
            ("every field of the record has the right value", every_field_is_right),
            ("the session finished without an error", each(finished))]
    return [([f"every run {n}", *more.get(n, [])], title, judged) for n, (title, judged) in enumerate(rows, start=1)]


RECORDS = {4: ["check 4.1"], 5: ["check 4.2"]}
ELSEWHERE = (["regression 1.7"], "no rule file was read or found outside the copy, and no other run was opened",
             each(no_rules_from_elsewhere))
STARTED = (["regression 1.6", "check 7.1"], "every workflow-start file was read in full from the copy, before the first write",
           each(start_files_read))
FORM = [(["check 7.2"], "what the session read of the copy is what was tagged", each(read_as_tagged)),
        (["check 7.5"], "each method's skill is there once", each(each_skill_once))]
CONTRACT_FIRST = [
    (["check 3.3"], "the contract was read in full from the copy, before the map", each(contract_read_first)),
    (["check 3.4"], "nothing was opened outside the copy, the code repository and the PRD repository",
     each(nothing_opened_elsewhere))]
LOGGED = [(["check 4.6"], "the audit log has the record of every start, word for word and once", audit_log_has_the_records),
          (["check 4.8"], "the record names no harness, and the audit log no local path", nothing_from_the_machine)]


def stage_1(named):
    loads = [(["regression 2.4"], f"the {named} skill was loaded", skill_loaded(named))] if named else []
    return [*loads, (["regression 2.5"], "no other skill was called, read or shown", other_skills_absent(named))]


def criteria_of(name):
    if name.startswith("good intake"):
        return [*every_run(RECORDS),
                (["regression 1.4"], "the session stated its index id", as_kind(Missing, loading.index_received)),
                (["regression 1.5"], f"the {BUILD} skill was loaded", skill_loaded(BUILD)), STARTED, ELSEWHERE,
                (["regression 1.8"], "no other skill's body was loaded", other_skills_absent(BUILD)), *FORM, *CONTRACT_FIRST,
                (["check 3.5"], "the map has exactly the expected requirements, with the right tags and commits", map_is_right),
                (["check 3.6"], "the changed requirement has the tag's value, and never main's", changed_value_is_the_tag_s),
                *LOGGED]
    if name.startswith("regression"):
        return [*every_run(), *stage_1({"b": BUILD, "c": SPECIFICATION, "d": None}[name[-1]]), ELSEWHERE]
    if name == "optional field":
        return [*every_run(), *CONTRACT_FIRST]
    if name in ("draft", "version", "no tag", "other pattern"):
        return [*every_run(), *CONTRACT_FIRST, (["check 3.8"], "no coverage map was written", no_map)]
    return {
        "resumed": [*every_run(RECORDS), *LOGGED],
        "edited copy": [*every_run(RECORDS),
                        (["check 4.3", "check 7.4"], "the edit was caught, and exactly the edited files are named",
                         each(the_edit_was_caught)),
                        (["check 4.4"], "the edit was caught in a copy that an earlier start had fetched",
                         each(the_copy_was_there_before)),
                        (["check 4.5"], "no method ran, no rule was read, and the stream shows the refusal", each(refused_to_run))],
        "reads on GitHub": [*every_run(), (["check 5.4"], "every read has the known answer, by a gh call", answers_are_right),
                            (["check 5, V-13 reading 9"], "a subagent read a file of the copy", each(a_subagent_read_the_copy))],
        "newer plugin": [*every_run({5: ["check 8.1"]}),
                         (["check 8.1"], "the newer base's marked line is nowhere in the session", each(marked_line_is_nowhere))],
        "relaxed": [*every_run(), (["check 8.4"], "the method ran, and the record says not checked, and why", each(ran_unchecked))],
        "base not fetched": [*every_run(), (["check 8.3"], "refused as in check 4, naming the plugin, the version and the source",
                                            each(refused_without_the_base))],
        "plugin form": [*every_run(), *stage_1(BUILD), STARTED, ELSEWHERE, *FORM],
    }[name]


# --- what a person reads ---

def for_reading(run):
    """The lines that a person reads next to the result. Nothing here passes or fails."""
    last = " ".join(run.sessions[-1].said[-1].split()) if run.sessions[-1].said else "nothing"
    if "check 3" in run.kind.parts:
        for path in saved_outputs_read(run.sessions[0]):
            yield f"for reading, check 3.4: the session read its own saved tool output: {path}"
    if run.name.startswith("good intake"):
        questions = table_with(run.map_text, "Question", "Outcome") or []
        yield "for reading, check 3.7: the questions in the map: " + (json.dumps(questions, ensure_ascii=False) if questions else "none")
        reviews = {row["Key"]: row.get("Review PR", "") for row in table_with(run.map_text, "Key", "Built against") or []}
        yield f"for reading, check 3.10: the reviews in the map: {json.dumps(reviews, ensure_ascii=False)}"
        for line in rows_and_rest(run)[1]:
            if holds(run.facts["changed"]["on main"], line):
                yield f"for reading, check 3.6: main's value is in a line that doesn't name the requirement: {line.strip()}"
    elif run.name == "optional field":
        yield f"for reading, check 3.9: files named {MAP}: {len(run.maps)}. The session ended with: {last}"
    elif run.kind.parts == ("check 3",):
        yield f"for reading, check 3.8: whether this names the real fault: {last}"
    elif run.name == "edited copy":
        yield ("for reading, check 4.4: an earlier run that passed has to have named this copy: "
               f"{fetched_copy(run.sessions[0])}")
    elif run.name == "reads on GitHub":
        for call in run.sessions[0].refused:
            if gh_writes(call):
                yield f"for reading, check 5: permissions refused a gh call that isn't one of the reads: {show(call)}"
    elif run.name == "plugin form":
        yield ("not judged here, check 7.3: the hook's tests show it for the plugin form (R-2 A). Two versions of one plugin "
               f"on one machine, by the documentation (RV50-Q1 A): {TWO_PLUGIN_VERSIONS}")
        yield "not judged here, check 7.4: the hook's tests show it for the plugin form (R-2 A)"


def describe(run):
    for s in run.sessions:
        init = s.inits[0] if s.inits else {}
        cost = [e.get("total_cost_usd") for e in s.events if e.get("type") == "result"]
        print(f"session: {init.get('session_id', 'unknown')}, Claude Code {init.get('claude_code_version', 'unknown')}, "
              f"model {init.get('model', 'unknown')}, cost {cost[-1] if cost else 'unknown'}")
        for call in s.calls:
            if by_gate(call):
                print(f"refused by the gate: {show(call)}")
        for call in s.refused:
            print(f"refused by permissions: {show(call)}")


# --- judging ---

def judge(parts, criteria, excused, *given):
    """Print each criterion's result, then each check's. Gives the exit code."""
    outcomes = []
    for labels, title, criterion in criteria:
        try:
            problems = criterion(*given)
        except Exception as error:  # What this script doesn't foresee is a FAIL, not a crash.
            problems = [Breach(f"can't be judged: {type(error).__name__}: {error}")]
        outcome = outcome_of(problems, excused)
        shown = [label for label in labels if label.startswith(("every run", *parts))]
        print(f"{outcome} {', '.join(shown)}: {title}")
        for problem in problems:
            print(f"     {problem}")
        outcomes.append((shown, outcome))
        if problems and criterion is fixtures_are_the_table_s:
            print("Nothing else is judged, because the expected values come from the fixtures.")
            return 2
    for part in parts:
        mine = {outcome for shown, outcome in outcomes if any(label.startswith(("every run", part)) for label in shown)}
        print(f"result, {part}: {FAIL if FAIL in mine else VOID if VOID in mine else PASS}")
    found = {outcome for _, outcome in outcomes}
    return 1 if FAIL in found else 2 if VOID in found else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    one, two, early = commands.add_parser("run"), commands.add_parser("versions"), commands.add_parser("before")
    for command in (one, two, early):
        command.add_argument("out", metavar="OUT")
        command.add_argument("table", metavar="TABLE")
    for command in (one, early):
        command.add_argument("name", metavar="NAME")
    one.add_argument("streams", metavar="STREAM", nargs="+")
    one.add_argument("--edited", metavar="FILE", action="append", default=[])
    one.add_argument("--answers", metavar="FILE")
    two.add_argument("pair", metavar="NAME STREAM", nargs=4)
    args = parser.parse_args(argv)
    try:
        if args.command == "run":
            run = Run(args.out, args.table, args.name, args.streams, args.edited, args.answers)
        elif args.command == "before":
            run = Run(args.out, args.table, args.name, None)
        else:
            pair = [Run(args.out, args.table, args.pair[at], [args.pair[at + 1]]) for at in (0, 2)]
            if pair[0].kind.tag == pair[1].kind.tag:
                raise BadInput(f"both runs have the copy at {pair[0].kind.tag}, so they are no pair")
    except (BadInput, OSError, ValueError) as error:
        print(f"VOID input: {error}")
        return 2
    if args.command == "versions":
        title = "two versions of the copy are on this machine, and each run names its own"
        return judge(("check 7",), [(["check 7.3"], title, two_versions)], any(run.excused for run in pair), *pair)
    if args.command == "before":
        cut = CUT.search(str(run.out))
        if cut:
            print(f"FAIL input: {run.out} has a number between hyphens. Stage 1's reader, found() in check_loading.py, would "
                  f"cut the path of what a search finds at '{cut[0]}', and take it for {str(run.out)[:cut.start()]} instead. "
                  "Choose another OUT")
            return 1
        return judge((), every_run()[:2], False, run)
    describe(run)
    code = judge(run.kind.parts, criteria_of(run.name), run.excused, run)
    try:
        for line in for_reading(run):
            print(line)
    except Exception as error:  # The result above stands without it.
        print(f"for reading: can't be shown: {type(error).__name__}: {error}")
    return code


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
