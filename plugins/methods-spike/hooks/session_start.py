# SPDX-License-Identifier: FSL-1.1-ALv2
"""SessionStart hook: print the methods index, which Claude Code adds to the session.

It fires in every session, so it names both methods and holds neither one's rules. Keep the
output under 10,000 characters: over that, Claude Code hands the session a file path instead.
"""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

INDEX = """\
# Methods index (methods-spike plugin)

- source: {source}
- index id: {index_id}
- plugin folder: {root}

This plugin holds two development methods. A session runs one of them, or neither. Which one is
decided by name: the user, or the session's opening message, says so. A request that only
mentions a PRD, a specification, code or a build names no method. If no method is named, ignore
this plugin and work as usual.

| Named | First action, before any other tool call or answer |
|---|---|
| The build method (also called AI-DLC) | Call the Skill tool with `methods-spike:build-method` |
| The specification method (also called AI-PRD) | Call the Skill tool with `methods-spike:specification-method` |

Once a method is running:
- Never load the other method's skill, and never read a file in its folder, even when the work
  touches the other method's subject.
- Read rule files only from the plugin folder above, never from a copy found elsewhere.
"""

AFTER_COMPACTION = """
## This session was just compacted

The rule files it had read are now only summarized. If it was running a method, then before
continuing, read again, in full:
1. every file in the "Load at workflow start" section of that method's skill;
2. the rule file of the stage in progress, and of each extension that is on.

If the skill's text is no longer in the conversation, call the Skill tool for that method first.
"""


def main():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        event = {}
    if not isinstance(event, dict):
        event = {}
    source = event.get("source", "unknown")
    session = event.get("session_id", "")
    index_id = hashlib.sha256(f"{session}:{source}".encode()).hexdigest()[:10]
    text = INDEX.format(source=source, index_id=index_id, root=ROOT)
    if source == "compact":
        text += AFTER_COMPACTION
    sys.stdout.write(text)


if __name__ == "__main__":
    main()
