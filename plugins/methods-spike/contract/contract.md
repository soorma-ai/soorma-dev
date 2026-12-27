---
# SPDX-License-Identifier: FSL-1.1-ALv2
version: 0.1
---

# The hand-off contract (stub)

This is a stub. It holds the form of one thing, the provenance record. The full contract replaces it in stage 2's
slice 3.

## The provenance record

At every session start, the methods plugin writes one record of what the session runs on. The first line is
`Methods provenance, contract` and the version of this contract in the plugin that wrote it. That version decides
the form. Each line after it is a field's name, a colon, a space and its value, in the order below.

| Field | Values | Required | Writer | Reader |
|---|---|---|---|---|
| `start` | The kind of start: `startup`, `resume`, `clear`, `compact` or `fork` | Required | The methods plugin | People, reviews and tools |
| `plugin` | The plugin's name and its installed version. One line for each plugin | Required | The methods plugin | People, reviews and tools |
| `copy` | The copy's repository and folder, then its tag, commit and hash, or `not fetched` in place of the last two. The hash is the one its `copy.json` gives, or `hash not given` if the copy's record can't be read | Required | The methods plugin | People, reviews and tools |
| `contract` | The version of the contract in the copy | Optional: left out if the copy's record can't be read | The methods plugin | People, reviews and tools |
| `input` | The kind, name and version of one input that the copy records, then its commit or `not fetched`. One line for each input, from the base down | Optional: left out if the copy's record can't be read | The methods plugin | People, reviews and tools |
| `rebuild` | `matched`; `mismatched` and what differs; `not checked` and why; or `stopped` and why, such as what is missing, or the two formats if the plugin can't read the copy's | Required | The methods plugin | People, reviews and tools |

An example, with short stand-ins for commits and hashes:

```text
Methods provenance, contract 0.1
start: resume
plugin: methods-spike 0.1.0
copy: example-methods methods/copy, tag v1.0.0, commit <commit>, hash <sha256>
contract: 0.1
input: base methods-spike 0.1.0, commit <commit>
input: organization example-org 1.0.0, commit <commit>
rebuild: matched
```

- **A reader that meets an `input` of a kind it doesn't know** still reads the rest of the record.
- **The record names no agent or tool that reads it**, and holds no path or address from the machine.
