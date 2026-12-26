# SPDX-License-Identifier: FSL-1.1-ALv2
"""The package as stage 1 and the probes tested it: the live one, with three files as they were at 615dea7.

Those tests judge sessions that ran on the head, the index and the hook of that time. The three have changed since, so
the setup lays the old ones over a copy of the package (ST1 A in session-start.md). The head is stored under another
name, because its links only work where it is laid (G4-8 A).
"""

import shutil
from pathlib import Path

SPIKE = Path(__file__).resolve().parents[1]
PACKAGE = SPIKE.parents[1] / "plugins" / "methods-spike"
FROZEN = SPIKE / "fixtures" / "package-615dea7"
PLACES = {"SKILL.md.txt": "skills/build-method/SKILL.md", "session_start.py": "hooks/session_start.py",
          "hooks.json": "hooks/hooks.json"}


def copy_package(target):
    """Copy the live package to this folder, and lay the frozen files over it."""
    shutil.copytree(PACKAGE, target, ignore=shutil.ignore_patterns("__pycache__"))
    for name, place in PLACES.items():
        shutil.copyfile(FROZEN / name, Path(target) / place)


def copy_repository(target):
    """What make_probes.py builds from, laid out as in this repository."""
    copy_package(Path(target) / "plugins" / "methods-spike")
    hooks = Path("spikes/methods-machinery/probes/hooks")
    shutil.copytree(SPIKE.parents[1] / hooks, Path(target) / hooks, ignore=shutil.ignore_patterns("__pycache__"))
    return Path(target)
