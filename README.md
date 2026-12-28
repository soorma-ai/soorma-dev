# soorma-dev

Tooling for working by soorma.ai's development methodology.

> **Status: pre-release.** One plugin to use so far, [`soorma-review`](plugins/soorma-review/README.md),
> with one skill for reviewing working sessions. Names and behavior may change until a first release.

## What this is

soorma.ai builds software with a methodology in two parts: AI-PRD, which turns intent into
approved requirements and a backlog, and AI-DLC, which turns approved requirements into a
reviewed implementation. Both are defined as rules that an AI coding agent follows, with a human
approving at every gate that matters: merges, tags, repository settings, legal text, and
decisions.

`soorma-dev` packages both as [Claude Code](https://docs.claude.com/en/docs/claude-code) plugins.
The methods plugin carries the methodology's rules. Any other plugin carries a procedure, and
points at the rules rather than restating them.

## Plugins

| Plugin | What it does |
|---|---|
| [`soorma-review`](plugins/soorma-review/README.md) | Review an AI agent's working session as its reviewer: verify its claims against git, GitHub and CI, merge with the human approver, and hand back paste-ready instructions |
| [`methods-spike`](plugins/methods-spike/README.md) | **A test package, not for installing**: the build method's rules as a plugin, to find out whether they load on demand |

This repository is a Claude Code plugin marketplace:

```sh
claude plugin marketplace add soorma-ai/soorma-dev
claude plugin install soorma-review@soorma-dev
```

How to run a review session with it, how to upgrade it after later merges, and how to try it
from a local checkout: see
[Using it](plugins/soorma-review/README.md#using-it) and
[Install](plugins/soorma-review/README.md#install) in the plugin's README.

## What this is not, yet

- **Not yet the released home of the methodology's rules.** They are moving in, the build
  method's (AI-DLC) first, as a test package. Until the methods plugin's first release, the rules
  in use are maintained separately, and what moves in still holds parts specific to soorma.ai,
  each marked by an anchor until it is split out.
- **Not an agent harness.** Running a generating agent and a reviewing agent as a pair, with
  instructions passed between them as messages, is the long-term direction. Today a human passes
  them.
- **Not stable.** Names, layout, and behavior may change until a first release is tagged.

## License

**Source-available, not open source.** `soorma-dev` is licensed under [FSL-1.1-ALv2](LICENSE):
you may do anything with it except offer a commercial product or service that competes with
soorma.ai. Internal use at any scale, research, and education are all permitted.

**Each release becomes Apache 2.0 two years after it ships**, automatically, and not revocably by
soorma.ai.

[`LICENSE`](LICENSE) is authoritative; the above is a summary.

## Working on this repository

There is nothing to build. You need git, bash, Python 3, whose standard library is enough, and
`shasum`, which macOS and Ubuntu come with. You need
[Claude Code](https://docs.claude.com/en/docs/claude-code) only to try a plugin.

Get the repository and run its checks, which are the ones that CI runs:

```sh
git clone https://github.com/soorma-ai/soorma-dev.git
cd soorma-dev
python3 -I tools/validate.py
python3 -I tools/run_tests.py
```

- **`validate.py`** checks the structure of the repository, and ends with
  `Validate: N tracked files, no findings.` It reads only the files that git tracks, so run
  `git add` on a new file first. Otherwise a link to it reads as broken.
- **`run_tests.py`** runs every test, which takes a few minutes. It ends with `OK`.

Both exit with code 0 if all is well.

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md). Contributions require a signed Contributor License
Agreement: [`CLA.md`](CLA.md) for individuals, [`CCLA.md`](CCLA.md) for organizations.

For anything security-sensitive, email founders@soorma.ai rather than opening a public issue.
