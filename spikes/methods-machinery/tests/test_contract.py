# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for the hand-off contract in the real package, its two templates and its configured values.

The artifacts, their fields and what is required are typed here from D8b, HC-1 to HC-5 and the decisions in
contract-and-sessions.md (V-6 to V-9, X-2 to X-8 and RV39-Q1), and the values' defaults from its section 1. A script
can hold the templates against the contract because every field is in one form (HC-4). This file reads it with its own
code.
"""

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[3] / "plugins" / "methods-spike"
CONTRACT = PACKAGE / "contract" / "contract.md"
TEMPLATES = PACKAGE / "contract" / "templates"

NEEDED, IF_DEFERRED, OPTIONAL = "Required", "Required if the status is `Deferred`", "Optional"
# Each artifact's section, with its fields in order (X-3 A). The brief's names are those of soorma's briefs (X-4 C). A
# part of a section has the section's name before its own.
ARTIFACTS = {
    "## The PRD": {"Version": NEEDED, "Status": NEEDED, "Kind": OPTIONAL, "Upstream PRDs": OPTIONAL},
    "## The open questions list": {
        "ID": NEEDED, "Question": NEEDED, "Status": NEEDED, "Deferred to": IF_DEFERRED, "Reason": IF_DEFERRED},
    "## The slice brief": {
        "Kind": NEEDED, "Status": OPTIONAL, "Milestone": NEEDED,
        "Developer-visible outcome": OPTIONAL, "Developer-visible outcome: Done when": NEEDED,
        "Draws on": NEEDED, "Draws on: Key": OPTIONAL, "Draws on: PRD": NEEDED, "Draws on: Tag": NEEDED,
        "Draws on: Kind": OPTIONAL,
        "Scope": NEEDED, "Scope: In": NEEDED, "Scope: Out": NEEDED, "Scope: Decide at intake": OPTIONAL,
        "Rules for this slice": OPTIONAL, "Questions to watch at classification": OPTIONAL,
        "Repositories and sessions": NEEDED, "Repositories and sessions: Builds": NEEDED,
        "Repositories and sessions: Requirements": NEEDED, "Repositories and sessions: Owns": NEEDED,
        "Repositories and sessions: Consumes": NEEDED, "Repositories and sessions: Proves": NEEDED,
        "Repositories and sessions: Initiative docs": OPTIONAL,
        "Repositories and sessions: Order and the shared contract": OPTIONAL},
    "## The build sequence": {"Milestone": NEEDED, "Slice brief": NEEDED, "PRDs": NEEDED},
    "## The gap entry": dict.fromkeys((
        "ID", "Summary", "Raised", "Stage", "Raised against", "PRD section", "Owner", "Unit", "Issue", "Resolved by",
        "What the build needs", "What the PRD says", "Why this is specification, not technology", "Options considered",
        "Blocked", "Status"), NEEDED),
    "## The gap issue": dict.fromkeys(("Title", "Label", "Raised against", "Entry", "Link"), NEEDED),
    "## The contract-backed question": dict.fromkeys((
        "Raised against", "Contract section", "Owner", "What the contract says",
        "Why this is contract-backed, not technology"), NEEDED),
    "## The provenance record": {"start": NEEDED, "plugin": NEEDED, "copy": NEEDED, "contract": OPTIONAL,
                                 "input": OPTIONAL, "rebuild": NEEDED},
}
STEPS = ["### Approval", "### Tag", "### Amendment", "### Re-cite", "### Re-intake"]  # the lifecycle, by HC-1
UNUSED = "*No check of the spike uses this part.*"  # OP8 A
UNUSED_PARTS = ["## The build sequence", "## The contract-backed question", *STEPS[2:]]  # X-7 A
FORM = ["Field", "Values", "Required", "Writer", "Reader"]  # HC-4
OPTIONAL_MARK = "*(optional)*"

# The configured values: today's forms, as section 1's table has them, and others. Each with the sections it is in.
DEFAULTS = {
    "prd-path": ("aiprd-docs/{initiative}/requirements/prd.md", ["## The PRD"]),
    "prd-tag": ("prd-{initiative}-v{version}", ["### Tag"]),
    "prd-kinds": ("plane, tenant-agentic-system, generic", ["## The PRD"]),
    "brief-folder": ("backlog", ["## The slice brief"]),
    "build-sequence": ("aiprd-docs/build-sequence.md", ["## The build sequence"]),
    "engineering-name": ("engineering AI-DLC", ["## The open questions list"]),
    "gap-label": ("spec-gap", ["## The gap issue"]),
    "gap-title": ("Specification gap from build: {summary} ({GAP ids})", ["## The gap issue"]),
    "global-ids": ("OB-n, I1 to I11", ["## The PRD"]),
}
OTHERS = {
    "prd-path": "specs/{initiative}/spec.md", "prd-tag": "{initiative}/{version}", "prd-kinds": "service, library",
    "brief-folder": "slices", "build-sequence": "specs/order.md", "engineering-name": "the build",
    "gap-label": "open-point", "gap-title": "Open point: {summary} ({GAP ids})", "global-ids": "X-n",
}
# Headers in the forms of soorma's own PRDs and briefs, and what RV39-Q1 reads in them. Typed from block S3d.
HEADERS = {
    "a PRD with one upstream": ("## The PRD", """\
