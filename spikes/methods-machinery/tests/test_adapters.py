# SPDX-License-Identifier: FSL-1.1-ALv2
"""Tests for the code host's adapters, and for the rules that name its capabilities: check 5's criteria 1, 2, 3 and 6.

The capabilities are typed here from J-3 A, and the statuses from J-5 A, both in contract-and-sessions.md. What round 4
verified, and the meanings that it made exact, are typed from CK-9 A, in build-and-check-6.md. Nothing here runs a host's
command. The one thing that runs is the search for closing keywords, with a shell and grep.
"""

import re
import subprocess
import tempfile
import unittest
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[3] / "plugins" / "methods-spike"
ADAPTERS = PACKAGE / "adapters"
BUILD = PACKAGE / "skills" / "build-method"
RULES = BUILD / "rules"
CONTRACT = PACKAGE / "contract"
POSTING = "Closing Keywords in Text Posted to a Code Host"  # RV42-Q1 A

CAPABILITIES = {
    "Reads": [
        "A change request's state and merge commit", "The change request that brought in a commit",
        "A change request's review comments", "The issues a change request will close", "A change request's checks",
        "A push's CI run", "Open issues", "An issue's state", "An issue's comments"],
    "Writes": [
        "Open a change request", "Edit a change request's description", "Comment on a change request", "File an issue",
        "Comment on an issue", "Rerun a CI run or check"],
}
# Each adapter's fields, in order (check 5's criterion 3, D7a). A person has no command line form.
FIELDS = {"github.md": ["Meaning", "Source", "CLI", "By hand", "Status"], "manual.md": ["Meaning", "Source", "By hand", "Status"]}
# The reads of GitHub's adapter that a run verified, with the run and its date (CK-9 A). Every other entry there is
# unverified: two reads had only empty answers (AA-2 A), and no write has been made.
VERIFIED = {
    "A change request's state and merge commit": ("reads on GitHub", "2026-12-30"),
    "The change request that brought in a commit": ("reads on GitHub", "2026-12-30"),
    "A change request's checks": ("reads on GitHub", "2026-12-30"),
    "A push's CI run": ("reads on GitHub", "2026-12-30"),
    "Open issues": ("reads on GitHub", "2026-12-30"),
    "An issue's state": ("reads on GitHub", "2026-12-30"),
    "An issue's comments": ("reads on GitHub", "2026-12-30"),
}
UNVERIFIED = [
    "A change request's review comments", "The issues a change request will close", "Open a change request",
    "Edit a change request's description", "Comment on a change request", "File an issue", "Comment on an issue",
    "Rerun a CI run or check"]
# The meanings that are made exact (CK-9 A, and RV65-Q2 A for the open issues). The third is from this repository's ci.yml,
# whose one workflow runs on a push and on a pull request. The others are from round 4.
MEANINGS = {
    "A change request's checks": "A wait for them can print the list more than once, and only the last one counts.",
    "A change request's review comments": "For a pull request without comments, the first command prints nothing.",
    "A push's CI run": "One workflow can have more than one, such as one for the push and one for a pull request.",
    "Open issues": "In round 4, only the form with a label was verified, and the form with words is unverified.",
}
# J-7, reading 1, and the commands of two other hosts.
HOSTS_COMMAND = re.compile(r"(?<![\w-])(?:gh|glab|az)(?![\w-])|closingIssuesReferences|github\.com")
KEYWORD = re.compile(r"`(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)`")


def markdown(folder):
    return {path.relative_to(folder).as_posix(): path.read_text(encoding="utf-8") for path in sorted(folder.rglob("*.md"))}


def sections(text, level):
    """The text below each heading of one level, by the heading's name."""
    parts = re.split(rf"^{'#' * level} (.+)$", text, flags=re.M)
    return dict(zip(parts[1::2], parts[2::2]))


