<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->
<!-- The build method's rules derive in part from awslabs/aidlc-workflows (MIT-0): see the plugin's README, Third-party material. -->

# Tickets Extension Rules

## Overview

When enabled, this extension generates tickets at the end of the Inception phase, for
whatever tracker the team uses. It produces two kinds of ticket, named after {{build-method-name}}'s
own artifacts:

- one **initiative ticket** per initiative
- one **unit ticket** per unit of work

All ticket content is derived from completed Inception artifacts. No interactive Q&A is
required during generation.

<!-- soorma:begin id=tickets-unit-shapes kind=architecture -->
**A unit of work is never called a story.** A unit is a technical decomposition: a
plane face, a contract, or a harness (`units-generation.md` Step 2.5). A user story is a
slice of user-visible value, and {{build-method-name}}'s User Stories stage already uses the word. The
two map many-to-many through `unit-of-work-story-map.md`, so each unit ticket says which
user stories it serves (Section 3).
<!-- soorma:end id=tickets-unit-shapes -->

**Output target**: chosen at opt-in, and recorded in the `Notes` column of this
extension's row under *Extension Configuration* in `{{build-state-file}}`:

- **Markdown file**: `{INITIATIVE_ROOT}/inception/tickets/tickets.md`
- **Issues on a tracker**: a named tracker and location, such as GitHub issues on a
  repository or a JIRA project, with the team's issue type for each ticket kind

Either way, completion is recorded under `## Tickets` in `{{build-state-file}}` (Section 7).
Other extensions read that section, never the output's path.

**Legacy name**: an entry named `jira-tickets` under *Extension Configuration* is read
as `tickets`.

**Enforcement**: All rules in this file are hard constraints. Non-compliance is a blocking finding.

---

## Section 1: Trigger Conditions

Execute ticket generation **only when ALL of the following are true**:

- `tickets` (or legacy `jira-tickets`) is listed as `Enabled` in `{INITIATIVE_ROOT}/{{build-state-file}}` under `## Extension Configuration`
- The current workflow position is **end of Inception phase** — all applicable Inception stages are complete (Workspace Detection, Reverse Engineering if applicable, Requirements Analysis, Workflow Planning, Application Design if applicable, Units Generation)
- The following artifact files exist and are non-empty:
  - `{INITIATIVE_ROOT}/inception/requirements/requirements.md`
  - `{INITIATIVE_ROOT}/inception/application-design/unit-of-work.md`
  - `{INITIATIVE_ROOT}/inception/application-design/unit-of-work-dependency.md`
  - `{INITIATIVE_ROOT}/{{build-state-file}}`
- These are also read **when they exist**, for the User stories fields (Sections 2 and 3):
  - `{INITIATIVE_ROOT}/inception/user-stories/stories.md`
  - `{INITIATIVE_ROOT}/inception/application-design/unit-of-work-story-map.md`

**Ordering with pr-checkpoint extension**: If the `pr-checkpoint` extension is also enabled, ticket generation MUST run **before** the PR checkpoint gate executes, so generated tickets are included in the PR artifacts.

**Missing artifact behavior**: If any required artifact is missing or empty, HALT ticket generation and report the missing file path to the user. Do NOT generate partial tickets.

---

## Section 2: Initiative Ticket Rules

**One initiative ticket per initiative.** Derive `{functional_area}` and `{feature}` from `{INITIATIVE_ROOT}/{{build-state-file}}` (Project Information section).

**Required fields** (no others):

| Field | Derivation |
|-------|-----------|
| **Name** | `{functional_area} — {feature}` (e.g., `tooling — workflow-enhancements`) |
| **Description** | 1–2 paragraph narrative: business value + initiative summary. Source from `business-overview.md` (if present) and the Intent Analysis section of `requirements.md`. |
| **Acceptance Criteria** | 3–5 bullet points in natural language, derived from the FRs in `requirements.md`. Correspond roughly to FRs but MUST NOT copy FR IDs or technical requirement language verbatim. |
| **Stories Completed, by Unit** | Each unit, in build order (Section 5), with the user stories that **become complete when it closes** (Section 3). When User Stories did not run: "None (User Stories not run)" |
| **Initiative Artifacts** | Relative path to `{INITIATIVE_ROOT}` from workspace root (e.g., `{{build-docs-folder}}/tooling/workflow-enhancements/`) |

