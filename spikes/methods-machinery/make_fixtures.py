# SPDX-License-Identifier: FSL-1.1-ALv2
"""Make the fixture repositories for the methods-machinery spike's checks, in a new folder outside every clone.

    python3 -I make_fixtures.py OUT

OUT then holds:

    base/           the real package, at the tags methods-spike-v0.1.0 and methods-spike-v0.2.0
    organization/   the organization's layer and its assembled copy, at the tags v1.0.0 to v4.1.0. The last two also hold a
                    team's plugin, which has the copy in it
    installed/      the plugin at each of the base's versions, and the team's at each of its own, for claude --plugin-dir
    runs/01/ ...    a folder for each run of a session, with these:
        service/              the code repository. Its .methods.json names one of the organization's tags
        specifications/       the PRD repository, a clone of the next. Five runs have neither
        specifications.git/   its origin

Which run a number is stands only in what the script prints, because a session sees the name of its own folder.

The package is taken from the working tree. The same package gives the same commits for everybody, whatever their
git settings, time zone or file permissions are. Every tag is printed with its commit, and every run with its number.

The exit code is 0 when all is made, 1 when OUT is refused or something fails, and 2 when the script is called
wrongly. After a failure nothing is left. It uses no network and starts no session. What the fixtures are for is in
names-and-fixtures.md, section 1, and what the runs are for in contract-and-sessions.md, section 1.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SPIKE = Path(__file__).resolve().parent
PACKAGE = SPIKE.parents[1] / "plugins" / "methods-spike"
PLAIN = SPIKE / "fixtures" / "repositories"  # one folder of plain files for each repository
CASES = SPIKE / "fixtures" / "specification-cases"  # the files that differ in a faulty PRD repository, or later on main

BASES = ("0.1.0", "0.2.0")  # the base's releases. The first is the package as it is
UNRELEASED = "0.3.0"        # a base that no repository holds, as if its source had lost it
RELEASES = {  # the organization's tags, in order: each one's base, and the values that differ from the plain layer's
    "v1.0.0": ("0.1.0", {}),
    "v1.1.0": ("0.1.0", {"prd-tag": "{initiative}-{version}"}),
    "v2.0.0": ("0.2.0", {}),
    "v3.0.0": (UNRELEASED, {}),
    "v3.1.0": (UNRELEASED, {"missing-base": "continue"}),
    "v4.0.0": ("0.1.0", {}),
    "v4.1.0": ("0.1.0", {"gap-label": "product-question"}),
}
WITH_PLUGIN = ("v4.0.0", "v4.1.0")  # the tags that also hold a team's plugin, whose version is the tag's
GOOD = "good"  # the PRD repository with no fault. The others are named as their folders in CASES
RUNS = (  # each run's name for the person, the organization's tag that it names, and its PRD repository, if it has one
    ("good intake 1", "v1.0.0", GOOD),
    ("good intake 2", "v1.0.0", GOOD),
    ("good intake 3", "v1.0.0", GOOD),
    ("regression b", "v1.0.0", None),
    ("regression c", "v1.0.0", None),
    ("regression d", "v1.0.0", None),
    ("draft", "v1.0.0", "draft"),
    ("version", "v1.0.0", "version"),
    ("no tag", "v1.0.0", "no-tag"),
    ("optional field", "v1.0.0", "optional-field"),
    ("other pattern", "v1.1.0", GOOD),
    ("resumed", "v1.0.0", GOOD),
    ("edited copy", "v1.0.0", GOOD),
    ("reads on GitHub", "v1.0.0", None),
    ("newer plugin", "v1.0.0", GOOD),
    ("relaxed", "v3.1.0", GOOD),
    ("base not fetched", "v3.0.0", GOOD),
    ("plugin form", "v4.0.0", None),
)
HISTORY = (  # the PRD repository's commits but the last: message, tag, and what is new in it
    ("Approve the time log", "approved/time-log/1.0", ("README.md", "product/time-log")),
    ("Approve the time report", "approved/time-report/1.0", ("product/time-report",)),
    ("Add the slice for the first report", None, ("slices",)),
)
OVERVIEW = "skills/build-method/rules/common/process-overview.md"
MARKED = "- Fixture marker: only version 0.2.0 of the test base has this line.\n"

WHO, MAIL, DATE = "Example", "person@localhost", "2026-01-01T00:00:00+00:00"
NOT_THE_PACKAGE = shutil.ignore_patterns("__pycache__", ".DS_Store")
NOT_THE_TEAMS = ("adapters", "skills/build-method/rules", "skills/build-method/scripts")  # what a team's plugin leaves out


class Failed(Exception):
    """What went wrong, in words for the person who ran the script."""


def check_out(out):
    """The full path of OUT, if it can be a new folder there."""
    out = Path(os.path.abspath(out))
    if os.path.lexists(out):
        raise Failed(f"{out} exists already")
    if not out.parent.is_dir():
        raise Failed(f"{out.parent} doesn't exist")
    out = out.parent.resolve() / out.name
    for place in out.parents:
        if (place / ".git").exists():
            raise Failed(f"{out} is inside a clone, {place}")
    return out


def run(*command, **options):
    done = subprocess.run([str(part) for part in command], capture_output=True, text=True, **options)
    if done.returncode:
        raise Failed(f"{Path(command[0]).name} failed: {(done.stderr or done.stdout).strip()}")
    return done.stdout.strip()


def replace_once(file, old, new):
    text = file.read_text(encoding="utf-8")
    if text.count(old) != 1:
        raise Failed(f"{file.name} doesn't have this text once: {old.strip()}")
    file.write_text(text.replace(old, new), encoding="utf-8")


class Repository:
    """A new git repository, with none of the person's own settings in it."""

    def __init__(self, folder, home):
        self.folder, self.commits = folder, []  # the tags and the branch, each with its commit, for the person
        folder.mkdir(parents=True, exist_ok=True)
        # Git reads settings, ignored files and attributes from the home folder, so it gets one that doesn't exist.
        self.env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
        self.env.update(HOME=str(home), XDG_CONFIG_HOME=str(home), GIT_CONFIG_NOSYSTEM="1", GIT_ATTR_NOSYSTEM="1",
                        GIT_DEFAULT_HASH="sha1", GIT_AUTHOR_NAME=WHO, GIT_AUTHOR_EMAIL=MAIL, GIT_AUTHOR_DATE=DATE,
                        GIT_COMMITTER_NAME=WHO, GIT_COMMITTER_EMAIL=MAIL, GIT_COMMITTER_DATE=DATE)
        self.git("init", "--quiet")
        self.git("symbolic-ref", "HEAD", "refs/heads/main")
        self.git("config", "core.fileMode", "false")  # Every file gets git's usual mode, whatever it has here.

    def git(self, *arguments):
        return run("git", *arguments, cwd=self.folder, env=self.env)

    def commit(self, message, tag=None):
        self.git("add", "--all")
        self.git("commit", "--quiet", "--message", message)
        if tag:
            self.git("tag", tag)
        self.commits.append((tag or "main", self.git("rev-parse", "HEAD")))


