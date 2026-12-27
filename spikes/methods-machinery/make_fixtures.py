# SPDX-License-Identifier: FSL-1.1-ALv2
"""Make the fixture repositories for the methods-machinery spike's checks, in a new folder outside every clone.

    python3 -I make_fixtures.py [--tag TAG] OUT

OUT then holds:

    base/           the real package, at the tags methods-spike-v0.1.0 and methods-spike-v0.2.0
    organization/   the organization's layer and its assembled copy, at the tags v1.0.0 to v3.1.0
    service/        the code repository. Its .methods.json names TAG, one of the organization's (v1.0.0 if not given)
    installed/      the plugin at each of the base's versions, for claude --plugin-dir

The package is taken from the working tree. The same package gives the same commits for everybody, whatever their
git settings, time zone or file permissions are. Every tag is printed with its commit.

The exit code is 0 when all is made, 1 when OUT is refused or something fails, and 2 when the script is called
wrongly. After a failure nothing is left. It uses no network and starts no session. What the fixtures are for is in
names-and-fixtures.md, section 1.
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

BASES = ("0.1.0", "0.2.0")  # the base's releases. The first is the package as it is
UNRELEASED = "0.3.0"        # a base that no repository holds, as if its source had lost it
RELEASES = {  # the organization's tags, in order: each one's base, and its missing-base if it sets one
    "v1.0.0": ("0.1.0", None),
    "v2.0.0": ("0.2.0", None),
    "v3.0.0": (UNRELEASED, None),
    "v3.1.0": (UNRELEASED, "continue"),
}
OVERVIEW = "skills/build-method/rules/common/process-overview.md"
MARKED = "- Fixture marker: only version 0.2.0 of the test base has this line.\n"

WHO, MAIL, DATE = "Example", "person@localhost", "2026-01-01T00:00:00+00:00"
NOT_THE_PACKAGE = shutil.ignore_patterns("__pycache__", ".DS_Store")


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
        folder.mkdir(exist_ok=True)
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


def make_plugin(version, into):
    """The package at this version. Every version after the first has the marked line."""
    shutil.copytree(PACKAGE, into, ignore=NOT_THE_PACKAGE)
    replace_once(into / ".claude-plugin" / "plugin.json", f'"version": "{BASES[0]}"', f'"version": "{version}"')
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


def make_organization(folder, plugins, home):
    """Each release has the layer, with its own version and its base's, and the copy that they give."""
    repository = Repository(folder, home)
    for tag, (base, missing_base) in RELEASES.items():
        shutil.rmtree(folder / "methods", ignore_errors=True)
        shutil.copytree(PLAIN / "organization", folder, dirs_exist_ok=True, ignore=NOT_THE_PACKAGE)
        layer = folder / "methods" / "layers" / "example-org"
        replace_once(layer / "layer.json", '"version": "1.0.0"', f'"version": "{tag[1:]}"')
        replace_once(layer / "layer.json", f'"{PACKAGE.name} {BASES[0]}"', f'"{PACKAGE.name} {base}"')
        for delta in (layer / "deltas").iterdir():
            replace_once(delta, f"\nbase: {PACKAGE.name} {BASES[0]}\n", f"\nbase: {PACKAGE.name} {base}\n")
        if missing_base:
            value = json.dumps({"value": missing_base, "lock": False})
            replace_once(layer / "layer.json", '"values": {\n', f'"values": {{\n    "missing-base": {value},\n')
        run(sys.executable, "-I", PACKAGE / "machinery" / "assemble.py", "--base", plugins[base], "--layer", layer,
            "--out", folder / "methods" / "copy")
        repository.commit(f"Release {tag}", tag)
    return repository


def make_service(folder, tag, home):
    repository = Repository(folder, home)
    shutil.copytree(PLAIN / "service", folder, dirs_exist_ok=True, ignore=NOT_THE_PACKAGE)
    settings = {"source": "../organization", "tag": tag, "copy": "methods/copy"}
    (folder / ".methods.json").write_text(json.dumps(settings) + "\n", encoding="utf-8")
    repository.commit("Name the copy of the methods")
    return repository


def make(out, tag):
    """Make everything beside OUT, then move it there in one step. Gives the repositories by name."""
    with tempfile.TemporaryDirectory(prefix=f".{out.name}-", dir=out.parent) as beside:
        # A folder inside the temporary one, because only its owner may open that one.
        beside, whole = Path(beside), Path(beside) / "whole"
        home = beside / "no-home"
        plugins = {version: whole / "installed" / version for version in BASES}
        plugins[UNRELEASED] = beside / "unreleased"
        for version, folder in plugins.items():
            make_plugin(version, folder)
        repositories = {"base": make_base(whole / "base", whole / "installed", home),
                        "organization": make_organization(whole / "organization", plugins, home),
                        "service": make_service(whole / "service", tag, home)}
        os.rename(whole, out)
    return repositories


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tag", choices=RELEASES, default="v1.0.0", help="the organization's tag that service/ names")
    parser.add_argument("out", metavar="OUT", help="a folder that doesn't exist yet")
    given = parser.parse_args(argv)
    try:
        repositories = make(check_out(given.out), given.tag)
    except (Failed, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    for name, repository in repositories.items():
        for tag, commit in repository.commits:
            print(f"{name} {tag} {commit}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
