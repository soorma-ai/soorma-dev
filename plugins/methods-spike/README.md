<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# methods-spike

**A test package. Don't install it.** It holds the build method (AI-DLC) as a Claude Code plugin,
to find out whether the method's rules still load when they aren't an always-on `CLAUDE.md`. The
name is a working name. The plan, the checks and their pass criteria are in
[`spikes/methods-loading/`](../../spikes/methods-loading/plan.md).

## What's inside

| Path | Purpose |
|---|---|
| [`hooks/session_start.py`](hooks/session_start.py) | Prints a short index at session start and after compaction. It names both methods and holds neither one's rules |
| [`base.json`](base.json) | Makes this package a base: which files go into an assembled copy, and which values an organisation or a team may set |
| [`contract/contract.md`](contract/contract.md) | A stub of the hand-off contract. So far it holds only the form of the provenance record |
| [`machinery/assemble.py`](machinery/assemble.py) | Assembles one copy of the rules from a base and its layers. [How it works](../../spikes/methods-machinery/assembly.md) |
| [`skills/build-method/SKILL.md`](skills/build-method/SKILL.md) | The build method's head: what to load at workflow start, and which file each stage needs |
| [`skills/build-method/rules/`](skills/build-method/rules/workflow.md) | The build method's rules |
| [`skills/specification-method/SKILL.md`](skills/specification-method/SKILL.md) | A stub for the specification method (AI-PRD), with no rules |

A session runs one method, chosen by name in its opening message. The hook needs Python 3.

## Trying it

For one session, without installing anything, start Claude Code with the plugin directory's
absolute path:

```sh
claude --plugin-dir <absolute path>/soorma-dev/plugins/methods-spike
```

Start it in a folder with no `CLAUDE.md` that holds the same rules, and open with "This session
runs the build method."

## Where the rules come from

The rules are soorma.ai's build method at commit `ea8ce8c` of its rule repository, `soorma-aidlc`.
The text is unchanged except for these edits:

| File | Edit |
|---|---|
| `rules/workflow.md` | The former always-on entry file. Its frontmatter is gone. It overrides other workflows only in a session that runs the build method. Its rule paths point at its own folder |
| `rules/inception/workspace-detection.md` | An example home path is now `<home>/projects/...` |
| `rules/inception/workspace-detection.md` | The state-file template's `Workspace Root` asks for a relative path, not an absolute one, as the file's own path rule says |
| `rules/extensions/tickets/tickets.md` | An example home path is now `<home>/...` |
| `rules/extensions/tickets/tickets.md`, `rules/inception/prd-intake.md`, `rules/inception/reverse-engineering.md` | Line breaks moved, so that no inline code span is split across two lines (four places) |
| Every rule file | Two comment lines on top (licence, third-party source), and the anchors below |

Some rules mention files of the source repository that aren't here, such as
`docs/artifacts-overview.md`.

## Anchors

The rules still hold parts specific to soorma.ai. Each is marked, so that it can move out later:

- `<!-- soorma:begin id=... kind=... -->` to `<!-- soorma:end id=... -->` around a block.
- `<!-- soorma:in-fence id=... kind=... text="..." -->` on the line before a code fence, for text
  inside it.

`kind` is `architecture` (soorma.ai's product structure), `convention` (its repositories, paths,
labels and tags) or `history` (its own incidents, used as examples). When you edit the rules, keep
new text generic or anchor it. The tests check that every `soorma` is inside an anchor.

## Third-party material

The build method's rules derive in part from
[awslabs/aidlc-workflows](https://github.com/awslabs/aidlc-workflows) by Amazon Web Services, Inc.,
licensed under MIT-0 (MIT No Attribution).

## Licence

[FSL-1.1-ALv2](../../LICENSE), as the rest of this repository.
