# SPDX-License-Identifier: FSL-1.1-ALv2
"""Turn the transcript of a Claude Code session into its list of tool calls (check 6, CK-1 A).

A transcript is one JSONL file for each session, SESSION.jsonl, and the folder SESSION/subagents/ beside it with a file for
each subagent. Claude Code's documentation calls the form of its events internal, and says that it changes between versions.
So this reader is made for one version, MADE_FOR, and compare_transcripts.py shows whether it reads that one rightly.

A call has the same keys as in check_loading.py's Session, and its ID: {"id", "at", "main", "tool", "input", "ok", "result"}.
"at" is the number of its line. What judges a session sees only these lists, so another source can take this one's place.

The other events of a transcript hold account and organization identifiers, among other things. Nothing here prints, and
`trouble` has only counts.
"""

import importlib.util
import json
from pathlib import Path

MADE_FOR = "2.1.358"  # the version of Claude Code whose transcripts have this form (blocks S4c and S4e in the record)
STARTS_A_SUBAGENT = "Agent"


def load_stage_1():
    path = Path(__file__).resolve().parents[1] / "methods-loading" / "check_loading.py"
    spec = importlib.util.spec_from_file_location("check_loading", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


loading = load_stage_1()


def count(number, one, more):
    return f"{number} {one if number == 1 else more}"


def repeated(calls):
    """How many calls have the ID of an earlier one."""
    return len(calls) - len({call["id"] for call in calls})


def events_in(path, main):
    """The events of a file with the numbers of their lines, and how many lines can't be read."""
    events, unread = [], 0
    for number, line in enumerate(path.read_bytes().split(b"\n"), start=1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except ValueError:
            unread += 1
            continue
        # A subagent's event has a file of its own. In the main one it would pass for the main session's.
        if loading.unreadable(event) or main and event.get("isSidechain"):
            unread += 1
        else:
            events.append((number, event))
    return events, unread


def blocks_in(event):
    message = event.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    return content if isinstance(content, list) and event["type"] in ("assistant", "user") else []


def calls_in(events, main):
    """The calls, in order, and for each subagent that a call here started, its ID and that call's."""
    calls, by_id, links = [], {}, {}
    for number, event in events:
        for block in blocks_in(event):
            if block["type"] == "tool_use":
                call = {"id": block["id"], "at": number, "main": main, "tool": block["name"], "input": block["input"],
                        "ok": False, "result": ""}
                by_id[block["id"]] = call
                calls.append(call)
            elif block["type"] == "tool_result" and block["tool_use_id"] in by_id:
                call = by_id[block["tool_use_id"]]
                call["ok"], call["result"] = not block.get("is_error"), loading.text_of(block.get("content"))
                more = event.get("toolUseResult")
                if call["tool"] == STARTS_A_SUBAGENT and isinstance(more, dict) and isinstance(more.get("agentId"), str):
                    links[more["agentId"]] = call["id"]
    return calls, links


def named_in_meta(file):
    """The call that a subagent's meta file says it was started by, or None."""
    try:
        meta = json.loads(file.with_suffix(".meta.json").read_bytes())
    except (OSError, ValueError):
        return None
    start = meta.get("toolUseId") if isinstance(meta, dict) else None
    return start if isinstance(start, str) else None


class Transcript:
    """One session. `calls` are the main session's, and `subagents` has each subagent's by the ID of the call that started
    it, in the order of those calls. `trouble` says what keeps the lists from being whole."""

    def __init__(self, path):
        path = Path(path)
        events, unread = events_in(path, main=True)
        self.calls, links = calls_in(events, main=True)
        theirs = {}
        for file in sorted((path.parent / path.stem / "subagents").glob("agent-*.jsonl")):
            events, more = events_in(file, main=False)
            theirs[file], found = calls_in(events, main=False)
            unread += more
            links.update(found)
        everything = [call for calls in (self.calls, *theirs.values()) for call in calls]
        known = {call["id"] for call in everything}
        files, without, at_odds = {}, 0, 0
        for file in theirs:
            named = {start for start in (named_in_meta(file), links.get(file.stem.removeprefix("agent-"))) if start in known}
            at_odds += len(named) > 1
            without += not named
            for start in sorted(named)[:1]:
                files.setdefault(start, []).append(file)
        self.subagents = {call["id"]: theirs[files[call["id"]][0]] for call in everything if call["id"] in files}
        alone = sum(call["tool"] == STARTS_A_SUBAGENT and call["id"] not in files for call in everything)
        doubled = sum(len(found) > 1 for found in files.values())
        self.trouble = [count(number, one, more) for number, one, more in (
            (unread, "line can't be read", "lines can't be read"),
            (repeated(everything), "call has the ID of another call", "calls have the ID of another call"),
            (without, "subagent's file has no start call", "subagents' files have no start call"),
            (at_odds, "subagent's file names two start calls", "subagents' files name two start calls"),
            (doubled, "start call has two subagents' files", "start calls have two subagents' files"),
            (alone, "start call has no subagent's file", "start calls have no subagent's file")) if number]
