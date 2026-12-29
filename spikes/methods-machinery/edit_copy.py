# SPDX-License-Identifier: FSL-1.1-ALv2
"""Edit one rule in a fetched copy, and bring the copy's own hashes up to date: the edit of check 4 (V-13, reading 8).

    python3 -I edit_copy.py COPY FILE

COPY is the copy's folder in the plugin's cache, as a good run's start named it after "- copy:". FILE is a rule file, by
its path in the copy.

FILE gets one more line at its end. In copy.json, FILE's hash and the copy's own then fit the new text, so nothing in the
copy itself shows the edit. Only a rebuild from the recorded inputs does, and that is what the check wants to see.

It refuses a folder that isn't in the plugin's cache, a copy whose hashes don't fit already, and a second edit of the same
file. Then it changes nothing. The exit code is 0 after an edit, 1 after a refusal, and 2 when it is called wrongly. The
hashes are worked out here, not by the plugin's code.
"""

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

LINE = "- An edit made for a check: this line isn't in the released copy.\n"
RULES = "build-method/rules/"


class Refused(Exception):
    """Why there is no edit, in words for the person who asked for it."""


def hashes(copy):
    """The hash of every file in the copy, but for copy.json."""
    return {path.relative_to(copy).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(copy.rglob("*")) if path.is_file() and path != copy / "copy.json"}


def hash_of_all(listed):
    """The copy's own hash: of the list of its files that `shasum -a 256` prints."""
    return hashlib.sha256("".join(f"{listed[name]}  {name}\n" for name in sorted(listed)).encode()).hexdigest()


def edit(copy, file):
    copy = Path(os.path.realpath(copy))
    if not re.search(r"/cache/copies/[^/]+/files$", copy.as_posix()):
        raise Refused(f"{copy} isn't a copy in the plugin's cache")
    record = json.loads((copy / "copy.json").read_text(encoding="utf-8"))
    listed = hashes(copy)
    if record["files"] != listed or record["sha256"] != hash_of_all(listed):
        raise Refused(f"copy.json doesn't fit the files in {copy}, so something was changed there before")
    if file not in listed or not (file.startswith(RULES) and file.endswith(".md")):
        raise Refused(f"{file} isn't a rule file of this copy")
    text = (copy / file).read_text(encoding="utf-8")
    if LINE in text:
        raise Refused(f"{file} was edited already")
    with (copy / file).open("a", encoding="utf-8") as opened:
        opened.write(LINE)
    listed = hashes(copy)
    record["files"][file], record["sha256"] = listed[file], hash_of_all(listed)
    (copy / "copy.json").write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("copy", metavar="COPY")
    parser.add_argument("file", metavar="FILE")
    given = parser.parse_args(argv)
    try:
        edit(given.copy, given.file)
    except (Refused, OSError, ValueError, KeyError, TypeError) as error:
        print(f"stopped: {error}", file=sys.stderr)
        return 1
    print(f"edited: {given.file}, and its hash and the copy's in copy.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
