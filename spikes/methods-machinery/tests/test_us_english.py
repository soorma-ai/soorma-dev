# SPDX-License-Identifier: FSL-1.1-ALv2
"""The package and the spikes are written in US English (the human's, block S2v; RV31-Q2 A).

This looks for the British spellings listed below, in the text and in the names of the files. It isn't a spelling
checker: a word that isn't listed passes. It names each file with the words found there.
"""

import re
import subprocess
import tempfile
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LOOKED_AT = ("plugins/methods-spike", "spikes")
LEFT_OUT = (
    "spikes/methods-loading/record.md",  # the blocks, word for word
    "spikes/methods-machinery/fixtures/package-615dea7/",  # frozen
    "spikes/methods-machinery/tests/test_us_english.py",  # it lists the words
)
# A value that another tool defines, as it is written where it is quoted: GitHub's conclusion for a stopped run.
OUTSIDE = ("`cancelled`", '"cancelled"', "'cancelled'")

# The beginnings of words that end in -ise, -ised, -ising, -isation and so on.
ISE = """apolog author capital categor character critic custom emphas final general initial local maxim memor minim
normal optim organ priorit random real recogn sanit serial special standard summar synchron token util visual"""
# The beginnings of words that double the l before -ed, -ing or -er.
DOUBLED = "cancel channel dial initial label level model signal total travel"
OTHERS = r"""acknowledgement analys(?:e[dr]?\b|ing) armour artefact behaviour catalogue centre colour defence favour
fibre flavour fulfil\b grey harbour honour judgement labour learnt licenc neighbour offence practis(?:e|ing)
programmes?\b rumour whilst"""
WORDS = (f"(?:{'|'.join(ISE.split())})is(?:e|ing|ation)", f"(?:{'|'.join(DOUBLED.split())})l(?:ed|ing|er)",
         *OTHERS.split())
BRITISH = re.compile(f"(?:{'|'.join(WORDS)})[a-z]*", re.I)


def british_words(text):
    for value in OUTSIDE:
        text = text.replace(value, "")
    return Counter(word.lower() for word in BRITISH.findall(text))


def search(root):
    """The files looked at in this repository, and a line for each one with a listed word in its name or its text."""
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *LOOKED_AT],
        cwd=root, capture_output=True, text=True, check=True).stdout.split("\0")
    paths = [path for path in listed if path and not path.startswith(LEFT_OUT) and (root / path).is_file()]
    found = []
    for path in paths:
        words = british_words(f"{path}\n{(root / path).read_bytes().decode(errors='replace')}")
        if words:
            found.append(f"{path}: {', '.join(f'{word} {count}' for word, count in sorted(words.items()))}")
    return paths, sorted(found)


class USEnglish(unittest.TestCase):
    maxDiff = None

    def test_the_package_and_the_spikes_hold_no_listed_british_spelling(self):
        paths, found = search(ROOT)
        self.assertGreater(len(paths), 100)
        self.assertEqual([], found)

    def test_the_search_reads_names_and_new_files_and_leaves_out_what_is_listed(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for path in ("plugins/methods-spike/a.md", "spikes/organisation/b.json", "plugins/another/c.md", "d.md",
                         "spikes/methods-loading/record.md", "spikes/methods-machinery/fixtures/package-615dea7/e.py",
                         "spikes/new.md"):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text("Text.\n" if "organisation" in path else "Behaviour and a licence.\n")
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(["git", "add", "plugins", "spikes/organisation"], cwd=root, check=True)
            self.assertEqual(["plugins/methods-spike/a.md: behaviour 1, licence 1",
                              "spikes/new.md: behaviour 1, licence 1",
                              "spikes/organisation/b.json: organisation 1"], search(root)[1])

    def test_the_list_finds_british_words_and_lets_us_ones_pass(self):
        british = """organisation Organisations reorganised authorised recognise summarised summarising initialisation
        licence LICENCES behaviour behavioural labelled labelling modelling cancelled favourably colour coloured analyse
        analysed prioritise centre grey defence fulfil judgement practising programme test_an_organisation_can
        value-for-organisations"""
        for word in british.split():
            with self.subTest(word):
                self.assertTrue(british_words(word), "not found")
        us = """organization organism license licensed behavior labeled modeling canceled cancellation favorably color
        analysis analyses emphasis exercise otherwise revise promise precise parallel controlled installed called filled
        finalist specialist realistic optimism minimal programmed programmer fulfill practice your hour initially"""
        self.assertEqual({}, {word: found for word in us.split() if (found := british_words(word))})

    def test_a_value_that_another_tool_defines_passes_only_as_a_quoted_value(self):
        self.assertFalse(british_words('a run\'s conclusion is `cancelled` or "cancelled"'))
        self.assertTrue(british_words("the run was cancelled"))


if __name__ == "__main__":
    unittest.main()
