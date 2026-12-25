# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for the structure check in tools/validate.py."""

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / "validate.py"
_spec = importlib.util.spec_from_file_location("validate", SCRIPT)
validate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(validate)

SPLIT = "inline code span is split across lines"


class Structure(unittest.TestCase):
    def findings(self, text, name="a.md"):
        with mock.patch.object(validate, "read_text", return_value=text), \
                mock.patch.object(validate, "findings", []) as found:
            validate.check_structure([name])
            return found

    def assert_split(self, text, *lines):
        self.assertEqual([f"a.md:{n}: {SPLIT}" for n in lines], self.findings(text))

    def assert_clean(self, text):
        self.assertEqual([], self.findings(text))


class CodeSpans(Structure):
    def test_split_in_a_paragraph(self):
        self.assert_split("Intro.\n\nRun `git log\n--oneline` now.\n", 3)

    def test_split_over_three_lines_is_one_finding(self):
        self.assert_split("`a\nb\nc`\n", 1)

    def test_split_after_a_whole_span(self):
        self.assert_split("`one` and `two\nthree` and `four`\n", 1)

    def test_split_in_list_items(self):
        for text in ("- run `a\n  b`\n", "1. run `a\n   b`\n", "- x\n  - run `a\n    b`\n"):
            with self.subTest(text=text):
                self.assert_split(text, 2 if "x" in text else 1)

    def test_split_in_a_quote(self):
        self.assert_split("> run `a\n> b`\n", 1)

    def test_split_before_a_pipe_is_not_a_table(self):
        self.assert_split("Run `git log\n| tail -1` now.\n", 1)

    def test_split_with_double_backticks(self):
        self.assert_split("``a ` b\nc``\n", 1)

    def test_split_after_a_fence(self):
        self.assert_split("```sh\nx `\n```\nrun `a\nb`\n", 4)

    def test_whole_spans(self):
        self.assert_clean("`a` and\n`b` and ``c ` d``\n")

    def test_unclosed_backtick(self):
        self.assert_clean("a ` here\nand nothing after\n")

    def test_escaped_backticks(self):
        self.assert_clean("a \\` here\nand \\` there\n")

    def test_backslash_does_not_escape_inside_a_span(self):
        self.assert_clean("`a\\` and\n`b`\n")

    def test_backticks_in_separate_blocks(self):
        for gap in ("\n\n", "\n- ", "\n# ", "\n<!-- x -->\n", "\n---\n", "\n>\n> "):
            with self.subTest(gap=gap):
                self.assert_clean(f"> a ` b{gap}c ` d\n" if ">\n" in gap else f"a ` b{gap}c ` d\n")

    def test_fenced_code(self):
        for text in ("```\n`a\nb`\n```\n", "~~~\n`a\nb`\n~~~\n", "- x\n  ```\n  `a\n  b`\n  ```\n",
                     "- ```\n  `a\n  b`\n  ```\n", "> ```\n> `a\n> b`\n> ```\n"):
            with self.subTest(text=text):
                self.assert_clean(text)

    def test_nested_fences(self):
        self.assert_clean("````md\n```sh\nx\n```\n`a\nb`\n````\n")

    def test_a_fence_marker_in_a_list_item_does_not_close_a_fence(self):
        self.assert_clean("```\n- ```\n`a\nb`\n```\n")

    def test_other_files_are_not_read(self):
        self.assertEqual([], self.findings("`a\nb`\n", name="a.txt"))


class NumberedRows(Structure):
    HEAD = "| # | What |\n|---|---|\n"

    def rows(self, *cells):
        return self.HEAD + "".join(f"| {c} | x |\n" for c in cells)

    def assert_rows(self, cells, *expected):
        self.assertEqual(
            [f"a.md:{n}: numbered row {got} follows row {after}, expected {after + 1}"
             for n, got, after in expected],
            self.findings(self.rows(*cells)))

    def test_repeated(self):
        self.assert_rows([1, 2, 2, 3], (5, 2, 2))

    def test_missing(self):
        self.assert_rows([1, 2, 4, 5], (5, 4, 2))

    def test_swapped(self):
        self.assert_rows([1, 3, 2, 4], (4, 3, 1), (5, 2, 3), (6, 4, 2))

    def test_bold(self):
        self.assert_rows(["**1**", "**3**"], (4, 3, 1))

    def test_row_without_a_number_is_passed_over(self):
        self.assert_rows([1, "note", 3], (5, 3, 1))
        self.assert_rows([1, "note", 2])

    def test_in_order(self):
        self.assert_rows([1, 2, 3])

    def test_any_first_number(self):
        self.assert_rows([9, 10, 11])
        self.assert_rows([0, 1])

    def test_cells_that_are_not_whole_numbers(self):
        self.assert_rows(["1.2", "1.5", "`3`", "7 days", "R9"])

    def test_two_tables(self):
        self.assert_clean(self.rows(1, 2) + "\n" + self.rows(1, 2))

    def test_table_without_outer_pipes(self):
        self.assertEqual(["a.md:4: numbered row 3 follows row 1, expected 2"],
                         self.findings("# | What\n---|---\n1 | x\n3 | x\n"))

    def test_table_in_a_quote_and_in_a_list(self):
        for mark in ("> ", "  "):
            text = "- item\n\n" + "".join(mark + l + "\n" for l in self.rows(1, 3).splitlines())
            with self.subTest(mark=mark):
                self.assertEqual(["a.md:6: numbered row 3 follows row 1, expected 2"], self.findings(text))

    def test_table_right_after_text(self):
        self.assertEqual(["a.md:5: numbered row 3 follows row 1, expected 2"],
                         self.findings("Text:\n" + self.rows(1, 3)))

    def test_fenced_table(self):
        self.assert_clean("```\n" + self.rows(1, 3) + "```\n")

    def test_ordered_list(self):
        self.assert_clean("1. a\n3. b\n2. c\n")


class Script(unittest.TestCase):
    def run_on(self, text):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "a.md").write_text(text, encoding="utf-8")
            for args in (["init", "-q"], ["add", "a.md"]):
                subprocess.run(["git", *args], cwd=d, check=True, capture_output=True)
            return subprocess.run([sys.executable, "-I", str(SCRIPT)], cwd=d,
                                  capture_output=True, text=True)

    def test_findings_fail_the_run(self):
        result = self.run_on("Run `a\nb`.\n\n| # | |\n|---|---|\n| 1 | |\n| 3 | |\n")
        self.assertEqual(1, result.returncode)
        self.assertIn(f"a.md:1: {SPLIT}\n", result.stdout)
        self.assertIn("a.md:7: numbered row 3 follows row 1, expected 2\n", result.stdout)

    def test_a_clean_repository_passes(self):
        result = self.run_on("Run `a b`.\n")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
