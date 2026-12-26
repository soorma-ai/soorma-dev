# SPDX-License-Identifier: FSL-1.1-ALv2
"""Build an assembled copy again from its recorded inputs, and compare the two.

    python3 -I rebuild.py --copy <folder> --base <folder> --layer <folder> ...

Give the layers from upper to lower. The exit code is 0 when the copy matches, 1 when it doesn't or can't be
checked, with every reason on standard error, and 2 when the command is called wrongly. Nothing is written.

rebuild() is the same check for other code. compare_own_hashes() is the weaker one for a copy whose base can't be
had: it finds an accidental edit, but not one that also updates the hashes in copy.json. The rules are described in
soorma-dev's spikes/methods-machinery/session-start.md.
"""

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python3 -I leaves the script's own folder out.
import assemble  # noqa: E402

# The words of the provenance record's `rebuild` field, as the contract gives them.
MATCHED, MISMATCHED, NOT_CHECKED, STOPPED = "matched", "mismatched", "not checked", "stopped"
IGNORED = ".DS_Store"  # macOS writes it when somebody opens the folder.


@dataclass
class Result:
    verdict: str
    reasons: list  # what differs, or why the copy couldn't be checked


def rebuild(copy_folder, base_folder, layer_folders):
    """Compare every file of the copy, copy.json included, with what these inputs give."""
    copy = read_copy(copy_folder)
    record = read_record(copy)
    stop = other_format(record) or wrong_inputs(record, base_folder, layer_folders)
    if stop:
        return Result(STOPPED, stop)
    try:
        built = assemble.build(base_folder, layer_folders)
    except assemble.Refused as refusal:
        return Result(MISMATCHED, [f"the recorded inputs don't build: {problem}" for problem in refusal.problems])
    found = differences(built, copy)
    return Result(MISMATCHED, found) if found else Result(MATCHED, [])


def compare_own_hashes(copy_folder):
    """Compare the copy's files with the hashes in its own copy.json. At best the copy is still "not checked"."""
    copy = read_copy(copy_folder)
    record = read_record(copy)
    stop = other_format(record)
    if stop:
        return Result(STOPPED, stop)
    if assemble.RECORD not in copy:
        return Result(MISMATCHED, [f"{assemble.RECORD} is missing"])
    listed = record.get("files")
    if not isinstance(listed, dict):
        return Result(MISMATCHED, [f"{assemble.RECORD} was edited"])
    files = {path: data for path, data in copy.items() if path != assemble.RECORD}
    hashes = {path: None if data is None else assemble.file_hash(data) for path, data in files.items()}
    found = differences(listed, hashes)
    if not found and assemble.list_hash(files) != record.get("sha256"):
        found = [f"{assemble.RECORD} was edited"]
    return Result(MISMATCHED, found) if found else Result(NOT_CHECKED, [])


def read_copy(folder):
    """The bytes of every file below the folder, by its path there. A link gives None, and isn't followed."""
    folder = Path(folder)
    copy = {}
    for entry in folder.iterdir():
        if entry.is_symlink():
            copy[entry.name] = None
        elif entry.is_dir():
            copy.update({f"{entry.name}/{path}": data for path, data in read_copy(entry).items()})
        elif entry.name != IGNORED:
            copy[entry.name] = entry.read_bytes()
    return copy


def read_record(copy):
    """What copy.json holds, or nothing if it is missing or damaged. The comparison then names it."""
    try:
        record = json.loads(copy.get(assemble.RECORD) or b"")
    except ValueError:
        return {}
    return record if isinstance(record, dict) else {}


def other_format(record):
    """Why this plugin can't read the copy's record, as a list of one or none."""
    number = record.get("format")
    if not isinstance(number, int) or number == assemble.FORMAT:
        return []
    return [f"the copy is in format {number}, and this plugin reads format {assemble.FORMAT}"]


def wrong_inputs(record, base_folder, layer_folders):
    """How the given inputs aren't the recorded ones. Nothing, if either can't be read: building then says why."""
    recorded = record.get("inputs")
    if not isinstance(recorded, list) or not all(isinstance(entry, dict) for entry in recorded):
        return []
    recorded = [tuple(entry.get(field) for field in ("kind", "name", "version")) for entry in recorded]
    base = assemble.read_object(Path(base_folder), ".claude-plugin/plugin.json", "", ("name", "version"), None, [])
    layers = [assemble.read_object(Path(folder), "layer.json", "", ("kind", "name", "version"), None, [])
              for folder in layer_folders]
    if not all(map(all, recorded)) or not all([base, *layers]):
        return []
    given = [("base", base["name"], base["version"])]
    given += [(layer["kind"], layer["name"], layer["version"]) for layer in layers]
    found = [f"the copy records {' '.join(map(str, entry))}, which wasn't given" for entry in recorded if entry not in given]
    found += [f"{' '.join(entry)} was given, which the copy doesn't record" for entry in given if entry not in recorded]
    if not found and given != recorded:
        found = [f"the layers were given in another order than the copy records: {', '.join(str(e[1]) for e in recorded[1:])}"]
    return found


def differences(expected, found):
    """Each path at which the two differ, in order, and how."""
    said = []
    for path in sorted({*expected, *found}):
        if path not in found:
            said.append(f"{path} is missing")
        elif path not in expected:
            said.append(f"{path} was added")
        elif expected[path] != found[path]:
            said.append(f"{path} was edited")
    return said


# --- the command ------------------------------------------------------------


def read_arguments(arguments):
    """The command's arguments. Exits with 2 if they are wrong."""
    parser = argparse.ArgumentParser(
        description="Build an assembled copy again from its inputs, and compare the two.", allow_abbrev=False)
    parser.add_argument("--copy", action="append", required=True, metavar="<folder>", help="the copy to check")
    parser.add_argument("--base", action="append", required=True, metavar="<folder>", help="the base it was built from")
    parser.add_argument("--layer", action="append", default=[], metavar="<folder>",
                        help="a layer it was built from; give this once for each one, from upper to lower")
    given = parser.parse_args(arguments)
    for name in ("copy", "base"):
        if len(getattr(given, name)) > 1:
            parser.error(f"argument --{name}: given twice")
    return given.copy[0], given.base[0], given.layer


def main(arguments=None):
    copy, base, layers = read_arguments(arguments)
    folders = [("--copy", copy), ("--base", base), *(("--layer", layer) for layer in layers)]
    absent = [f"{option} {folder}: not a folder" for option, folder in folders if not Path(folder).is_dir()]
    try:
        result = Result(STOPPED, absent) if absent else rebuild(copy, base, layers)
        if result.verdict == MATCHED:
            files = read_copy(copy)
            print(f"{MATCHED}: {len(files) - 1} files, sha256 {read_record(files)['sha256']}")
            return 0
    except OSError as error:
        result = Result(STOPPED, [f"can't read: {error}"])
    print("\n".join(f"{result.verdict}: {reason}" for reason in result.reasons), file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
