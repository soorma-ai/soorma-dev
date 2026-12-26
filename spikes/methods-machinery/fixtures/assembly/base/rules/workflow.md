<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# Workflow

No layer can change this line of the {{method-name}}, because it is outside every anchor.

<!-- base:begin id=code-tests mode=default -->
## Tests

Write tests for every change.
<!-- base:end id=code-tests -->

<!-- base:begin id=approval-gate mode=lock -->
## Approval

Wait for a {{approver}} to approve each stage.
<!-- base:end id=approval-gate -->

<!-- base:begin id=commit-style mode=default -->
## Commits

Make one commit for each change.
<!-- base:end id=commit-style -->

<!-- soorma:begin id=release-note kind=convention -->
Write a release note for each tag.
<!-- soorma:end id=release-note -->

## Files

<!-- soorma:in-fence id=state-example kind=convention text="an example" -->
```text
{{docs-folder}}/{{state-file}}
<!-- base:begin id=an-example mode=default -->
```
