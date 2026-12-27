# SPDX-License-Identifier: FSL-1.1-ALv2
"""Assemble one copy of the methods' rules from a base and an ordered list of layers.

    python3 -I assemble.py --base <folder> --layer <folder> ... --out <folder>

Give the layers from upper to lower, as many as there are. --out is a new or an empty folder. The exit code is
0 when the copy is built, 1 when it is refused or can't be written, with every problem on standard error, and 2
when the command is called wrongly. Without a copy, nothing is left behind.

build() is the same work without the writing: it gives the bytes of every file of the copy, so that a copy can
be built again and compared. The file formats and the rules are described in soorma-dev's
spikes/methods-machinery/assembly.md.
"""

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

FORMAT = 1  # of copy.json, the copy's record
RECORD = "copy.json"

NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
VERSION = re.compile(r"[A-Za-z0-9]+(?:[.+-][A-Za-z0-9]+)*")
OPERATIONS = ("add", "tighten", "replace")
DELTA_FIELDS = ("target", "operation", "base")

# Every {{ in a text. It has a name only if it begins a well-formed token. In {{{name}}, the first brace is plain
# text, and the token begins at the second. With one brace more, the first two are found here, with no name.
TOKEN = re.compile(r"(?!\{\{\{" + NAME.pattern + r"\}\})\{\{(?:(?P<name>" + NAME.pattern + r")\}\})?")

# Anything that looks like an anchor or a mark, damaged or not, and what to call it.
MARK = re.compile(r"<!--\s*(base|soorma|delta):", re.I)
CALLED = {"base": "a base: anchor", "soorma": "a soorma: anchor", "delta": "a delta: mark"}
ONLY = {"base": "which only the base may hold", "soorma": "which only the base may hold",
        "delta": "which only the script may write"}
BEGIN = re.compile(r"\s*<!-- (?:base:begin id=(?P<base>[a-z0-9-]+) mode=(?P<mode>default|lock)"
                   r"|soorma:begin id=(?P<soorma>[a-z0-9-]+) kind=[a-z]+) -->")
END = re.compile(r"\s*<!-- (?P<kind>base|soorma):end id=(?P<id>[a-z0-9-]+) -->")
IN_FENCE = re.compile(r'\s*<!-- soorma:in-fence id=(?P<id>[a-z0-9-]+) kind=[a-z]+ text=".+" -->')
# A code block's first line, and the quote and list marks that may stand before it. The same rule as in
# soorma-dev's tools/validate.py, which the plugin can't import.
CONTAINER = re.compile(r"(?:[ \t]*(?:>|(?:[-*+]|\d{1,9}[.)])(?:[ \t]+|$)))*[ \t]*")
FENCE = re.compile(r"(`{3,})[^`]*$|(~{3,})")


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
    sources: dict   # each file's path in the base, by its path in the copy
    values: dict    # each value's declaration, by name
    contract: str   # the version that the contract gives itself


@dataclass
class Delta:
    layer: str
    name: str
    target: str
    operation: str
    base: str
    text: str
    first_line: int  # the text's first line number in the delta's file

    def __str__(self):
        return f"{self.layer}/{self.name}"


@dataclass
class Layer:
    kind: str
    name: str
    version: str
    base: str
    values: dict  # the value and lock of each one it sets, by name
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
        check_tokens(base, layers, problems)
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


def read_values(entries, place, required, optional, problems):
    """The entries of a `values` object that are whole, by name. Each has these fields and no others."""
    if not isinstance(entries, dict):
        problems.append(f'{place}: "values" must be an object')
        return {}
    values = {}
    for name, entry in entries.items():
        if not NAME.fullmatch(name):
            found = [f'"{name}" must be lowercase letters, digits and hyphens']
        elif not isinstance(entry, dict):
            found = [f'"{name}" must be an object']
        else:
            found = [f'"{name}" has an unknown field "{field}"' for field in entry if field not in (*required, *optional)]
            found += [f'"{name}" has no "{field}"' for field in required if field not in entry]
            if not isinstance(entry.get("lock", False), bool):
                found.append(f'the "lock" of "{name}" must be true or false')
            found += [f'the "{field}" of "{name}" {limit_broken(entry[field])}' for field in ("value", "default")
                      if field in entry and limit_broken(entry[field])]
        problems += [f"{place}: {problem}" for problem in found]
        if not found:
            values[name] = entry
    return values


