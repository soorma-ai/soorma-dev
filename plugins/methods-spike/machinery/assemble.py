# SPDX-License-Identifier: FSL-1.1-ALv2
"""Assemble one copy of the methods' rules from a base and an ordered list of layers.

So far this reads the inputs and refuses the ones that break a rule. It doesn't build the copy yet.

    inputs = read(base_folder, layer_folders)      # upper layers first, any number of them

read() raises Refused with every problem it found, each one naming what it is about. The file formats and
the rules are described in soorma-dev's spikes/methods-machinery/assembly.md.
"""

import json
import re
from dataclasses import dataclass
from pathlib import Path

NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
VERSION = re.compile(r"[A-Za-z0-9]+(?:[.+-][A-Za-z0-9]+)*")
OPERATIONS = ("add", "tighten", "replace")
DELTA_FIELDS = ("target", "operation", "base")

ANCHOR_LIKE = re.compile(r"<!--\s*(?:base|soorma):", re.I)
BEGIN = re.compile(r"\s*<!-- (?:base:begin id=(?P<base>[a-z0-9-]+) mode=(?P<mode>default|lock)"
                   r"|soorma:begin id=(?P<soorma>[a-z0-9-]+) kind=[a-z]+) -->")
END = re.compile(r"\s*<!-- (?P<kind>base|soorma):end id=(?P<id>[a-z0-9-]+) -->")
IN_FENCE = re.compile(r'\s*<!-- soorma:in-fence id=(?P<id>[a-z0-9-]+) kind=[a-z]+ text=".+" -->')
FENCE = re.compile(r"\s*(`{3,}(?=[^`]*$)|~{3,})")


class Refused(Exception):
    """The inputs break a rule. `problems` lists every one."""

    def __init__(self, problems):
        super().__init__("\n".join(problems))
        self.problems = problems


@dataclass
class Section:
    """A base section: its file in the copy, and the line indexes of its two anchors there."""
    mode: str
    file: str
    begin: int
    end: int


@dataclass
class Base:
    name: str
    version: str
    sections: dict  # by ID
    files: dict     # each file's text, by its path in the copy


@dataclass
class Delta:
    layer: str
    name: str
    target: str
    operation: str
    base: str
    text: str

    def __str__(self):
        return f"{self.layer}/{self.name}"


@dataclass
class Layer:
    kind: str
    name: str
    version: str
    base: str
    locks: list
    deltas: list


@dataclass
class Inputs:
    base: Base
    layers: list


def read(base_folder, layer_folders):
    problems = []
    base = read_base(Path(base_folder), problems)
    layers = [read_layer(Path(folder), f"layer {number} ({Path(folder).name})", problems)
              for number, folder in enumerate(layer_folders, start=1)]
    layers = [layer for layer in layers if layer]
    if base:
        check_layers(base, layers, problems)
    if problems:
        raise Refused(problems)
    return Inputs(base, layers)


# --- files ------------------------------------------------------------------


def is_link(root, path):
    """Whether this path, or a folder on the way to it from root, is a link."""
    place = root
    for part in Path(path).parts:
        place = place / part
        if place.is_symlink():
            return True
    return False


def read_text(root, path, place, problems):
    """The file's text, or None and a problem. Only UTF-8 with plain line ends passes."""
    if is_link(root, path):
        problems.append(f"{place}, {path}: a link")
        return None
    if not (root / path).is_file():
        problems.append(f"{place}, {path}: missing")
        return None
    try:
        text = (root / path).read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        problems.append(f"{place}, {path}: not UTF-8 text")
        return None
    if "\r" in text:
        problems.append(f"{place}, {path}: has a carriage return, not plain line ends")
        return None
    return text


def files_below(root, folder, place, problems):
    """The paths, from root, of every file below this folder. A link is a problem, and isn't followed."""
    paths = []
    for entry in sorted((root / folder).iterdir(), key=lambda entry: entry.name):
        path = entry.relative_to(root).as_posix()
        if entry.is_symlink():
            problems.append(f"{place}, {path}: a link")
        elif entry.is_dir():
            paths += files_below(root, path, place, problems)
        else:
            paths.append(path)
    return sorted(paths)


