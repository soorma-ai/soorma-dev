# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for assemble.py, the plugin's assembly script. They cover reading the inputs, refusing faulty
ones, the text of the copy and its values, and the command that writes the copy.

The inputs are in fixtures/assembly/, written by hand. Each test works on a throwaway copy of the small
base and its three layers. A refusal is compared with the whole list of problems, so a test also fails
when a faulty input is refused for a second reason, or for another one.
"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SPIKE = Path(__file__).resolve().parents[1]
SCRIPT = SPIKE.parents[1] / "plugins" / "methods-spike" / "machinery" / "assemble.py"
FIXTURES = SPIKE / "fixtures" / "assembly"
FAULTY = FIXTURES / "faulty"
UNUSUAL = FIXTURES / "unusual"

spec = importlib.util.spec_from_file_location("assemble", SCRIPT)
assemble = importlib.util.module_from_spec(spec)
sys.modules["assemble"] = assemble
spec.loader.exec_module(assemble)


class Case(unittest.TestCase):
    """The small base and its three layers, in a throwaway folder that a test may change."""

    def setUp(self):
        self.reset()

    def reset(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        shutil.copytree(FIXTURES / "base", self.root / "base")
        shutil.copytree(FIXTURES / "layers", self.root / "layers")
        self.base = self.root / "base"
        self.organisation, self.architecture, self.team = self.layers = [
            self.root / "layers" / kind for kind in ("organisation", "architecture", "team")]

    def read(self, layers=None):
        return assemble.read(self.base, self.layers if layers is None else layers)

    def problems(self):
        try:
            self.read()
        except assemble.Refused as refusal:
            return refusal.problems
        return []

    def add_delta(self, name):
        shutil.copy(FAULTY / "deltas" / name, self.team / "deltas" / name)

    def clear_team(self):
        shutil.rmtree(self.team / "deltas")
        (self.team / "deltas").mkdir()

    def check_deltas(self, cases, alone=False):
        """Each faulty delta, added to the team's own ones or alone there, gives exactly this problem."""
        for name, problem in cases.items():
            with self.subTest(name):
                self.reset()
                if alone:
                    self.clear_team()
                self.add_delta(f"{name}.md")
                self.assertEqual([f"delta example-team/{name}: {problem}"], self.problems())

    def check_rules(self, cases):
        """Each faulty rule file, added to the base on its own, gives exactly this problem."""
        for name, problem in cases.items():
            with self.subTest(name):
                self.reset()
                shutil.copy(FAULTY / "rules" / f"{name}.md", self.base / "rules")
                self.assertEqual([f"base, rules/{name}.md, {problem}"], self.problems())

    def check_files(self, folder, place, cases):
        """Each faulty file, put in this place on its own, gives exactly this problem."""
        for name, problem in cases.items():
            with self.subTest(name):
                self.reset()
                shutil.copy(FAULTY / folder / f"{name}.json", self.root / place)
                self.assertEqual([problem], self.problems())


class Reading(Case):
    def test_the_base_gives_its_name_version_and_sections(self):
        base = self.read().base
        self.assertEqual(("small-methods", "1.0.0"), (base.name, base.version))
        self.assertEqual(
            {"code-tests": "default", "approval-gate": "lock", "commit-style": "default", "review-depth": "default",
             "evidence": "default", "findings": "default", "question-form": "default", "open-questions": "default"},
            {name: section.mode for name, section in base.sections.items()})

    def test_the_base_gives_each_file_at_its_place_in_the_copy(self):
        files = self.read().base.files
        self.assertEqual(["contract/contract.md", "small-method/rules/common/questions.md",
                          "small-method/rules/review.md", "small-method/rules/workflow.md"], list(files))
        self.assertEqual((FIXTURES / "base" / "rules" / "review.md").read_text(encoding="utf-8"),
                         files["small-method/rules/review.md"])

    def test_a_section_says_where_its_text_is(self):
        base = self.read().base
        self.assertIn("question-form", base.sections)
        section = base.sections["question-form"]
        lines = base.files[section.file].split("\n")
        self.assertEqual("<!-- base:begin id=question-form mode=default -->", lines[section.begin])
        self.assertEqual("<!-- base:end id=question-form -->", lines[section.end])

    def test_the_layers_give_their_deltas_in_the_order_of_their_names(self):
        self.assertEqual(
            [("organisation", "example-org", "1.0.0", ["evidence"],
              [("commit-form", "replace", "commit-style"), ("review-notes", "add", "review-depth"),
               ("test-first", "tighten", "code-tests")]),
             ("architecture", "example-services", "2.1.0", ["findings"],
              [("service-findings", "tighten", "findings"), ("service-tests", "add", "code-tests")]),
             ("team", "example-team", "0.3.0", [],
              [("coverage", "tighten", "code-tests"), ("grouped-questions", "replace", "question-form"),
               ("signed-commits", "tighten", "commit-style"), ("slow-tests", "tighten", "code-tests")])],
            [(layer.kind, layer.name, layer.version, layer.locks,
              [(d.name, d.operation, d.target) for d in layer.deltas]) for layer in self.read().layers])

    def test_a_delta_gives_its_text_without_the_header(self):
        texts = {d.name: d.text for layer in self.read().layers for d in layer.deltas}
        self.assertEqual("## Commits\n\nMake one commit for each theme, and say why.\n", texts.get("commit-form"))

    def test_the_list_of_layers_can_have_any_length(self):
        for count in range(4):
            with self.subTest(count):
                inputs = self.read(self.layers[:count])
                self.assertEqual(("small-methods", count), (inputs.base.name, len(inputs.layers)))

    def test_a_layer_can_have_no_deltas_and_a_kind_of_its_own(self):
        shutil.rmtree(self.team / "deltas")
        (self.team / "layer.json").write_text(
            '{"kind": "squad", "name": "example-team", "version": "0.3.0", "base": "small-methods 1.0.0"}', encoding="utf-8")
        self.assertEqual([("squad", 0)], [(layer.kind, len(layer.deltas)) for layer in self.read().layers[2:]])


class Targets(Case):
    """Criterion 3: a delta on a lock, on an unknown anchor, or on text without one."""

    def test_any_delta_on_a_section_the_base_locks_is_refused(self):
        locked = 'section "approval-gate" is locked by small-methods'
        self.check_deltas({"locked-by-base-add": locked, "locked-by-base-tighten": locked,
                           "locked-by-base-replace": locked})

    def test_a_delta_on_a_section_an_upper_layer_locks_is_refused(self):
        self.check_deltas({"locked-by-organisation": 'section "evidence" is locked by example-org',
                           "locked-by-architecture": 'section "findings" is locked by example-services'})

    def test_a_delta_on_an_unknown_section_is_refused(self):
        self.check_deltas({"unknown-section": 'the base has no section "no-such-section"'})

    def test_a_delta_on_text_without_a_base_anchor_is_refused(self):
        self.check_deltas({"heading-words": 'the base has no section "Workflow"',
                           "soorma-part": 'the base has no section "release-note"',
                           "anchor-in-code-block": 'the base has no section "an-example"'})

    def test_a_lock_on_an_unknown_section_is_refused(self):
        self.check_files("layers", "layers/team/layer.json", {
            "unknown-lock": 'layer example-team: locks "no-such-section", but the base has no such section'})


class Replacing(Case):
    """AS1 A, and AS11's second reading."""

    def test_a_replace_on_a_section_an_upper_layer_changed_is_refused_naming_both(self):
        self.check_deltas({
            "replace-tightened": 'replaces section "code-tests", which a layer above changed: '
                                 "example-org/test-first, example-services/service-tests",
            "replace-replaced": 'replaces section "commit-style", which a layer above changed: example-org/commit-form',
            "replace-added": 'replaces section "review-depth", which a layer above changed: example-org/review-notes'},
            alone=True)

    def test_without_the_upper_layers_the_same_replace_is_accepted(self):
        for name in ("replace-tightened", "replace-replaced", "replace-added"):
            with self.subTest(name):
                self.reset()
                self.clear_team()
                self.add_delta(f"{name}.md")
                self.assertEqual([name], [d.name for layer in self.read([self.team]).layers for d in layer.deltas])

    def test_a_replace_beside_another_delta_of_its_layer_is_refused(self):
        self.add_delta("beside-own-replace.md")
        self.assertEqual(['delta example-team/grouped-questions: replaces section "question-form", which its own layer '
                          "also changes: example-team/beside-own-replace"], self.problems())


class Versions(Case):
    """Criterion 5."""

    def test_a_delta_for_another_base_is_refused_naming_both(self):
        self.check_deltas({"older-base": "written for small-methods 0.9.0, but the base is small-methods 1.0.0",
                           "other-base": "written for other-methods 1.0.0, but the base is small-methods 1.0.0"})

    def test_a_layer_for_another_base_is_refused_naming_both(self):
        self.check_files("layers", "layers/team/layer.json", {
            "older-base": "layer example-team: written for small-methods 0.9.0, but the base is small-methods 1.0.0"})

    def test_after_a_base_upgrade_every_layer_and_delta_is_named(self):
        manifest = self.base / ".claude-plugin" / "plugin.json"
        manifest.write_text(manifest.read_text(encoding="utf-8").replace("1.0.0", "1.1.0"), encoding="utf-8")
        places = ["layer example-org", "delta example-org/commit-form", "delta example-org/review-notes",
                  "delta example-org/test-first", "layer example-services", "delta example-services/service-findings",
                  "delta example-services/service-tests", "layer example-team", "delta example-team/coverage",
                  "delta example-team/grouped-questions", "delta example-team/signed-commits",
                  "delta example-team/slow-tests"]
        self.assertEqual([f"{place}: written for small-methods 1.0.0, but the base is small-methods 1.1.0"
                          for place in places], self.problems())


class DeltaFiles(Case):
    def test_a_delta_without_text_is_refused_for_each_operation(self):
        """AS1-Q4 A."""
        self.check_deltas({"empty-add": "has no text", "empty-tighten": "has no text", "empty-replace": "has no text"})

    def test_a_damaged_header_is_refused(self):
        self.check_deltas({
            "no-header": "has no header: its first line isn't ---",
            "open-header": "its header has no closing ---",
            "missing-field": 'its header has no "operation"',
            "unknown-field": 'its header has an unknown field "mode"',
            "repeated-field": 'its header gives "operation" twice',
            "field-without-value": 'its header line "target:" isn\'t "field: value"',
            "unknown-operation": 'unknown operation "remove": it can be add, tighten or replace'})

    def test_anything_else_among_the_deltas_is_refused(self):
        self.add_delta("notes.txt")
        self.add_delta("Bad_Name.md")
        (self.team / "deltas" / "more").mkdir()
        self.assertEqual([f"layer 3 (team), deltas/{name}: not a delta file, which is named like test-first.md"
                          for name in ("Bad_Name.md", "more", "notes.txt")], self.problems())


class LayerFiles(Case):
    def test_a_damaged_layer_file_is_refused(self):
        place = "layer 3 (team), layer.json: "
        self.check_files("layers", "layers/team/layer.json", {
            "misspelled-field": place + 'unknown field "lock"',
            "repeated-field": place + '"locks" is given twice',
            "no-version": place + 'no "version"',
            "locks-not-a-list": place + '"locks" must be a list of section IDs',
            "bad-name": place + '"name" must be lowercase letters, digits and hyphens',
            "bad-version": place + '"version" must be letters and digits, joined by dots, hyphens or plus signs',
            "not-an-object": place + "not a JSON object"})

    def test_two_layers_with_one_name_are_refused(self):
        self.check_files("layers", "layers/team/layer.json", {
            "name-used-above": "layer example-org: two layers have this name"})

    def test_a_missing_or_unreadable_layer_file_is_refused(self):
        (self.team / "layer.json").write_text('{"kind": "team",', encoding="utf-8")
        (self.architecture / "layer.json").unlink()
        self.assertEqual(["layer 2 (architecture), layer.json: missing", "layer 3 (team), layer.json: not valid JSON"],
                         self.problems())


class BaseFiles(Case):
    def test_a_damaged_anchor_is_refused(self):
        cases = {
            "left-open": 'line 5: "extra" has no end',
            "end-without-begin": 'line 6: "extra" ends but never began',
            "other-end": 'line 7: "extra" ends with another ID, "other"',
            "nested": 'line 7: "inner" begins inside "outer"',
            "soorma-part-inside": 'line 7: "extra-part" begins inside "extra"',
            "soorma-left-open": 'line 5: "extra-part" has no end',
            "no-mode": "line 5: damaged anchor: <!-- base:begin id=extra -->",
            "unknown-mode": "line 5: damaged anchor: <!-- base:begin id=extra mode=open -->",
            "not-alone": "line 5: damaged anchor: Some text. <!-- base:begin id=extra mode=default -->",
            "end-in-code-block": 'line 5: "extra" has no end'}
        self.check_rules(cases)

    def test_an_id_used_twice_is_refused_in_both_kinds_of_anchor(self):
        for name, line, anchor in (("id-used-twice", 7, "code-tests"), ("id-of-a-soorma-part", 25, "release-note")):
            with self.subTest(name):
                self.reset()
                shutil.copy(FAULTY / "rules" / f"{name}.md", self.base / "rules")
                self.assertEqual([f'base, rules/workflow.md, line {line}: the ID "{anchor}" is already used in '
                                  f"rules/{name}.md"], self.problems())

    def test_a_damaged_base_file_is_refused(self):
        self.check_files("bases", "base/base.json", {
            "no-folders": 'base, base.json: no "folders"',
            "unknown-field": 'base, base.json: unknown field "folder"',
            "missing-folder": 'base, base.json: the base has no folder "adapters"',
            "folder-outside": 'base, base.json: "../layers" isn\'t a folder inside the base',
            "copy-outside": 'base, base.json: "../contract" isn\'t a folder inside the copy',
            "same-file-twice": "base, rules/common/questions.md: a second file for small-method/common/questions.md"})

    def test_a_base_without_a_version_is_refused(self):
        self.check_files("bases", "base/.claude-plugin/plugin.json", {
            "manifest-without-version": 'base, .claude-plugin/plugin.json: no "version"'})


class HiddenText(Case):
    """RV15-Q2, RV16-Q1 to Q4 and RV16-G1: text that hides a rule from a reader, or fakes a mark."""

    def check_texts(self, cases):
        """Each faulty delta, added to the team's own ones, gives exactly this problem."""
        for name, problem in cases.items():
            with self.subTest(name):
                self.reset()
                self.add_delta(f"{name}.md")
                self.assertEqual([f"delta example-team/{name}, {problem}"], self.problems())

    def check_late_lock(self, name):
        """The locked section at the end of this unusual rule file is read, and a delta on it is refused."""
        shutil.copy(UNUSUAL / "rules" / f"{name}.md", self.base / "rules")
        delta = (FAULTY / "deltas" / "locked-by-base-replace.md").read_text(encoding="utf-8")
        (self.team / "deltas" / "late.md").write_text(delta.replace("approval-gate", "late-lock"), encoding="utf-8")
        self.assertEqual(['delta example-team/late: section "late-lock" is locked by small-methods'], self.problems())

    def test_a_code_block_left_open_is_refused_in_the_base(self):
        self.check_rules({"open-code-block": "line 7: a code block opens and never closes",
                          "open-code-block-in-list": "line 5: a code block opens and never closes"})

    def test_a_comment_left_open_is_refused_in_the_base(self):
        self.check_rules({"open-comment": "line 5: a comment opens and never closes"})

    def test_an_anchor_in_an_open_comment_is_refused_in_the_base(self):
        self.check_rules({"anchor-in-comment": "line 7: a base: anchor inside the comment that opens on line 5"})

    def test_a_comment_or_anchor_in_inline_code_is_refused_in_the_base(self):
        quoted = 'line 5: "<!--" in inline code: only a closed code block can quote it'
        self.check_rules({"anchor-in-inline-code": quoted, "comment-in-inline-code": quoted})

    def test_a_delta_mark_is_refused_in_the_base(self):
        self.check_rules({"delta-mark": "line 5: a delta: mark, which only the script may write"})

    def test_an_indented_base_anchor_is_refused(self):
        self.check_rules({
            "indented-begin": "line 6: indented anchor: <!-- base:begin id=extra mode=default -->",
            "indented-end": "line 7: indented anchor: <!-- base:end id=extra -->"})

    def test_a_fence_inside_a_comment_hides_no_locked_section(self):
        self.check_late_lock("fence-in-comment")

    def test_a_code_block_after_a_list_mark_hides_no_locked_section(self):
        self.check_late_lock("fence-after-list-mark")

    def test_a_shorter_fence_does_not_close_a_longer_one(self):
        self.check_late_lock("fence-inside-a-longer-one")

    def test_a_code_block_after_a_quote_mark_can_quote_an_anchor(self):
        self.check_late_lock("fence-after-quote-mark")

    def test_a_code_block_left_open_is_refused_in_a_delta(self):
        self.check_texts({"open-code-block": "line 9: a code block opens and never closes",
                          "open-code-block-in-quote": "line 9: a code block opens and never closes"})

    def test_a_comment_left_open_is_refused_in_a_delta(self):
        self.check_texts({"open-comment": "line 8: a comment opens and never closes"})

    def test_an_anchor_or_mark_is_refused_in_a_delta(self):
        self.check_texts({"fake-anchor": "line 8: a base: anchor, which only the base may hold",
                          "soorma-anchor": "line 8: a soorma: anchor, which only the base may hold",
                          "fake-mark": "line 8: a delta: mark, which only the script may write"})

    def test_a_mark_in_an_open_comment_is_refused_in_a_delta(self):
        self.check_texts({"mark-in-comment": "line 10: a delta: mark inside the comment that opens on line 8"})

    def test_a_comment_or_mark_in_inline_code_is_refused_in_a_delta(self):
        quoted = 'line 7: "<!--" in inline code: only a closed code block can quote it'
        self.check_texts({"mark-in-inline-code": quoted, "comment-in-inline-code": quoted})

    def test_a_delta_that_is_only_a_comment_is_refused(self):
        self.check_texts({"only-comment": "line 8: its text is only a comment"})

    def test_a_closed_code_block_quotes_marks_that_are_refused_without_it(self):
        text = (UNUSUAL / "deltas" / "quoted-marks.md").read_text(encoding="utf-8")
        place = self.team / "deltas" / "quoted-marks.md"
        place.write_text(text, encoding="utf-8")
        self.assertEqual([], self.problems())
        place.write_text(text.replace("```text\n", "").replace("```\n", ""), encoding="utf-8")
        self.assertEqual([f"delta example-team/quoted-marks, line {problem}" for problem in (
            "9: a base: anchor, which only the base may hold", "10: a delta: mark, which only the script may write",
            "11: a soorma: anchor, which only the base may hold", "12: a comment opens and never closes")],
            self.problems())


class Text(Case):
    """Criteria 1 (the text) and 6."""

    maxDiff = None

    def build(self, layers=None):
        return assemble.apply_deltas(self.read(layers))

    def check_copy(self, name, layers):
        """The files, with their tokens filled, equal the ones written by hand."""
        inputs = self.read(layers)
        files = assemble.fill_tokens(assemble.apply_deltas(inputs)[0], assemble.configured(inputs))
        folder = FIXTURES / "expected" / name
        expected = {file.relative_to(folder).as_posix(): file.read_text(encoding="utf-8")
                    for file in folder.rglob("*") if file.is_file() and file.name != "copy.json"}
        self.assertEqual(4, len(expected))
        self.assertEqual(expected, files)

    def write_delta(self, name, target, operation, text):
        (self.team / "deltas" / f"{name}.md").write_text(
            f"---\ntarget: {target}\noperation: {operation}\nbase: small-methods 1.0.0\n---\n{text}", encoding="utf-8")

    def questions(self, layers=None):
        """questions.md in the copy, without its first lines, which are outside every section."""
        head = "<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->\n\n# Questions\n\n"
        text = self.build(layers)[0].get("small-method/rules/common/questions.md", "")
        self.assertEqual(head, text[:len(head)])
        return text[len(head):]

    def test_one_layer_gives_the_files_written_by_hand(self):
        self.check_copy("one-layer", [self.organisation])

    def test_three_layers_give_the_files_written_by_hand(self):
        self.check_copy("three-layers", self.layers)

    def test_no_layer_gives_the_base_without_its_anchors(self):
        self.assertEqual("Ask one question at a time.\n\nKeep the open questions in a list.\n", self.questions([]))

    def test_each_replacement_is_listed_with_its_layer_and_section(self):
        organisation = {"layer": "example-org", "name": "commit-form", "target": "commit-style"}
        team = {"layer": "example-team", "name": "grouped-questions", "target": "question-form"}
        self.assertEqual([organisation], self.build([self.organisation])[1])
        self.assertEqual([organisation, team], self.build()[1])
        self.assertEqual([], self.build([self.architecture])[1])

    def test_two_deltas_of_one_layer_apply_in_the_order_of_their_names(self):
        self.write_delta("b-second", "open-questions", "add", "Second.\n")
        self.write_delta("a-first", "open-questions", "add", "First.\n")
        self.assertTrue(self.questions().endswith(
            "Keep the open questions in a list.\n"
            "<!-- delta:begin layer=example-team name=a-first operation=add target=open-questions -->\n"
            "First.\n"
            "<!-- delta:end layer=example-team name=a-first -->\n"
            "<!-- delta:begin layer=example-team name=b-second operation=add target=open-questions -->\n"
            "Second.\n"
            "<!-- delta:end layer=example-team name=b-second -->\n"), self.questions())

    def test_blank_lines_stay_and_only_a_missing_line_end_is_added(self):
        """RV17-Q2 A."""
        begin = "<!-- delta:begin layer=example-team name=spaced operation=tighten target=open-questions -->\n"
        end = "<!-- delta:end layer=example-team name=spaced -->\n"
        for text, copied in (("\nDate each one.\n\n\n", "\nDate each one.\n\n\n"),
                             ("Date each one.", "Date each one.\n")):
            with self.subTest(text):
                self.write_delta("spaced", "open-questions", "tighten", text)
                self.assertTrue(self.questions().endswith(
                    "Keep the open questions in a list.\n" + begin + copied + end), self.questions())

    def test_a_file_can_end_with_an_anchor_that_has_no_line_end(self):
        place = self.base / "rules" / "common" / "questions.md"
        place.write_text(place.read_text(encoding="utf-8").rstrip("\n"), encoding="utf-8")
        self.assertEqual("Ask one question at a time.\n\nKeep the open questions in a list.\n", self.questions([]))

    def test_text_after_the_last_section_can_have_no_line_end(self):
        with (self.base / "rules" / "common" / "questions.md").open("a", encoding="utf-8") as file:
            file.write("The last line.")
        self.assertEqual("Ask one question at a time.\n\nKeep the open questions in a list.\nThe last line.",
                         self.questions([]))

    def test_only_a_line_end_ends_a_line(self):
        """A form feed or a Unicode line separator is part of its line, and moves no section."""
        place = self.base / "rules" / "common" / "questions.md"
        text = place.read_text(encoding="utf-8")
        place.write_text(text.replace("# Questions\n\n", "# Questions\n\nOne\fline,\u2028still.\n"), encoding="utf-8")
        self.assertEqual("One\fline,\u2028still.\nAsk one question at a time.\n\nKeep the open questions in a list.\n",
                         self.questions([]))

    def test_a_lower_layer_cannot_undo_what_an_upper_one_added(self):
        """Whatever it may do to the section leaves the upper text in place, and a replace gives no copy."""
        added = ("<!-- delta:begin layer=example-org name=review-notes operation=add target=review-depth -->\n"
                 "## Notes\n\nKeep the review's notes in `{{docs-folder}}/notes.md`.\n"
                 "<!-- delta:end layer=example-org name=review-notes -->\n")
        for operation in ("tighten", "add"):
            with self.subTest(operation):
                self.reset()
                self.write_delta("undo", "review-depth", operation, "Keep no notes.\n")
                text = self.build()[0].get("small-method/rules/review.md", "")
                self.assertIn(added, text)
                self.assertIn("Read every changed file.\n", text)
                self.assertIn("Keep no notes.\n<!-- delta:end layer=example-team name=undo -->\n", text)
        self.reset()
        self.write_delta("undo", "review-depth", "replace", "Keep no notes.\n")
        with self.assertRaises(assemble.Refused) as caught:
            self.build()
        self.assertEqual(['delta example-team/undo: replaces section "review-depth", which a layer above changed: '
                          "example-org/review-notes"], caught.exception.problems)

    def test_building_changes_no_input(self):
        inputs = self.read()
        first = assemble.apply_deltas(inputs)
        self.assertIn("contract/contract.md", first[0])
        self.assertEqual(first, assemble.apply_deltas(inputs))
        self.assertEqual(self.read(), inputs)


class Values(Case):
    """Criterion 4, and RV18-Q2 to Q4."""

    def configured(self, layers=None):
        return assemble.configured(self.read(layers))

    def use(self, layer, name):
        shutil.copy(FAULTY / "layers" / f"{name}.json", layer / "layer.json")

    def test_every_value_is_given_with_the_input_that_set_it(self):
        for name, layers in (("one-layer", [self.organisation]), ("three-layers", self.layers)):
            with self.subTest(name):
                record = json.loads((FIXTURES / "expected" / name / "copy.json").read_text(encoding="utf-8"))
                self.assertEqual(list(record["values"].items()), list(self.configured(layers).items()))

    def test_a_team_can_relax_the_stop_unless_its_organisation_locked_it(self):
        """D8p. The team's own layer sets "continue"."""
        relaxed = {"value": "continue", "from": "example-team"}
        self.assertEqual(relaxed, self.configured().get("missing-base"))
        self.use(self.organisation, "organisation-leaves-stop-open")
        self.assertEqual(relaxed, self.configured().get("missing-base"))
        self.use(self.organisation, "organisation-locks-stop")
        self.assertEqual(['layer example-team: sets "missing-base", which is locked by example-org'], self.problems())

    def test_a_locked_value_cannot_be_set_again_even_to_the_same(self):
        self.use(self.organisation, "organisation-locks-continue")
        self.assertEqual(['layer example-team: sets "missing-base", which is locked by example-org'], self.problems())

    def test_a_layer_can_lock_a_value_without_changing_it(self):
        self.use(self.organisation, "organisation-locks-stop")
        self.assertEqual({"value": "stop", "from": "example-org"},
                         self.configured([self.organisation]).get("missing-base"))

    def test_a_value_that_the_layer_may_not_set_is_refused(self):
        self.check_files("layers", "layers/team/layer.json", {name: f"layer example-team: sets {problem}" for name, problem in {
            "value-locked-by-base": '"approver", which is locked by small-methods',
            "value-locked-above": '"docs-folder", which is locked by example-org',
            "value-for-organisations": '"state-file", which only these kinds of layer may set: organisation',
            "value-undeclared": '"colour", but the base declares no such value',
            "value-not-allowed": '"missing-base" to "wait", which isn\'t one of its allowed values: stop, continue',
        }.items()})

    def test_a_value_that_no_kind_of_layer_may_set_is_refused(self):
        place = self.base / "base.json"
        place.write_text(place.read_text(encoding="utf-8").replace('"lock": true, "set-by": []', '"lock": false, "set-by": []'),
                         encoding="utf-8")
        self.use(self.team, "value-locked-by-base")
        self.assertEqual(['layer example-team: sets "approver", which no layer may set'], self.problems())

    def test_a_damaged_value_in_a_layer_is_refused(self):
        self.check_files("layers", "layers/team/layer.json", {
            name: f"layer 3 (team), layer.json: {problem}" for name, problem in {
                "value-without-lock": '"method-name" has no "lock"',
                "value-without-value": '"method-name" has no "value"',
                "value-unknown-field": '"method-name" has an unknown field "locked"',
                "value-lock-as-text": 'the "lock" of "method-name" must be true or false',
                "value-not-an-object": '"method-name" must be an object',
                "values-as-a-list": '"values" must be an object',
                "value-given-twice": '"method-name" is given twice'}.items()})

    def test_a_value_outside_the_limits_is_refused(self):
        self.check_files("layers", "layers/team/layer.json", {
            name: f'layer 3 (team), layer.json: the "value" of "method-name" {problem}' for name, problem in {
                "value-a-number": "isn't text", "value-empty": "is empty",
                "value-space-before": "has a space at one end", "value-space-after": "has a space at one end",
                "value-line-break": "has a line break", "value-backtick": "has a backtick",
                "value-token": "has {{ in it", "value-comment-begin": "has a comment mark",
                "value-comment-end": "has a comment mark"}.items()})

    def test_a_damaged_value_in_the_base_is_refused(self):
        self.check_files("bases", "base/base.json", {name: f"base, base.json: {problem}" for name, problem in {
            "value-without-default": '"extra" has no "default"',
            "value-without-lock": '"extra" has no "lock"',
            "value-without-set-by": '"extra" has no "set-by"',
            "value-unknown-field": '"extra" has an unknown field "values"',
            "value-default-not-allowed": 'the "default" of "extra" isn\'t one of its allowed values: two, three',
            "value-default-empty": 'the "default" of "extra" is empty',
            "value-allowed-with-backtick": 'an "allowed" value of "extra" has a backtick',
            "value-allowed-not-a-list": 'the "allowed" of "extra" must be a list of values',
            "value-set-by-not-a-list": 'the "set-by" of "extra" must be a list of kinds of layer',
            "value-bad-name": '"Extra Value" must be lowercase letters, digits and hyphens'}.items()})


class Tokens(Case):
    def test_an_undeclared_token_is_refused_in_the_base(self):
        self.check_rules({name: f"line {line}: {token} doesn't begin a token that the base declares" for name, line, token in (
            ("token-undeclared", 5, '"{{notes-folder}}"'), ("token-with-capitals", 5, '"{{Docs-Folder}}"'),
            ("token-with-spaces", 5, '"{{ docs-folder }}"'), ("token-left-open", 5, '"{{docs-folder, or elsewhere."'),
            ("token-in-code-block", 6, '"{{notes-folder}}"'))})

    def test_an_undeclared_token_is_refused_in_a_delta(self):
        self.add_delta("token-undeclared.md")
        self.assertEqual(['delta example-team/token-undeclared, line 8: "{{notes-folder}}" doesn\'t begin a token that '
                          "the base declares"], self.problems())

    def test_closing_braces_alone_are_plain_text(self):
        shutil.copy(UNUSUAL / "rules" / "closing-braces.md", self.base / "rules")
        inputs = self.read([self.organisation])
        files = assemble.fill_tokens(assemble.apply_deltas(inputs)[0], assemble.configured(inputs))
        self.assertIn("\nStatus: {status{; accepted, see {date}}}, in `build-notes`}}.\n",
                      files.get("small-method/rules/closing-braces.md", ""))

    def write_blanks(self, in_base, in_delta):
        """A rule file, and a delta of the team's whose text begins on line 6."""
        (self.base / "rules" / "blanks.md").write_text(in_base, encoding="utf-8")
        (self.team / "deltas" / "blanks.md").write_text(
            f"---\ntarget: review-depth\noperation: add\nbase: small-methods 1.0.0\n---\n{in_delta}", encoding="utf-8")

    def test_one_brace_right_before_a_token_is_plain_text(self):
        """N-2 A. The rules use {...} for a blank to fill in, and a blank can begin with a name."""
        self.write_blanks("{{{docs-folder}}, or elsewhere}\n\nIn {{{docs-folder}}} or `{{docs-folder}}{{{docs-folder}}`.\n",
                          "Name it {{{docs-folder}}, or another}.\n")
        self.assertEqual([], self.problems())
        inputs = self.read()
        files = assemble.fill_tokens(assemble.apply_deltas(inputs)[0], assemble.configured(inputs))
        self.assertEqual("{build-notes, or elsewhere}\n\nIn {build-notes} or `build-notes{build-notes`.\n",
                         files["small-method/rules/blanks.md"])
        self.assertIn("\nName it {build-notes, or another}.\n", files["small-method/rules/review.md"])

    def test_no_other_brace_before_a_token_is_let_through(self):
        """N-2 A narrows RV18-Q2 A to the one case above."""
        shown = {"{{{{docs-folder}} has one brace too many.": "{{{{docs-folder}}",
                 "A name is missing after {{{ here.": "{{{ here.",
                 "The end is missing in {{{docs-folder}, or so.": "{{{docs-folder}, or so.",
                 "Nobody declared {{{notes-folder}} yet.": "{{notes-folder}}"}
        text = "".join(f"{line}\n" for line in shown)
        self.write_blanks(text, text)
        self.assertEqual(
            [f'{place}, line {number}: "{token}" doesn\'t begin a token that the base declares'
             for place, first in (("base, rules/blanks.md", 1), ("delta example-team/blanks", 6))
             for number, token in enumerate(shown.values(), start=first)], self.problems())


class PlainFiles(Case):
    """AS11's sixth reading: UTF-8 text with plain line ends, and no links."""

    def test_a_file_that_is_not_plain_text_is_refused(self):
        (self.base / "rules" / "latin.md").write_bytes("caf\u00e9\n".encode("latin-1"))
        (self.base / "rules" / "windows.md").write_bytes(b"One line.\r\nAnother.\r\n")
        self.assertEqual(["base, rules/latin.md: not UTF-8 text",
                          "base, rules/windows.md: has a carriage return, not plain line ends"], self.problems())

    def test_a_link_is_refused_in_the_base_and_in_a_layer(self):
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "extra.md").write_text("Text from elsewhere.\n", encoding="utf-8")
        (self.base / "rules" / "linked.md").symlink_to(outside / "extra.md")
        (self.base / "rules" / "linked-folder").symlink_to(outside)
        self.assertEqual(["base, rules/linked-folder: a link", "base, rules/linked.md: a link"], self.problems())
        self.reset()
        (self.team / "deltas" / "linked.md").symlink_to(self.organisation / "deltas" / "test-first.md")
        self.assertEqual(["layer 3 (team), deltas/linked.md: a link"], self.problems())
        self.reset()
        shutil.move(self.team / "deltas", self.root / "moved")
        (self.team / "deltas").symlink_to(self.root / "moved")
        self.assertEqual(["layer 3 (team), deltas: a link"], self.problems())


