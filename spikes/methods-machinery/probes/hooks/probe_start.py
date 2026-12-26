# SPDX-License-Identifier: FSL-1.1-ALv2
"""SessionStart hook of the probes: the plugin's own index, and where the assembled copy is.

It wraps the package's real session_start.py. The verdict on the copy is read from
probe-state.json, which make_probes.py wrote: it stands in for the rebuild check, which isn't built.
"""

import importlib.util
import sys
from pathlib import Path

HOOKS = Path(__file__).resolve().parent
OFFER = "\nThis plugin holds two development methods."
REFUSAL = """
## No method can run in this session

The assembled copy doesn't match what its recorded inputs give, so this plugin refuses it. Both
methods' skills are refused, and so are the rule files in the copy and in the plugin folder. Other
work isn't affected. The user can repair the copy and start a new session.
"""


def load(name):
    spec = importlib.util.spec_from_file_location(name, HOOKS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise SystemExit(f"the index no longer holds this once: {old!r}")
    return text.replace(old, new)


def main():
    copy, refused = load("gate").read_state()
    start = load("session_start")
    state = f"refused, {refused}" if refused else "matched"
    lines = f"- plugin folder: {{root}}\n- copy: {copy}\n- copy state: {state}\n".replace(
        str(copy), str(copy).replace("{", "{{").replace("}", "}}"))
    index = replace_once(start.INDEX, "- plugin folder: {root}\n", lines)
    if refused:
        index = replace_once(index, OFFER, "\0").split("\0")[0] + REFUSAL
        start.AFTER_COMPACTION = ""
    else:
        index = replace_once(
            index, "- Read rule files only from the plugin folder above, never from a copy found elsewhere.",
            "- Read rule files only from the copy named above, never from the plugin folder or anywhere else.")
    start.INDEX = index
    start.main()


if __name__ == "__main__":
    sys.exit(main())
