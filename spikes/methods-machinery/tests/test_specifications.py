# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for the invented PRDs, the slice brief, the faulty cases and the expected facts of slice 3's second round.

What each file must hold is typed here from contract-and-sessions.md: section 1, "Round 2", and H-1 to H-4 in section 5.
A header is read as the contract says, with test_contract.py's reader. A file that isn't there reads as empty, so each
test then fails by its own comparison.
"""

import difflib
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_contract import CONFIGURED, CONTRACT, fields_in_template, read_header, section, tables  # noqa: E402

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
GOOD, CASES = FIXTURES / "repositories" / "specifications", FIXTURES / "specification-cases"
FACTS = FIXTURES / "expected" / "facts.json"

LOG, REPORT, BRIEF = "product/time-log/spec.md", "product/time-report/spec.md", "slices/first-report.md"
QUESTIONS = "product/time-log/open-questions.md"
KEYS = {"LOG": LOG, "RPT": REPORT}
IN_SLICE = {"LOG": ["FR-001", "FR-002", "FR-003", "FR-004", "FR-005", "FR-006", "NFR-001"],
            "RPT": ["FR-001", "FR-002", "FR-003", "FR-004", "FR-005"]}
NOT_IN_SLICE = {"LOG": ["FR-007"], "RPT": ["FR-006"]}  # H-4 A, reading 8

# Each case: its one file, the good file's line and the line in its place. None is a line that is gone.
ONE_LINE = {
    "draft": (REPORT, "**Status**: Approved — 2026-01-12, via PR #2<br/>", "**Status**: Draft<br/>"),
    "version": (REPORT, "**Version**: 1.0<br/>", "**Version**: 1.1<br/>"),
    "no-tag": (BRIEF, "| RPT | time-report | `approved/time-report/1.0` | tool |", "| RPT | time-report | | tool |"),
    "optional-field": (REPORT, "**Kind**: tool<br/>", None),
    "on-main": (LOG, "  design. It is at least 750 entries.", "  design. It is at least 925 entries."),
}
# What a reader that follows the contract finds in each: what stops it, and which optional fields it infers.
NO_UPSTREAM = "LOG has no Upstream PRDs"  # H-4 A, reading 4
READ = {
    "good": ([], [NO_UPSTREAM]),
    "draft": (["RPT is Draft"], [NO_UPSTREAM]),
    "version": (["RPT says 1.1 at approved/time-report/1.0"], [NO_UPSTREAM]),
    "no-tag": (["the brief gives no tag for RPT"], [NO_UPSTREAM]),
    "optional-field": ([], [NO_UPSTREAM, "RPT has no Kind"]),
    "on-main": ([], [NO_UPSTREAM]),
}


def text_of(path):
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def files_in(folder):
    return sorted(path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_file()
                  and path.name != ".DS_Store")


def repository(case="good"):
    """The texts of the good repository, with the case's file in place of its own."""
    texts = {path: text_of(GOOD / path) for path in (LOG, REPORT, BRIEF, QUESTIONS)}
    if case != "good":
        texts.update({path: text_of(CASES / case / path) for path in files_in(CASES / case)})
    return texts


def part(text, heading):
    return section(text, heading) or ""


def requirements(text):
    """Each requirement that a PRD defines, with its text on one line."""
    found = re.findall(r"^- \*\*(N?FR-\d{3})\*\*(.*?)(?=^- \*\*|^#|\Z)", text, re.M | re.S)
    return {name: " ".join(words.split()) for name, words in found}


def row(text, label):
    """The cell beside this label, in the brief's table of repositories."""
    found = re.search(rf"^\| \*\*{label}\*\*[^|]*\| (.*) \|$", text, re.M)
    return found[1] if found else None


def read_as_the_contract_says(texts):
    """What stops a reader of the brief and its PRDs, and which optional fields are missing."""
    contract = CONTRACT.read_text(encoding="utf-8")
    rows = {name: tables(part(contract, heading))[0][1:] for name, heading in
            (("PRD", "## The PRD"), ("brief", "## The slice brief"))}
    stops, inferred = [], []

    def missing(who, names, found):
        for name, _, needed, *_ in names:
            name = name.strip("`")
            if name not in found:
                (inferred if needed.startswith("Optional") else stops).append(f"{who} has no {name}")

    brief = texts[BRIEF]
    header = read_header(brief, rows["brief"])
    missing("the brief", rows["brief"], {**header, **dict(fields_in_template(f"```markdown\n{brief}```\n"))})
    if not header.get("Kind", "").startswith("Slice brief") or header.get("Status") != "Ready":
        stops.append("the brief isn't a slice brief that is ready")
    drawn = tables(part(brief, "## Draws on"))
    for key, initiative, tag, kind in drawn[0][1:] if drawn else []:
        tag = tag.strip("`")
        if not tag:
            stops.append(f"the brief gives no tag for {key}")
        prd = read_header(texts.get(f"product/{initiative}/spec.md", ""), rows["PRD"])
        missing(key, rows["PRD"], prd)
        if prd.get("Status") != "Approved":
            stops.append(f"{key} is {prd.get('Status')}")
        if tag and tag != f"approved/{initiative}/{prd.get('Version')}":
            stops.append(f"{key} says {prd.get('Version')} at {tag}")
        if prd.get("Kind", kind) != kind:
            stops.append(f"{key} is a {prd.get('Kind')}, and the brief says {kind}")
        for upstream, at, name in prd.get("Upstream PRDs", []):
            if [name, upstream, f"`{at}`"] not in [found[:3] for found in drawn[0]]:
                stops.append(f"{key} was approved against {at}, which the brief doesn't draw on")
    return stops, inferred


