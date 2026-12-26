# SPDX-License-Identifier: FSL-1.1-ALv2
"""The frozen files are exactly the ones at 615dea7, and are laid where they belong."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import frozen_package  # noqa: E402

# From `git rev-parse 615dea7:plugins/methods-spike/<place>`. CI's clone doesn't hold that commit.
AT_615DEA7 = {
    "skills/build-method/SKILL.md": "5a384bdb01ba88cd16cd94f31951ff76076cdefb",
    "hooks/session_start.py": "2ae41518fc11cf2db82a6a81725a7e67db32dcf4",
    "hooks/hooks.json": "cec8a31db58cc7eb28b8406d2308e05fc024e4dd",
}


class FrozenPackage(unittest.TestCase):
    def test_the_three_files_have_their_git_hashes_of_615dea7(self):
        with tempfile.TemporaryDirectory() as tmp:
            package = Path(tmp) / "methods-spike"
            frozen_package.copy_package(package)
            for place, blob in AT_615DEA7.items():
                with self.subTest(place=place):
                    done = subprocess.run(["git", "hash-object", "--no-filters", str(package / place)],
                                          capture_output=True, text=True, check=True)
                    self.assertEqual(blob, done.stdout.strip())


if __name__ == "__main__":
    unittest.main()