def read_object(root, path, place, required, optional, problems):
    """A JSON object with these fields and no others, or None and its problems.

    `optional` is None for a file that isn't ours to restrict, such as plugin.json.
    """
    text = read_text(root, path, place, problems)
    if text is None:
        return None
    repeated = []

    def pairs_to_dict(pairs):
        names = [name for name, _ in pairs]
        repeated.extend(name for name in dict.fromkeys(names) if names.count(name) > 1)
        return dict(pairs)

    try:
        data = json.loads(text, object_pairs_hook=pairs_to_dict)
    except ValueError:
        problems.append(f"{place}, {path}: not valid JSON")
        return None
    if not isinstance(data, dict):
        problems.append(f"{place}, {path}: not a JSON object")
        return None
    found = [f'"{name}" is given twice' for name in repeated]
    if optional is not None:
        found += [f'unknown field "{name}"' for name in data if name not in (*required, *optional)]
    found += [f'no "{name}"' for name in required if name not in data]
    for name, form, rule in (("kind", NAME, "lowercase letters, digits and hyphens"),
                             ("name", NAME, "lowercase letters, digits and hyphens"),
                             ("version", VERSION, "letters and digits, joined by dots, hyphens or plus signs")):
        if name in required and name in data and not (isinstance(data[name], str) and form.fullmatch(data[name])):
            found.append(f'"{name}" must be {rule}')
    problems += [f"{place}, {path}: {problem}" for problem in found]
    return None if found else data


# --- the base ---------------------------------------------------------------


def read_base(root, problems):
    """The base, or None and its problems."""
    before = len(problems)
    manifest = read_object(root, ".claude-plugin/plugin.json", "base", ("name", "version"), None, problems)
    settings = read_object(root, "base.json", "base", ("folders",), ("contract", "values"), problems)
    sources = copied_files(root, settings["folders"], problems) if settings else {}
    files, sections, used = {}, {}, {}
    for path, source in sorted(sources.items()):
        text = read_text(root, source, "base", problems)
        if text is not None:
            files[path] = text
            read_anchors(path, source, text, sections, used, problems)
    if len(problems) > before:
        return None
    return Base(manifest["name"], manifest["version"], sections, files)


def is_inside(path):
    """Whether a relative path is written plainly, and so stays inside the folder it starts from."""
    return isinstance(path, str) and all(part not in ("", ".", "..") for part in path.split("/")) and "\\" not in path


def copied_files(root, folders, problems):
    """Which base file becomes each file of the copy, by its path in the copy."""
    if not isinstance(folders, dict) or not folders:
        problems.append('base, base.json: "folders" must map folders of the copy to folders of the base')
        return {}
    sources = {}
    for target, folder in folders.items():
        if not is_inside(target):
            problems.append(f'base, base.json: "{target}" isn\'t a folder inside the copy')
        elif not is_inside(folder):
            problems.append(f'base, base.json: "{folder}" isn\'t a folder inside the base')
        elif is_link(root, folder):
            problems.append(f"base, {folder}: a link")
        elif not (root / folder).is_dir():
            problems.append(f'base, base.json: the base has no folder "{folder}"')
        else:
            for source in files_below(root, folder, "base", problems):
                path = target + source[len(folder):]
                if path in sources:
                    problems.append(f"base, {source}: a second file for {path}")
                else:
                    sources[path] = source
    return sources


def read_anchors(path, source, text, sections, used, problems):
    """Add the file's sections to `sections`, and the ID of every anchor to `used`, with its file.

    An anchor inside a code block is plain text.
    """
    found, damaged, opened, fence = [], [], [], None
    for index, line in enumerate(text.split("\n")):
        place = f"base, {source}, line {index + 1}"
        if fence:
            end = line.strip()
            if len(end) >= len(fence) and not end.strip(fence[0]):
                fence = None
            continue
        mark = FENCE.match(line)
        if mark:
            fence = mark.group(1)
            continue
        if not ANCHOR_LIKE.search(line):
            continue
        begin, end, in_fence = BEGIN.fullmatch(line), END.fullmatch(line), IN_FENCE.fullmatch(line)
        if not (begin or end or in_fence):
            damaged.append(f"{place}: damaged anchor: {line.strip()}")
            continue
        if end:
            if not opened:
                found.append(f'{place}: "{end["id"]}" ends but never began')
                continue
            kind, anchor, mode, first = opened.pop()
            if (kind, anchor) != (end["kind"], end["id"]):
                found.append(f'{place}: "{anchor}" ends with another ID, "{end["id"]}"')
            elif kind == "base" and anchor not in sections:
                sections[anchor] = Section(mode, path, first, index)
            continue
        anchor = in_fence["id"] if in_fence else begin["base"] or begin["soorma"]
        if anchor in used:
            found.append(f'{place}: the ID "{anchor}" is already used in {used[anchor]}')
        used.setdefault(anchor, source)
        if begin:
            if opened:
                found.append(f'{place}: "{anchor}" begins inside "{opened[-1][1]}"')
            opened.append(("base" if begin["base"] else "soorma", anchor, begin["mode"], index))
    found += [f'base, {source}, line {first + 1}: "{anchor}" has no end' for _, anchor, _, first in opened]
    # One damaged anchor makes its partner look wrong too, so only the damaged ones are reported.
    problems += damaged or found


