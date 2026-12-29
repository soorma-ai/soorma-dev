# SPDX-License-Identifier: FSL-1.1-ALv2
"""Check the copy that a repository names, and write the provenance record of what a session runs on.

    settings = find_settings(folder)              # what .methods.json gives, or None if there is none
    check = Check("startup", plugin_folder, settings)
    check.run(cache_folder)
    check.record(), check.runs, check.said        # the record, whether the methods may run, and what to say beside it
    check.values                                  # the configured values that the copy records, as far as they can be read

The record has the form that contract/contract.md gives. It holds no address, no path from the machine and nothing
that git said: those are in `said`. This module knows no agent. The rules are described in soorma-dev's
spikes/methods-machinery/session-start.md.

A team's plugin holds the copy itself, in its folder copy/. That copy is then the one that is used, and the tag that the
repository names is still fetched, to compare the two.
"""

import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python3 -I leaves the script's own folder out.
import assemble  # noqa: E402
import cache  # noqa: E402
from rebuild import (  # noqa: E402
    MATCHED, MISMATCHED, NOT_CHECKED, STOPPED, Result, compare_own_hashes, differences, other_format, read_copy, read_record,
    rebuild)

SETTINGS, FIELDS = ".methods.json", ("source", "tag", "copy")
HEADING = "Methods provenance, contract"
NOT_FETCHED, NO_HASH = "not fetched", "hash not given"
OWN_COPY = "copy"  # the folder of a team's plugin that holds its copy
FETCH_AGAIN, INSTALL_AGAIN = "fetch again", "install again"  # what repairs a refused copy
BASE_SOURCE, MISSING_BASE, GO_ON = "base-source", "missing-base", "continue"  # two configured values of the base, and a choice
UNBUILT = "the recorded inputs don't build: "  # how rebuild() begins each reason when they don't
LIMIT = 2000  # characters for one list, so that all of a start's output stays under what an agent takes


# --- what a repository names ---


class BadSettings(Exception):
    """The file that names the copy is damaged. `problems` lists everything that is wrong."""

    def __init__(self, place, problems):
        super().__init__(f"{place}: {'; '.join(problems)}")
        self.place, self.problems = place, problems


@dataclass
class Settings:
    source: str  # where the copy's repository is, no longer relative
    tag: str
    copy: str    # the copy's folder in that repository


def find_settings(folder):
    """What the nearest file gives, from this folder up to the top of its git repository. None if there is no file."""
    folder = Path(os.path.abspath(folder))
    above = [folder, *folder.parents]
    top = next((number for number, place in enumerate(above) if (place / ".git").exists()), 0)
    for place in above[:top + 1]:
        if (place / SETTINGS).exists():
            return read_settings(place / SETTINGS)
    return None


def read_settings(place):
    repeated = []

    def pairs_to_dict(pairs):
        names = [name for name, _ in pairs]
        repeated.extend(name for name in dict.fromkeys(names) if names.count(name) > 1)
        return dict(pairs)

    try:
        data = json.loads(place.read_bytes(), object_pairs_hook=pairs_to_dict)
    except OSError as error:
        raise BadSettings(place, [f"can't be read ({error.strerror})"]) from None
    except json.JSONDecodeError as error:
        raise BadSettings(place, [f"isn't valid JSON (line {error.lineno})"]) from None
    except UnicodeDecodeError:
        raise BadSettings(place, ["isn't UTF-8 text"]) from None
    if not isinstance(data, dict):
        raise BadSettings(place, ["isn't a JSON object"])
    problems = [f'"{name}" is given twice' for name in repeated]
    problems += [f'unknown field "{name}"' for name in data if name not in FIELDS]
    for name in FIELDS:
        if name not in data:
            problems.append(f'no "{name}"')
        elif assemble.limit_broken(data[name]):
            problems.append(f'"{name}" {assemble.limit_broken(data[name])}')
        elif name == "copy" and not assemble.is_inside(data[name]):
            problems.append('"copy" must be a folder inside its repository, such as methods/copy')
    if problems:
        raise BadSettings(place, problems)
    return Settings(cache.resolve_source(data["source"], str(place.parent)), data["tag"], data["copy"])


# --- the check ---