class Reporting(Case):
    def test_the_order_of_the_problems_does_not_depend_on_the_folder_listing(self):
        for name in ("a-link.md", "b-link.md", "common/c-link.md", "z-link.md"):
            (self.base / "rules" / name).symlink_to(self.root / "elsewhere.md")
        for name in ("a-link.md", "b-link.md"):
            (self.team / "deltas" / name).symlink_to(self.root / "elsewhere.md")
        expected = ["base, rules/a-link.md: a link", "base, rules/b-link.md: a link",
                    "base, rules/common/c-link.md: a link", "base, rules/z-link.md: a link",
                    "layer 3 (team), deltas/a-link.md: a link", "layer 3 (team), deltas/b-link.md: a link"]
        listed = Path.iterdir
        for backwards in (False, True):
            with self.subTest(backwards=backwards), mock.patch.object(
                    Path, "iterdir", lambda folder: iter(sorted(listed(folder), reverse=backwards))):
                self.assertEqual(expected, self.problems())

    def test_one_build_names_every_problem(self):
        self.add_delta("unknown-section.md")
        self.add_delta("empty-replace.md")
        self.add_delta("replace-replaced.md")
        self.assertEqual({"delta example-team/empty-replace", "delta example-team/replace-replaced",
                          "delta example-team/unknown-section"}, {p.split(": ")[0] for p in self.problems()})

    def test_the_refusal_itself_prints_every_problem(self):
        self.add_delta("unknown-section.md")
        self.add_delta("empty-add.md")
        with self.assertRaises(assemble.Refused) as caught:
            self.read()
        self.assertEqual("\n".join(caught.exception.problems), str(caught.exception))
        self.assertEqual(2, len(caught.exception.problems))