# --- the layers -------------------------------------------------------------


def read_layer(root, place, problems):
    """One layer, or None and its problems."""
    data = read_object(root, "layer.json", place, ("kind", "name", "version", "base"), ("values", "locks"), problems)
    if data is None:
        return None
    locks = data.get("locks", [])
    if not isinstance(locks, list) or not all(isinstance(lock, str) for lock in locks):
        problems.append(f'{place}, layer.json: "locks" must be a list of section IDs')
        locks = []
    return Layer(data["kind"], data["name"], data["version"], data["base"], locks,
                 read_deltas(root, data["name"], place, problems))


def read_deltas(root, layer, place, problems):
    folder = root / "deltas"
    if folder.is_symlink():
        problems.append(f"{place}, deltas: a link")
        return []
    if not folder.exists():
        return []
    deltas = []
    for entry in sorted(folder.iterdir(), key=lambda entry: entry.name):
        path = f"deltas/{entry.name}"
        if not entry.is_symlink() and not (
                entry.is_file() and entry.suffix == ".md" and NAME.fullmatch(entry.stem)):
            problems.append(f"{place}, {path}: not a delta file, which is named like test-first.md")
            continue
        text = read_text(root, path, place, problems)
        delta = None if text is None else read_delta(layer, entry.stem, text, problems)
        if delta:
            deltas.append(delta)
    return deltas


def read_delta(layer, name, text, problems):
    """One delta, or None and its problems. Its header has the fields in DELTA_FIELDS and no others."""
    place = f"delta {layer}/{name}"
    lines = text.split("\n")
    if lines[0] != "---":
        problems.append(f"{place}: has no header: its first line isn't ---")
        return None
    if "---" not in lines[1:]:
        problems.append(f"{place}: its header has no closing ---")
        return None
    end = lines.index("---", 1)
    fields, found = {}, []
    for line in lines[1:end]:
        if line.startswith("#"):
            continue
        field, _, value = (part.strip() for part in line.partition(":"))
        if not field or not value:
            found.append(f'its header line "{line}" isn\'t "field: value"')
        elif field not in DELTA_FIELDS:
            found.append(f'its header has an unknown field "{field}"')
        elif field in fields:
            found.append(f'its header gives "{field}" twice')
        else:
            fields[field] = value
    found = found or [f'its header has no "{field}"' for field in DELTA_FIELDS if field not in fields]
    if fields.get("operation", "add") not in OPERATIONS:
        found.append(f'unknown operation "{fields["operation"]}": it can be add, tighten or replace')
    body = "\n".join(lines[end + 1:])
    if not body.strip():
        found.append("has no text")
    problems += [f"{place}: {problem}" for problem in found]
    return None if found else Delta(layer, name, text=body, **fields)


# --- the rules between them -------------------------------------------------


def check_layers(base, layers, problems):
    """Check each layer against the base and against the layers above it."""
    current = f"{base.name} {base.version}"
    locked = {anchor: base.name for anchor, section in base.sections.items() if section.mode == "lock"}
    names, changed = set(), {}
    for layer in layers:
        if layer.name in names:
            problems.append(f"layer {layer.name}: two layers have this name")
        names.add(layer.name)
        if layer.base != current:
            problems.append(f"layer {layer.name}: written for {layer.base}, but the base is {current}")
        for delta in layer.deltas:
            found = []
            if delta.base != current:
                found.append(f"written for {delta.base}, but the base is {current}")
            if delta.target not in base.sections:
                found.append(f'the base has no section "{delta.target}"')
            elif delta.target in locked:
                found.append(f'section "{delta.target}" is locked by {locked[delta.target]}')
            elif delta.operation == "replace":
                beside = [other for other in layer.deltas if other.target == delta.target and other is not delta]
                found += check_replacement(delta, changed.get(delta.target, []), beside)
            problems += [f"delta {delta}: {problem}" for problem in found]
        for delta in layer.deltas:
            changed.setdefault(delta.target, []).append(delta)
        for anchor in layer.locks:
            if anchor not in base.sections:
                problems.append(f'layer {layer.name}: locks "{anchor}", but the base has no such section')
            locked.setdefault(anchor, layer.name)


def check_replacement(delta, above, beside):
    """Why this delta may not replace its section: the one place that decides it.

    `above` holds the deltas of upper layers on the section, and `beside` the others of its own layer.
    """
    found = []
    if above:
        found.append(f'replaces section "{delta.target}", which a layer above changed: {", ".join(map(str, above))}')
    if beside:
        found.append(f'replaces section "{delta.target}", which its own layer also changes: '
                     f'{", ".join(map(str, beside))}')
    return found
