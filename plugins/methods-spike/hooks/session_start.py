# SPDX-License-Identifier: FSL-1.1-ALv2
"""SessionStart hook: check the copy of the methods that the repository names, and print the result for the session.

The output is the provenance record, then the methods index, or why no method can run. It fires in every session, so
the index names both methods and holds neither one's rules. It gives the copy's own name for the build method, and that
method's folder and state file, because an organization can set all three. Keep the output under 10,000 characters:
over that, Claude Code hands the session a file path instead.

It also leaves a verdict for the session in the plugin's data folder. The gate, gate.py, looks it up and refuses the
methods without a good one. This hook holds what belongs to Claude Code. The check itself is in
machinery/provenance.py.
"""

import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "hooks"), str(ROOT / "machinery")]
import provenance  # noqa: E402
from gate import SESSION, verdict_place  # noqa: E402

STARTS = ("startup", "resume", "clear", "compact", "fork")
NAME, FOLDER, STATE_FILE = "build-method-name", "build-docs-folder", "build-state-file"  # configured values, in base.json

INDEX = """\
# Methods index (methods-spike plugin)

- source: {source}
- index id: {index_id}
- plugin folder: {root}
{lines}
This plugin holds two development methods: the build method{called}, and
the specification method (also called AI-PRD). A session runs one of them, or neither. Which one is
decided by name: the user, or the session's opening message, says so. A request that only
mentions a PRD, a specification, code or a build names no method. If no method is named, ignore
this plugin and work as usual.
{asked}"""

OTHER_NAME = """
The build method is called {name} here. If somebody asks for {default}, ask whether they mean {name}. \
Don't load the method before they say yes.
"""

OFFER = """
| Named | First action, before any other tool call or answer |
|---|---|
| The build method{called} | Call the Skill tool with `methods-spike:build-method` |
| The specification method (also called AI-PRD) | Call the Skill tool with `methods-spike:specification-method` |

Once a method is running:
- Never load the other method's skill, and never read a file in its folders, even when the work
  touches the other method's subject.
- Read rule files only from the copy named above, never from anywhere else, the plugin's other folders
  included.
"""

AFTER_COMPACTION = """
## This session was just compacted

The rule files it had read are now only summarized. If it was running a method, then before
continuing, read again, in full:
1. every file in the "Load at workflow start" section of that method's skill;
2. the rule file of the stage in progress, and of each extension that is on.

If the skill's text is no longer in the conversation, call the Skill tool for that method first.
"""

REFUSAL = """
## No method can run in this session

{why}

If the user names one of the methods, tell them this. Both skills are refused, and so are the fetched copies
and the plugin folder. Don't take the rules from anywhere else. Other work isn't affected.
"""

HOW_TO_NAME = """\
This repository names no copy of the methods. To name one, commit a file `.methods.json` at the top of the
repository. It gives the repository that holds the copy, a tag there, and the copy's folder:

```json
{"source": "https://example.com/our-methods", "tag": "v1.0.0", "copy": "methods/copy"}
```

Then start a new session."""

EDITED = """\
The copy differs from what its recorded inputs give. The user can repair it, outside this session:
delete the folder {copy}, then start a new session, which fetches the copy again.
Here, every command that names the folder is refused. If the copy is refused again after that, it is
wrong at its tag, and that is for the people who release it."""

# For a team's plugin, which holds the copy itself.
NOT_THE_TAGS = """\
The plugin's own copy isn't the one at the tag {tag}, which this repository names. The user can repair
it, outside this session: install the plugin's release {tag} again, then start a new session.
Here, every command that names the plugin's folder is refused. If the copy is refused again after that,
it is wrong at its tag, and that is for the people who release it."""


class Refusal(Exception):
    """No method can run, and there is no copy to make a record of. `reason` is the short form, for the verdict."""

    def __init__(self, reason, why):
        super().__init__(why)
        self.reason, self.why = reason, why


def read_event():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        event = {}
    return event if isinstance(event, dict) else {}


