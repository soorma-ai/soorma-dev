# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for transcript.py, which turns a session's transcript into its list of tool calls.

Every event is invented and typed here, in the shape that the review saw in transcripts of Claude Code 2.1.358 (blocks S4c
and S4e in the record). No test reads a real transcript.
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_probe_hooks import SPIKE, load  # noqa: E402

transcript = load(SPIKE / "transcript.py")
SESSION = "11111111-2222-4333-8444-555555555555"


def event(kind, **more):
    return {"type": kind, "sessionId": SESSION, "uuid": "an-event", "parentUuid": None, "isSidechain": False,
            "timestamp": "2026-01-01T00:00:00Z", **more}


def said(kind, *blocks, **more):
    return event(kind, message={"role": kind, "content": list(blocks)}, **more)


def use(name, tool, **given):
    return {"type": "tool_use", "id": name, "name": tool, "input": given}


def answer(name, text, error=False):
    return {"type": "tool_result", "tool_use_id": name, "content": text, "is_error": error}


def read(name, path, text, **more):
    """One call of Read with its result, as two events."""
    return [said("assistant", use(name, "Read", file_path=path), **more), said("user", answer(name, text), **more)]


def in_subagent(agent, events):
    return [{**e, "isSidechain": True, "agentId": agent} for e in events]


def started(name, agent):
    """A call that starts a subagent, and its result."""
    return [said("assistant", use(name, "Agent", prompt="Read a file")),
            said("user", answer(name, "It is read"), toolUseResult={"agentId": agent, "status": "completed"})]


def save(folder, events, subagents=None, metas=None, session=SESSION):
    """A session's files. An event that is a text goes in as it is."""
    def lines(all_of_them):
        return "".join((e if isinstance(e, str) else json.dumps(e)) + "\n" for e in all_of_them)

    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{session}.jsonl"
    path.write_text(lines(events), encoding="utf-8")
    if subagents:
        (folder / session / "subagents").mkdir(parents=True)
    for agent, their in (subagents or {}).items():
        (folder / session / "subagents" / f"agent-{agent}.jsonl").write_text(lines(their), encoding="utf-8")
    for agent, meta in (metas or {}).items():
        (folder / session / "subagents" / f"agent-{agent}.meta.json").write_text(json.dumps(meta), encoding="utf-8")
    return path


def short(calls):
    """A call as the tests type it: its ID, tool, input, whether it worked, and its result."""
    return [(c["id"], c["tool"], c["input"], c["ok"], c["result"]) for c in calls]


