# SPDX-License-Identifier: FSL-1.1-ALv2
"""Get a plugin's base, or an assembled copy with its layers, from a git tag, and keep it for later sessions.

    with Cache(folder) as cache:
        copy = cache.get_copy(source, "v1.0.0", "methods/copy")
        base = cache.get_base(source, "methods-spike", "0.1.0")

A released tag doesn't move, so each one is fetched once: with everything in the cache, no call uses the network or
git. What can't be had raises Missing, which says why. A damaged base or layer is fetched again, and the answer's
`damage` says what was wrong. An edited copy is given as it is, because the rebuild has to see the edit. The rules are
described in soorma-dev's spikes/methods-machinery/session-start.md.
"""

import hashlib
import json
import os
import posixpath
import re
import signal
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python3 -I leaves the script's own folder out.
import assemble  # noqa: E402
import rebuild  # noqa: E402

SECONDS = 45  # for all fetching together. The hook that calls this has a limit of its own, which is longer.
NOTE, FILES = "note.json", "files"
# Where git is told to find a repository. A session started from a git hook would have them set.
GIT_PLACES = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY",
              "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE", "GIT_PREFIX")
# Nobody can answer a question at a session's start, so git, SSH and the password helpers must not ask one.
NEVER_ASK = {"GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "", "SSH_ASKPASS_REQUIRE": "never", "GCM_INTERACTIVE": "never",
             "LC_ALL": "C"}


class Missing(Exception):
    """Something can't be had. The text is for the session. `for_record` holds no address and nothing git said."""

    def __init__(self, what, why, source="", said=""):
        self.what, self.why, self.source, self.said = what, why, without_password(source), without_password(said)
        self.for_record = f"{what} can't be fetched"
        super().__init__(f"{what} can't be fetched from {self.source}: {why}" + (f". Git said: {self.said}" if said else ""))


@dataclass
class Entry:
    folder: Path
    commit: str
    damage: str = None  # what was wrong with the cached one, if it was fetched again


@dataclass
class Copy(Entry):
    layers: Path = None  # the folder that holds the layers' own folders


def without_password(text):
    """The text with no user name or password in its addresses."""
    return re.sub(r"(://)[^/@\s]*@", r"\1", text)


def resolve_source(source, given_by):
    """A source that starts with ./ or ../, seen from the folder or the source that gives it. Others stay as they are."""
    if not source.startswith(("./", "../")):
        return source
    start, path = re.fullmatch(r"([a-z][a-z0-9+.-]*://[^/]*/|[^/:]+:|/)?(.*)", given_by, re.S).groups()
    return (start or "") + posixpath.normpath(f"{path}/{source}")


