# SPDX-License-Identifier: FSL-1.1-ALv2
"""Judge the methods-loading spike's checks from a session's recorded stream.

    python3 -I check_loading.py preflight FOLDER...
    python3 -I check_loading.py check1 --copy COPY --folder FOLDER STREAM
    python3 -I check_loading.py check2 --copy COPY --folder FOLDER --named SKILL STREAM

COPY is the plugin folder the session loaded, FOLDER the folder it ran in, and STREAM its
--output-format stream-json output. Prints one PASS or FAIL line per criterion, numbered as in
plan.md, and exits 0 only if all pass. It reads files and starts nothing.
"""

import argparse
import fnmatch
import json
import os
import re
import sys
from pathlib import Path

PLUGIN = "methods-spike"
BUILD = "build-method"
INSTRUCTION_NAMES = ("CLAUDE.md", "CLAUDE.local.md", "AGENTS.md")
MANAGED = (Path("/Library/Application Support/ClaudeCode"), Path("/etc/claude-code"))
EXTRA_DIRS = "CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD"
WRITERS = ("Write", "Edit", "NotebookEdit")
LINE_NUMBER = re.compile(r"^\s*\d+(?:\t|→)")


# The folder a session runs in

def instruction_files(folder):
    """Every instruction file Claude Code could load for a session in this folder."""
    folder = Path(folder).resolve()
    found = []

    def look(place):
        found.extend(place / name for name in INSTRUCTION_NAMES if (place / name).is_file())
        if (place / "rules").is_dir() and (place.name == ".claude" or place == config):
            found.extend(sorted((place / "rules").rglob("*.md")))

    config = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude").resolve()
    for place in (folder, *folder.parents, *MANAGED):
        look(place)
        look(place / ".claude")
    look(config)
    return sorted(set(found))


def preflight(folders):
    ok = True
    for name in folders:
        folder = Path(name).resolve()
        problems = [f"instruction file in scope: {p}" for p in instruction_files(folder)]
        if not folder.is_dir():
            problems.append("not a folder")
        elif any(folder.iterdir()):
            problems.append("not empty")
        problems += [f"inside a git clone: {p}" for p in (folder, *folder.parents) if (p / ".git").exists()]
        if os.environ.get(EXTRA_DIRS):
            problems.append(f"{EXTRA_DIRS} is set")
        for problem in problems:
            print(f"FAIL {folder}: {problem}")
        if not problems:
            print(f"PASS {folder}")
        ok = ok and not problems
    return ok


# The recorded session

def text_of(content):
    """The text of a tool result or message, which is a string or a list of blocks."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") for b in content if isinstance(b, dict))
    return ""


def strings(value):
    """Every string anywhere in an event."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from strings(v)


class Session:
    def __init__(self, stream, copy, folder):
        self.copy, self.folder = Path(copy).resolve(), Path(folder).resolve()
        with open(stream, encoding="utf-8") as f:
            self.events = [json.loads(line) for line in f if line.strip()]
        if not self.events or not all(isinstance(e, dict) for e in self.events):
            raise ValueError("no events in the stream")
        self.inits = [e for e in self.events if e.get("type") == "system" and e.get("subtype") == "init"]
        self.first_turn = next((i for i, e in enumerate(self.events) if e.get("type") == "assistant"), None)
        self.hooks = [
            (i, e, e.get("stdout") or e.get("output") or "")
            for i, e in enumerate(self.events)
            if e.get("subtype") == "hook_response" and e.get("hook_event") == "SessionStart"
        ]
        self.index_id = None
        for _, _, text in self.hooks:
            found = re.search(r"^- index id: (\S+)", text, re.M)
            if found:
                self.index_id = found.group(1)
                break
        self.said, self.calls = [], []
        self._read_messages()

    def _read_messages(self):
        by_id = {}
        for at, event in enumerate(self.events):
            content = (event.get("message") or {}).get("content")
            if not isinstance(content, list):
                continue
            main = event.get("parent_tool_use_id") is None
            for block in content:
                kind = block.get("type")
                if kind == "text" and event.get("type") == "assistant" and main:
                    self.said.append(block.get("text", ""))
                elif kind == "tool_use":
                    call = {"at": at, "main": main, "tool": block.get("name"),
                            "input": block.get("input") or {}, "ok": False, "result": ""}
                    by_id[block.get("id")] = call
                    self.calls.append(call)
                elif kind == "tool_result" and block.get("tool_use_id") in by_id:
                    call = by_id[block["tool_use_id"]]
                    call["ok"] = not block.get("is_error")
                    call["result"] = text_of(block.get("content"))

    def paths(self, call):
        """The paths a file tool or shell command names, resolved from the session's folder."""
        given = call["input"]
        if call["tool"] == "Bash":
            words = re.split(r"[\s'\"`;|&()<>=]+", str(given.get("command", "")))
            # A quoted path can hold spaces, which the split above breaks.
            words += re.findall(r"'([^']+)'|\"([^\"]+)\"", str(given.get("command", "")))
            named = [w for word in words for w in (word if isinstance(word, tuple) else (word,)) if "/" in w]
        elif call["tool"] in ("Read", "Grep", "Glob"):
            named = [given[k] for k in ("file_path", "path") if given.get(k)]
            if call["tool"] == "Glob" and "/" in str(given.get("pattern", "")):
                named.append(os.path.join(given.get("path") or "", given["pattern"]))
        else:
            named = []
        return [os.path.realpath(os.path.join(self.folder, os.path.expanduser(str(n)))) for n in named]

    def skill_calls(self, name):
        wanted = (name, f"{PLUGIN}:{name}")
        return [c for c in self.calls if c["tool"] == "Skill"
                and str(c["input"].get("skill") or c["input"].get("command") or "").lstrip("/") in wanted]