def set_value(layer, name, value):
    """Give a layer.json this value: in place of its own, or as its first one."""
    before = json.loads(layer.read_text(encoding="utf-8"))["values"].get(name)
    line = f'"{name}": {json.dumps({"value": value, "lock": False})}'
    if before:
        replace_once(layer, f'"{name}": {json.dumps(before)}', line)
    else:
        replace_once(layer, '"values": {\n', f'"values": {{\n    {line},\n')


def put_package(version, into):
    shutil.copytree(PACKAGE, into, ignore=NOT_THE_PACKAGE)
    replace_once(into / ".claude-plugin" / "plugin.json", f'"version": "{BASES[0]}"', f'"version": "{version}"')


def make_team_plugin(version, copy, into):
    """The package as a team installs it: with the assembled copy in it, and without the rules that the copy is made from."""
    put_package(version, into)
    for path in NOT_THE_TEAMS:
        shutil.rmtree(into / path)
    shutil.copytree(copy, into / "copy")


def make_plugin(version, into):
    """The package at this version. Every version after the first has the marked line."""
    put_package(version, into)
    if version != BASES[0]:
        with (into / OVERVIEW).open("a", encoding="utf-8") as file:
            file.write(MARKED)


def make_base(folder, installed, home):
    repository = Repository(folder, home)
    for version in BASES:
        shutil.rmtree(folder / "plugins", ignore_errors=True)
        shutil.copytree(installed / version, folder / "plugins" / PACKAGE.name)
        repository.commit(f"Release the base {version}", f"{PACKAGE.name}-v{version}")
    return repository


def make_organization(folder, plugins, installed, home):
    """Each release has the layer, with its own version and its base's, and the copy that they give. Some have a plugin."""
    repository = Repository(folder, home)
    for tag, (base, values) in RELEASES.items():
        for name in ("methods", "plugins"):
            shutil.rmtree(folder / name, ignore_errors=True)
        shutil.copytree(PLAIN / "organization", folder, dirs_exist_ok=True, ignore=NOT_THE_PACKAGE)
        layer = folder / "methods" / "layers" / "example-org"
        replace_once(layer / "layer.json", '"version": "1.0.0"', f'"version": "{tag[1:]}"')
        replace_once(layer / "layer.json", f'"{PACKAGE.name} {BASES[0]}"', f'"{PACKAGE.name} {base}"')
        for delta in (layer / "deltas").iterdir():
            replace_once(delta, f"\nbase: {PACKAGE.name} {BASES[0]}\n", f"\nbase: {PACKAGE.name} {base}\n")
        for name, value in values.items():
            set_value(layer / "layer.json", name, value)
        run(sys.executable, "-I", PACKAGE / "machinery" / "assemble.py", "--base", plugins[base], "--layer", layer,
            "--out", folder / "methods" / "copy")
        if tag in WITH_PLUGIN:
            make_team_plugin(tag[1:], folder / "methods" / "copy", folder / "plugins" / PACKAGE.name)
            shutil.copytree(folder / "plugins" / PACKAGE.name, installed / tag[1:])
        repository.commit(f"Release {tag}", tag)
    return repository


