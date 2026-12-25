# SPDX-License-Identifier: FSL-1.1-ALv2
"""The local gate must find a spike's tests as well as the plugins'."""

import importlib.util
import tempfile
import unittest
from pathlib import Path

RUNNER = Path(__file__).resolve().parents[3] / "tools" / "run_tests.py"


class Discovery(unittest.TestCase):
    def test_finds_plugin_and_spike_test_directories(self):
        spec = importlib.util.spec_from_file_location("run_tests", RUNNER)
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wanted = [root / "plugins/p/skills/s/scripts/tests", root / "spikes/x/tests"]
            for d in [*wanted, root / "spikes/x/other", root / "plugins/p/tests"]:
                d.mkdir(parents=True)
            self.assertEqual(wanted, runner.test_dirs(root))


if __name__ == "__main__":
    unittest.main()