class Contract(Case):
    """RV19-Q2 A: the base must name its contract, and the contract must give its version."""

    def test_a_base_that_does_not_name_a_copied_contract_is_refused(self):
        self.check_files("bases", "base/base.json", {name: f"base, base.json: {problem}" for name, problem in {
            "no-contract": 'no "contract"',
            "contract-not-text": '"contract" must be the path of a file in the base',
            "contract-missing": 'the contract, "contract/agreement.md", isn\'t a file that goes into the copy',
            "contract-not-copied": 'the contract, "base.json", isn\'t a file that goes into the copy',
            "contract-as-in-the-copy":
                'the contract, "small-method/rules/review.md", isn\'t a file that goes into the copy'}.items()})

    def test_a_contract_without_a_version_in_its_header_is_refused(self):
        form = 'the "version" in its header must be letters and digits, joined by dots, hyphens or plus signs'
        for name, problem in {
                "no-header": "has no header: its first line isn't ---",
                "open-header": "its header has no closing ---",
                "no-version": 'its header has no "version"',
                "empty-version": form,
                "bad-version": form,
                "version-twice": 'its header gives "version" twice'}.items():
            with self.subTest(name):
                self.reset()
                shutil.copy(FAULTY / "contracts" / f"{name}.md", self.base / "contract" / "contract.md")
                self.assertEqual([f"base, contract/contract.md: {problem}"], self.problems())

    def test_the_contract_is_checked_only_once_the_rest_of_the_base_reads(self):
        contract = "base, contract/contract.md: its header has no \"version\""
        shutil.copy(FAULTY / "contracts" / "no-version.md", self.base / "contract" / "contract.md")
        self.assertEqual([contract], self.problems())
        shutil.copy(FAULTY / "rules" / "open-comment.md", self.base / "rules")
        self.assertEqual(["base, rules/open-comment.md, line 5: a comment opens and never closes"], self.problems())


