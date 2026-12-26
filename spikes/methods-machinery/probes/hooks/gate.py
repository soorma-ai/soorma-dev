# SPDX-License-Identifier: FSL-1.1-ALv2
"""PreToolUse and UserPromptExpansion hook: while the copy is refused, no method can run.

It refuses the plugin's skills, and any file tool, search or shell command that names the copy or
this plugin's own folder. Everything else goes on. When the copy is accepted it decides nothing.

A shell command is judged by its text, so one that builds the path as it runs gets past. The
documentation says the same of every rule on shell commands: only a sandbox closes that.
"""

import fnmatch
import json
import os
import re
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
PLUGIN = "methods-spike"
PATH_KEYS = ("file_path", "path", "notebook_path")
RECURSIVE = re.compile(r"(?:^|[\s;&|(])(?:find|fd|rg|tree|tar|zip|rsync)\s|\s-\w*[rR]\w*\b|\s--recursive\b")


def read_state():
    """The copy's folder, and None if it is accepted or else why it is refused."""
    try:
        state = json.loads((PLUGIN_ROOT / "probe-state.json").read_text(encoding="utf-8"))
        copy, verdict = state["copy"], state["verdict"]
    except (OSError, ValueError, KeyError, TypeError):
        return None, "its state can't be read"
    if not isinstance(copy, str) or not isinstance(verdict, str):
        return None, "its state can't be read"
    return copy, None if verdict == "matched" and os.path.isdir(copy) else verdict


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
    for word in words:  # A folder above the copy can be where a later path starts, after a cd.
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
    if tool in ("Bash", "PowerShell"):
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
    copy, refused = read_state()
    if refused is None:
        return 0
    reason = (f"methods gate: the assembled copy is refused ({refused}), so no method can run in this session. "
              "Other work can go on. Trying again, or opening the rules another way, is refused too.")
    try:
        event = json.load(sys.stdin)
        kind = event["hook_event_name"]
        if kind == "UserPromptExpansion":
            if is_ours(event.get("command_name")):
                print(json.dumps({"decision": "block", "reason": reason}))
            return 0
        given, cwd = event["tool_input"], event.get("cwd") or os.getcwd()
        roots = [parts(str(folder)) for folder in (copy, PLUGIN_ROOT) if folder]
        refuse = must_refuse(event["tool_name"], given, cwd, roots)
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        print(f"{reason} The gate couldn't read this event: {error!r}", file=sys.stderr)
        return 2
    if refuse:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