def limit_broken(value):
    """What keeps this from being a value, or None. A value is one short piece of text for the middle of a line."""
    if not isinstance(value, str):
        return "isn't text"
    if not value:
        return "is empty"
    if len(f"{value}.".splitlines()) > 1:
        return "has a line break"
    if value != value.strip():
        return "has a space at one end"
    if "`" in value:
        return "has a backtick"
    if "{{" in value:
        return "has {{ in it"
    if "<!--" in value or "-->" in value:
        return "has a comment mark"
    return None


# --- code blocks and comments -----------------------------------------------


@dataclass
class Scan:
    marks: list     # (line index, line, kind) of each line with an anchor or mark, damaged or not
    flaws: list     # (line index, problem) of whatever hides text, or quotes a mark in the wrong way
    comment_at: int  # the line index of the first comment, if the text is nothing but comments


def scan(text, first_line=1):
    """Find the anchors and marks in a text, and what could hide them.

    A code block and a comment can't hold each other: whichever opens first wins, as in Markdown. A comment
    runs from <!-- to the next -->, on whatever line that is. `first_line` is the text's first line number in its
    file, for the one message that points at a second line.
    """
    marks, flaws = [], []
    fence = opened = None        # the open code block's fence, and its line
    comment = first = None       # the open comment's line, and the first comment's
    other_text = False
    for index, line in enumerate(text.split("\n")):
        if fence:
            # Only quote marks can stand before a closing fence, never a list mark.
            end = line.lstrip(" \t>").rstrip()
            if len(end) >= len(fence) and not end.strip(fence[0]):
                fence = None
            continue
        opening = comment is None and FENCE.match(line[CONTAINER.match(line).end():])
        if opening:
            fence, opened, other_text = opening[1] or opening[2], index, True
            continue
        position, kinds = 0, []
        while position < len(line):
            if comment is not None:
                close = line.find("-->", position)
                end = close if close >= 0 else len(line)
                mark = MARK.search(line, position, end)
                if mark:
                    kind = CALLED[mark[1].lower()]
                    flaws.append((index, f"{kind} inside the comment that opens on line {comment + first_line}"))
                if close >= 0:
                    comment = None
                position = end + 3
                continue
            start = re.compile(r"<!--|`+").search(line, position)
            other_text = other_text or bool(line[position:start.start() if start else None].strip())
            if not start:
                break
            if start[0] == "<!--":
                mark = MARK.match(line, start.start())
                if mark:
                    kinds.append(mark[1].lower())
                comment = index
                first = index if first is None else first
                position = start.start() + 2  # <!--> is a whole comment
                continue
            other_text = True
            end = re.compile(rf"(?<!`){start[0]}(?!`)").search(line, start.end())
            if end and "<!--" in line[start.end():end.start()]:
                flaw = (index, '"<!--" in inline code: only a closed code block can quote it')
                if flaw not in flaws:
                    flaws.append(flaw)
            position = end.end() if end else start.end()
        if kinds:
            marks.append((index, line, kinds[0]))
    if fence:
        flaws.append((opened, "a code block opens and never closes"))
    if comment is not None:
        flaws.append((comment, "a comment opens and never closes"))
    return Scan(marks, flaws, None if other_text else first)


# --- the base ---------------------------------------------------------------


def read_base(root, problems):
    """The base, or None and its problems."""
    before = len(problems)
    manifest = read_object(root, ".claude-plugin/plugin.json", "base", ("name", "version"), None, problems)
    settings = read_object(root, "base.json", "base", ("folders",), ("contract", "values"), problems)
    sources = copied_files(root, settings["folders"], problems) if settings else {}
    values = read_declarations(settings.get("values", {}), problems) if settings else {}
    files, sections, used = {}, {}, {}
    for path, source in sorted(sources.items()):
        text = read_text(root, source, "base", problems)
        if text is not None:
            files[path] = text
            read_anchors(path, source, text, sections, used, problems)
    if len(problems) > before:
        return None
    contract, problem = read_contract(settings, sources, files)
    if problem:
        problems.append(f"base, {problem}")
        return None
    return Base(manifest["name"], manifest["version"], sections, files, sources, values, contract)


