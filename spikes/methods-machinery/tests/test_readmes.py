# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for the two READMEs, and for what the build method asks of a README (RV8-Q3 A).

A README holds a newcomer's steps itself. It links no instructions of one initiative, which the next one would replace.
The commands that this repository's README must hold are read from the CI workflow, which runs them on a fresh checkout.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PACKAGE = ROOT / "plugins" / "methods-spike"
BUILD_AND_TEST = PACKAGE / "skills" / "build-method" / "rules" / "construction" / "build-and-test.md"


def read(path):
    return path.read_text(encoding="utf-8")


def links(text):
    return re.findall(r"\]\(([^)\s]+)\)", text)


class Readmes(unittest.TestCase):
    def test_this_repositorys_readme_links_no_initiatives_documents(self):
        self.assertEqual([], [link for link in links(read(ROOT / "README.md")) if "aidlc-docs" in link])

    def test_this_repositorys_readme_holds_the_steps_itself(self):
        """In one shell block: get the repository, then what CI's Validate job runs, in its order."""
        validate = read(ROOT / ".github" / "workflows" / "ci.yml").partition("\n  validate:\n")[2].partition("\n  dependency-review:\n")[0]
        checks = re.findall(r"^ +run: (.+)$", validate, re.M)
        self.assertEqual(2, len(checks))
        steps = ["git clone https://github.com/soorma-ai/soorma-dev.git", "cd soorma-dev", *checks]
        found = [block.splitlines() for block in re.findall(r"^```sh\n(.*?)^```$", read(ROOT / "README.md"), re.M | re.S)]
        self.assertIn(steps, found)

    def test_the_packages_readme_names_the_whole_contract_and_the_adapters(self):
        text = read(PACKAGE / "README.md")
        rows = {link: line for line in text.splitlines() if line.startswith("| [`") for link in links(line)[:1]}
        for path in ("contract/contract.md", "contract/templates/", "adapters/github.md", "adapters/manual.md"):
            with self.subTest(path=path):
                self.assertIn(path, rows)
        self.assertNotIn("stub", rows["contract/contract.md"])

    def test_the_rule_asks_for_a_readme_that_holds_the_steps_itself(self):
        text = read(BUILD_AND_TEST)
        step = text.partition("\n## Step 1a: ")[2].partition("\n## ")[0]
        self.assertIn("**The README holds the steps itself**", step)
        self.assertNotIn("{INITIATIVE_ROOT}", step)
        summary = text.partition("\n## README\n")[2].partition("\n## ")[0]
        self.assertIn("**Holds the steps itself**", summary)
        self.assertNotIn("Links this stage's instructions", summary)

    def test_the_summary_counts_open_gaps_by_status_and_not_by_plane(self):
        """E-3 A. One line for each status that a build can leave open."""
        text = read(BUILD_AND_TEST)
        self.assertNotIn("by plane", text)
        for name in ("PRD Specification Gaps, Open", "PRD Specification Gaps, Awaiting PRD",
                     "Contract-Backed Questions, Open — contract"):
            with self.subTest(line=name):
                self.assertEqual(1, len(re.findall(rf"^- \*\*{name}\*\* .*: \[X\]", text, re.M)))


if __name__ == "__main__":
    unittest.main()