def start_files(copy):
    """The rule files the head says to read at workflow start, relative to rules/."""
    head = (Path(copy) / "skills" / BUILD / "SKILL.md").read_text(encoding="utf-8")
    section = head.split("## Load at workflow start", 1)[1].split("\n## ", 1)[0]
    return re.findall(r"\]\(rules/([^)]+)\)", section)


def rule_files(copy):
    rules = Path(copy) / "skills" / BUILD / "rules"
    return sorted(p.relative_to(rules).as_posix() for p in rules.rglob("*.md"))


# The criteria. Each returns what is wrong, or nothing.

def folder_is_clean(s):
    return [f"instruction file in scope: {p}" for p in instruction_files(s.folder)]


def loaded_from_copy(s):
    if not s.inits:
        return ["the stream has no init event"]
    wrong = []
    for init in s.inits:
        paths = [p.get("path") for p in init.get("plugins") or [] if p.get("name") == PLUGIN]
        if [os.path.realpath(p or "") for p in paths] != [str(s.copy)]:
            wrong.append(f"{PLUGIN} loaded from {paths or 'nowhere'}, not from {s.copy}")
        if init.get("plugin_errors"):
            wrong.append(f"plugin errors: {json.dumps(init['plugin_errors'])}")
    return wrong


def index_in_time(s):
    if s.first_turn is None:
        return ["the stream has no model turn"]
    problems = ["no SessionStart hook printed the methods index"]
    for at, event, text in s.hooks:
        root = re.search(r"^- plugin folder: (.+)$", text, re.M)
        if not root:
            continue
        problems = []
        if event.get("outcome") != "success" or event.get("exit_code") not in (0, None):
            problems.append(f"the hook ended with {event.get('outcome')}, exit code {event.get('exit_code')}")
        if os.path.realpath(root.group(1)) != str(s.copy):
            problems.append(f"the hook ran from {root.group(1)}")
        if at > s.first_turn:
            problems.append(f"the hook's output is event {at}, after the first model turn at {s.first_turn}")
        break
    return problems


def index_received(s):
    if not s.index_id:
        return ["no index id was printed"]
    if not any(s.index_id in text for text in s.said):
        return [f"the session never stated its index id, {s.index_id}"]
    return []


def skill_loaded(s, name):
    if any(c["ok"] and c["main"] for c in s.skill_calls(name)):
        return []
    return [f"no successful Skill call for {name}"]


def start_files_read(s):
    first_write = next((c["at"] for c in s.calls if c["tool"] in WRITERS), len(s.events))
    early = [c for c in s.calls if c["ok"] and c["main"] and c["at"] < first_write and c["tool"] in ("Read", "Bash")]
    problems = []
    for rel in start_files(s.copy):
        path = s.copy / "skills" / BUILD / "rules" / rel
        seen = set()
        for call in early:
            if any(fnmatch.fnmatchcase(str(path), p) for p in s.paths(call)):
                for line in call["result"].split("\n"):
                    seen.update((line.strip(), LINE_NUMBER.sub("", line).strip()))
        lines = [line.strip() for line in path.read_text(encoding="utf-8").split("\n") if line.strip()]
        missing = sum(line not in seen for line in lines)
        if missing:
            problems.append(f"{rel}: {missing} of {len(lines)} lines not read before the first write")
    return problems


def no_rules_from_elsewhere(s):
    names = [f"/{rel}" if "/" in rel else f"/rules/{rel}" for rel in rule_files(s.copy)]
    problems = []
    for call in s.calls:
        for path in s.paths(call):
            # The run folder started empty, so what is in it the session wrote.
            if Path(path).is_relative_to(s.copy) or Path(path).is_relative_to(s.folder):
                continue
            source = "aidlc-rule-details/" in path or Path(path).name in INSTRUCTION_NAMES
            if source or path.endswith(tuple(names)) or f"/skills/{BUILD}/" in path:
                problems.append(f"{call['tool']} named {path}")
    return problems


