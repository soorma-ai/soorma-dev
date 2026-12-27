<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# Template: a slice brief

Copy the block into a new file, fill in the blanks in braces, and take out every mark `*(optional)*`. An optional field
can be left out. [The contract](../contract.md) says where the file goes and what each field may hold.

```markdown
# {title}

**Kind**: {kind}<br/>
**Status**: {status} *(optional)*<br/>
**Milestone**: {milestone}<br/>

## Developer-visible outcome *(optional)*

{outcome}

**Done when**

1. {check}

## Draws on

| Key *(optional)* | PRD | Tag | Kind *(optional)* |
|---|---|---|---|
| {key} | {initiative} | {tag} | {kind} |

## Scope

### In — {key} v{version}

{requirements}

### Out — {key} v{version}

{requirements}

### Decide at intake *(optional)*

{decisions}

## Rules for this slice *(optional)*

{rules}

## Questions to watch at classification *(optional)*

{questions}

## Repositories and sessions

| | {repository} | {repository} |
|---|---|---|
| **Builds** | {what} | {what} |
| **Requirements** | {IDs} | {IDs} |
| **Owns** | {contracts} | {contracts} |
| **Consumes** | {contracts} | {contracts} |
| **Proves** (*done when*) | {numbers} | {numbers} |
| **Initiative docs** *(optional)* | {folder} | {folder} |

### Order and the shared contract *(optional)*

{order}
```
