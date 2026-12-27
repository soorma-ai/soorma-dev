<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->
<!-- The build method's rules derive in part from awslabs/aidlc-workflows (MIT-0): see the plugin's README, Third-party material. -->

# Team Collaboration Review Gates — Opt-In

**Extension**: PR Checkpoint (`pr-checkpoint`)

## Opt-In Prompt

The following question is automatically included in the Requirements Analysis clarifying questions when this extension is loaded:

```markdown
## Question: Team Collaboration Review Gates

Is this initiative a **solo effort** (one developer working end-to-end without team review),
or a **team-based project** where multiple people collaborate and need to sync on key decisions
before work proceeds?

{{build-method-name}} supports team-based development by enabling **human review gates** at critical workflow
checkpoints. When enabled, the team pauses at three points to review and approve via a PR before work continues:

1. **After Inception** — the scrum master / engineering manager reviews the initiative scope,
   requirements, and planned units of work; the engineering team reviews the application design.
   Construction does not begin until this PR is reviewed and approved.

2. **After each unit's design** — the engineering team reviews the detailed functional design
   for that unit before code generation begins. One gate per unit of work.

3. **After each unit's code** — the unit's code PR is opened and left for the team to
   review and merge. The unit is not complete until every check on it passes.

These checkpoints create a natural team sync rhythm and ensure key decisions are visible and
agreed upon before the team commits to building. A **git repository** is required for this
extension (the AI generates step-by-step PR instructions using standard `git` commands).

A) Enable team review gates — I am working with a team and we use PRs as collaboration checkpoints
B) Skip review gates — This is a solo project or my team does not use PR-based review checkpoints
X) Other (please describe after [Answer]: tag below)

[Answer]: 
```