class CommandCase(Case):
    """Runs the script as a person or the build does: in a process of its own."""
    maxDiff = None

    def run_command(self, *arguments, before="", cwd=None, env=None):
        """The finished process. `before` is Python to run first, for a condition set inside the process."""
        start = [str(SCRIPT)]
        if before:
            start = ["-c", f"import os, runpy, sys\n{before}\nsys.argv = sys.argv[1:]\n"
                           "runpy.run_path(sys.argv[0], run_name='__main__')", str(SCRIPT)]
        return subprocess.run([sys.executable, *start, *map(str, arguments)], capture_output=True, cwd=cwd or self.root,
                              env={**os.environ, **(env or {})}, timeout=60)

    def build(self, layers=None, out="copy", **conditions):
        """Build from the throwaway base and layers. A name for `out` is a place in the throwaway folder."""
        chosen = [part for layer in (self.layers if layers is None else layers) for part in ("--layer", layer)]
        return self.run_command("--base", self.base, *chosen, "--out", self.root / out, **conditions)

    def tree(self, folder):
        """Everything below the folder, hidden files too: each file's bytes, and None for a folder."""
        return {entry.relative_to(folder).as_posix(): None if entry.is_dir() else entry.read_bytes()
                for entry in Path(folder).rglob("*")}

    def check_built(self, done):
        self.assertEqual((0, ""), (done.returncode, done.stderr.decode()))

    def check_refused(self, done, problems, before):
        """Exit code 1, exactly these problems on standard error, and the throwaway folder as it was."""
        self.assertEqual((1, problems), (done.returncode, done.stderr.decode().splitlines()))
        self.assertEqual(b"", done.stdout)
        self.assertEqual(before, self.tree(self.root))