class Reader(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def of(self, events, subagents=None, metas=None):
        return transcript.Transcript(save(self.folder, events, subagents, metas))

    def test_it_names_the_version_that_it_is_made_for(self):
        self.assertEqual("2.1.358", transcript.MADE_FOR)

    def test_the_calls_come_in_order_with_what_was_given_and_what_came_back(self):
        got = self.of([
            said("user", {"type": "text", "text": "Go on"}),
            *read("toolu_1", "notes.md", "a note"),
            said("assistant", {"type": "text", "text": "Now two at once"}, use("toolu_2", "Bash", command="ls"),
                 use("toolu_3", "Glob", pattern="*.md")),
            said("user", answer("toolu_3", "notes.md")),
            said("user", answer("toolu_2", "notes.md\nplan.md"))])
        self.assertEqual([("toolu_1", "Read", {"file_path": "notes.md"}, True, "a note"),
                          ("toolu_2", "Bash", {"command": "ls"}, True, "notes.md\nplan.md"),
                          ("toolu_3", "Glob", {"pattern": "*.md"}, True, "notes.md")], short(got.calls))
        self.assertEqual([True, True, True], [call["main"] for call in got.calls])
        self.assertEqual(([], {}), (got.trouble, got.subagents))

    def test_a_call_with_an_error_or_with_no_result_did_not_work(self):
        got = self.of([said("assistant", use("toolu_1", "Bash", command="false")),
                       said("user", answer("toolu_1", "It wasn't allowed", error=True)),
                       said("assistant", use("toolu_2", "Bash", command="ls"))])
        self.assertEqual([("toolu_1", "Bash", {"command": "false"}, False, "It wasn't allowed"),
                          ("toolu_2", "Bash", {"command": "ls"}, False, "")], short(got.calls))

    def test_a_result_in_blocks_is_their_text(self):
        got = self.of([said("assistant", use("toolu_1", "Read", file_path="a.md")),
                       said("user", answer("toolu_1", [{"type": "text", "text": "one"}, {"type": "image", "source": {}},
                                                       {"type": "text", "text": "two"}]))])
        self.assertEqual([("toolu_1", "Read", {"file_path": "a.md"}, True, "one\ntwo")], short(got.calls))

    def test_other_events_hold_no_call(self):
        """A hook's output, a compaction, a message that is a plain text, and metadata of a kind that nobody named."""
        got = self.of([
            {"type": "some-metadata", "accountId": "an-account"},
            event("attachment", attachment={"type": "hook_success", "hookEvent": "SessionStart", "stdout": "started"}),
            event("user", message={"role": "user", "content": "Go on"}),
            *read("toolu_1", "a.md", "one"),
            event("system", subtype="compact_boundary"),
            "",
            *read("toolu_2", "b.md", "two")])
        self.assertEqual(["toolu_1", "toolu_2"], [call["id"] for call in got.calls])
        self.assertEqual([], got.trouble)

    def test_lines_that_it_cannot_read_are_counted(self):
        got = self.of(["{half a line", "[1, 2]", '{"no": "type"}', event("assistant"),
                       said("assistant", {"type": "tool_use", "id": "toolu_9", "name": "Read"}),
                       *read("toolu_1", "a.md", "one")])
        self.assertEqual(["toolu_1"], [call["id"] for call in got.calls])
        self.assertEqual(["5 lines can't be read"], got.trouble)

    def test_a_subagents_event_in_the_main_file_cannot_be_read(self):
        """It has a file of its own. Here it would pass for the main session's."""
        got = self.of([*read("toolu_1", "a.md", "one"), *in_subagent("a1", read("toolu_2", "b.md", "two"))[:1]])
        self.assertEqual(["toolu_1"], [call["id"] for call in got.calls])
        self.assertEqual(["1 line can't be read"], got.trouble)

    def test_an_id_that_two_calls_have_is_trouble(self):
        got = self.of([*read("toolu_1", "a.md", "one"), *read("toolu_1", "b.md", "two"), *started("toolu_2", "a1")],
                      {"a1": in_subagent("a1", read("toolu_1", "c.md", "three"))})
        self.assertEqual(["2 calls have the ID of another call"], got.trouble)

    # --- subagents (TR-2 C) ---

    def test_a_subagents_calls_are_apart_under_the_call_that_started_it(self):
        """The file is matched by its meta file's toolUseId, or by the agentId in the start call's result."""
        events = [*read("toolu_1", "a.md", "one"), *started("toolu_2", "a1"), *read("toolu_4", "d.md", "four")]
        plain = [e if "toolUseResult" not in e else {k: v for k, v in e.items() if k != "toolUseResult"} for e in events]
        theirs = {"a1": in_subagent("a1", read("toolu_3", "c.md", "three"))}
        meta = {"a1": {"toolUseId": "toolu_2", "agentType": "general", "description": "Read a file", "finished": True}}
        for what, given in (("both", (events, theirs, meta)), ("the meta file", (plain, theirs, meta)),
                            ("the result", (events, theirs, None)),
                            ("the result, and a meta file without the ID", (events, theirs, {"a1": {"finished": True}}))):
            with self.subTest(matched_by=what), tempfile.TemporaryDirectory() as folder:
                got = transcript.Transcript(save(Path(folder), *given))
                self.assertEqual(["toolu_1", "toolu_2", "toolu_4"], [call["id"] for call in got.calls])
                self.assertEqual(["toolu_2"], list(got.subagents))
                self.assertEqual([("toolu_3", "Read", {"file_path": "c.md"}, True, "three")], short(got.subagents["toolu_2"]))
                self.assertEqual([False], [call["main"] for call in got.subagents["toolu_2"]])
                self.assertEqual([], got.trouble)

    def test_two_subagents_come_in_the_order_of_their_start_calls(self):
        got = self.of([*started("toolu_1", "z9"), *started("toolu_2", "a1")],
                      {"a1": in_subagent("a1", read("toolu_4", "b.md", "two")),
                       "z9": in_subagent("z9", read("toolu_3", "a.md", "one"))})
        self.assertEqual([("toolu_1", ["toolu_3"]), ("toolu_2", ["toolu_4"])],
                         [(start, [call["id"] for call in calls]) for start, calls in got.subagents.items()])

    def test_a_subagent_can_start_another(self):
        got = self.of(started("toolu_1", "a1"), {"a1": in_subagent("a1", started("toolu_2", "b2")),
                                                 "b2": in_subagent("b2", read("toolu_3", "a.md", "one"))})
        self.assertEqual({"toolu_1": ["toolu_2"], "toolu_2": ["toolu_3"]},
                         {start: [call["id"] for call in calls] for start, calls in got.subagents.items()})
        self.assertEqual([], got.trouble)

    def test_a_subagents_file_with_no_start_call_is_trouble(self):
        theirs = {"a1": in_subagent("a1", read("toolu_3", "c.md", "three"))}
        for what, metas in (("no link", None), ("a link to no call", {"a1": {"toolUseId": "toolu_8"}})):
            with self.subTest(what), tempfile.TemporaryDirectory() as folder:
                got = transcript.Transcript(save(Path(folder), read("toolu_1", "a.md", "one"), theirs, metas))
                self.assertEqual(["1 subagent's file has no start call"], got.trouble)
                self.assertEqual({}, got.subagents)

    def test_a_start_call_with_no_file_is_trouble(self):
        got = self.of([*read("toolu_1", "a.md", "one"), *started("toolu_2", "a1")])
        self.assertEqual(["toolu_1", "toolu_2"], [call["id"] for call in got.calls])
        self.assertEqual(["1 start call has no subagent's file"], got.trouble)

    def test_two_links_that_do_not_agree_are_trouble(self):
        got = self.of([*started("toolu_1", "a1"), *started("toolu_2", "b2")],
                      {"a1": in_subagent("a1", read("toolu_3", "a.md", "one")),
                       "b2": in_subagent("b2", read("toolu_4", "b.md", "two"))}, {"a1": {"toolUseId": "toolu_2"}})
        self.assertIn("1 subagent's file names two start calls", got.trouble)

    def test_two_files_for_one_start_call_are_trouble(self):
        got = self.of(started("toolu_1", "a1"), {"a1": in_subagent("a1", read("toolu_3", "a.md", "one")),
                                                 "b2": in_subagent("b2", read("toolu_4", "b.md", "two"))},
                      {"b2": {"toolUseId": "toolu_1"}})
        self.assertEqual(["1 start call has two subagents' files"], got.trouble)

    def test_a_subagents_line_that_it_cannot_read_is_counted(self):
        got = self.of(started("toolu_1", "a1"), {"a1": ["{half", *in_subagent("a1", read("toolu_3", "a.md", "one"))]})
        self.assertEqual(["1 line can't be read"], got.trouble)
        self.assertEqual(["toolu_3"], [call["id"] for call in got.subagents["toolu_1"]])


if __name__ == "__main__":
    unittest.main()