class Adapters(unittest.TestCase):
    maxDiff = None

    def adapter(self, name):
        self.assertTrue((ADAPTERS / name).is_file(), f"the package has no adapters/{name}")
        return (ADAPTERS / name).read_text(encoding="utf-8")

    def entries(self, name):
        """Each capability of an adapter with its fields, in their order."""
        found = {}
        for kind in CAPABILITIES:
            for capability, body in sections(sections(self.adapter(name), 2)[kind], 3).items():
                fields = re.findall(r"^- \*\*(.+?)\*\*: (.+?)(?=^- |\Z)", body, re.M | re.S)
                found[capability] = [(field, " ".join(value.split())) for field, value in fields]
        return found

    def test_no_rule_names_a_hosts_command(self):
        """Criterion 1. The head and the contract don't either."""
        texts = {**markdown(RULES), "SKILL.md": (BUILD / "SKILL.md").read_text(encoding="utf-8"), **markdown(CONTRACT)}
        self.assertEqual([], [f"{name}:{number}: {line.strip()}" for name, text in texts.items()
                              for number, line in enumerate(text.splitlines(), start=1) if HOSTS_COMMAND.search(line)])

    def test_both_adapters_have_the_decided_capabilities(self):
        """Criterion 2, first half, with J-3 A."""
        self.assertEqual(sorted(FIELDS), sorted(path.name for path in ADAPTERS.glob("*")))
        for name in FIELDS:
            parts = sections(self.adapter(name), 2)
            with self.subTest(adapter=name):
                self.assertEqual(CAPABILITIES, {kind: list(sections(parts.get(kind, ""), 3)) for kind in CAPABILITIES})

    def test_the_rules_name_every_capability_and_no_other(self):
        """Criterion 2. A rule names one as: the capability *an issue's state*."""
        texts = {name: " ".join(text.split()) for name, text in markdown(RULES).items()}
        named = {match for text in texts.values() for match in re.findall(r"\bcapability \*([^*]+)\*", text)}
        listed = {name[0].lower() + name[1:] for names in CAPABILITIES.values() for name in names}
        self.assertEqual(listed, named)
        # The contract names one of them, by its second half.
        self.assertIn('the capability "a change request\'s merge commit"', " ".join(markdown(CONTRACT)["contract.md"].split()))
        self.assertIn('"a change request\'s merge commit"', dict(self.entries("github.md")[CAPABILITIES["Reads"][0]])["Meaning"])

    def test_each_entry_has_its_meaning_source_forms_and_status(self):
        """Criterion 3."""
        for name, fields in FIELDS.items():
            for capability, entry in self.entries(name).items():
                with self.subTest(adapter=name, capability=capability):
                    self.assertEqual(fields, [field for field, _ in entry])
                    if "CLI" in fields:
                        self.assertRegex(dict(entry)["CLI"], "`gh [a-z]")

    def test_what_isnt_verified_uses_manual_mode(self):
        """Criterion 6, with J-5 A."""
        self.assertEqual({"`manual`"}, {dict(entry)["Status"] for entry in self.entries("manual.md").values()})
        rule = sections(markdown(RULES)["common/content-validation.md"], 2).get("Using a Code Host", "")
        items = [" ".join(item.split()) for item in re.findall(r"^- (.+?)(?=^- |^$|\Z)", rule, re.M | re.S)]
        chosen = {item.split(":")[0]: item for item in items}
        self.assertIn("`adapters/github.md`", chosen.get("**A repository on GitHub**", ""))
        self.assertIn("`adapters/manual.md`", chosen.get("**Any other repository**, or one with no remote", ""))
        self.assertIn("**manual mode**", chosen.get("**Any other status**, or no tool for it", ""))
        self.assertIn("attested", rule)

    def test_each_status_on_github_is_the_one_that_a_run_gave(self):
        """V-13, reading 10, and CK-9 A."""
        self.assertEqual(sorted(CAPABILITIES["Reads"] + CAPABILITIES["Writes"]), sorted([*VERIFIED, *UNVERIFIED]))
        wanted = {name: f"`verified` on {date}, by a session whose answer equaled the known one (the run \"{run}\")"
                  for name, (run, date) in VERIFIED.items()}
        wanted.update(dict.fromkeys(UNVERIFIED, "`unverified`"))
        self.assertEqual(wanted, {name: dict(entry)["Status"] for name, entry in self.entries("github.md").items()})

    def test_the_meanings_are_exact(self):
        """CK-9 A and RV65-Q2 A."""
        found = self.entries("github.md")
        for name, sentence in MEANINGS.items():
            with self.subTest(capability=name):
                self.assertIn(sentence, dict(found[name])["Meaning"])
        self.assertNotIn("one for each workflow", dict(found["A push's CI run"])["Meaning"])

    def test_the_closing_keywords_are_in_the_adapter_and_the_check_in_the_rule(self):
        """V-8 A, J-1 A and J-7, reading 2."""
        rules = markdown(RULES)
        self.assertEqual([], [name for name, text in rules.items() if KEYWORD.search(text)])
        self.assertEqual(9, len(set(KEYWORD.findall(self.adapter("github.md")))))
        self.assertEqual([], [name for name, text in rules.items() if "Posted to GitHub" in " ".join(text.split())])
        self.assertIn(POSTING, sections(rules["common/content-validation.md"], 2))
        self.assertEqual(
            {"workflow.md", "construction/code-generation.md", "extensions/pr-checkpoint/pr-checkpoint.md",
             "inception/prd-gap-classification.md"},
            {name for name, text in rules.items() if f"*{POSTING}*" in " ".join(text.split())})

    def test_the_rules_search_finds_a_closing_keyword_with_each_adapters_pattern(self):
        """The commands are the rule's, the pattern is the adapter's, and the texts are typed here."""
        hits = ["closes #37", "This doesn't close #37.", "Fixed: #37", "resolves some-org/some-repo#37", "It fixes\n#37 at last",
                "RESOLVED https://github.com/some-org/some-repo/issues/37"]
        clean = ["for #37", "This fixes the parser, for #37.", "The issue #37 is closed"]
        rule = sections(markdown(RULES)["common/content-validation.md"], 2).get(POSTING, "")
        search = re.search(r"^```bash\nP=.*\n((?:.*\n)+?)```$", rule, re.M)
        self.assertTrue(search, "the rule has no search")
        for name in FIELDS:
            pattern = re.search(r"^```bash\n(P='.+')\n```$", self.adapter(name), re.M)
            self.assertTrue(pattern, f"{name} has no pattern")
            for text in hits + clean:
                with self.subTest(adapter=name, text=text), tempfile.TemporaryDirectory() as folder:
                    (Path(folder) / "text").write_text(text + "\n", encoding="utf-8")
                    script = f"{pattern[1]}\n{search[1]}".replace("{file}", "text")
                    done = subprocess.run(["bash", "-c", script], cwd=folder, capture_output=True, text=True)
                    self.assertEqual("", done.stderr)
                    self.assertEqual(text in hits, bool(done.stdout))


if __name__ == "__main__":
    unittest.main()
