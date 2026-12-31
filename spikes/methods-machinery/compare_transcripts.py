# SPDX-License-Identifier: FSL-1.1-ALv2
"""Compare round 4's transcripts with its streams, before check 6 relies on transcript.py (RV64-Q2 A).

    python3 -I compare_transcripts.py KEEP KEEP-REPEAT TRANSCRIPTS

KEEP has the streams of round 4's 18 runs, as the runbook names them, and KEEP-REPEAT those of the repeat. TRANSCRIPTS has
copies of the sessions' transcripts, each with its folder SESSION/subagents/, at any depth. For each run, the session in the
stream names the transcript. The stream is read by check_machinery.py's reader, and the transcript by transcript.py's.

Two calls agree if they have the same ID, tool, input, success and result (TR-1 A). A subagent's calls are compared apart,
matched by the call that started it (TR-2 C). Each run gets one line, with counts, names of tools and names of fields. No
input, result, message or metadata is ever printed, and only the version of Claude Code comes from the stream's start.

The exit code is 0 if every run agrees, 1 if one doesn't or can't be compared, and 2 if a folder isn't there. It reads files
and starts nothing.
"""

import argparse
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELDS = (("ID", "id"), ("tool", "tool"), ("input", "input"), ("success", "ok"), ("result", "result"))
RESUME = "-resume"  # the runbook's name for the second stream of a run (TR-4 A)


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


machinery, transcript = load("check_machinery"), load("transcript")


class Streams:
    """The calls of a run's streams, one after the other, in the same form as transcript.py's."""

    def __init__(self, paths):
        # The two folders are for the judge's criteria. Nothing here asks for them.
        sessions = [machinery.Session(path, HERE, HERE) for path in paths]
        self.calls, self.subagents = [], {}
        for session in sessions:
            made = [(block["id"], event.get("parent_tool_use_id")) for at, event in enumerate(session.events)
                    if at not in session.unread for block in self.blocks(event) if block["type"] == "tool_use"]
            for (name, start), call in zip(made, session.calls, strict=True):
                (self.calls if start is None else self.subagents.setdefault(start, [])).append({**call, "id": name})
        inits = [init for session in sessions for init in session.inits]
        self.names = {init["session_id"] for init in inits if isinstance(init.get("session_id"), str)}
        self.versions = sorted({str(init.get("claude_code_version", "unknown")) for init in inits}) or ["unknown"]
        unread = sum(len(session.unread) for session in sessions)
        double = transcript.repeated([call for calls in (self.calls, *self.subagents.values()) for call in calls])
        self.trouble = [transcript.count(number, one, more) for number, one, more in (
            (unread, "line can't be read", "lines can't be read"),
            (double, "call has the ID of another call", "calls have the ID of another call")) if number]

    @staticmethod
    def blocks(event):
        message = event.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        return content if isinstance(content, list) else []


def runs_in(folder):
    """The streams of a folder by run: NAME.jsonl, and NAME-resume.jsonl after it."""
    names = sorted(path.stem for path in folder.glob("*.jsonl"))
    second = {name for name in names if name.endswith(RESUME) and name.removesuffix(RESUME) in names}
    return {name: [folder / f"{each}.jsonl" for each in (name, name + RESUME) if each == name or each in second]
            for name in names if name not in second}


def runs_of_round_4(keep, repeat):
    """Every run that has to agree, with its streams. One with none is here too (TR-5 A)."""
    kept, again, runs = runs_in(keep), runs_in(repeat), []
    for name in machinery.RUNS:
        runs.append((name, kept.pop(name.replace(" ", "-"), [])))
    runs += kept.items()
    for name in machinery.RUNS:
        if paths := again.pop(name.replace(" ", "-"), []):
            runs.append((f"{name}, the repeat", paths))
    runs += [(f"{name}, the repeat", paths) for name, paths in again.items()]
    return runs if any(repeat.glob("*.jsonl")) else [*runs, ("the repeat", [])]


def first_difference(ours, theirs, where=""):
    for at in range(max(len(ours), len(theirs))):
        pair = [calls[at] if at < len(calls) else None for calls in (ours, theirs)]
        tools = " and ".join(call["tool"] if call else "no call" for call in pair)
        if None in pair:
            return f"differs at call {at + 1}{where}, {tools}"
        fields = [shown for shown, key in FIELDS if pair[0][key] != pair[1][key]]
        if fields:
            return f"differs at call {at + 1}{where}, {tools}, in its {', '.join(fields)}"
    return None


def verdict(paths, transcripts):
    """A run's counts, and what is wrong with it, or nothing."""
    try:
        ours = Streams(paths)
    except (OSError, ValueError):
        return counts(None, None, ["unknown"]), ["the stream can't be read"]
    found = transcripts.get(next(iter(ours.names)), []) if len(ours.names) == 1 else []
    if len(found) != 1:
        why = ("the stream names no session" if not ours.names else f"the streams name {len(ours.names)} sessions"
               if len(ours.names) > 1 else f"{len(found)} transcripts" if found else "no transcript")
        return counts(ours, None, ours.versions), [why]
    theirs = transcript.Transcript(found[0])
    problems = [f"stream: {each}" for each in ours.trouble] + [f"transcript: {each}" for each in theirs.trouble]
    pairs = [(ours.calls, theirs.calls, "")]
    for number, start in enumerate(dict.fromkeys([*ours.subagents, *theirs.subagents]), start=1):
        pairs.append((ours.subagents.get(start, []), theirs.subagents.get(start, []), f" of subagent {number}"))
    differences = [difference for pair in pairs if (difference := first_difference(*pair))]
    return counts(ours, theirs, ours.versions), problems + differences[:1]


def counts(ours, theirs, versions):
    main = [len(side.calls) if side else "none" for side in (ours, theirs)]
    subs = [sum(map(len, side.subagents.values())) if side else "none" for side in (ours, theirs)]
    return f"calls {main[0]} and {main[1]}, subagents' {subs[0]} and {subs[1]}, Claude Code {' and '.join(versions)}"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("KEEP", "KEEP-REPEAT", "TRANSCRIPTS"):
        parser.add_argument(name, type=Path)
    folders = vars(parser.parse_args(argv))
    for name, folder in folders.items():
        if not folder.is_dir():
            print(f"{name} isn't a folder")
            return 2
    transcripts = {}
    for path in sorted(folders["TRANSCRIPTS"].rglob("*.jsonl")):
        transcripts.setdefault(path.stem, []).append(path)
    print(f"The stream's count comes before the transcript's. The reader is made for Claude Code {transcript.MADE_FOR}.")
    runs, wrong = runs_of_round_4(folders["KEEP"], folders["KEEP-REPEAT"]), 0
    for name, paths in runs:
        shown, problems = verdict(paths, transcripts) if paths else ("", ["no stream"])
        wrong += bool(problems)
        print(": ".join([name, *([shown] if shown else []), "; ".join(problems) or "agree"]))
    print(f"all {len(runs)} runs agree" if not wrong else
          f"{wrong} of {len(runs)} runs {'doesn' if wrong == 1 else 'don'}'t agree")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.exit(main())
