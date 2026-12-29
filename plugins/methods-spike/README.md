<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# methods-spike

**A test package. Don't install it.** It holds the build method (AI-DLC) as a Claude Code plugin,
to find out whether the method's rules still load when they aren't an always-on `CLAUDE.md`. The
name is a working name. The plan, the checks and their pass criteria are in
[`spikes/methods-loading/`](../../spikes/methods-loading/plan.md).

## What's inside

| Path | Purpose |
|---|---|
| [`hooks/session_start.py`](hooks/session_start.py) | At every session start, has the repository's copy checked, then prints the provenance record and a short index, or why no method can run. The index names both methods and holds neither one's rules |
| [`hooks/gate.py`](hooks/gate.py) | Refuses both methods and their rules in a session whose start found no good copy |
| [`base.json`](base.json) | Makes this package a base: which files go into an assembled copy, and which values each kind of layer may set |
| [`contract/contract.md`](contract/contract.md) | The hand-off contract: every artifact that one method writes for another to read, with its fields and its lifecycle, and the form of the provenance record. The rules point at it, and don't repeat it |
| [`contract/templates/`](contract/templates/) | Two templates for people who write by hand: a PRD's header and a slice brief |
| [`adapters/github.md`](adapters/github.md) | What each capability that the rules need from a code host means on GitHub, and how to use it. None is verified yet, so a session uses manual mode for all of them |
| [`adapters/manual.md`](adapters/manual.md) | Manual mode, for any other host and for what isn't verified: the session writes out a step, a person takes it, and the answer is recorded as attested |
| [`machinery/assemble.py`](machinery/assemble.py) | Assembles one copy of the rules from a base and its layers. [How it works](../../spikes/methods-machinery/assembly.md) |
| [`machinery/rebuild.py`](machinery/rebuild.py) | Builds a copy again from its recorded inputs, and names every file that differs |
| [`machinery/cache.py`](machinery/cache.py) | Gets a base, or a copy with its layers, from a git tag, and keeps it for later sessions |
| [`machinery/provenance.py`](machinery/provenance.py) | Checks the copy that a repository names, using the two above, and writes the provenance record |
| [`skills/build-method/SKILL.md`](skills/build-method/SKILL.md) | The build method's head: what to load at workflow start, and which file each stage needs |
| [`skills/build-method/rules/`](skills/build-method/rules/workflow.md) | The build method's rules, as the base that copies are made from. A session reads a copy, never these |
| [`skills/specification-method/SKILL.md`](skills/specification-method/SKILL.md) | A stub for the specification method (AI-PRD), with no rules |

A session runs one method, chosen by name in its opening message. The hook needs Python 3 and git.

## Naming a copy

**The package runs no method unless a repository names a copy of the rules.** A copy is assembled from this
package's rules and an organization's changes, and released at a tag. A code repository names it in a file
`.methods.json` at its top:

```json
{"source": "https://example.com/our-methods", "tag": "v1.0.0", "copy": "methods/copy"}
```

`source` is the repository that holds the copy. It can also be a path that starts with `./` or `../`, relative to
the file. `copy` is the copy's folder there, with the layers it was made from in `layers/` beside it.

**A team can install the copy as a plugin.** Such a plugin is this package with the assembled copy in a folder `copy/`, and
without the rules that the copy is made from. A session then reads the copy there. `.methods.json` stays the same, and
names the tag that the plugin was released at. The hook still fetches that tag, and refuses the plugin's copy if the two
differ. Load only one of the two plugins: they have the same name.

At every start, the hook fetches the copy and what it was made from, builds it again and compares the two. If
they differ, or something can't be had, it says why and offers no method.
[How it works](../../spikes/methods-machinery/session-start.md).

**An organization's names reach the session.** A copy can give the build method another name, folder and state
file than the defaults in [`base.json`](base.json), and the index gives the copy's. If the name isn't the
default, the index also has the session ask what is meant when somebody uses the default one. If no copy can be
read, the index gives the default name.

**No base tag exists yet.** The check gets the base from a tag such as `methods-spike-v0.1.0`, and this repository
has none. Until it does, only a copy whose organization sets `base-source` to a repository with such a tag can be
checked. The tests make theirs in a temporary folder.

## What the gate refuses