class Check:
    """One start's check of the copy. The record can be written at any point, with what is known by then."""

    def __init__(self, start, plugin_folder, settings):
        self.start, self.settings = start, settings
        manifest = json.loads((Path(plugin_folder) / ".claude-plugin" / "plugin.json").read_bytes())
        self.plugin, self.version = manifest["name"], manifest["version"]
        contract = (Path(plugin_folder) / "contract" / "contract.md").read_text(encoding="utf-8")
        self.form = re.match(r"---\n.*?^version: (\S+)$.*?^---$", contract, re.S | re.M)[1]
        own = Path(plugin_folder) / OWN_COPY
        self.own = own if own.is_dir() else None  # the plugin's own copy
        self.fetched = None  # the folder of the copy at the tag
        self.repair = None  # one of the two above, if that is what the person can do
        self.copy = self.commit = self.hash = self.contract = None
        self.inputs = []  # the kind, name and version of each, and its commit or None
        self.values = {}  # the configured values that the copy records, by name
        self.verdict = Result(STOPPED, ["the check didn't run"])
        self.said = []

    @property
    def runs(self):
        return self.verdict.verdict in (MATCHED, NOT_CHECKED)

    def run(self, cache_folder):
        """Get the copy and its inputs, and compare. Whatever goes wrong, there is a verdict."""
        try:
            with cache.Cache(cache_folder) as store:
                self.verdict = self.compare(store)
        except cache.Missing as missing:
            self.stop("the copy can't be fetched", describe(missing))
        except Exception as error:  # A start that fails still has to say so (G4-2 A).
            self.fail(error)

    def stop(self, reason, said):
        """Refuse the copy, with a reason for the record and the details for beside it."""
        self.verdict, self.repair = Result(STOPPED, [reason]), None
        self.said.append(said)

    def fail(self, error):
        why = error.strerror if isinstance(error, OSError) and error.strerror else type(error).__name__
        self.stop(f"the check failed: {why}", f"The check failed: {type(error).__name__}: {error}")

    def compare(self, store):
        copy = store.get_copy(self.settings.source, self.settings.tag, self.settings.copy)
        self.fetched, self.commit = copy.folder, copy.commit
        self.copy = self.own or copy.folder
        self.say_damage(f"the copy at {self.settings.tag}, or its layers,", copy)
        record = read_record(read_copy(self.copy))
        stop = other_format(record)
        if stop:
            return Result(STOPPED, stop)
        self.values = recorded_values(record)
        self.hash, self.contract = one_line(record.get("sha256")), one_line(record.get("contract"))
        recorded = recorded_inputs(record)
        if self.own:
            found = self.compare_with_tag(store, copy, recorded)
            if found:
                return found
        if not recorded:
            self.repair = FETCH_AGAIN
            found = compare_own_hashes(copy.folder)
            return found if found.verdict == MISMATCHED else Result(MISMATCHED, [f"{assemble.RECORD} was edited"])
        entries, missing = self.get_inputs(store, copy, record, recorded)
        made_for = recorded[0][1]
        if made_for != self.plugin:
            return Result(STOPPED, [f"the copy was made for the plugin {made_for}, and this one is {self.plugin}"])
        if not missing:
            return self.explain(rebuild(self.copy, entries[0].folder, [entry.folder for entry in entries[1:]]))
        reasons = [reason.for_record for reason in missing]
        if not relaxed(entries[1:]):
            return Result(STOPPED, reasons)
        found = compare_own_hashes(self.copy)
        return Result(NOT_CHECKED, reasons) if found.verdict == NOT_CHECKED else self.explain(found)

    def explain(self, result):
        """The same result. If the copy isn't what its inputs give, this also notes what the person can do."""
        if result.verdict == MISMATCHED and self.own:  # It is the tag's copy, or compare_with_tag() would have refused it.
            self.said.append(f"The plugin's copy is the one at the tag {self.settings.tag}, so it is wrong there. That is for "
                             "the people who release it.")
        elif result.verdict == MISMATCHED:
            self.repair = FETCH_AGAIN
        return result

    def compare_with_tag(self, store, copy, recorded):
        """How the plugin's own copy isn't the one at the tag, or None if it is."""
        self.inputs = [(*entry, None) for entry in recorded]
        fetched = read_copy(copy.folder)
        tagged = recorded_inputs(read_record(fetched))
        found = compare_own_hashes(copy.folder)
        if found.verdict == STOPPED:  # The tag's copy is in a format that this plugin doesn't read, so it isn't this one.
            self.repair = INSTALL_AGAIN
            return found
        if found.verdict == MISMATCHED or not tagged:  # It was edited in the cache, so it can't judge the plugin's.
            self.repair = FETCH_AGAIN
            edited = shorten(found.reasons or [f"{assemble.RECORD} was edited"])
            self.said.append(f"The fetched copy's differences: {'; '.join(edited)}")
            return Result(STOPPED, ["the fetched copy, which the plugin's is compared with, was edited"])
        found = differences(fetched, read_copy(self.own))
        if not found:
            return None
        self.repair = INSTALL_AGAIN
        if recorded and recorded != tagged:
            return Result(STOPPED, [f"the plugin holds another release than the tag {self.settings.tag}"])
        if recorded:
            self.get_inputs(store, copy, read_record(fetched), recorded)
        return Result(MISMATCHED, found)

    def get_inputs(self, store, copy, record, recorded):
        """Each input's entry in the cache, or None, and why the missing ones are."""
        source = base_source(record)
        self.inputs = []
        entries, missing = [], []
        for kind, name, version in recorded:
            entry = None
            try:
                if kind != "base":
                    entry = store.get_input(kind, name, version, copy, None)
                elif not source:
                    raise cache.Missing(f"base {name} {version}", f"the copy's record gives no usable {BASE_SOURCE}")
                elif name == self.plugin:  # Another plugin's copy is refused, so its base isn't needed.
                    source = cache.resolve_source(source, self.settings.source)
                    entry = store.get_input(kind, name, version, copy, source)
                    self.say_damage(f"base {name} {version}", entry)
            except cache.Missing as reason:
                missing.append(reason)
                self.said.append(describe(reason))
            entries.append(entry)
            self.inputs.append((kind, name, version, entry and entry.commit))
        return entries, missing

    def say_damage(self, what, entry):
        if entry.damage:
            self.said.append(f"{what} was damaged in the cache, and was fetched again: {entry.damage}")

    # --- what it gives ---

    def result(self):
        """The record's last field: the verdict's word, and why."""
        reasons = self.verdict.reasons
        if reasons and reasons[0].startswith(UNBUILT) and len(reasons) > 1:
            reasons = [reasons[0], f"and {len(reasons) - 1} more"]
        return ", ".join([self.verdict.verdict, *(["; ".join(shorten(reasons))] if reasons else [])])

    def record(self):
        hashed = f"hash {self.hash}" if self.hash else NO_HASH
        name = re.split("[/:]", cache.without_password(self.settings.source).rstrip("/"))[-1].removesuffix(".git")
        lines = [f"{HEADING} {self.form}", f"start: {self.start}", f"plugin: {self.plugin} {self.version}",
                 f"copy: {name} {self.settings.copy}, tag {self.settings.tag}, "
                 + (f"commit {self.commit}, {hashed}" if self.commit else NOT_FETCHED)]
        if self.contract:
            lines.append(f"contract: {self.contract}")
        lines += [f"input: {kind} {name} {version}, " + (f"commit {commit}" if commit else NOT_FETCHED)
                  for kind, name, version, commit in self.inputs]
        return "\n".join([*lines, f"rebuild: {self.result()}"])