def check_copy(source, session):
    """The finished check of the copy that the session's repository names."""
    if source not in STARTS or not session:
        raise Refusal("the event couldn't be read", "The event of this session's start couldn't be read.")
    folder, data = os.environ.get("CLAUDE_PROJECT_DIR"), os.environ.get("CLAUDE_PLUGIN_DATA")
    if not folder:
        raise Refusal("the session's folder isn't known", "CLAUDE_PROJECT_DIR isn't set, so there is no folder in which to "
                                                          f"look for {provenance.SETTINGS}.")
    try:
        settings = provenance.find_settings(folder)
    except provenance.BadSettings as bad:
        problems = [f"- {problem}" for problem in provenance.shorten(bad.problems)]
        raise Refusal(f"{provenance.SETTINGS} is damaged", "\n".join(
            [f"The file that names the copy, {bad.place}, has to be repaired first:", *problems])) from None
    if not settings:
        raise Refusal("no copy is named", HOW_TO_NAME)
    check = provenance.Check(source, ROOT, settings)
    if data:
        check.run(Path(data) / "cache")
    else:
        check.stop("the plugin has no folder for its data", "CLAUDE_PLUGIN_DATA isn't set, so there is no place for the "
                                                            "cache and the verdict.")
    return check


def take_verdict(place):
    """The record that the session's last start left. It is removed, so that a start that never ends leaves none."""
    try:
        previous = json.loads(place.read_bytes())["record"]
        place.unlink()
    except (OSError, ValueError, KeyError, TypeError):
        return None  # If it can't be removed, then this start can't write its own either, and says so.
    return previous


def leave_verdict(place, check, refusal):
    verdict = {"copy": str(check.copy) if check and check.copy else None, "runs": bool(check and check.runs),
               "reason": check.result() if check else refusal.reason, "record": check.record() if check else None}
    place.parent.mkdir(parents=True, exist_ok=True)
    beside = place.with_suffix(".new")
    beside.write_text(json.dumps(verdict, indent=2) + "\n", encoding="utf-8")
    os.replace(beside, place)


def default_name():
    """The plugin's own name for the build method, which only base.json holds. None if it can't be read there."""
    try:
        return provenance.one_line(json.loads((ROOT / "base.json").read_bytes())["values"][NAME]["default"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def answer(source, index_id, check, refusal, previous):
    """What the session is given: the record if there is one, then the index and the methods, or the refusal."""
    runs = check and check.runs
    values = check.values if check else {}
    default = default_name()
    name = values.get(NAME) or default
    called = f" (also called {name})" if name else ""
    asked = OTHER_NAME.format(name=name, default=default) if default and name != default else ""
    record = f"{check.record()}\n\n" if check else ""
    shown = {"name": name}
    if runs:
        due = source != "compact" or provenance.changed(check.record(), previous)
        lines = (f"- copy: {check.copy}\n- copy state: {check.verdict.verdict}\n- record: "
                 + ("due in the audit log\n" if due else "not due in the audit log, because it hasn't changed\n"))
        shown.update({"folder": values.get(FOLDER), "state file": values.get(STATE_FILE)})
        rest = OFFER.format(called=called) + (AFTER_COMPACTION if source == "compact" else "")
        rest += "".join(f"\n{said}\n" for said in provenance.shorten(check.said))
    else:
        lines, rest = "- copy: none\n", REFUSAL.format(why=why_refused(check) if check else refusal.why)
    lines += "".join(f"- build method {what}: {value}\n" for what, value in shown.items() if value)
    return record + INDEX.format(source=source, index_id=index_id, root=ROOT, lines=lines, called=called, asked=asked) + rest


def why_refused(check):
    said = [f"The copy is refused: {check.verdict.verdict}. The record above says why.", *provenance.shorten(check.said)]
    if check.repair == provenance.FETCH_AGAIN:
        said.append(EDITED.format(copy=check.fetched))
    elif check.repair == provenance.INSTALL_AGAIN:
        said.append(NOT_THE_TAGS.format(tag=check.settings.tag))
    return "\n\n".join(said)


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # A file's name can hold what the terminal can't show.
    event = read_event()
    source, session = event.get("source"), event.get("session_id")
    source = source if isinstance(source, str) else "unknown"
    session = session if isinstance(session, str) and SESSION.fullmatch(session) else ""
    place = verdict_place(session)
    previous = take_verdict(place) if place else None
    check = refusal = None
    try:
        check = check_copy(source, session)
    except Refusal as error:
        refusal = error
    except Exception as error:
        refusal = Refusal("the start failed", f"The check couldn't begin, because the start failed: {error!r}")
    try:
        if place:
            leave_verdict(place, check, refusal)
    except OSError as error:  # Without a verdict the gate refuses the methods, so this start has to as well.
        if check:
            check.fail(error)
    index_id = hashlib.sha256(f"{session}:{source}".encode()).hexdigest()[:10]
    sys.stdout.write(answer(source, index_id, check, refusal, previous))


if __name__ == "__main__":
    main()
