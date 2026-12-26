<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->
<!-- The build method's rules derive in part from awslabs/aidlc-workflows (MIT-0): see the plugin's README, Third-party material. -->

# QA Test Cases — Opt-In

**Extension**: QA Test Cases (`qa-test-cases`)

## Opt-In Prompt

The following question is automatically included in the Requirements Analysis clarifying questions when this extension is loaded:

```markdown
## Question: QA Test Cases Extension
Should structured test case specifications be generated from your units of work and functional requirements?

When enabled, this extension generates acceptance-level test specs at end of Inception (one set per unit)
and enriches them with technical details after each unit's Functional Design during Construction.
Specification files only — no executable automation code is generated.

A) Yes — generate QA test case specs
   If yes, choose scope:
     A1) Happy path only
     A2) Happy path + basic negative cases
     A3) Comprehensive — happy path, negative, edge cases, boundary conditions (default)
B) No — skip QA test case generation
X) Other (please describe after [Answer]: tag below)

[Answer]: 
```