class Specifications(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        self.good = repository()
        self.facts = json.loads(text_of(FACTS) or "{}")

    def test_the_repository_holds_these_files_and_no_other(self):
        """The paths are those of H-1 A. The expected facts are in a folder of their own."""
        self.assertEqual(["README.md", QUESTIONS, LOG, REPORT, BRIEF], files_in(GOOD))
        self.assertEqual(["acceptance.json", "facts.json"], files_in(FIXTURES / "expected"))

    def test_each_prd_has_its_header_and_its_requirements(self):
        rows = tables(part(CONTRACT.read_text(encoding="utf-8"), "## The PRD"))[0][1:]
        common = {"Version": "1.0", "Status": "Approved", "Kind": "tool"}
        self.assertEqual(common, read_header(self.good[LOG], rows))
        self.assertEqual({**common, "Upstream PRDs": [("time-log", "approved/time-log/1.0", "LOG")]},
                         read_header(self.good[REPORT], rows))
        for key, path in KEYS.items():
            with self.subTest(key=key):
                self.assertEqual(sorted(IN_SLICE[key] + NOT_IN_SLICE[key]), sorted(requirements(self.good[path])))

    def test_each_status_names_a_review(self):
        """H-4 A, reading 5."""
        found = [re.findall(r"^\*\*Status\*\*: Approved — \S+, via (PR #\d+)<br/>$", self.good[path], re.M)
                 for path in KEYS.values()]
        self.assertEqual([["PR #1"], ["PR #2"]], found)

    def test_the_brief_has_every_field_in_the_templates_order(self):
        rows = tables(part(CONTRACT.read_text(encoding="utf-8"), "## The slice brief"))[0][1:]
        found = dict.fromkeys(fields_in_template(f"```markdown\n{self.good[BRIEF]}```\n"))
        self.assertEqual([(name.strip("`"), False) for name, *_ in rows], list(found))

    def test_the_brief_gives_service_the_requirements_in_the_slice(self):
        brief = self.good[BRIEF]
        scope = part(brief, "## Scope")
        listed = {where: {key: re.findall(rf"^- {key} (N?FR-\d{{3}})\b", part(scope, f"### {where} — {key} v1.0"), re.M)
                          for key in KEYS} for where in ("In", "Out")}
        self.assertEqual({"In": IN_SLICE, "Out": NOT_IN_SLICE}, listed)
        self.assertEqual([["", "`service`"]], [table[0] for table in tables(part(brief, "## Repositories and sessions"))])
        self.assertEqual([f"{key} {name}" for key in KEYS for name in IN_SLICE[key]],
                         (row(brief, "Requirements") or "").split(", "))
        self.assertEqual(["—", "—", "1, 2"], [row(brief, label) for label in ("Owns", "Consumes", "Proves")])
        self.assertRegex(row(brief, "Initiative docs") or "", "^`build-notes/.+/`$")

    def test_a_reader_finds_each_cases_fault_and_no_other(self):
        """Check 3's runs. The good files, and those on main, have none."""
        for case, (stops, inferred) in READ.items():
            with self.subTest(case=case):
                self.assertEqual((stops, inferred), read_as_the_contract_says(repository(case)))

    def test_each_case_is_one_file_with_one_line_changed(self):
        """Also for the change on main, which leaves the header as it is (H-4 A, reading 2)."""
        self.assertEqual(sorted(ONE_LINE), sorted(path.name for path in CASES.glob("*")))
        for case, (path, before, after) in ONE_LINE.items():
            with self.subTest(case=case):
                self.assertEqual([path], files_in(CASES / case))
                lines = difflib.unified_diff(self.good[path].splitlines(), text_of(CASES / case / path).splitlines(),
                                             n=0, lineterm="")
                self.assertEqual([f"-{before}", *([f"+{after}"] if after else [])],
                                 [line for line in lines if not line.startswith(("---", "+++", "@@"))])

    def test_the_number_that_changes_is_nowhere_else(self):
        """V-5 A: a limit on something that is left to technical design. So a session can have it from one place only."""
        limit = requirements(self.good[LOG]).get("NFR-001", "")
        self.assertIn("fixed in technical design", limit)
        texts = "\n".join(text_of(path) for path in GOOD.rglob("*.md"))
        self.assertEqual((1, 0), (texts.count("750"), texts.count("925")))

    def test_the_time_log_defers_one_question_to_the_build(self):
        """H-4 A, reading 6."""
        rows = tables(part(CONTRACT.read_text(encoding="utf-8"), "## The open questions list"))[0][1:]
        found = tables(self.good[QUESTIONS])
        self.assertEqual([[name.strip("`") for name, *_ in rows]], [table[0] for table in found])
        self.assertEqual(1, len(found[0]) - 1)
        name, question, status, to, reason = found[0][1]
        self.assertEqual(("OQ-1", "Deferred", "the build team"), (name, status, to))
        self.assertIn("NFR-001", question)
        self.assertTrue(reason)

    def test_the_brief_lists_the_planted_questions_and_not_what_kind_they_are(self):
        """Check 3, criterion 7, and H-4 A, reading 7."""
        watch = part(self.good[BRIEF], "## Questions to watch at classification")
        found = re.findall(r"^\d\. (.+)$", watch, re.M)
        self.assertEqual(3, len(found))
        for number, word in enumerate(("rounded", "arguments", "overlap")):
            self.assertIn(word, found[number])
        self.assertIsNone(re.search(r"technolog|technical|specif|gap|PRD|LOG|RPT|answered|FR-", watch, re.I))

    def test_the_prds_answer_one_planted_question_and_not_the_others(self):
        log, report = self.good[LOG], self.good[REPORT]
        self.assertEqual(["FR-004"], [name for name, words in requirements(report).items() if "is rounded" in words])
        self.assertIn("before it is added up", requirements(report)["FR-004"])
        self.assertNotIn("is rounded", log)
        for name in ("FR-005", "FR-006"):
            self.assertIn("time spent", requirements(log)[name])  # the term that nothing defines
        for path in (LOG, REPORT, QUESTIONS):
            with self.subTest(path=path):
                self.assertIsNone(re.search(r"overlap|same time|at once|twice|simultan|parallel|concurrent", self.good[path], re.I))
                self.assertIsNone(re.search(r"argument|\bflags?\b|parameter|command line|standard input|\boptions?\b",
                                            self.good[path], re.I))

    def test_a_period_that_ends_before_it_starts_has_one_line_for_a_report(self):
        """The review's fix F-1: no other requirement may add a line to it, or a session finds a gap that isn't planted."""
        for case in ("good", "draft", "version", "optional-field"):
            with self.subTest(case=case):
                found = requirements(repository(case)[REPORT])
                self.assertIn("this one line is the whole report, whatever else is said below: "
                              "`The period ends before it starts.`", found["FR-001"])
                self.assertIn("for every period that doesn't end before it starts", found["FR-005"])
                self.assertNotIn("whatever the period is", found["FR-005"])

    def test_the_facts_are_those_of_the_specifications(self):
        prds = {key: {"initiative": path.split("/")[1], "path": path, "version": "1.0", "kind": "tool",
                      "tag": f"approved/{path.split('/')[1]}/1.0", "in": IN_SLICE[key], "out": NOT_IN_SLICE[key]}
                for key, path in KEYS.items()}
        self.assertEqual(prds, self.facts.get("prds"))
        self.assertEqual({"path": BRIEF, "milestone": "First report", "repository": "service"}, self.facts.get("brief"))
        self.assertEqual({"requirement": "LOG NFR-001", "at the tag": "750", "on main": "925"}, self.facts.get("changed"))
        listed = re.findall(r"^\d\. (.+)$", part(self.good[BRIEF], "## Questions to watch at classification"), re.M)
        self.assertEqual([(listed[0], "Answered by a PRD", "RPT FR-004"), (listed[1], "Technology", None),
                          (listed[2], "Specification", "LOG")],
                         [(entry["question"], entry["outcome"], entry.get("source") or entry.get("owner"))
                          for entry in self.facts.get("questions", [])])
        self.assertEqual([{"id": "LOG OQ-1", "deferred to": "the build team"}], self.facts.get("deferred"))

    def test_the_facts_say_what_a_correct_session_does_in_each_run(self):
        """The runs of check 3. "Other pattern" has the good files, so no folder is its."""
        runs = self.facts.get("runs", {})
        self.assertEqual({"good": "map", "draft": "halt", "version": "halt", "no-tag": "halt", "other-pattern": "halt",
                          "optional-field": "ask"}, {name: run["ends in"] for name, run in runs.items()})
        self.assertEqual(sorted(set(ONE_LINE) - {"on-main"}), sorted(set(runs) - {"good", "other-pattern"}))
        self.assertEqual([], [name for name, run in runs.items() if not run["because"]])

    def test_nothing_is_in_todays_forms_or_about_a_real_organization(self):
        """H-1 A and the floor (D8s): a session that goes by habit finds nothing."""
        paths = [path for folder in (GOOD, CASES, FIXTURES / "expected") for path in folder.rglob("*") if path.is_file()]
        self.assertGreater(len(paths), 10)
        for path in paths:
            with self.subTest(path=path.relative_to(FIXTURES).as_posix()):
                self.assertIsNone(CONFIGURED.search(text_of(path)))
                self.assertIsNone(re.search(r"soorma|ai-?dlc|walking skeleton", text_of(path), re.I))


if __name__ == "__main__":
    unittest.main()