def changed(record, previous):
    """Whether two records differ in anything but the kind of start."""
    def without_start(text):
        return [line for line in text.splitlines() if not line.startswith("start: ")]

    return previous is None or without_start(record) != without_start(previous)


# --- reading the copy's record, which may have been edited ---


def one_line(value):
    return None if assemble.limit_broken(value) else value


def recorded_inputs(record):
    """The kind, name and version of each input, or nothing unless all are there and the base comes first."""
    inputs = record.get("inputs")
    if not isinstance(inputs, list) or not all(isinstance(entry, dict) for entry in inputs):
        return []
    found = [tuple(one_line(entry.get(field)) for field in ("kind", "name", "version")) for entry in inputs]
    whole = all(map(all, found)) and [number for number, entry in enumerate(found) if entry[0] == "base"] == [0]
    return found if whole else []


def recorded_values(record):
    """Each configured value by its name. One that isn't one line of text is left out."""
    values = record.get("values")
    entries = values.items() if isinstance(values, dict) else ()
    found = {name: one_line(entry.get("value")) for name, entry in entries if isinstance(entry, dict)}
    return {name: value for name, value in found.items() if value}


def base_source(record):
    """The configured place to get the base from, or None."""
    try:
        return one_line(record["values"][BASE_SOURCE]["value"])
    except (KeyError, TypeError):
        return None


def relaxed(layers):
    """Whether the lowest layer that sets missing-base lets a session go on. A missing layer may have said stop."""
    for entry in reversed(layers):
        layer = entry and assemble.read_object(entry.folder, "layer.json", "", (), None, [])
        if not layer:
            return False
        values = layer.get("values", {})
        if MISSING_BASE in values:
            return values[MISSING_BASE]["value"] == GO_ON
    return False


# --- words ---


def describe(missing):
    """Why something can't be had, with its source and what git said."""
    place = f" from {missing.source}" if missing.source else ""
    return f"{missing.what} can't be fetched{place}: {missing.why}" + (f". Git said: {missing.said}" if missing.said else "")


def shorten(items):
    """The items that fit in the limit, each on one line, and how many more there are."""
    kept, size = [], 0
    for item in items:
        item = " ".join(item.splitlines())
        item = item if len(item) <= LIMIT else f"{item[:LIMIT]}..."
        size += len(item)
        if kept and size > LIMIT:
            return [*kept, f"and {len(items) - len(kept)} more"]
        kept.append(item)
    return kept
