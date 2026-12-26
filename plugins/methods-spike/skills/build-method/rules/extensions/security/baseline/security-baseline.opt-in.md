<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->
<!-- The build method's rules derive in part from awslabs/aidlc-workflows (MIT-0): see the plugin's README, Third-party material. -->

# Security Baseline — Opt-In

**Extension**: Security Baseline

## Opt-In Prompt

The following question is automatically included in the Requirements Analysis clarifying questions when this extension is loaded:

```markdown
## Question: Security Extensions
Should security extension rules be enforced for this project?

A) Yes — enforce all SECURITY rules as blocking constraints (recommended for production-grade applications)
   If yes, choose this milestone's deployment context:
     A1) hosted: the milestone deploys to a hosted environment (default)
     A2) local-only: no hosted deployment in this milestone. Clauses tagged *(hosted)*
         are N/A for the milestone, and carried to the first hosted deployment
B) No — skip all SECURITY rules (suitable for PoCs, prototypes, and experimental projects)
X) Other (please describe after [Answer]: tag below)

[Answer]: 
```

**Recording the answer**: the deployment context goes in the `Notes` column of the
`security-baseline` row under *Extension Configuration*: `Opted in — deployment: hosted`
or `Opted in — deployment: local-only`. If opted in without a context, the default is
`hosted`. Under `local-only`, write `## Carried Security Obligations` at the same time
(see `security-baseline.md`, *Deployment Context and Hosted-Only Clauses*). The context
is one sub-choice of this question, never a separate question, as QA's scope is.
