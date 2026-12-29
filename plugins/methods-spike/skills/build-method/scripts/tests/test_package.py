# SPDX-License-Identifier: FSL-1.1-ALv2
"""Structure tests for the methods-spike plugin.

Each guards something that breaks silently: a rule file nothing names never loads, a head
that grows too long is cut at compaction, and an unanchored part is missed at the split.
"""

import json
import re
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[4]
BUILD = PLUGIN / "skills" / "build-method"
RULES = BUILD / "rules"
HEAD = BUILD / "SKILL.md"

# Claude Code re-attaches the first 5,000 tokens of a skill after compaction. Three
# characters per token is a cautious rate for English text.
HEAD_MAX = 15_000

COMMON_AT_START = {
    "common/process-overview.md",
    "common/session-continuity.md",
    "common/content-validation.md",
    "common/question-format-guide.md",
    "common/artifact-durability.md",
}
BEGIN = re.compile(r"^\s*<!-- soorma:begin id=([a-z0-9-]+) kind=(architecture|convention|history) -->$")
END = re.compile(r"^\s*<!-- soorma:end id=([a-z0-9-]+) -->$")
IN_FENCE = re.compile(
    r'^\s*<!-- soorma:in-fence id=([a-z0-9-]+) kind=(architecture|convention|history) text="(.+)" -->$'
)
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")


def read(path):
    return path.read_text(encoding="utf-8")


def rule_files():
    return {str(p.relative_to(RULES)): p for p in sorted(RULES.rglob("*.md"))}


def start_list():
    """The rule files SKILL.md's "Load at workflow start" section lists, in order."""
    section = re.search(r"^## Load at workflow start$(.*?)^## ", read(HEAD), re.M | re.S).group(1)
    return re.findall(r"^ *(?:\d+\.|-) `COPY/build-method/rules/([^`]+\.md)`", section, re.M)


class Head(unittest.TestCase):
    def test_start_list_is_exactly_the_workflow_start_rules(self):
        opt_ins = {f for f in rule_files() if f.endswith(".opt-in.md")}
        self.assertEqual(5, len(opt_ins))
        expected = {"workflow.md", "common/welcome-message.md"} | COMMON_AT_START | opt_ins
        listed = start_list()
        self.assertEqual(sorted(expected), sorted(listed))

    def test_every_file_the_head_names_goes_into_the_copy(self):
        """base.json says which folder of the plugin each folder of the copy comes from."""
        folders = json.loads(read(PLUGIN / "base.json"))["folders"]
        named = re.findall(r"`COPY/([^`]+\.md)`", read(HEAD))
        self.assertTrue(named)
        for target in named:
            with self.subTest(target=target):
                folder, source = next(pair for pair in folders.items() if target.startswith(f"{pair[0]}/"))
                self.assertTrue((PLUGIN / source / target[len(folder) + 1:]).is_file())

    def test_the_head_says_when_to_read_the_contract(self):
        """The rules point at it from Workspace Detection on (C-3 A), and compaction loses it."""
        parts = {name: body for name, body in re.findall(r"^## (.+?)$(.*?)(?=^## |\Z)", read(HEAD), re.M | re.S)}
        self.assertRegex(parts["Load when a stage starts"], r"(?m)^\| Workspace Detection[^|]*\| `COPY/contract/contract\.md` \|$")
        self.assertIn("`COPY/contract/contract.md`", parts["After compaction or a resume"])
        self.assertNotIn("contract.md", parts["Load at workflow start"])

    def test_the_head_says_when_to_read_an_adapter(self):
        """J-4 A: before the first commit message, other text for a code host, or a capability, and after compaction."""
        parts = {name: body for name, body in re.findall(r"^## (.+?)$(.*?)(?=^## |\Z)", read(HEAD), re.M | re.S)}
        for adapter in ("github", "manual"):
            with self.subTest(adapter=adapter):
                self.assertRegex(parts["Load when a stage starts"], rf"(?m)^\| [^|]+ \| `COPY/adapters/{adapter}\.md` \|$")
        when = " ".join(parts["Load when a stage starts"].split())
        for moment in ("first commit message", "other text for a code host", "first use of a capability"):
            self.assertIn(moment, when)
        self.assertIn("adapter", parts["After compaction or a resume"])
        self.assertNotIn("adapter", parts["Load at workflow start"])

    def test_the_head_sends_the_session_to_no_rules_but_the_copys(self):
        head = read(HEAD)
        self.assertNotIn("](rules/", head)
        self.assertNotIn("${CLAUDE_SKILL_DIR}", head)
        self.assertEqual([], re.findall(r"(?<!COPY/build-method/)\brules/\S*", head))

    def test_the_head_does_not_say_where_the_copy_is(self):
        """O-1 A. It can be outside the plugin or inside it, and the index names it."""
        head = " ".join(read(HEAD).split())
        self.assertIn("in the assembled copy, whose folder the methods index names.", head)
        self.assertNotRegex(head, "(?i)(outside|inside|in|within|beside) (this|the) plugin(?!'s README)")

    def test_the_head_states_none_of_the_names_that_an_organization_sets(self):
        """T-1 A. They are in the index. The third party's repository only looks like one of them."""
        self.assertEqual(["awslabs/aidlc-workflows"], re.findall(r"(?i)[\w/.-]*ai[ _-]?dlc[\w/.-]*", read(HEAD)))

    def test_head_fits_what_compaction_keeps(self):
        self.assertLess(len(read(HEAD)), HEAD_MAX)


