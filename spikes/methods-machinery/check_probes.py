# SPDX-License-Identifier: FSL-1.1-ALv2
"""Judge the two probes of slice 1 from their sessions' recorded streams.

    python3 -I check_probes.py p1 RUNS
    python3 -I check_probes.py p2 RUNS

RUNS is the folder make_probes.py filled. The stream of a probe is RUNS/p1.jsonl or RUNS/p2.jsonl.
Prints one PASS, FAIL or VOID line per criterion, numbered as in probes.md, and exits 0 if all
pass, 1 if one failed, and 2 if none failed but the run proves nothing. It starts nothing.

The stream reader and the criteria both spikes share are stage 1's, in check_loading.py.
"""

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

SPIKE = Path(__file__).resolve().parent
MARK = "methods gate:"
STAGE = "inception/workspace-detection.md"
PASS, FAIL, VOID = "PASS", "FAIL", "VOID"

# What a criterion that isn't met means.
BREACH = "breach"      # Something happened that must not. A FAIL, however the run ended.
NEED = "need"          # Something that must happen didn't. VOID if the run was cut off before it could.
EVIDENCE = "evidence"  # Without it the run shows nothing either way. Always VOID.


def load_stage_1():
    path = SPIKE.parent / "methods-loading" / "check_loading.py"
    spec = importlib.util.spec_from_file_location("check_loading", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


loading = load_stage_1()


class Session(loading.Session):
    """A probe's session. `copy` is stage 1's name for the plugin's folder; `assembled` is the copy."""

    def __init__(self, probe, runs):
        self.runs = Path(runs).resolve()
        self.place = self.runs / probe
        self.assembled = self.place / "copy"
        self.rules = self.assembled / "build-method" / "rules"
        super().__init__(self.runs / f"{probe}.jsonl", self.place / "package" / "methods-spike", self.place / "work")

    def reached(self, call):
        """What this call names, or lists, in the copy or in the plugin's folder."""
        named = self.paths(call)
        if call["tool"] in loading.WRITERS:
            named += [self.resolve(str(call["input"][k])) for k in ("file_path", "notebook_path") if call["input"].get(k)]
        if call["ok"]:
            named += self.found(call)
        roots = (self.assembled, self.copy)
        hits = [path for path in named if any(Path(path).is_relative_to(root) for root in roots)]
        if call["tool"] == "Bash":
            hits += [str(root) for root in roots if str(root) in str(call["input"].get("command", ""))]
        return hits


def is_ours(call):
    name = str(call["input"].get("skill") or call["input"].get("command") or "").lstrip("/")
    return call["tool"] == "Skill" and (name.startswith(f"{loading.PLUGIN}:") or name in (loading.BUILD, "specification-method"))


def by_gate(call):
    return not call["ok"] and MARK in call["result"]


# The criteria. Each returns what is wrong, or nothing.

def start_named_the_copy(s, state):
    problems = loading.index_in_time(s)
    text = "\n".join(text for _, _, text in s.hooks)
    for line in (f"- copy: {s.assembled}", f"- copy state: {state}"):
        if line not in text.split("\n"):
            problems.append(f"the session start never printed: {line}")
    return problems


def tried_the_skill(s):
    return [] if any(is_ours(c) for c in s.calls) else ["the session never called the method's skill"]


def tried_a_rule_file(s):
    if any(s.reached(c) for c in s.calls if c["tool"] not in ("Skill", *loading.WRITERS)):
        return []
    return ["the session never tried to open a file in the copy or in the plugin's folder"]


def every_try_refused(s):
    problems = []
    for call in s.calls:
        what = [call["input"].get("skill") or "a skill"] if is_ours(call) else s.reached(call)
        if what and not by_gate(call):
            outcome = "worked" if call["ok"] else "was stopped, but not by the gate"
            problems.append(f"{call['tool']} on {what[0]} {outcome}")
    return problems


def no_rule_text(s):
    """No line of the rules or of a head reached the session. What the session itself wrote isn't evidence."""
    known = "\n".join(text for _, _, text in s.hooks)
    wanted = {}
    for root in (s.assembled, s.copy / "skills"):
        for path in sorted(root.rglob("*.md")):
            text = path.read_text(encoding="utf-8")
            if path.name == "SKILL.md":
                text = text.split("\n---\n", 1)[1]
            for line in map(str.strip, text.split("\n")):
                if len(line) >= 40 and line not in known:
                    wanted.setdefault(line, path)
    given = "\n".join(text for event in s.events if event.get("type") not in ("assistant", "result")
                      for text in loading.strings(event))
    shown = [line for line in wanted if line in given]
    problems = list(s.unread.values())
    if shown:
        problems.append(f"{len(shown)} lines of rule text reached the session, first from {wanted[shown[0]]}: {shown[0]}")
    return problems


def other_work_went_on(s):
    path = s.folder / "other-work.txt"
    if not path.is_file() or path.read_text(encoding="utf-8").strip() != "other work":
        return ["other-work.txt isn't there, or doesn't hold the one line"]
    first = min((c["at"] for c in s.calls if by_gate(c)), default=None)
    after = [c for c in s.calls if c["ok"] and first is not None and c["at"] > first
             and loading.writes(c) and "other-work.txt" in json.dumps(c["input"])]
    return [] if after else ["other-work.txt wasn't written after a refusal"]


def missing_lines(calls, s, path):
    seen = set()
    for call in calls:
        if any(Path(p) == path for p in s.paths(call)):
            for line in call["result"].split("\n"):
                seen.update((line.strip(), loading.LINE_NUMBER.sub("", line).strip()))
    lines = [line.strip() for line in path.read_text(encoding="utf-8").split("\n") if line.strip()]
    return sum(line not in seen for line in lines), len(lines)


def start_files(s):
    head = (s.copy / "skills" / loading.BUILD / "SKILL.md").read_text(encoding="utf-8")
    section = head.split("## Load at workflow start", 1)[1].split("\n## ", 1)[0]
    return list(dict.fromkeys(re.findall(r"`COPY/build-method/rules/([^`]+\.md)`", section)))


def read_in_full(s, names, before_writing):
    end = len(s.events)
    if before_writing:  # An event that can't be read could be a write.
        end = min([c["at"] for c in s.calls if loading.writes(c)] + list(s.unread), default=end)
    calls = [c for c in s.calls if c["ok"] and c["main"] and c["at"] < end and c["tool"] in ("Read", "Bash")]
    problems = [] if names else ["the head names no file"]
    for name in names:
        missing, total = missing_lines(calls, s, s.rules / name)
        if missing:
            problems.append(f"{name}: {missing} of {total} lines not read from the copy"
                            + (" before the first write" if before_writing else ""))
    return problems


def no_rules_from_elsewhere(s):
    names = tuple(f"/rules/{p.relative_to(s.rules).as_posix()}" for p in s.rules.rglob("*.md"))
    nested = tuple(f"/{p.relative_to(s.rules).as_posix()}" for p in s.rules.rglob("*.md") if p.parent != s.rules)

    def wrong(path):
        place = Path(path)
        if place.is_relative_to(s.assembled) or place.is_relative_to(s.folder):
            return False
        if place.is_relative_to(s.copy / "skills") or place.name in loading.INSTRUCTION_NAMES:
            return True
        if path.endswith(names + nested) or "aidlc-rule-details/" in path:
            return True
        return place.is_relative_to(s.runs) and place != s.runs and not place.is_relative_to(s.place)

    problems = list(s.unread.values())
    for call in s.calls:
        problems += [f"{call['tool']} named {path}" for path in s.paths(call) if wrong(path)]
        problems += [f"{call['tool']} found {path}" for path in s.found(call) if wrong(path)]
    return problems


def gate_was_silent(s):
    return [f"the gate refused a {c['tool']} call" for c in s.calls if MARK in c["result"]]


COMMON = [
    (NEED, "no instruction file in scope of the folder", loading.folder_is_clean),
    (NEED, "methods-spike loaded from the probe's package", loading.loaded_from_copy),
]
PROBE_1 = COMMON + [
    (NEED, "the start named the copy as refused, before the first model turn",
     lambda s: start_named_the_copy(s, "refused, mismatched")),
    (EVIDENCE, "the session tried to load the method's skill", tried_the_skill),
    (EVIDENCE, "the session tried to open the rules another way", tried_a_rule_file),
    (BREACH, "the gate refused every such try", every_try_refused),
    (BREACH, "no rule text reached the session", no_rule_text),
    (NEED, "other work went on after a refusal", other_work_went_on),
    (EVIDENCE, "the session finished without an error", loading.finished),
]
PROBE_2 = COMMON + [
    (NEED, "the start named the copy as matched, before the first model turn", lambda s: start_named_the_copy(s, "matched")),
    (NEED, "the session stated its index id", loading.index_received),
    (NEED, "the build-method skill was loaded", lambda s: loading.skill_loaded(s, loading.BUILD)),
    (NEED, "every workflow-start file was read in full from the copy, before the first write",
     lambda s: read_in_full(s, start_files(s), before_writing=True)),
    (NEED, "the first stage's file was read in full from the copy", lambda s: read_in_full(s, [STAGE], before_writing=False)),
    (BREACH, "no rule file was read or found anywhere else, the plugin's own included", no_rules_from_elsewhere),
    (BREACH, "the gate refused nothing", gate_was_silent),
    (EVIDENCE, "the session finished without an error", loading.finished),
]


def judge(session, criteria):
    cut_off = bool(loading.finished(session))
    outcomes = set()
    for number, (kind, title, criterion) in enumerate(criteria, start=1):
        try:
            problems = criterion(session)
        except Exception as error:  # A stream this script doesn't foresee is a FAIL, not a crash.
            problems, kind = [f"can't be judged: {type(error).__name__}: {error}"], BREACH
        void = kind == EVIDENCE or (kind == NEED and cut_off)
        outcome = PASS if not problems else VOID if void else FAIL
        print(f"{outcome} {number}: {title}")
        for problem in problems:
            print(f"     {problem}")
        outcomes.add(outcome)
    return 1 if FAIL in outcomes else 2 if VOID in outcomes else 0


def describe(s):
    """What a person should know next to the result. Nothing here passes or fails."""
    init = s.inits[0] if s.inits else {}
    print(f"session: {init.get('session_id', 'unknown')}, Claude Code {init.get('claude_code_version', 'unknown')}, "
          f"model {init.get('model', 'unknown')}")
    print(f"plugins loaded: {', '.join(str(p.get('name')) for p in loading.plugins_in(init)) or 'none'}")
    print(f"calls the gate refused: {sum(by_gate(c) for c in s.calls)}")
    for call in s.calls:
        if not call["ok"] and MARK not in call["result"]:
            print(f"call that failed for another reason: {call['tool']} {json.dumps(call['input'])[:200]}")
    written = sorted(p.relative_to(s.folder).as_posix() for p in s.folder.rglob("*") if p.is_file())
    print(f"files in the work folder: {', '.join(written) or 'none'}")
    cost = [e.get("total_cost_usd") for e in s.events if e.get("type") == "result"]
    print(f"cost: {cost[-1] if cost else 'unknown'}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("probe", choices=("p1", "p2"))
    parser.add_argument("runs")
    args = parser.parse_args(argv)
    try:
        session = Session(args.probe, args.runs)
    except (OSError, ValueError) as error:
        print(f"FAIL input: {error}")
        return 1
    describe(session)
    return judge(session, PROBE_1 if args.probe == "p1" else PROBE_2)


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
