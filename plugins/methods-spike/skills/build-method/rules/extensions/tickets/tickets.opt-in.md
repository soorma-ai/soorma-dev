<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->
<!-- The build method's rules derive in part from awslabs/aidlc-workflows (MIT-0): see the plugin's README, Third-party material. -->

# Tickets — Opt-In

**Extension**: Tickets (`tickets`). An entry named `jira-tickets` under *Extension
Configuration*, from before the extension was renamed, is read as `tickets`.

## Opt-In Prompt

The following question is automatically included in the Requirements Analysis clarifying questions when this extension is loaded:

```markdown
## Question: Tickets Extension
Should tickets be generated at the end of the Inception phase: one **initiative
ticket**, and one **unit ticket** per unit of work, each unit ticket listing the user
stories it serves?

Tickets include artifact links and a "How to Start Development" section for developer
handoff. No story points, sprint assignments, or scheduling metadata are ever generated.

A) Yes, as a markdown file (`{INITIATIVE_ROOT}/inception/tickets/tickets.md`)

B) Yes, as issues on a tracker. Name the tracker and where (e.g. "GitHub issues on
   owner/repo", "JIRA project KEY"), and the issue type for each ticket kind (e.g. a
   tracking issue with sub-issues; Epic, and Task or Story)

C) No, skip ticket generation (suitable for solo projects)

X) Other (please describe after [Answer]: tag below)

[Answer]: 
```

**Recording the answer**: the target goes in the `Notes` column of the `tickets` row
under *Extension Configuration*: `Opted in — target: markdown file` or
`Opted in — target: {tracker}: {where}; initiative ticket → {type}; unit ticket → {type}`.