class Copy(CommandCase):
    """Criteria 1, 2 and 7: the whole copy, with its record."""

    def check_copy(self, name, layers):
        done = self.build(layers)
        self.check_built(done)
        expected = self.tree(FIXTURES / "expected" / name)
        self.assertIn("copy.json", expected)
        self.assertEqual(expected, self.tree(self.root / "copy"))
        record = json.loads(expected["copy.json"])
        self.assertEqual(f"built 4 files, sha256 {record['sha256']}\n", done.stdout.decode())

    def record(self):
        """The record of the copy that was just built."""
        copy = self.tree(self.root / "copy")
        self.assertIn("copy.json", copy)
        return json.loads(copy["copy.json"])

    def test_one_layer_gives_the_whole_copy_written_by_hand(self):
        self.check_copy("one-layer", [self.organisation])

    def test_three_layers_give_the_whole_copy_written_by_hand(self):
        self.check_copy("three-layers", self.layers)

    def test_a_file_that_the_build_does_not_read_changes_nothing(self):
        for folder in (self.base, self.team):
            (folder / "README.md").write_text("A note for the owners.\n", encoding="utf-8")
        self.check_copy("three-layers", self.layers)

    def test_a_build_needs_no_layer(self):
        self.check_built(self.build([]))
        record = self.record()
        self.assertEqual([("base", "small-methods", "1.0.0")],
                         [(given["kind"], given["name"], given["version"]) for given in record["inputs"]])
        self.assertEqual([], record["replacements"])

    def test_an_empty_folder_takes_the_copy(self):
        (self.root / "copy").mkdir()
        self.check_copy("three-layers", self.layers)

    def test_the_current_folder_can_take_the_copy_if_it_is_empty(self):
        (self.root / "copy").mkdir()
        self.check_built(self.run_command("--base", self.base, "--layer", self.organisation, "--out", ".",
                                          cwd=self.root / "copy"))
        self.assertEqual(self.tree(FIXTURES / "expected" / "one-layer"), self.tree(self.root / "copy"))

    def test_nothing_but_the_copy_is_written_and_its_folder_is_an_ordinary_one(self):
        before = set(self.tree(self.root))
        self.check_built(self.build())
        self.assertEqual({"copy"}, {path.split("/")[0] for path in set(self.tree(self.root)) - before})
        (self.root / "ordinary").mkdir()
        self.assertEqual((self.root / "ordinary").stat().st_mode, (self.root / "copy").stat().st_mode)

    def test_the_contract_is_named_by_its_path_in_the_base(self):
        shutil.copy(UNUSUAL / "bases" / "contract-in-another-folder.json", self.base / "base.json")
        self.check_built(self.build())
        self.assertIn("shared/agreements/contract.md", self.tree(self.root / "copy"))
        self.assertEqual("0.1", self.record()["contract"])

    def test_the_contract_can_have_other_fields_in_its_header(self):
        shutil.copy(UNUSUAL / "contracts" / "other-fields.md", self.base / "contract" / "contract.md")
        self.check_built(self.build())
        self.assertEqual("0.2", self.record()["contract"])

    def add_accents(self):
        """A rule and a value that aren't plain ASCII."""
        (self.base / "rules" / "accents.md").write_bytes("Meet in the caf\u00e9 of the {{method-name}}.\n".encode())
        place = self.team / "layer.json"
        place.write_bytes(place.read_bytes().replace(b"careful method", "m\u00e9thode".encode()))

    def test_other_scripts_stay_readable_in_the_rules_and_in_the_record(self):
        self.add_accents()
        self.check_built(self.build())
        self.assertEqual("m\u00e9thode", self.record()["values"]["method-name"]["value"])
        copy = self.tree(self.root / "copy")
        self.assertEqual("Meet in the caf\u00e9 of the m\u00e9thode.\n".encode(), copy["small-method/rules/accents.md"])
        self.assertIn('"value": "m\u00e9thode"'.encode(), copy["copy.json"])

    def test_two_builds_under_different_conditions_are_identical(self):
        """Varied: the inputs' place, folder names, times and order of creation; the order in which a folder is
        listed; absolute and relative paths; the current folder; the locale and default encoding; the time zone;
        the umask; and Python's hash seed."""
        self.add_accents()
        listing = ("from pathlib import Path\nlisted = Path.iterdir\n"
                   "Path.iterdir = lambda folder: iter(sorted(listed(folder), reverse={}))\nos.umask({})")
        first = self.build(before=listing.format(False, 0o022), env={
            "LC_ALL": "C", "PYTHONUTF8": "0", "PYTHONCOERCECLOCALE": "0", "TZ": "UTC", "PYTHONHASHSEED": "0"})
        self.check_built(first)

        other = self.root / "elsewhere"
        names = {self.base: "methods", self.organisation: "first", self.architecture: "second", self.team: "third"}
        for folder, name in names.items():
            for file in sorted((entry for entry in folder.rglob("*") if entry.is_file()), reverse=True):
                place = other / name / file.relative_to(folder)
                place.parent.mkdir(parents=True, exist_ok=True)
                place.write_bytes(file.read_bytes())
                os.utime(place, (1_000_000_000, 1_000_000_000))
        second = self.run_command(
            "--base", "../methods", "--layer", "../first", "--layer", ".", "--layer", "../third", "--out", "../../again",
            before=listing.format(True, 0o077), cwd=other / "second", env={
                "LC_ALL": "tr_TR.UTF-8", "PYTHONUTF8": "1", "TZ": "Pacific/Kiritimati", "PYTHONHASHSEED": "1"})
        self.check_built(second)
        copy = self.tree(self.root / "copy")
        self.assertEqual(6, len([data for data in copy.values() if data is not None]))
        self.assertEqual(copy, self.tree(self.root / "again"))
        self.assertEqual(first.stdout, second.stdout)


