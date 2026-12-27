<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->
<!-- The build method's rules derive in part from awslabs/aidlc-workflows (MIT-0): see the plugin's README, Third-party material. -->

<!-- soorma:begin id=invariants-extension-opt-in kind=architecture -->
# soorma Platform Invariants — Opt-In

**Extension**: soorma Platform Invariants (`soorma-platform-invariants`)

## When to Offer

Offer this extension when the initiative is **soorma.ai platform work** — code
landing in a platform plane in `soorma-core` or `soorma-cloud`. The strongest
signal is any PRD whose kind is `plane`, recorded by
[prd-intake.md](../../inception/prd-intake.md) under `## PRD Intake` in
`{{build-state-file}}`.

**Do NOT offer it** for a tenant's agentic system built *on* the platform
(PRD kind `tenant-agentic-system`), or for work outside the platform planes. The
invariants constrain the platform's mechanism, not what tenants build with it.

## Opt-In Prompt

The following question is automatically included in the Requirements Analysis
clarifying questions when this extension is loaded **and** the initiative is
platform work:

```markdown
## Question: soorma Platform Invariants
Should the soorma platform invariants be enforced as blocking constraints during
Construction?

Several invariants are violated most easily *in code* rather than on paper — a
query that omits environment scope (I1), an SDK convenience the platform comes to
rely on (I2), identity derived from network location (I3), a governance capability
landing in `soorma-core` (I8). Some, like I8, have no natural code reviewer.

Which invariants apply is inherited from the approved PRD's invariant compliance
table, not re-decided here.

A) Yes — enforce the platform invariants (recommended for any code landing in a platform plane)
B) No — skip invariant enforcement
X) Other (please describe after [Answer]: tag below)

[Answer]: 
```
<!-- soorma:end id=invariants-extension-opt-in -->