def read_contract(settings, sources, files):
    """The version in the header of the contract that base.json names, and what is wrong with it, or None."""
    if "contract" not in settings:
        return None, 'base.json: no "contract"'
    named = settings["contract"]
    if not isinstance(named, str):
        return None, 'base.json: "contract" must be the path of a file in the base'
    text = next((files[path] for path, source in sources.items() if source == named), None)
    if text is None:
        return None, f'base.json: the contract, "{named}", isn\'t a file that goes into the copy'
    lines = text.split("\n")
    if lines[0] != "---":
        return None, f"{named}: has no header: its first line isn't ---"
    if "---" not in lines[1:]:
        return None, f"{named}: its header has no closing ---"
    header = lines[1:lines.index("---", 1)]
    versions = [line.partition(":")[2].strip() for line in header if line.partition(":")[0].rstrip() == "version"]
    if not versions:
        return None, f'{named}: its header has no "version"'
    if len(versions) > 1:
        return None, f'{named}: its header gives "version" twice'
    if not VERSION.fullmatch(versions[0]):
        return None, (f'{named}: the "version" in its header must be letters and digits, joined by dots, hyphens or '
                      "plus signs")
    return versions[0], None


def read_declarations(entries, problems):
    """The values the base declares: each one's default, its lock, who may set it, and what it may be."""
    place = "base, base.json"
    values = read_values(entries, place, ("default", "lock", "set-by"), ("allowed",), problems)
    for name, entry in values.items():
        if not isinstance(entry["set-by"], list) or not all(isinstance(kind, str) for kind in entry["set-by"]):
            problems.append(f'{place}: the "set-by" of "{name}" must be a list of kinds of layer')
        if "allowed" not in entry:
            continue
        if not isinstance(entry["allowed"], list):
            problems.append(f'{place}: the "allowed" of "{name}" must be a list of values')
            continue
        broken = [limit for limit in map(limit_broken, entry["allowed"]) if limit]
        problems += [f'{place}: an "allowed" value of "{name}" {limit}' for limit in broken]
        if not broken and entry["default"] not in entry["allowed"]:
            problems.append(f'{place}: the "default" of "{name}" isn\'t one of its allowed values: '
                            f'{", ".join(entry["allowed"])}')
    return values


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
    """Add the file's sections to `sections`, and the ID of every anchor to `used`, with its file."""
    result = scan(text)
    damaged, found, opened = list(result.flaws), [], []
    for index, line, kind in result.marks:
        begin, end, in_fence = BEGIN.fullmatch(line), END.fullmatch(line), IN_FENCE.fullmatch(line)
        if kind == "delta":
            damaged.append((index, f"{CALLED[kind]}, {ONLY[kind]}"))
        elif not (begin or end or in_fence):
            damaged.append((index, f"damaged anchor: {line.strip()}"))
        elif kind == "base" and line[0].isspace():
            damaged.append((index, f"indented anchor: {line.strip()}"))
        elif end:
            if not opened:
                found.append((index, f'"{end["id"]}" ends but never began'))
                continue
            kind, anchor, mode, first = opened.pop()
            if (kind, anchor) != (end["kind"], end["id"]):
                found.append((index, f'"{anchor}" ends with another ID, "{end["id"]}"'))
            elif kind == "base" and anchor not in sections:
                sections[anchor] = Section(mode, path, first, index)
        else:
            anchor = in_fence["id"] if in_fence else begin["base"] or begin["soorma"]
            if anchor in used:
                found.append((index, f'the ID "{anchor}" is already used in {used[anchor]}'))
            used.setdefault(anchor, source)
            if begin:
                if opened:
                    found.append((index, f'"{anchor}" begins inside "{opened[-1][1]}"'))
                opened.append((kind, anchor, begin["mode"], index))
    found += [(first, f'"{anchor}" has no end') for _, anchor, _, first in opened]
    # One damaged line makes its partner look wrong too, so only the damaged ones are reported.
    problems += [f"base, {source}, line {index + 1}: {problem}" for index, problem in sorted(damaged) or found]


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
    values = read_values(data.get("values", {}), f"{place}, layer.json", ("value", "lock"), (), problems)
    return Layer(data["kind"], data["name"], data["version"], data["base"], values, locks,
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
    result = scan(body, first_line=end + 2)
    hidden = sorted(result.flaws + [(index, f"{CALLED[kind]}, {ONLY[kind]}") for index, _, kind in result.marks])
    if not hidden and result.comment_at is not None:
        hidden.append((result.comment_at, "its text is only a comment"))
    problems += [f"{place}: {problem}" for problem in found]
    problems += [f"{place}, line {index + end + 2}: {problem}" for index, problem in hidden]
    return None if found or hidden else Delta(layer, name, text=body, first_line=end + 2, **fields)


# --- the rules between them -------------------------------------------------


def check_layers(base, layers, problems):
    """Check each layer against the base and against the layers above it."""
    current = f"{base.name} {base.version}"
    locked = {anchor: base.name for anchor, section in base.sections.items() if section.mode == "lock"}
    locked_values = {name: base.name for name, declared in base.values.items() if declared["lock"]}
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
        for name, entry in layer.values.items():
            problem = check_value(layer, name, entry["value"], base.values, locked_values)
            if problem:
                problems.append(f'layer {layer.name}: sets "{name}"{problem}')
            elif entry["lock"]:
                locked_values[name] = layer.name


def check_value(layer, name, value, declared, locked):
    """Why this layer may not set this value, or None."""
    if name not in declared:
        return ", but the base declares no such value"
    if name in locked:
        return f", which is locked by {locked[name]}"
    if layer.kind not in declared[name]["set-by"]:
        kinds = ", ".join(declared[name]["set-by"])
        return f", which only these kinds of layer may set: {kinds}" if kinds else ", which no layer may set"
    allowed = declared[name].get("allowed")
    if allowed and value not in allowed:
        return f' to "{value}", which isn\'t one of its allowed values: {", ".join(allowed)}'
    return None


def check_tokens(base, layers, problems):
    """Every {{ in the base and the deltas must begin a token that the base declares."""
    texts = [(f"base, {base.sources[path]}", 1, text) for path, text in base.files.items()]
    texts += [(f"delta {delta}", delta.first_line, delta.text) for layer in layers for delta in layer.deltas]
    for place, first_line, text in texts:
        for number, line in enumerate(text.split("\n"), start=first_line):
            for token in TOKEN.finditer(line):
                if token["name"] not in base.values:
                    shown = re.match(r".*?\}\}|.*", line[token.start():])[0]
                    problems.append(f'{place}, line {number}: "{shown}" doesn\'t begin a token that the base declares')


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


# --- the text of the copy ---------------------------------------------------


def apply_deltas(inputs):
    """The text of each file of the copy, by its path there, and the replacements for review at an upgrade.

    The inputs have passed read(), so every delta is allowed. The tokens aren't filled yet.
    """
    deltas = [delta for layer in inputs.layers for delta in layer.deltas]
    files = {path: with_line_ends(text) for path, text in inputs.base.files.items()}
    # From the last section to the first, so that the line numbers of the ones still to come stay right.
    for anchor, section in sorted(inputs.base.sections.items(), key=lambda item: item[1].begin, reverse=True):
        lines = files[section.file]
        own = lines[section.begin + 1:section.end]
        lines[section.begin:section.end + 1] = section_lines(own, [d for d in deltas if d.target == anchor])
    replacements = [{"layer": delta.layer, "name": delta.name, "target": delta.target}
                    for delta in deltas if delta.operation == "replace"]
    return {path: "".join(lines) for path, lines in files.items()}, replacements


def section_lines(own, deltas):
    """A section's lines in the copy: its text or the replacement, then each tighten, then each add."""
    of = {operation: [line for delta in deltas if delta.operation == operation for line in marked(delta)]
          for operation in OPERATIONS}
    return (of["replace"] or own) + of["tighten"] + of["add"]


def marked(delta):
    """A delta's lines between its two marks. The text is as written, except for a missing final line end."""
    text = delta.text if delta.text.endswith("\n") else delta.text + "\n"
    name = f"layer={delta.layer} name={delta.name}"
    return [f"<!-- delta:begin {name} operation={delta.operation} target={delta.target} -->\n",
            *with_line_ends(text), f"<!-- delta:end {name} -->\n"]


def with_line_ends(text):
    """The text's lines, each with its line end. Only \\n ends a line, unlike in str.splitlines()."""
    return re.findall(r"[^\n]*\n|[^\n]+", text)


# --- the configured values --------------------------------------------------


def configured(inputs):
    """Each value the base declares, as the copy records it: the value, and the input that set it last."""
    values = {name: {"value": declared["default"], "from": inputs.base.name}
              for name, declared in inputs.base.values.items()}
    for layer in inputs.layers:
        for name, entry in layer.values.items():
            values[name] = {"value": entry["value"], "from": layer.name}
    return values


def fill_tokens(files, values):
    """The files with every token replaced by its value. The inputs have passed read(), so each one is declared."""
    return {path: TOKEN.sub(lambda token: values[token["name"]]["value"], text) for path, text in files.items()}


def check_finished(files):
    """Raise Refused if a value left a code block or a comment open in the finished text."""
    problems = [f"copy, {path}, line {index + 1}: with the values filled in, {problem}"
                for path, text in files.items() for index, problem in scan(text).flaws]
    if problems:
        raise Refused(problems)


# --- the copy and its record ------------------------------------------------


def build(base_folder, layer_folders):
    """Every file of the copy, its record included: each one's bytes, by its path. Nothing is written."""
    inputs = read(base_folder, layer_folders)
    files, replacements = apply_deltas(inputs)
    values = configured(inputs)
    files = fill_tokens(files, values)
    check_finished(files)
    copy = {path: files[path].encode("utf-8") for path in sorted(files)}
    base = inputs.base
    used = [("base", base, base_folder, [".claude-plugin/plugin.json", "base.json", *base.sources.values()])]
    used += [(layer.kind, layer, folder, ["layer.json", *(f"deltas/{delta.name}.md" for delta in layer.deltas)])
             for layer, folder in zip(inputs.layers, layer_folders)]
    record = {
        "format": FORMAT,
        "inputs": [{"kind": kind, "name": given.name, "version": given.version,
                    "sha256": list_hash({path: (Path(folder) / path).read_bytes() for path in paths})}
                   for kind, given, folder, paths in used],
        "contract": base.contract,
        "values": values,
        "replacements": replacements,
        "files": {path: file_hash(data) for path, data in copy.items()},
        "sha256": list_hash(copy),
    }
    copy[RECORD] = (json.dumps(record, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    return copy


def file_hash(data):
    return hashlib.sha256(data).hexdigest()


def list_hash(files):
    """One hash over a list of files, each given by its path and bytes: the hash of what shasum -a 256 prints."""
    return file_hash("".join(f"{file_hash(files[path])}  {path}\n" for path in sorted(files)).encode("utf-8"))


def check_place(out):
    """Why the copy can't go here, or None. It can go to a new folder or an empty one."""
    if out.is_dir():
        return "already holds something" if any(out.iterdir()) else None
    if out.exists():
        return "not a folder"
    return None if out.parent.is_dir() else "its parent folder doesn't exist"


def write_copy(copy, out):
    """Write the copy beside its place, then move it there in one step, so that no half of it is ever in place."""
    out = out.resolve()
    with tempfile.TemporaryDirectory(prefix=f".{out.name}-", dir=out.parent) as beside:
        # A folder inside the temporary one, because only its owner may open that one.
        whole = Path(beside) / "copy"
        for path, data in copy.items():
            (whole / path).parent.mkdir(parents=True, exist_ok=True)
            (whole / path).write_bytes(data)
        os.replace(whole, out)


# --- the command ------------------------------------------------------------


def read_arguments(arguments):
    """The command's arguments. Exits with 2 if they are wrong."""
    parser = argparse.ArgumentParser(
        description="Assemble one copy of the methods' rules from a base and its layers.", allow_abbrev=False)
    parser.add_argument("--base", action="append", required=True, metavar="<folder>", help="the base")
    parser.add_argument("--layer", action="append", default=[], metavar="<folder>",
                        help="a layer; give this once for each one, from upper to lower")
    parser.add_argument("--out", action="append", required=True, metavar="<folder>",
                        help="where the copy goes: a new or an empty folder")
    given = parser.parse_args(arguments)
    for name in ("base", "out"):
        if len(getattr(given, name)) > 1:
            parser.error(f"argument --{name}: given twice")
    return given.base[0], given.layer, Path(given.out[0])


def main(arguments=None):
    base, layers, out = read_arguments(arguments)
    problems = []
    try:
        problem = check_place(out)
        if problem:
            problems.append(f"--out {out}: {problem}")
        try:
            copy = build(base, layers)
        except Refused as refusal:
            problems += refusal.problems
        if not problems:
            write_copy(copy, out)
    except OSError as error:
        problems.append(f"can't read or write: {error}")
    if problems:
        print("\n".join(problems), file=sys.stderr)
        return 1
    print(f"built {len(copy) - 1} files, sha256 {json.loads(copy[RECORD])['sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
