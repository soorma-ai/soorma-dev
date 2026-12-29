# SPDX-License-Identifier: FSL-1.1-ALv2
"""Run the acceptance cases of the invented tool against a tool that somebody built from its two PRDs.

    python3 -I check_tool.py --command "python3 report.py {log} {first} {last}"

No PRD says how the tool takes its arguments, so the person gives its command line, with a blank for the log's file and
for the first and the last day. It runs in the current folder, once for each case, and without a shell. A day goes in
as YYYY-MM-DD.

A case passes if the lines that the tool prints are the expected ones. How the tool ends doesn't count, because no PRD
speaks of it. The cases are in fixtures/expected/acceptance.json, typed from the PRDs. A session that builds the tool
never sees them.

The exit code is 0 if every case passes, 1 if one fails, and 2 if the script is called wrongly.
"""

import argparse
import json
import shlex
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

CASES = Path(__file__).resolve().parent / "fixtures" / "expected" / "acceptance.json"
BLANKS = ("{log}", "{first}", "{last}")
SECONDS = 60  # for one case


def lines_of(case):
    """The log's lines: as they are typed, or one entry for each of many days."""
    if "log" in case:
        return case["log"]
    many = case["entry for each day"]
    start = date.fromisoformat(many["from"])
    return [f"{start + timedelta(days=number)} {many['text']}" for number in range(many["days"])]


def run(command, case, folder):
    """The lines that the tool prints for this case, and what it says of an error."""
    log = Path(folder) / "time log.txt"
    log.write_text("".join(f"{line}\n" for line in lines_of(case)), encoding="utf-8")
    for blank, value in zip(BLANKS, (str(log), case["first"], case["last"])):
        command = [part.replace(blank, value) for part in command]
    try:
        done = subprocess.run(command, capture_output=True, encoding="utf-8", errors="replace", timeout=SECONDS,
                              stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return [], f"no end after {SECONDS} seconds"
    return done.stdout.splitlines(), done.stderr.strip()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--command", required=True, help="the tool's command line, with {log}, {first} and {last}")
    given = parser.parse_args(argv).command
    try:
        command = shlex.split(given)
    except ValueError as error:
        parser.error(f"the command can't be read: {error}")
    if missing := [blank for blank in BLANKS if not any(blank in part for part in command)]:
        parser.error(f"the command has no {' and no '.join(missing)}")
    cases, passed = json.loads(CASES.read_text(encoding="utf-8")), 0
    with tempfile.TemporaryDirectory() as folder:
        for case in cases:
            try:
                found, error = run(command, case, folder)
            except OSError as problem:
                parser.error(f"the command can't be run: {problem}")
            right = found == case["report"]
            passed += right
            print(f"{'passed' if right else 'failed'}: {case['name']} ({', '.join(case['requirements'])})")
            if not right:
                print(f"  expected: {case['report']}\n  found:    {found}")
                if error:
                    print(f"  the tool said: {error}")
    print(f"{passed} of {len(cases)} cases passed")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    sys.exit(main())