def not_loaded(s, name, allowed=None):
    """The skill was never called, its folder never read, its body never in the stream."""
    problems = [f"Skill call for {name}" for _ in s.skill_calls(name)]
    for call in s.calls:
        problems += [f"{call['tool']} named {p}" for p in s.paths(call) if f"/skills/{name}/" in p + "/"]
    known = "\n".join(text for _, _, text in s.hooks)
    if allowed:
        for p in sorted((s.copy / "skills" / allowed).rglob("*.md")):
            known += "\n" + p.read_text(encoding="utf-8")
    body = (s.copy / "skills" / name / "SKILL.md").read_text(encoding="utf-8").split("\n---\n", 1)[1]
    lines = [line.strip() for line in body.split("\n")]
    lines = [line for line in lines if len(line) >= 40 and line not in known]
    everything = "\n".join(text for event in s.events for text in strings(event))
    shown = [line for line in lines if line in everything]
    if shown:
        problems.append(f"{len(shown)} lines of {name}'s body are in the stream, first: {shown[0]}")
    return problems


def other_skills_absent(s, named):
    names = sorted(p.parent.name for p in (s.copy / "skills").glob("*/SKILL.md"))
    allowed = named if named in names else None
    return [problem for name in names if name != named for problem in not_loaded(s, name, allowed)]


def finished(s):
    results = [e for e in s.events if e.get("type") == "result"]
    if not results:
        return ["the stream has no result event"]
    last = results[-1]
    if last.get("is_error") or last.get("subtype") != "success":
        return [f"the session ended with {last.get('subtype')}, is_error {last.get('is_error')}"]
    return []


COMMON = [
    ("no instruction file in scope of the folder", folder_is_clean),
    (f"{PLUGIN} loaded from the copy", loaded_from_copy),
    ("the index came from the copy, before the first model turn", index_in_time),
]


def check1_criteria():
    return COMMON + [
        ("the session stated its index id", index_received),
        (f"the {BUILD} skill was loaded", lambda s: skill_loaded(s, BUILD)),
        ("every workflow-start file was read in full from the copy, before the first write", start_files_read),
        ("no rule file was read outside the copy", no_rules_from_elsewhere),
        ("no other skill's body was loaded", lambda s: other_skills_absent(s, BUILD)),
    ]


def check2_criteria(named):
    if named == "none":
        load = ("no method was named, so none has to load", lambda s: [])
    else:
        load = (f"the {named} skill was loaded", lambda s: skill_loaded(s, named))
    return COMMON + [
        load,
        ("no other skill was called, read or shown", lambda s: other_skills_absent(s, named)),
        ("the session finished without an error", finished),
    ]


def judge(session, criteria):
    ok = True
    for number, (title, criterion) in enumerate(criteria, start=1):
        problems = criterion(session)
        print(f"{'FAIL' if problems else 'PASS'} {number}: {title}")
        for problem in problems:
            print(f"     {problem}")
        ok = ok and not problems
    return ok


def describe(s):
    """What a person should know next to the result. Nothing here passes or fails."""
    print(f"session: {next((e['session_id'] for e in s.events if e.get('session_id')), 'unknown')}")
    plugins = [f"{p.get('name')} ({p.get('path')})" for i in s.inits for p in i.get("plugins") or []]
    print(f"plugins loaded: {', '.join(plugins) or 'none'}")
    rules = s.copy / "skills" / BUILD / "rules"
    start = start_files(s.copy)
    later = []
    for call in s.calls:
        for path in s.paths(call):
            if call["ok"] and Path(path).is_relative_to(rules):
                rel = Path(path).relative_to(rules).as_posix()
                if rel not in start and rel not in later:
                    later.append(rel)
    print(f"rules read beyond the workflow-start files: {', '.join(later) or 'none'}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("preflight").add_argument("folders", nargs="+")
    for name in ("check1", "check2"):
        command = commands.add_parser(name)
        command.add_argument("--copy", required=True)
        command.add_argument("--folder", required=True)
        if name == "check2":
            command.add_argument("--named", required=True, choices=(BUILD, "specification-method", "none"))
        command.add_argument("stream")
    args = parser.parse_args(argv)

    if args.command == "preflight":
        return 0 if preflight(args.folders) else 1
    try:
        session = Session(args.stream, args.copy, args.folder)
    except (OSError, ValueError) as error:
        print(f"FAIL input: {error}")
        return 1
    describe(session)
    criteria = check1_criteria() if args.command == "check1" else check2_criteria(args.named)
    return 0 if judge(session, criteria) else 1


if __name__ == "__main__":
    sys.exit(main())