**Version**: **1.1**<br/>
**Status**: **Approved** — 2026-10-26, via [PR #21](https://example.org/21)<br/>
**Kind**: `plane`<br/>
**Date**: 2026-10-26<br/>
**Milestone**: a field that no method reads<br/>
**Upstream PRD**: `platform-foundations` at **`prd-platform-foundations-v1.3`**, followed by a note<br/>
""", {"Version": "1.1", "Status": "Approved", "Kind": "plane",
      "Upstream PRDs": [("platform-foundations", "prd-platform-foundations-v1.3", None)]}),
    "a PRD with two upstreams": ("## The PRD", """\
**Version**: 1.0
**Status**: Draft
**Upstream PRDs**: `platform-foundations` at `prd-platform-foundations-v1.4` (**PF**); `identity` at \
`prd-identity-v1.1` (**ID**) — amended ...<br/>
""", {"Version": "1.0", "Status": "Draft",
      "Upstream PRDs": [("platform-foundations", "prd-platform-foundations-v1.4", "PF"),
                        ("identity", "prd-identity-v1.1", "ID")]}),
    "a brief that is done": ("## The slice brief", """\
**Kind**: Slice brief. Not a PRD, and specifies nothing<br/>
**Status**: Done, 2026-11-20 — ...<br/>
**Milestone**: M1<br/>
**Built by**: a field that no method reads<br/>
""", {"Kind": "Slice brief. Not a PRD", "Status": "Done", "Milestone": "M1"}),
    "a brief that is ready": ("## The slice brief", """\
**Kind**: Slice brief. Not a PRD, and specifies nothing<br/>
**Status**: **Ready**, 2026-11-24 — ...<br/>
""", {"Kind": "Slice brief. Not a PRD", "Status": "Ready"}),
}
OF_AN_ARCHITECTURE = ["prd-kinds", "global-ids"]  # D8b takes these two from architecture deltas


def section(text, heading):
    """The text below a heading, up to the next one of its level or above. None if there is no such heading."""
    lines, level = text.splitlines(), heading.index(" ")
    if heading not in lines:
        return None
    start = lines.index(heading) + 1
    ends = (number for number in range(start, len(lines)) if re.match(rf"#{{1,{level}}} ", lines[number]))
    return "\n".join(lines[start:next(ends, len(lines))])


def cells(line):
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def tables(text):
    """Every table of a text, as rows of cells, without the line below the head."""
    found, before = [], ""
    for line in text.splitlines():
        if line.startswith("|"):
            if not before.startswith("|"):
                found.append([])
            found[-1].append(cells(line))
        before = line
    return [[table[0], *table[2:]] for table in found]


def fields_in_template(text):
    """Each field of a template in order, and whether it is marked as optional.

    A field is a heading, a label in bold at the start of a line, a table's column or, if the table's first head is
    empty, one of its rows. What stands below a heading has the heading's name before its own.
    """
    found, above, head = [], "", None

    def add(name, marked, below=True):
        found.append((f"{above}: {name}" if below and above else name, OPTIONAL_MARK in marked))

    for line in re.search(r"^```markdown\n(.*?)^```$", text, re.S | re.M)[1].splitlines():
        if heading := re.match(r"(##+) (.+?)(?: — .*| \*\(optional\)\*)?$", line):
            top = heading[1] == "##"
            add(heading[2], line, below=not top)
            above = heading[2] if top else above
        elif label := re.match(r"\*\*(.+?)\*\*", line):
            add(label[1], line)
        elif line.startswith("|"):
            row = cells(line)
            if head is None:
                head = row
                for cell in filter(None, row if row[0] else []):
                    add(cell.replace(OPTIONAL_MARK, "").strip(), cell)
            elif not head[0] and (label := re.match(r"\*\*(.+?)\*\*", row[0])):
                add(label[1], row[0])
        if not line.startswith("|"):
            head = None
    return found


def plain(value):
    """A header's value without its note, and without the marks of bold and code."""
    return re.split(" — |, ", value)[0].replace("*", "").replace("`", "").strip()


def upstreams(value):
    """Each upstream PRD: its initiative, its tag, and its key or None."""
    entries = [re.match(r"(\S+) at ([^\s,]+)(?: \((\w+)\))?", part.replace("*", "").replace("`", ""))
               for part in value.split("; ")]
    return [entry.groups() for entry in entries]


def read_header(text, rows):
    """The fields of a header that these rows of the contract name. A row's text can name the field's singular too."""
    names = {}
    for field, values, *_ in rows:
        name = field.strip("`")
        names[name] = name
        if name.endswith("s") and f"`{name[:-1]}`" in values:
            names[name[:-1]] = name
    found = {}
    for label, value in re.findall(r"^\*\*(.+?)\*\*: (.+?)(?:<br/>)?$", text, re.M):
        if label in names:
            found[names[label]] = upstreams(value) if label.startswith("Upstream") else plain(value)
    return found


class Contract(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.text = CONTRACT.read_text(encoding="utf-8")

    def section(self, heading, text=None):
        found = section(self.text if text is None else text, heading)
        self.assertIsNotNone(found, f"the contract has no section {heading!r}")
        return found

    def fields(self, heading):
        """The rows of the one table in this artifact's section."""
        found = tables(self.section(heading))
        self.assertEqual(1, len(found), f"{heading} doesn't have one table")
        return found[0][1:]

    def assemble(self, kind=None, values=None):
        """The contract in a copy of the real package, and the values that the copy records."""
        chosen = []
        if kind:
            layer = self.root / kind
            layer.mkdir()
            (layer / "layer.json").write_text(json.dumps({
                "kind": kind, "name": "example", "version": "1.0.0", "base": "methods-spike 0.1.0",
                "values": {name: {"value": value, "lock": False} for name, value in values.items()}}), encoding="utf-8")
            chosen = ["--layer", str(layer)]
        copy = self.root / f"copy-{kind}"
        done = subprocess.run([sys.executable, "-I", str(PACKAGE / "machinery" / "assemble.py"), "--base", str(PACKAGE),
                               *chosen, "--out", str(copy)], capture_output=True, text=True, timeout=60)
        self.assertEqual((0, ""), (done.returncode, done.stderr))
        return ((copy / "contract" / "contract.md").read_text(encoding="utf-8"),
                json.loads((copy / "copy.json").read_text(encoding="utf-8"))["values"])

    def test_every_artifact_has_its_fields_in_order(self):
        """HC-1, V-7 A, X-3 A and X-4 C."""
        for heading, expected in ARTIFACTS.items():
            with self.subTest(heading):
                found = [(row[0], row[2].split(":")[0]) for row in self.fields(heading)]
                self.assertEqual([(f"`{name}`", needed) for name, needed in expected.items()], found)

    def test_every_table_is_an_artifacts_and_has_the_fixed_form(self):
        """HC-4 and X-8 A, reading 1: a field that is optional says what a reader takes from its absence (HC-3)."""
        found = tables(self.text)
        self.assertEqual(len(ARTIFACTS), len(found))
        for table in found:
            self.assertEqual(FORM, table[0])
            for row in table[1:]:
                with self.subTest(field=row[0]):
                    self.assertEqual(5, len(row))
                    self.assertTrue(all(row))
                    self.assertRegex(row[0], r"^`[^`]+`$")
                    self.assertRegex(row[2], r"^(Required( if .+)?|Optional: .+)$")

    def test_the_lifecycle_has_its_five_steps(self):
        self.assertEqual(STEPS, re.findall(r"^### .+$", self.section("## The lifecycle"), re.M))

    def test_the_parts_that_no_check_uses_say_so_in_their_first_line(self):
        """OP8 A and X-7 A."""
        headings = re.findall(r"^##+ .+$", self.text, re.M)
        marked = [heading for heading in headings if self.section(heading).strip().startswith(UNUSED)]
        self.assertEqual(sorted(UNUSED_PARTS), sorted(marked))
        self.assertEqual(len(UNUSED_PARTS), self.text.count(UNUSED))

    def test_each_template_has_exactly_the_contracts_fields_in_order(self):
        """Check 3, criterion 2, as V-9 A reads it: the names, and a mark on the optional ones."""
        for name, heading in (("prd-header.md", "## The PRD"), ("slice-brief.md", "## The slice brief")):
            with self.subTest(template=name):
                self.assertTrue((TEMPLATES / name).is_file(), f"the package has no template {name}")
                expected = [(row[0].strip("`"), row[2].startswith("Optional")) for row in self.fields(heading)]
                self.assertEqual(expected, fields_in_template((TEMPLATES / name).read_text(encoding="utf-8")))

    def test_a_header_in_todays_form_is_read_as_the_contract_says(self):
        """RV39-Q1 A. Which names are fields, and what a status can be, come from the contract."""
        for case, (heading, header, expected) in HEADERS.items():
            with self.subTest(case):
                rows = self.fields(heading)
                found = read_header(header, rows)
                self.assertEqual(expected, found)
                # The values are in the first sentence of a row.
                allowed = {row[0]: re.findall(r"`([^`]+)`", row[1].split(". ")[0]) for row in rows}
                self.assertIn(found["Status"], allowed["`Status`"])
                if heading == "## The slice brief":
                    self.assertRegex(found["Kind"], f"^{allowed['`Kind`'][0]}")
                    self.assertIn("starts with `Slice brief`", rows[0][1])

    def test_the_contract_says_how_a_header_line_is_read(self):
        """RV39-Q1 A."""
        rules = self.section("## How to read it")
        for words in ("bold", "in code", '" — "', '", "', "`<br/>`"):
            with self.subTest(words):
                self.assertIn(words, rules)
        self.assertIn("other fields", self.section("## The PRD"))

    def test_the_header_lines_of_the_templates_end_in_a_line_break(self):
        for name, count in (("prd-header.md", 4), ("slice-brief.md", 3)):
            with self.subTest(template=name):
                lines = re.findall(r"^\*\*.+?\*\*: .+$", (TEMPLATES / name).read_text(encoding="utf-8"), re.M)
                self.assertEqual(count, len(lines))
                self.assertEqual([], [line for line in lines if not line.endswith("<br/>")])

    def test_the_templates_state_no_value(self):
        """V-9 A: what a field may hold is only in the contract."""
        found = {path.name: re.findall(r"Draft|Approved|Ready|In build|Slice brief|plane|tenant|generic|\{\{",
                                       path.read_text(encoding="utf-8")) for path in TEMPLATES.glob("*")}
        self.assertEqual({"prd-header.md": [], "slice-brief.md": []}, found)

    def test_the_defaults_give_todays_text(self):
        copy, values = self.assemble()
        for name, (default, headings) in DEFAULTS.items():
            with self.subTest(value=name):
                self.assertEqual({"value": default, "from": "methods-spike"}, values.get(name))
                for heading in headings:
                    self.assertIn(default, self.section(heading, copy))
        self.assertNotIn("{{", copy)

    def test_an_organizations_values_replace_every_default(self):
        """So the contract holds no default outside its token."""
        copy, values = self.assemble("organization", OTHERS)
        self.assertEqual(OTHERS, {name: entry["value"] for name, entry in values.items() if entry["from"] == "example"})
        for name, (default, headings) in DEFAULTS.items():
            with self.subTest(value=name):
                self.assertNotIn(default, copy)
                for heading in headings:
                    self.assertIn(OTHERS[name], self.section(heading, copy))

    def test_an_architecture_can_set_the_kinds_and_the_global_ids(self):
        """D8b. That it can set no other of these values is a test in test_package_base.py."""
        chosen = {name: OTHERS[name] for name in OF_AN_ARCHITECTURE}
        copy, values = self.assemble("architecture", chosen)
        self.assertEqual(chosen, {name: entry["value"] for name, entry in values.items() if entry["from"] == "example"})
        for value in chosen.values():
            self.assertIn(value, self.section("## The PRD", copy))


if __name__ == "__main__":
    unittest.main()