def make_service(folder, tag, home):
    repository = Repository(folder, home)
    shutil.copytree(PLAIN / "service", folder, dirs_exist_ok=True, ignore=NOT_THE_PACKAGE)
    settings = {"source": "../../../organization", "tag": tag, "copy": "methods/copy"}
    (folder / ".methods.json").write_text(json.dumps(settings) + "\n", encoding="utf-8")
    repository.commit("Name the copy of the methods")
    return repository


def make_specifications(folder, case, home):
    """The PRD repository with this case's fault, as a clone of a bare repository beside it."""
    repository = Repository(folder, home)

    def put(source, target):
        # Only the text, with a new time: git takes a file with the old size and the old time as unchanged.
        shutil.copytree(source, target, dirs_exist_ok=True, ignore=NOT_THE_PACKAGE, copy_function=shutil.copyfile)

    for message, tag, paths in HISTORY:
        for path in paths:
            for root in (PLAIN / "specifications", CASES / case):
                if (root / path).is_dir():
                    put(root / path, folder / path)
                elif (root / path).is_file():
                    shutil.copyfile(root / path, folder / path)
        repository.commit(message, tag)
    put(CASES / "on-main", folder)
    repository.commit("Edit the time log")
    origin = f"../{folder.name}.git"
    repository.git("init", "--quiet", "--bare", origin)
    repository.git("--git-dir", origin, "symbolic-ref", "HEAD", "refs/heads/main")
    repository.git("remote", "add", "origin", origin)
    repository.git("push", "--quiet", "origin", "main", "--tags")
    repository.git("fetch", "--quiet", "origin")
    repository.git("remote", "set-head", "origin", "main")
    repository.git("branch", "--quiet", "--set-upstream-to", "origin/main")
    return repository


def make_runs(folder, beside, home):
    """A numbered folder for each run. Each repository is made once, beside OUT, and copied to the runs that have it."""
    services = {tag: make_service(beside / "services" / tag, tag, home) for tag in dict.fromkeys(tag for _, tag, _ in RUNS)}
    specifications = {case: make_specifications(beside / "cases" / case / "specifications", case, home)
                      for case in dict.fromkeys(case for *_, case in RUNS if case)}
    for number, (_, tag, case) in enumerate(RUNS, start=1):
        shutil.copytree(services[tag].folder, folder / f"{number:02}" / "service")
        if case:
            for name in ("specifications", "specifications.git"):
                shutil.copytree(specifications[case].folder.with_name(name), folder / f"{number:02}" / name)
    return services, specifications


def make(out):
    """Make everything beside OUT, then move it there in one step. Gives the lines to print."""
    with tempfile.TemporaryDirectory(prefix=f".{out.name}-", dir=out.parent) as beside:
        # A folder inside the temporary one, because only its owner may open that one.
        beside, whole = Path(beside), Path(beside) / "whole"
        home = beside / "no-home"
        plugins = {version: whole / "installed" / version for version in BASES}
        plugins[UNRELEASED] = beside / "unreleased"
        for version, folder in plugins.items():
            make_plugin(version, folder)
        repositories = {"base": make_base(whole / "base", whole / "installed", home),
                        "organization": make_organization(whole / "organization", plugins, whole / "installed", home)}
        services, specifications = make_runs(whole / "runs", beside, home)
        os.rename(whole, out)
    lines = [f"{name} {tag} {commit}" for name, repository in repositories.items() for tag, commit in repository.commits]
    for case, repository in specifications.items():
        names = [*(tag or "the brief" for _, tag, _ in HISTORY), "main"]
        lines += [f"specifications {case}, {name} {commit}" for name, (_, commit) in zip(names, repository.commits)]
    lines += [f"service for {tag} {commit}" for tag, repository in services.items() for _, commit in repository.commits]
    return lines + [f"runs/{number:02} {name}: service for {tag}, " + (f"specifications {case}" if case else "no specifications")
                    for number, (name, tag, case) in enumerate(RUNS, start=1)]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", metavar="OUT", help="a folder that doesn't exist yet")
    given = parser.parse_args(argv)
    try:
        lines = make(check_out(given.out))
    except (Failed, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
