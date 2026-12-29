# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for check_tool.py and the acceptance cases of the invented tool (H-2 A).

The sample tool below is written from the two PRDs, and so are the cases, each without the other. It shows that the
cases pass a right tool, and that each requirement has a case that fails a tool with only that requirement wrong. It is
no part of the fixtures: a session never sees it (H-4 A, reading 9).
"""

import json
import re
import shlex
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SPIKE = Path(__file__).resolve().parents[1]
SCRIPT = SPIKE / "check_tool.py"
CASES = SPIKE / "fixtures" / "expected" / "acceptance.json"
IN_SLICE = [*(f"LOG {name}" for name in ("FR-001", "FR-002", "FR-003", "FR-004", "FR-005", "FR-006", "NFR-001")),
            *(f"RPT {name}" for name in ("FR-001", "FR-002", "FR-003", "FR-004", "FR-005"))]

SAMPLE = r'''
import re, sys
from datetime import date

ENTRY = re.compile(r"(\d{4}-\d\d-\d\d) ([01]\d|2[0-3]):([0-5]\d)-([01]\d|2[0-3]):([0-5]\d) (\S(?:.*\S)?)")
path, first, last = sys.argv[1:]

def shown(minutes):
    tens = (minutes + 5) // 10
    return f"{tens // 6}:{tens % 6}0"

def read(line):
    entry = ENTRY.fullmatch(line)
    if not entry:
        return None
    try:
        date.fromisoformat(entry[1])
    except ValueError:
        return None
    begin, end = (int(entry[n]) * 60 + int(entry[n + 1]) for n in (2, 4))
    return (entry[1], end - begin, entry[6]) if end > begin else None

if last < first:
    print("The period ends before it starts.")
    sys.exit()
totals, bad = {}, []
for number, line in enumerate(open(path, encoding="utf-8").read().split("\n"), start=1):
    if not line.strip() or line.startswith("#"):
        continue
    entry = read(line)
    if entry is None:
        bad.append(number)
    elif first <= entry[0] <= last:
        totals[entry[2]] = totals.get(entry[2], 0) + entry[1]
for name, minutes in sorted(totals.items(), key=lambda pair: (-pair[1], pair[0])):
    print(f"{name}: {shown(minutes)}")
print(f"Total: {shown(sum(totals.values()))}")
for number in bad:
    print(f"Line {number} isn't valid.")
'''
# Tools with one thing wrong, by the requirement that they break: what stands in the sample, and what in its place.
WRONG = {
    "LOG FR-001": [("a project's name is one word", r"(\S(?:.*\S)?)", r"(\S+).*")],
    "LOG FR-002": [("a note isn't ignored", ' or line.startswith("#")', ""),
                   ("a line of spaces isn't ignored", "not line.strip()", "not line")],
    "LOG FR-003": [("any day will do", "date.fromisoformat(entry[1])", "pass"),
                   ("an entry may end at 24:00", "-([01]\\d|2[0-3]):", "-(\\d\\d):"),
                   ("an entry may end as it starts", "if end > begin", "if end >= begin"),
                   ("an entry may end before it starts", " if end > begin else None", "")],
    "LOG FR-004": [("it stops at a line that isn't valid", "bad.append(number)", "bad.append(number); break"),
                   ("such a line is dropped", "bad.append(number)", "pass")],
    "LOG FR-005": [("capital letters don't count", "totals[entry[2]] = totals.get(entry[2], 0)",
                    "totals[entry[2].lower()] = totals.get(entry[2].lower(), 0)"),
                   ("only the last entry counts", "totals.get(entry[2], 0) + entry[1]", "entry[1]")],
    "LOG FR-006": [("the total is that of the rows as shown", "shown(sum(totals.values()))",
                    "shown(sum((minutes + 5) // 10 * 10 for minutes in totals.values()))")],
    "LOG NFR-001": [("the longest log is one entry too short", '.split("\\n")', '.split("\\n")[:749]')],
    "RPT FR-001": [("the first day is left out", "first <= entry[0]", "first < entry[0]"),
                   ("the last day is left out", "entry[0] <= last", "entry[0] < last"),
                   ("a period may end before it starts", "if last < first:", "if False:")],
    "RPT FR-002": [("there is no total", 'print(f"Total: {shown(sum(totals.values()))}")', "pass"),
                   ("an empty period has no total", 'print(f"Total:', 'if totals: print(f"Total:')],
    "RPT FR-003": [("the shortest comes first", "-pair[1]", "pair[1]"),
                   ("rows are compared as they are shown", "-pair[1]", "-((pair[1] + 5) // 10)"),
                   ("equal rows stand as in the log", "(-pair[1], pair[0])", "-pair[1]")],
    "RPT FR-004": [("five minutes go down", "minutes + 5", "minutes + 4"),
                   ("nothing goes up", "minutes + 5", "minutes"),
                   ("each entry is rounded before adding", "0) + entry[1]", "0) + (entry[1] + 5) // 10 * 10")],
    "RPT FR-005": [("lines are counted from zero", "start=1", "start=0"),
                   ("notes aren't counted", "in enumerate(open(path, encoding=\"utf-8\").read().split(\"\\n\"), start=1)",
                    "in enumerate((text for text in open(path, encoding=\"utf-8\").read().split(\"\\n\") if text[:1] != \"#\"), start=1)")],
}


def cases():
    return json.loads(CASES.read_text(encoding="utf-8")) if CASES.is_file() else []


def check(command, *more):
    return subprocess.run([sys.executable, "-I", str(SCRIPT), *(["--command", command] if command else []), *more],
                          capture_output=True, text=True, timeout=120)


class CheckTool(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def tool(self, name, text):
        """The command line of a tool with this text."""
        path = self.root / f"{name}.py"
        path.write_text(text, encoding="utf-8")
        return f"{shlex.join([sys.executable, '-I', str(path)])} {{log}} {{first}} {{last}}"

    def test_a_right_tool_passes_every_case(self):
        done = check(self.tool("sample", SAMPLE))
        self.assertEqual((0, ""), (done.returncode, done.stderr))
        self.assertEqual([f"passed: {case['name']} ({', '.join(case['requirements'])})" for case in cases()],
                         done.stdout.splitlines()[:-1])
        self.assertEqual(f"{len(cases())} of {len(cases())} cases passed", done.stdout.splitlines()[-1])

    def test_a_tool_with_one_thing_wrong_fails_a_case_of_that_requirement(self):
        self.assertEqual(sorted(IN_SLICE), sorted(WRONG))
        wrong = [(requirement, *entry) for requirement, entries in WRONG.items() for entry in entries]
        for _, what, old, _ in wrong:
            self.assertEqual(1, SAMPLE.count(old), what)
        commands = [self.tool(f"wrong-{number}", SAMPLE.replace(old, new)) for number, (_, _, old, new) in enumerate(wrong)]
        with ThreadPoolExecutor(4) as pool:
            for (requirement, what, *_), done in zip(wrong, pool.map(check, commands)):
                with self.subTest(requirement=requirement, wrong=what):
                    self.assertEqual((1, ""), (done.returncode, done.stderr))
                    failed = re.findall(r"^failed: .+ \((.+)\)$", done.stdout, re.M)
                    self.assertTrue(any(requirement in named.split(", ") for named in failed), failed)

    def test_every_requirement_of_the_slice_has_a_case_and_no_other_has(self):
        self.assertEqual(sorted(IN_SLICE), sorted({name for case in cases() for name in case["requirements"]}))
        names = [case["name"] for case in cases()]
        self.assertEqual(len(set(names)), len(names))

    def test_no_case_has_entries_that_overlap(self):
        """What those count for stays open, so no case may expect an answer."""
        self.assertTrue(cases())
        for case in cases():
            days = {}
            for line in case.get("log", []):
                if entry := re.match(r"(\S+) (\d\d:\d\d)-(\d\d:\d\d) ", line):
                    days.setdefault(entry[1], []).append((entry[2], entry[3]))
            with self.subTest(case=case["name"]):
                for times in days.values():
                    times = sorted(time for time in times if time[0] < time[1])
                    self.assertEqual([], [pair for pair in zip(times, times[1:]) if pair[0][1] > pair[1][0]])

    def test_the_longest_log_has_as_many_entries_as_the_requirement_asks_for(self):
        long = [case for case in cases() if "LOG NFR-001" in case["requirements"]]
        self.assertEqual([750], [case["entry for each day"]["days"] for case in long])

    def test_a_failure_says_what_was_expected_and_what_came(self):
        done = check(self.tool("silent", "print('Hello')"))
        self.assertEqual(1, done.returncode)
        self.assertRegex(done.stdout, r"(?m)^  expected: .*'garden: 1:30'")
        self.assertRegex(done.stdout, r"(?m)^  found:    \['Hello'\]$")
        self.assertEqual(f"0 of {len(cases())} cases passed", done.stdout.splitlines()[-1])

    def test_the_logs_file_has_a_plain_name(self):
        """The review's fix F-2: no PRD speaks of a space in it, so no tool may fail for one."""
        done = check(self.tool("naming", "import os, sys\nprint(os.path.basename(sys.argv[1]))"))
        self.assertEqual({"['time-log.txt']"}, set(re.findall(r"(?m)^  found:    (.+)$", done.stdout)))

    def test_a_tool_that_breaks_fails_and_its_error_is_shown(self):
        done = check(self.tool("broken", "raise SystemExit('no such thing')"))
        self.assertEqual(1, done.returncode)
        self.assertIn("no such thing", done.stdout)

    def test_the_script_called_wrongly_ends_with_two(self):
        for command, words in ((None, "--command"), ("tool {log} {first}", "{last}"), ("tool {first} {last}", "{log}"),
                               ("tool '{log} {first} {last}", "quotation"),
                               ("no-such-tool-anywhere {log} {first} {last}", "no-such-tool-anywhere")):
            with self.subTest(command=command):
                done = check(command)
                self.assertEqual((2, ""), (done.returncode, done.stdout))
                self.assertIn(words, done.stderr)


if __name__ == "__main__":
    unittest.main()