**Prohibited fields** (NEVER include): labels, priority, fix version, story points, sprint, components, reporter, assignee, due date, or any tracker metadata not listed above.

---

## Section 3: Unit Ticket Rules

**One unit ticket per unit of work**, derived from `{INITIATIVE_ROOT}/inception/application-design/unit-of-work.md`.

**Required fields** (no others):

| Field | Derivation |
|-------|-----------|
| **Title** | `[unit-name]: [short capability phrase]` — derive phrase from the unit's Description line in `unit-of-work.md` |
| **Description** | Free-form 2–3 sentence narrative: (1) what the unit delivers, (2) why it is needed. No structured templates. Concise — this is a project management anchor; full details are in the {{build-method-name}} artifacts. If the unit scope is large (3+ distinct deliverable components each requiring separate engineering assignment), include a **Sub-tasks** bullet list within the Description section. Sub-tasks are descriptive only — no points, no assignees, no sprint. |
| **Acceptance Criteria** | 3–5 bullets. Use done-criteria style for observable outputs ("The opt-in prompt appears in clarifying questions") and BDD style (Given/When/Then) for behavioral outcomes. Use whichever style is clearest per bullet — do not force all into one style. |
| **User Stories** | From `unit-of-work-story-map.md`, three lists: **Primary for**, the stories this unit is the primary unit of; **Contributes to**, the stories it contributes to; **Completes**, the stories whose last unit, in build order (Section 5), is this one. A list with no stories reads "None". When User Stories did not run, the field reads "None (User Stories not run)" |
| **Initiative Ticket** | A reference to the initiative ticket (Section 2) |
| **Dependencies** | List of unit ticket titles for upstream units that must complete first, derived from `unit-of-work-dependency.md`. If no upstream dependencies exist, set to `"None"` — do not omit this field. |
| **How to Start Development** | See Section 4 — mandatory for every unit ticket |

**Prohibited fields** (NEVER include): story points, effort estimates, T-shirt sizes, sprint, fix version, labels, priority, components, reporter, assignee, due date, or any tracker metadata not listed above.

**Story point estimation is EXPLICITLY PROHIBITED** — this is always the responsibility of the engineering team, never the AI model.

---

## Section 4: How to Start Development (Mandatory per Unit Ticket)

Every unit ticket MUST include a `How to Start Development` section. This section gives the assigned developer a **ready-to-paste prompt** they can use directly in their AI IDE to begin Construction for this unit — no guesswork required.

Tickets are generated at the end of Inception, so Construction has not yet started for any unit. Always use the **Start Construction prompt** below.

**Always resolve all template tokens** (`{functional_area}`, `{feature}`, `{unit-name}`, `{INITIATIVE_ROOT}` path, project repo name from `{{build-state-file}}`) before writing the ticket. Never leave placeholder tokens in the final output.

**Start Construction prompt**:

```
Using {{build-method-name}}, resume the {feature} initiative in the {functional_area} area.

{{build-state-file}} is at: {INITIATIVE_ROOT}/{{build-state-file}}
Project repo: {repo-name}

Intent: Start Construction for unit "{unit-name}". Inception is complete.
Please load all Inception artifacts and begin the Construction phase for this unit.

Follow all {{build-method-name}} approval gates. Stop after each phase, present the completion
message, and wait for my explicit approval before proceeding. Do not execute
end-to-end without my confirmation at each gate.
```

---

## Section 5: Dependency Ordering Rules

- Order unit tickets: **independent units first** (Dependencies = "None"), then units ordered by dependency chain (topological sort — upstream units before downstream)
- This order is the **build order** that the User Stories fields use (Sections 2 and 3)
- If a circular dependency is detected (unit A depends on unit B which depends on unit A), **HALT** ticket generation and report the cycle to the user — do not produce partial output
- Dependencies express sequencing constraints only
- **NEVER** suggest sprint ordering, release ordering, parallel sprint execution, or any form of project schedule

---

## Section 6: Output Targets

### Markdown file

**File path**: `{INITIATIVE_ROOT}/inception/tickets/tickets.md`

**Document structure**:

