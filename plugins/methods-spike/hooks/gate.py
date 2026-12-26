# SPDX-License-Identifier: FSL-1.1-ALv2
"""PreToolUse and UserPromptExpansion hook: without a good verdict on the copy, no method can run.

The session's start leaves the verdict (session_start.py). Until there is a good one, this refuses the plugin's
skills, and any file tool, search or shell command that reaches a fetched copy, the rest of the cache, or this
plugin's own folder. Everything else goes on. With a good verdict it decides nothing.

It guards against accidents. A shell command is judged by its text, so one that builds the path as it runs gets past.
Exit code 2 blocks. If the gate can't even start, onFailure in hooks.json blocks.
"""

import fnmatch
import json
import os
import re
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
PLUGIN = "methods-spike"
SESSION = re.compile(r"[A-Za-z0-9-]+")
PATH_KEYS = ("file_path", "path", "notebook_path")
RECURSIVE = re.compile(r"(?:^|[\s;&|(])(?:find|fd|rg|tree|tar|zip|rsync)\s|\s-\w*[rR]\w*\b|\s--recursive\b")
REASON = 300  # characters of the start's reason. The rest is in the record.


# --- the verdict ---


def verdict_place(session):
    """Where a session's verdict is, or None if there can't be one."""
    data = os.environ.get("CLAUDE_PLUGIN_DATA")
    return Path(data) / "verdicts" / f"{session}.json" if data and SESSION.fullmatch(session) else None


def read_verdict(session):
    """Why no method can run, or None if one can, and the copy's folder if the verdict names one."""
    none = "this session has no verdict on a copy, so its start has to run again"
    try:
        verdict = json.loads(verdict_place(session).read_bytes())
        runs, reason, copy = verdict["runs"], verdict["reason"], verdict.get("copy")
    except (AttributeError, OSError, ValueError, KeyError, TypeError):
        return none, None
    if runs is True:
        return None, copy
    if runs is not False or not isinstance(reason, str):
        return none, None
    return reason if len(reason) <= REASON else f"{reason[:REASON]}...", copy if isinstance(copy, str) else None


# --- what a call reaches ---


def parts(path, base=""):
    """A path's components with links resolved. Case is dropped: some file systems ignore it."""
    full = os.path.join(base, os.path.expanduser(os.path.expandvars(path)))
    try:
        full = os.path.realpath(full)
    except ValueError:  # A character no file name can hold.
        full = os.path.normpath(full)
    return Path(full.casefold()).parts


def within(path, root):
    return path[:len(root)] == root


def reaches(pattern, root):
    """Whether a path with wildcards can name the root or something in it."""
    for at, part in enumerate(root):
        if at < len(pattern) and pattern[at] == "**":
            return True
        if at >= len(pattern) or not fnmatch.fnmatchcase(part, pattern[at]):
            return False
    return True


def shell_reaches(command, cwd, roots):
    text = command.replace("\\ ", " ").casefold()
    if any(os.path.join(*root) in text for root in roots):
        return True
    words = [w for w in re.split(r"[\s'\"`;|&()<>=]+", command) if w]
    bases = [cwd]
    for word in words:  # A folder above a root can be where a later path starts, after a cd.
        if any(within(root, parts(word, cwd)) for root in roots) and ("/" in word or word.startswith((".", "~", "$"))):
            bases.append(os.path.join(cwd, os.path.expanduser(os.path.expandvars(word))))
    named = [parts(word, base) for base in bases for word in words] + [parts(cwd)]
    if any(within(path, root) or reaches(path, root) for path in named for root in roots):
        return True
    return bool(RECURSIVE.search(command)) and any(within(root, parts(base)) for base in bases for root in roots)


def is_ours(name):
    if not isinstance(name, str):
        return True  # A skill call the gate can't read could be one of ours.
    plugin, _, skill = name.lstrip("/").rpartition(":")
    return plugin == PLUGIN if plugin else (PLUGIN_ROOT / "skills" / skill).is_dir()


def must_refuse(tool, given, cwd, roots):
    if tool == "Skill":
        return is_ours(given.get("skill") or given.get("command"))
    if tool in ("Bash", "PowerShell", "Monitor"):
        return shell_reaches(str(given.get("command", "")), cwd, roots)
    paths = [parts(str(given[key]), cwd) for key in PATH_KEYS if given.get(key)]
    if tool in ("Grep", "Glob"):
        base = os.path.join(cwd, str(given.get("path") or ""))
        paths.append(parts(base))
        if tool == "Glob":
            pattern = parts(str(given.get("pattern", "")), base)
            if any(reaches(pattern, root) for root in roots):
                return True
        # A search from a folder above looks inside too.
        if any(within(root, path) for path in paths for root in roots):
            return True
    return any(within(path, root) for path in paths for root in roots)


def main():
    reason = "methods gate: this event couldn't be read, so it is blocked."
    try:
        event = json.load(sys.stdin)
        refused, copy = read_verdict(event.get("session_id"))
        if refused is None:
            return 0
        reason = (f"methods gate: no method can run in this session ({refused}). Their skills, the fetched copies and the "
                  "plugin's own folder are refused, in whatever way they are opened. Other work can go on. What the user "
                  "can do about it is in the methods index that the session received at its start.")
        if event["hook_event_name"] == "UserPromptExpansion":
            if is_ours(event.get("command_name")):
                print(json.dumps({"decision": "block", "reason": reason}))
            return 0
        data = os.environ.get("CLAUDE_PLUGIN_DATA")
        roots = [parts(str(folder)) for folder in (PLUGIN_ROOT, data and Path(data) / "cache", copy) if folder]
        refuse = must_refuse(event["tool_name"], event["tool_input"], event.get("cwd") or os.getcwd(), roots)
    except Exception as error:
        print(f"{reason} The gate failed on this event: {error!r}", file=sys.stderr)
        return 2
    if refuse:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
