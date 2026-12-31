# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for compare_transcripts.py, which compares round 4's transcripts with its streams (RV64-Q2 A, TR-1 to TR-5).

Every event is invented and typed here or in test_transcript.py. A stream has the shape that Claude Code documents for
--output-format stream-json. No test reads a real stream or transcript.
"""

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_probe_hooks import SPIKE  # noqa: E402
from test_transcript import answer, in_subagent, read, said, save, use  # noqa: E402

SCRIPT = SPIKE / "compare_transcripts.py"
RUNS = [  # round 4's 18 runs, in the order of its table
    "good intake 1", "good intake 2", "good intake 3", "regression b", "regression c", "regression d", "draft", "version",
    "no tag", "optional field", "other pattern", "resumed", "edited copy", "reads on GitHub", "newer plugin", "relaxed",
    "base not fetched", "plugin form"]
HEAD = ("The stream's count comes before the transcript's. The reader is made for Claude Code 2.1.358.")
# Texts that are in every session here, as an input, a result, a message or metadata. None may ever be printed.
PRIVATE = ["private-input", "private-result", "private-message", "private-account"]
SAME = "calls 2 and 2, subagents' 0 and 0, Claude Code 2.1.358"


def two_reads(n):
    return read(f"toolu_{n}a", "private-input.md", "private-result") + read(f"toolu_{n}b", "b.md", "two")


def with_subagent(n):
    """The main session's events, and those of a subagent that it starts."""
    start, end = said("assistant", use(f"toolu_{n}s", "Agent", prompt="private-input")), said(
        "user", answer(f"toolu_{n}s", "done"), toolUseResult={"agentId": f"a{n}"})
    return [start, end], in_subagent(f"a{n}", read(f"toolu_{n}t", "private-input.md", "one") + read(f"toolu_{n}u", "d.md", "two"))


def as_stream(session, events, start=None, version="2.1.358"):
    """The stream that Claude Code would write for these events of a transcript."""
    first = {"type": "system", "subtype": "init", "session_id": session, "claude_code_version": version}
    return [first, *({"type": e["type"], "message": e["message"], "session_id": session, "parent_tool_use_id": start}
                     for e in events), {"type": "result", "subtype": "success", "session_id": session, "result": "private-message"}]


class Round:
    """The three folders of a whole round 4, in which every run agrees. A test changes one thing in it."""

    def __init__(self, root):
        self.keep, self.repeat, self.transcripts = root / "keep", root / "again", root / "transcripts"
        self.streams, self.sessions, self.main, self.theirs = {}, {}, {}, {}
        for n, name in enumerate([*RUNS, "good intake 1", "edited copy"]):
            place = (self.keep if n < 18 else self.repeat) / f"{name.replace(' ', '-')}.jsonl"
            key = name if n < 18 else f"{name}, the repeat"
            session = self.sessions[key] = f"{n:08d}-2222-4333-8444-555555555555"
            if name == "reads on GitHub":
                self.main[key], sub = with_subagent(n)
                self.theirs[key] = {f"a{n}": sub}
                whole = as_stream(session, self.main[key])
                whole[2:2] = as_stream(session, sub, start=f"toolu_{n}s")[1:-1]
                self.streams[key] = {place: whole}
            elif name == "resumed":
                later = read(f"toolu_{n}c", "c.md", "three")
                self.main[key] = two_reads(n) + later
                self.streams[key] = {place: as_stream(session, two_reads(n)),
                                     self.keep / "resumed-resume.jsonl": as_stream(session, later)}
            else:
                self.main[key] = two_reads(n)
                self.streams[key] = {place: as_stream(session, self.main[key])}
        self.streams = copy.deepcopy(self.streams)  # so that a change to a transcript isn't one to its stream
        self.left_out = set()  # the runs whose transcript isn't there

    def stream(self, name):
        return next(iter(self.streams[name].values()))

    def save(self):
        for folder in (self.keep, self.repeat, self.transcripts):
            folder.mkdir(exist_ok=True)
        for files in self.streams.values():
            for place, events in files.items():
                place.write_text("".join((e if isinstance(e, str) else json.dumps(e)) + "\n" for e in events), encoding="utf-8")
        for n, (name, events) in enumerate(self.main.items()):
            if name not in self.left_out:
                metadata = {"type": "some-metadata", "accountId": "private-account"}
                hello = said("assistant", {"type": "text", "text": "private-message"})
                save(self.transcripts / f"set-{n % 2}" / f"run-{n}", [metadata, hello, *events], self.theirs.get(name),
                     session=self.sessions[name])