````markdown
# Tickets — {functional_area} / {feature}

> Generated by the {{build-method-name}} tickets extension at end of Inception phase.
> Initiative artifacts: [relative path to {INITIATIVE_ROOT}]

---

## Initiative Ticket

**Name**: {name}

**Description**:
{description paragraph(s)}

**Acceptance Criteria**:
- {bullet 1}
- {bullet 2}
- {bullet 3}

**Stories Completed, by Unit**:
- {unit-name}: {story IDs, or "None"}

**Initiative Artifacts**: `{relative INITIATIVE_ROOT path}`

---

## Unit Tickets

### Unit Ticket: {title}

**Description**:
{2–3 sentence free-form narrative}

[**Sub-tasks** (if unit scope is large):
- {sub_task_1}
- {sub_task_2}]

**Acceptance Criteria**:
- {bullet 1}
- {bullet 2}
- {bullet 3}

**User Stories**:
- Primary for: {story IDs, or "None"}
- Contributes to: {story IDs, or "None"}
- Completes: {story IDs, or "None"}

**Initiative Ticket**: {functional_area} — {feature}

**Dependencies**: {unit ticket title(s) or "None"}

#### How to Start Development

Open the repository in your AI IDE (GitHub Copilot, Cursor, Claude Code, etc.) and paste the following prompt:

```
[resolved Start Construction prompt from Section 4, with all tokens replaced]
```

---
[repeat ### Unit Ticket block for each unit, ordered per Section 5]
````

### Issues on a tracker

Create the initiative ticket and one unit ticket per unit as issues on the named
tracker, using the issue types recorded at opt-in. For example, a tracking issue with
one sub-issue per unit on GitHub, or an Epic with one Task or Story per unit in JIRA. The
recorded type names the tracker's own issue type; the ticket is still a unit ticket. Each
issue's body carries the same fields, in the same order, as the markdown file's block for
that ticket. Create unit tickets in Section 5's order.

Where the session cannot write to the tracker, it writes the ticket content to the
markdown file's path, the developer creates the issues from it, and the session then
records their references in `## Tickets`.

**Path rule**: All artifact links MUST use paths relative to the workspace root. Never use absolute machine paths (e.g., `<home>/...`).

---

## Section 7: Recording Completion

Whichever target, write to `{INITIATIVE_ROOT}/{{build-state-file}}`:

```markdown
## Tickets
- **Status**: Complete | Skipped: {reason}
- **Target**: Markdown file | {tracker}: {where}
- **Kinds**: initiative ticket → {type}; unit ticket → {type}
- **Initiative ticket**: {path | reference}

| Unit | Ticket |
|---|---|
| {unit-name} | {heading in the markdown file | reference} |
```

For the markdown target, **Kinds** reads
`initiative ticket → ## Initiative Ticket; unit ticket → ### Unit Ticket`.

A skip is recorded with its reason, never inferred: for example, the tracker was
unavailable and the developer chose not to create the issues.

**Legacy read rule**: an initiative that has
`{INITIATIVE_ROOT}/inception/jira-tickets/jira-tickets.md` and no `## Tickets` section is
read as `Status: Complete` and `Target: Markdown file`, at that path.

---

## Section 8: Prohibited Fields Enforcement

Before writing any ticket, scan all generated content for the following prohibited fields and remove any that are found:

- `Story Points` / `SP` / effort estimate / T-shirt size (S/M/L/XL)
- `Sprint` / sprint ID / sprint name
- `Fix Version` / `Release`
- `Priority` (High/Medium/Low/Critical/etc.)
- `Labels` / `Tags`
- `Components`
- `Reporter`
- `Assignee`
- `Due Date` / `Target Date`

**If any prohibited field is removed**: add a warning note at the top of the markdown file, or to the initiative ticket's body on a tracker:

```markdown
> ⚠️ **Note**: The following prohibited fields were detected and removed from generated content: [list of field names]. Story point estimation and sprint/release scheduling are always the responsibility of the engineering team.
```

**Story point estimation is EXPLICITLY PROHIBITED** — this must be enforced even if the user requests it. If a user asks the AI to add story points to generated tickets, the AI must refuse and explain that this is an explicit constraint of the tickets extension.