class Cache:
    def __init__(self, folder, seconds=SECONDS):
        self.folder, self.seconds, self.until = Path(folder), seconds, time.monotonic() + seconds
        self.fetched = {}  # the commit and the git folder of each source and tag that this start has fetched

    def __enter__(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        self.making = tempfile.TemporaryDirectory(dir=self.folder, prefix=".")
        return self

    def __exit__(self, *_):
        self.making.cleanup()

    # --- what a session start asks for ---

    def get_base(self, source, plugin, version):
        """A plugin's folder, as released at this version."""
        what = f"base {plugin} {version}"
        if not (isinstance(plugin, str) and assemble.NAME.fullmatch(plugin)
                and isinstance(version, str) and assemble.VERSION.fullmatch(version)):
            raise Missing(what, "that isn't a plugin's name and version", source)
        tag = f"{plugin}-v{version}"

        def check(files):
            held = assemble.read_object(files, ".claude-plugin/plugin.json", "", ("name", "version"), None, [])
            if not held:
                raise Missing(what, f"the tag {tag} holds no plugin with a name and version", source)
            if (held["name"], held["version"]) != (plugin, version):
                raise Missing(what, f"the tag {tag} holds {held['name']} {held['version']}", source)

        return Entry(*self.keep(Path("bases", plugin, version), what, source, tag, f"plugins/{plugin}", check=check))

    def get_copy(self, source, tag, folder):
        """The copy in this folder of the source, and the layers beside it."""
        name = posixpath.basename(source.rstrip("/")).removesuffix(".git")
        what = f"the copy {name} {tag}"
        if not assemble.is_inside(folder):
            raise Missing(what, f"{folder} isn't a folder inside a repository", source)
        key = hashlib.sha256("\0".join((source, tag, folder)).encode()).hexdigest()[:20]
        files, commit, damage = self.keep(Path("copies", key), what, source, tag, folder, judged=False)
        beside = posixpath.join(posixpath.dirname(folder), "layers")
        layers, _, worse = self.keep(Path("layers", key), f"the layers of {name} {tag}", source, tag, beside, needed=False)
        return Copy(files, commit, damage or worse, layers)

    def get_input(self, kind, name, version, copy, base_source):
        """Where an input of the copy comes from. This is the one place that decides it."""
        if kind == "base":
            return self.get_base(base_source, name, version)
        what = f"{kind} {name} {version}"
        if not (isinstance(name, str) and assemble.NAME.fullmatch(name) and (copy.layers / name).is_dir()):
            raise Missing(what, f"the copy's repository has no folder layers/{name}")
        return Entry(copy.layers / name, copy.commit)

    # --- the entries ---

    def keep(self, place, what, source, tag, folder, judged=True, needed=True, check=None):
        """The entry's files, its commit, and what was wrong with it if it had to be fetched again."""
        place = self.folder / place
        damage = None
        if place.exists():
            commit, damage = self.look(place, judged)
            if not damage:
                return place / FILES, commit, None
        try:
            commit, store = self.fetch(what, source, tag)
            made = Path(tempfile.mkdtemp(dir=self.making.name))
            count = self.write_files(store, commit, folder, made / FILES)
            if needed and not count:
                raise Missing(what, f"the tag {tag} has no folder {folder}", source)
            if check:
                check(made / FILES)
        except Missing as error:
            if damage:
                raise Missing(what, f"{error.why}, and the cached one is damaged: {damage}", source, error.said) from None
            raise
        note = {"source": without_password(source), "tag": tag, "folder": folder, "commit": commit,
                "files": hashes(made / FILES)}
        (made / NOTE).write_text(json.dumps(note, indent=2) + "\n", encoding="utf-8")
        place.parent.mkdir(parents=True, exist_ok=True)
        try:
            if damage and place.exists():
                os.replace(place, Path(tempfile.mkdtemp(dir=self.making.name)) / "damaged")
            os.replace(made, place)
        except OSError:  # Another session was first. Its entry is as good as this one, if it is whole.
            commit, broken = self.look(place, judged)
            if broken:
                raise
        return place / FILES, commit, damage

    def look(self, place, judged):
        """An entry's commit, and what is wrong with it. A copy isn't judged by its note: only the rebuild judges it."""
        try:
            note = json.loads((place / NOTE).read_bytes())
            commit, listed = note["commit"], dict(note["files"])
        except (OSError, ValueError, KeyError, TypeError):
            return None, "its note can't be read"
        if not (place / FILES).is_dir():
            return None, "its files are gone"
        differ = rebuild.differences(listed, hashes(place / FILES)) if judged else []
        return commit, ", ".join(differ)

    # --- git ---

    def fetch(self, what, source, tag):
        """The tag's commit, and a git folder that holds it."""
        if (source, tag) not in self.fetched:
            store = tempfile.mkdtemp(dir=self.making.name)
            code, _, said = self.git(what, source, "init", "--quiet", "--bare", store)
            if not code:
                code, _, said = self.git(what, source, "--git-dir", store, "fetch", "--quiet", "--depth", "1", "--no-tags",
                                         "--", source, f"refs/tags/{tag}")
            if code:
                absent = "couldn't find remote ref" in said.lower()
                raise Missing(what, f"the source has no tag {tag}" if absent else "the source can't be reached or read",
                              source, said)
            code, out, said = self.git(what, source, "--git-dir", store, "rev-parse", "--verify", "FETCH_HEAD^{commit}")
            if code:
                raise Missing(what, f"the tag {tag} isn't on a commit", source, said)
            self.fetched[source, tag] = out.decode().strip(), store
        return self.fetched[source, tag]

    def write_files(self, store, commit, folder, into):
        """Write the folder's files as they were committed, with no conversion by git. Gives their number."""
        into.mkdir()
        _, listed, _ = self.git("", "", "--git-dir", store, "ls-tree", "-r", "-z", commit, "--", f"{folder}/")
        entries = [entry.split("\t", 1) for entry in listed.decode("utf-8", "surrogateescape").split("\0") if entry]
        blobs = [(about.split(), path) for about, path in entries if about.split()[1] == "blob"]
        _, data, _ = self.git("", "", "--git-dir", store, "cat-file", "--batch",
                              given="".join(f"{about[2]}\n" for about, _ in blobs).encode())
        at = 0
        for (mode, _, _), path in blobs:
            start = data.index(b"\n", at) + 1
            size = int(data[at:start].split()[2])
            content, at = data[start:start + size], start + size + 1
            place = into / path[len(folder) + 1:]
            place.parent.mkdir(parents=True, exist_ok=True)
            if mode == "120000":
                place.symlink_to(os.fsdecode(content))
            else:
                place.write_bytes(content)
        return len(blobs)

    def git(self, what, source, *arguments, given=b""):
        """Run git until all fetching together has taken too long. Gives its exit code, output and last lines."""
        env = {name: value for name, value in os.environ.items() if name not in GIT_PLACES}
        late = Missing(what, f"fetching took longer than {self.seconds} seconds", source)
        left = self.until - time.monotonic()
        if left <= 0:
            raise late
        try:
            # A session of its own has no terminal to ask on, and is stopped as a whole.
            process = subprocess.Popen(["git", *arguments], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, env={**env, **NEVER_ASK}, start_new_session=True)
        except FileNotFoundError:
            raise Missing(what, "git isn't installed", source) from None
        try:
            out, said = process.communicate(given, timeout=left)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.communicate()
            raise late from None
        lines = [line.strip() for line in said.decode("utf-8", "replace").splitlines() if line.strip()]
        return process.returncode, out, " / ".join(lines[-4:])


def hashes(folder):
    """Each file's hash, by its path in the folder. A link has none."""
    return {path: None if data is None else assemble.file_hash(data) for path, data in rebuild.read_copy(folder).items()}
