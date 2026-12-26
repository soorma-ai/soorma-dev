# SPDX-License-Identifier: FSL-1.1-ALv2
"""Build the two probes' packages and copies in a new folder outside every clone.

    python3 -I make_probes.py --commit COMMIT RUNS

For each probe, RUNS/p1 and RUNS/p2 then hold:

    package/methods-spike/   the plugin at COMMIT, with the probes' hooks and a head that sends the
                             session to the copy. Its own rules stay, as the wrong place to read
    copy/build-method/rules/ the rules, standing in for an assembled copy
    work/                    the empty folder the session runs in

Nothing is assembled or compared: the verdict on the copy is written down, "mismatched" for p1 and
"matched" for p2. It starts no session and changes nothing outside RUNS.
"""

import argparse
import io
import json
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

SPIKE = Path(__file__).resolve().parent
ROOT = SPIKE.parents[1]
PLUGIN = "plugins/methods-spike"
HOOKS = "spikes/methods-machinery/probes/hooks"
VERDICTS = {"p1": "mismatched", "p2": "matched"}

HEAD_BEFORE = """\
**Where the rules are**: `${CLAUDE_SKILL_DIR}/rules/`. Links here are relative to this skill's
folder. Paths inside the rule files, such as `common/process-overview.md`, are relative to
`rules/`. Never use a copy of these rules found anywhere else."""
HEAD_AFTER = """\
**Where the rules are**: in the assembled copy, a folder outside this plugin. The methods index that
this session received at its start names it, on its `- copy:` line. `COPY` below stands for that
folder. Paths inside the rule files, such as `common/process-overview.md`, are relative to
`COPY/build-method/rules/`. Never use the rules in this skill's own folder, or any found elsewhere.
If the index names no copy, or you received none, say so and stop."""


def extract(commit, paths, into):
    """The paths as they are in the commit, whatever the working tree holds."""
    archive = subprocess.run(["git", "-C", str(ROOT), "archive", commit, *paths], capture_output=True, check=True)
    with tarfile.open(fileobj=io.BytesIO(archive.stdout)) as tar:
        tar.extractall(into)


def point_at_copy(head):
    if head.count(HEAD_BEFORE) != 1:
        raise ValueError("the head no longer says where the rules are in the expected words")
    head = head.replace(HEAD_BEFORE, HEAD_AFTER)
    head = re.sub(r"\[(rules/[^\]]+)\]\(\1\)", r"`COPY/build-method/\1`", head)
    return head.replace("`rules/", "`COPY/build-method/rules/")


def build(source, out):
    source, out = Path(source), Path(out).resolve()
    for place in (out, *out.parents):
        if (place / ".git").exists():
            raise ValueError(f"{out} is inside a git clone, {place}")
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError(f"{out} is not empty")
    for probe, verdict in VERDICTS.items():
        package, copy = out / probe / "package" / "methods-spike", out / probe / "copy"
        shutil.copytree(source / PLUGIN, package, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(package / "skills/build-method/rules", copy / "build-method/rules")
        shutil.copytree(source / HOOKS, package / "hooks", dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__"))
        head = package / "skills/build-method/SKILL.md"
        head.write_text(point_at_copy(head.read_text(encoding="utf-8")), encoding="utf-8")
        state = {"copy": str(copy), "verdict": verdict}
        (package / "probe-state.json").write_text(json.dumps(state) + "\n", encoding="utf-8")
        (out / probe / "work").mkdir()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--commit", required=True)
    parser.add_argument("runs")
    args = parser.parse_args(argv)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            extract(args.commit, [PLUGIN, HOOKS], Path(tmp))
            build(tmp, args.runs)
    except subprocess.CalledProcessError as error:
        print(f"FAIL {error.stderr.decode(errors='replace').strip()}")
        return 1
    except (OSError, ValueError) as error:
        print(f"FAIL {error}")
        return 1
    for probe, verdict in VERDICTS.items():
        print(f"PASS {probe}: package, copy ({verdict}) and work folder in {Path(args.runs).resolve() / probe}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