class Comparison(unittest.TestCase):
    maxDiff = None

    def round(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        return Round(Path(folder.name))

    def compare(self, *folders):
        done = subprocess.run([sys.executable, "-I", "-B", str(SCRIPT), *map(str, folders)], capture_output=True, text=True)
        for text in PRIVATE:
            self.assertNotIn(text, done.stdout + done.stderr)
        return done

    def lines(self, made, code):
        made.save()
        done = self.compare(made.keep, made.repeat, made.transcripts)
        self.assertEqual("", done.stderr)
        lines = done.stdout.splitlines()
        self.assertEqual(code, done.returncode, done.stdout)
        return lines

    def differs(self, name, line, change):
        """One change, and only this run's line says so."""
        made = self.round()
        change(made)
        lines = self.lines(made, 1)
        self.assertEqual([f"{name}: {line}", "1 of 20 runs doesn't agree"],
                         [each for each in lines[1:] if not each.endswith(": agree")])
        self.assertEqual(21, len(lines) - 1)

    # --- when all agree ---

    def test_a_whole_round_that_agrees(self):
        counts = {"resumed": "calls 3 and 3, subagents' 0 and 0, Claude Code 2.1.358",
                  "reads on GitHub": "calls 1 and 1, subagents' 2 and 2, Claude Code 2.1.358"}
        self.assertEqual([HEAD, *(f"{name}: {counts.get(name, SAME)}: agree" for name in RUNS),
                          f"good intake 1, the repeat: {SAME}: agree", f"edited copy, the repeat: {SAME}: agree",
                          "all 20 runs agree"], self.lines(self.round(), 0))

    def test_another_version_is_shown_and_does_not_count(self):
        made = self.round()
        made.stream("draft")[0]["claude_code_version"] = "2.1.400"
        self.assertIn("draft: calls 2 and 2, subagents' 0 and 0, Claude Code 2.1.400: agree", self.lines(made, 0))

    def test_a_stream_that_is_no_run_of_round_4_is_compared_too(self):
        made = self.round()
        made.streams["draft"][made.keep / "one-more.jsonl"] = [*made.stream("draft")]
        lines = self.lines(made, 0)
        self.assertIn(f"one-more: {SAME}: agree", lines)
        self.assertEqual("all 21 runs agree", lines[-1])

    # --- a call that differs (TR-1 A) ---

    def test_a_field_that_differs_is_named(self):
        def other(**new):
            return lambda made: made.main["draft"][2]["message"]["content"][0].update(new)

        def came_back(**new):
            return lambda made: made.main["draft"][3]["message"]["content"][0].update(new)

        for what, change in (("tool", other(name="Grep")), ("input", other(input={"file_path": "private-input"})),
                             ("result", came_back(content="private-result")), ("success", came_back(is_error=True))):
            with self.subTest(what):
                self.differs("draft", f"{SAME}: differs at call 2, Read and {'Grep' if what == 'tool' else 'Read'}, in its "
                             f"{what}", change)

    def test_all_fields_that_differ_in_a_call_are_named(self):
        def change(made):
            made.main["draft"][2]["message"]["content"][0]["id"] = "toolu_x"
            made.main["draft"][3]["message"]["content"][0].update(tool_use_id="toolu_x", content="more")
        self.differs("draft", f"{SAME}: differs at call 2, Read and Read, in its ID, result", change)

    def test_calls_in_another_order_differ_at_the_first(self):
        def change(made):
            events = made.main["draft"]
            made.main["draft"] = events[2:] + events[:2]
        self.differs("draft", f"{SAME}: differs at call 1, Read and Read, in its ID, input, result", change)

    def test_a_call_that_only_one_side_has(self):
        def shorter(made):
            del made.main["draft"][2:]

        def longer(made):
            made.main["draft"] += read("toolu_x", "e.md", "five")
        counts = "subagents' 0 and 0, Claude Code 2.1.358"
        self.differs("draft", f"calls 2 and 1, {counts}: differs at call 2, Read and no call", shorter)
        self.differs("draft", f"calls 2 and 3, {counts}: differs at call 3, no call and Read", longer)

    # --- subagents (TR-2 C) ---

    def test_a_subagents_call_that_differs(self):
        def change(made):
            made.theirs["reads on GitHub"]["a13"][2]["message"]["content"][0]["input"] = {"file_path": "private-input"}
        self.differs("reads on GitHub", "calls 1 and 1, subagents' 2 and 2, Claude Code 2.1.358: differs at call 2 of "
                     "subagent 1, Read and Read, in its input", change)

    def test_a_start_call_with_no_file(self):
        self.differs("reads on GitHub", "calls 1 and 1, subagents' 2 and 0, Claude Code 2.1.358: transcript: 1 start call has "
                     "no subagent's file; differs at call 1 of subagent 1, Read and no call", lambda made: made.theirs.clear())

    def test_a_subagents_file_with_no_start_call(self):
        def change(made):
            made.theirs["draft"] = {"b2": in_subagent("b2", read("toolu_x", "a.md", "one"))}
        self.differs("draft", f"{SAME}: transcript: 1 subagent's file has no start call", change)

    def test_a_subagent_that_the_stream_does_not_have(self):
        def change(made):
            whole = made.stream("reads on GitHub")
            whole[:] = [e for e in whole if not e.get("parent_tool_use_id")]
        self.differs("reads on GitHub", "calls 1 and 1, subagents' 0 and 2, Claude Code 2.1.358: differs at call 1 of "
                     "subagent 1, no call and Read", change)

    # --- what can't be compared (TR-3 A) ---

    def test_no_transcript(self):
        self.differs("draft", "calls 2 and none, subagents' 0 and none, Claude Code 2.1.358: no transcript",
                     lambda made: made.left_out.add("draft"))

    def test_a_transcript_that_is_there_twice(self):
        made = self.round()
        save(made.transcripts / "a-copy", made.main["draft"], session=made.sessions["draft"])
        self.assertIn("draft: calls 2 and none, subagents' 0 and none, Claude Code 2.1.358: 2 transcripts", self.lines(made, 1))

    def test_lines_that_cannot_be_read(self):
        self.differs("draft", f"{SAME}: transcript: 1 line can't be read",
                     lambda made: made.main["draft"].insert(0, "{private-message"))
        self.differs("draft", f"{SAME}: stream: 2 lines can't be read",
                     lambda made: made.stream("draft").extend([{"no": "type"}, {"type": "user"}]))

    def test_a_stream_that_is_not_json(self):
        self.differs("draft", "calls none and none, subagents' none and none, Claude Code unknown: the stream can't be read",
                     lambda made: made.stream("draft").insert(1, "{private-message"))

    def test_an_id_that_two_calls_have(self):
        def change(made):
            made.stream("draft")[3]["message"]["content"][0]["id"] = "toolu_6a"
            made.main["draft"][2]["message"]["content"][0]["id"] = "toolu_6a"
            for events in (made.stream("draft")[4:5], made.main["draft"][3:4]):
                events[0]["message"]["content"][0]["tool_use_id"] = "toolu_6a"
        self.differs("draft", f"{SAME}: stream: 1 call has the ID of another call; transcript: 1 call has the ID of another "
                     "call", change)

    def test_a_stream_that_names_no_session(self):
        self.differs("draft", "calls 1 and none, subagents' 0 and none, Claude Code unknown: the stream names no session",
                     lambda made: made.stream("draft").__delitem__(slice(0, 2)))

    # --- the resumed run (TR-4 A) ---

    def test_two_streams_of_different_sessions(self):
        def change(made):
            made.streams["resumed"][made.keep / "resumed-resume.jsonl"][0]["session_id"] = "another-session"
        self.differs("resumed", "calls 3 and none, subagents' 0 and none, Claude Code 2.1.358: the streams name 2 sessions",
                     change)

    def test_the_resume_comes_second(self):
        def change(made):
            first, second = made.streams["resumed"]
            files = made.streams["resumed"]
            files[first], files[second] = files[second], files[first]
        self.differs("resumed", "calls 3 and 3, subagents' 0 and 0, Claude Code 2.1.358: differs at call 1, Read and Read, in "
                     "its ID, input, result", change)

    # --- the whole of round 4 (TR-5 A) ---

    def test_a_run_with_no_stream(self):
        self.differs("draft", "no stream", lambda made: made.streams["draft"].clear())

    def test_no_stream_of_the_repeat(self):
        made = self.round()
        for name in ("good intake 1, the repeat", "edited copy, the repeat"):
            made.streams[name].clear()
        lines = self.lines(made, 1)
        self.assertEqual(["the repeat: no stream", "1 of 19 runs doesn't agree"], lines[-2:])

    def test_two_runs_that_do_not_agree(self):
        made = self.round()
        made.left_out |= {"draft", "relaxed"}
        self.assertEqual("2 of 20 runs don't agree", self.lines(made, 1)[-1])

    def test_a_folder_that_is_not_there(self):
        made = self.round()
        made.save()
        for at, name in enumerate(("KEEP", "KEEP-REPEAT", "TRANSCRIPTS")):
            folders = [made.keep, made.repeat, made.transcripts]
            folders[at] = made.keep / "nowhere"
            with self.subTest(name):
                done = self.compare(*folders)
                self.assertEqual((2, f"{name} isn't a folder\n"), (done.returncode, done.stdout))


if __name__ == "__main__":
    unittest.main()