class Refusing(CommandCase):
    """Criterion 3's last sentence, RV19-Q1 A and RV19-Q3 A: when there is no copy, and what is said."""

    def test_a_value_that_leaves_a_code_block_open_is_refused(self):
        """RV19-Q1 A. With the team's usual value the same rule file builds."""
        shutil.copy(UNUSUAL / "rules" / "token-at-line-start.md", self.base / "rules")
        self.check_built(self.build(out="usual"))
        shutil.copy(FAULTY / "layers" / "value-tildes.json", self.team / "layer.json")
        before = self.tree(self.root)
        self.check_refused(self.build(), [
            "copy, small-method/rules/token-at-line-start.md, line 5: with the values filled in, a code block opens and "
            "never closes"], before)

    def test_every_problem_is_listed_and_nothing_is_left(self):
        self.add_delta("locked-by-base-add.md")
        self.add_delta("unknown-section.md")
        shutil.copy(FAULTY / "layers" / "unknown-lock.json", self.team / "layer.json")
        (self.root / "copy").write_text("Something else.\n", encoding="utf-8")
        before = self.tree(self.root)
        self.check_refused(self.build(), [
            f"--out {self.root / 'copy'}: not a folder",
            'delta example-team/locked-by-base-add: section "approval-gate" is locked by small-methods',
            'delta example-team/unknown-section: the base has no section "no-such-section"',
            'layer example-team: locks "no-such-section", but the base has no such section'], before)

    def test_a_refused_build_leaves_an_empty_folder_empty(self):
        self.add_delta("locked-by-base-add.md")
        (self.root / "copy").mkdir()
        before = self.tree(self.root)
        self.check_refused(self.build(), [
            'delta example-team/locked-by-base-add: section "approval-gate" is locked by small-methods'], before)

    def test_a_place_that_cannot_take_the_copy_is_refused(self):
        (self.root / "used").mkdir()
        (self.root / "used" / ".hidden").write_text("Something else.\n", encoding="utf-8")
        (self.root / "file").write_text("Something else.\n", encoding="utf-8")
        before = self.tree(self.root)
        for out, problem in (("used", "already holds something"), ("file", "not a folder"),
                             ("missing/copy", "its parent folder doesn't exist"),
                             ("file/copy", "its parent folder doesn't exist")):
            with self.subTest(out):
                self.check_refused(self.build(out=out), [f"--out {self.root / out}: {problem}"], before)

    def test_a_write_that_fails_halfway_leaves_nothing(self):
        """No file may grow past 1000 bytes: three of the four rule files fit, and workflow.md doesn't."""
        (self.root / "empty").mkdir()
        before = self.tree(self.root)
        for out in ("copy", "empty"):
            with self.subTest(out):
                done = self.build(out=out, before="import resource\nresource.setrlimit(resource.RLIMIT_FSIZE, (1000, 1000))")
                self.assertEqual(1, done.returncode)
                self.assertRegex(done.stderr.decode(), r"\Acan't read or write: .*File too large.*\n\Z")
                self.assertEqual(before, self.tree(self.root))

    def test_a_wrong_call_exits_2_and_leaves_nothing(self):
        base, out = ("--base", self.base), ("--out", self.root / "copy")
        before = self.tree(self.root)
        for name, arguments, said in (
                ("nothing", (), "--base, --out"), ("no base", out, "--base"), ("no out", base, "--out"),
                ("unknown option", (*base, *out, "--force"), "--force"), ("a bare path", (*base, *out, "more"), "more"),
                ("a layer with no folder", (*base, *out, "--layer"), "--layer"),
                ("a shortened option", (*base, *out, "--lay", self.team), "--lay"),
                ("two bases", (*base, *base, *out), "--base"), ("two places", (*base, *out, *out), "--out")):
            with self.subTest(name):
                done = self.run_command(*arguments)
                self.assertEqual(2, done.returncode)
                self.assertIn(said, done.stderr.decode().splitlines()[-1])
                self.assertEqual(before, self.tree(self.root))


if __name__ == "__main__":
    unittest.main()