In a session with no good copy, the gate refuses three things, and other work goes on:
- both methods' skills, called by Claude or typed as `/name`;
- every file tool, search or shell command that reaches a fetched copy or the rest of the cache;
- the same for this plugin's own folder. If you load the plugin from a working clone, such a session can't edit the
  plugin there.

A search from a folder above these looks inside them, so it is refused too. That includes a recursive search of your
whole home folder.

**To repair an edited copy**, delete the folder that the session's start names, in your own terminal, then start a new
session. The gate refuses that command inside the session. If the new session refuses the copy again, it is wrong at
its tag, and its owners have to release it again. For a copy inside a team's plugin, install the plugin's release again
instead. The session's start says which of the two is needed.

The gate guards against accidents, not against someone set on getting past it. If it fails or can't start, it blocks,
which needs Claude Code 2.1.295 or later. Without Python 3, the tools it watches are blocked in every session where the
plugin is on.

## Trying it

For one session, without installing anything, start Claude Code with the plugin directory's
absolute path:

```sh
claude --plugin-dir <absolute path>/soorma-dev/plugins/methods-spike
```

Start it in a repository that names a copy, with no `CLAUDE.md` that holds the same rules, and open with
"This session runs the build method." The copy is kept in the plugin's data folder, or in the plugin itself if
it is a team's. Both are outside your repository, so Claude Code may ask before it reads the rules there.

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
| `rules/common/question-format-guide.md`, `rules/construction/build-and-test.md`, `rules/extensions/qa-test-cases/qa-test-cases.md`, `rules/extensions/soorma-platform-invariants/soorma-platform-invariants.md`, `rules/inception/prd-gap-classification.md`, `rules/inception/prd-intake.md` | US spelling, in 18 places |
| `rules/workflow.md`, `rules/common/question-format-guide.md`, `rules/inception/workspace-detection.md`, `rules/inception/prd-intake.md`, `rules/inception/prd-gap-classification.md` | They point at the hand-off contract, and no longer state its paths, fields, statuses, labels and tags. Intake stops at a required field that is missing, at a status that the contract doesn't give, and at a brief's tag in another form than the contract's |
| `rules/workflow.md`, `rules/common/content-validation.md`, `rules/inception/prd-intake.md`, `rules/inception/prd-gap-classification.md`, `rules/inception/reverse-engineering.md`, `rules/construction/code-generation.md`, `rules/extensions/pr-checkpoint/pr-checkpoint.md` | They name what they need from a code host as capabilities. GitHub's commands and closing keywords are in its adapter |
| `rules/construction/build-and-test.md` | Step 1a asks for a README that holds the steps itself, and links no initiative's instructions. The summary counts open gaps by status |
| Every rule file | Two comment lines on top (license, third-party source), and the anchors below |
| 35 of the 39 rule files | The method's name, its folder and its state file are tokens: `{{build-method-name}}`, `{{build-docs-folder}}` and `{{build-state-file}}`. A copy has an organization's values there, or the defaults in [`base.json`](base.json): `AI-DLC`, `aidlc-docs` and `aidlc-state.md` |

**When you edit the rules**, write the token, never the name or path itself. The tests fail otherwise.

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

**A second kind marks what an organization's layer can change**: `<!-- base:begin id=... mode=... -->` to
`<!-- base:end id=... -->`, on lines of their own. The mode is `default`, or `lock` for a part that no layer may change.
Assembly removes these lines, so a copy doesn't show them. [How a layer uses them](../../spikes/methods-machinery/assembly.md).
So far there are three, the ones that the spike's test organization needs:

| ID | Marks | In |
|---|---|---|
| `code-plan-steps` | The steps for a unit's code generation plan | `rules/construction/code-generation.md` |
| `welcome-opening` | The greeting's first paragraph | `rules/common/welcome-message.md` |
| `error-prevention` | The rules for preventing errors in a file's content | `rules/common/content-validation.md` |

A layer names the ID, so changing one breaks every layer that uses it.

## Third-party material

The build method's rules derive in part from
[awslabs/aidlc-workflows](https://github.com/awslabs/aidlc-workflows) by Amazon Web Services, Inc.,
licensed under MIT-0 (MIT No Attribution).

## License

[FSL-1.1-ALv2](../../LICENSE), as the rest of this repository.