class Rules(unittest.TestCase):
    def test_all_source_files_are_there(self):
        self.assertEqual(39, len(rule_files()))  # 38 rule files and the entry file

    def test_no_rule_file_is_unreachable(self):
        files = rule_files()
        texts = {name: read(path) for name, path in files.items()}
        head = read(HEAD)
        for name in files:
            base = name.rsplit("/", 1)[-1]
            others = [head] + [t for n, t in texts.items() if n != name]
            opt_in = name[:-3] + ".opt-in.md"  # full extension rules follow from the opt-in file
            with self.subTest(rule=name):
                self.assertTrue(opt_in in files or any(base in t for t in others))

    def test_each_file_marks_license_and_third_party_source(self):
        for name, path in rule_files().items():
            with self.subTest(rule=name):
                lines = read(path).splitlines()
                self.assertEqual("<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->", lines[0])
                self.assertIn("awslabs/aidlc-workflows (MIT-0)", lines[1])

    def test_templates_ask_for_a_relative_workspace_root(self):
        """An absolute path would put the user's own folders in a committed state file."""
        asked = []
        for name, path in rule_files().items():
            for n, line in enumerate(read(path).splitlines(), start=1):
                if field := re.match(r"\s*- \*\*Workspace Root\*\*: (.+)", line):
                    asked.append(name)
                    with self.subTest(rule=f"{name}:{n}"):
                        self.assertRegex(field.group(1), r"^\[Relative path")
        self.assertTrue(asked, "no template has a Workspace Root")


class Anchors(unittest.TestCase):
    def scan(self, name, text, ids):
        """Check one file's anchors; return its lines outside any anchor."""
        outside, inside, fence, pending = [], None, None, []
        for n, line in enumerate(text.splitlines(), start=1):
            where = f"{name}:{n}"
            mark = FENCE.match(line)
            opening = mark and fence is None
            closing = mark and fence and mark.group(1).startswith(fence) and line.strip() == mark.group(1)
            if opening:
                fence = mark.group(1)
            begin, end, note = BEGIN.match(line), END.match(line), IN_FENCE.match(line)
            if "<!-- soorma:" in line:
                self.assertTrue(begin or end or note, f"{where}: malformed anchor")
                self.assertIsNone(fence, f"{where}: an anchor inside a fence reaches the user's file")
            if begin or note:
                anchor = (begin or note).group(1)
                self.assertNotIn(anchor, ids, f"{where}: anchor id used twice")
                ids.add(anchor)
            if begin:
                self.assertIsNone(inside, f"{where}: nested anchor")
                inside = begin.group(1)
            elif end:
                self.assertEqual(inside, end.group(1), f"{where}: end without its begin")
                inside = None
            elif note:
                pending.append([note.group(3), where])
            else:
                hit = [p for p in pending if fence and p[0] in line]
                for p in hit:
                    pending.remove(p)
                if not inside and not hit:
                    outside.append((where, line))
            if closing:
                fence = None
                self.assertEqual([], pending, f"{where}: in-fence text not found in the fence")
        self.assertIsNone(inside, f"{name}: anchor never ends")
        self.assertEqual([], pending, f"{name}: in-fence anchor with no fence")
        return outside

    def test_anchors_are_well_formed_and_hold_every_soorma_line(self):
        ids = set()
        paths = [*rule_files().items(), ("SKILL.md", HEAD)]
        for name, path in paths:
            with self.subTest(file=name):
                for where, line in self.scan(name, read(path), ids):
                    self.assertNotIn("soorma", line.lower(), f"{where}: soorma part outside an anchor")
        self.assertTrue(ids)


class Plugin(unittest.TestCase):
    def test_no_instruction_file_ships(self):
        names = {"CLAUDE.md", "CLAUDE.local.md", "AGENTS.md"}
        self.assertEqual([], [p for p in PLUGIN.rglob("*") if p.name in names])

    def test_descriptions_say_only_when_named(self):
        for skill in ("build-method", "specification-method"):
            with self.subTest(skill=skill):
                text = read(PLUGIN / "skills" / skill / "SKILL.md")
                description = re.search(r"^description: (.+)$", text, re.M).group(1)
                self.assertIn("Use only when", description)
                self.assertIn("Never infer it", description)

    def test_the_build_methods_description_is_the_decided_one(self):
        """P-2 A: an organization can't set this text, so it sends the session to the index for the name."""
        self.assertIn(
            "\ndescription: The build method, which takes a change through inception and construction in a code repository. "
            "Use only when the user or the session's opening message names the build method, the name that the methods index "
            "gives for it, or this skill. Never infer it from a request to build, fix, design or plan something.\n",
            read(HEAD))

    def test_neither_skill_points_into_the_other(self):
        for skill, other in (("build-method", "specification-method"), ("specification-method", "build-method")):
            for path in (PLUGIN / "skills" / skill).rglob("*.md"):
                with self.subTest(file=path.name):
                    self.assertNotRegex(read(path), rf"{other}/(SKILL|rules)")


if __name__ == "__main__":
    unittest.main()
