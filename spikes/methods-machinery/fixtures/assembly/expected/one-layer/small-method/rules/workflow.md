<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# Workflow

No layer can change this line of the small method, because it is outside every anchor.

## Tests

Write tests for every change.
<!-- delta:begin layer=example-org name=test-first operation=tighten target=code-tests -->
Write the test first, and see it fail.
<!-- delta:end layer=example-org name=test-first -->

## Approval

Wait for a person to approve each stage.

<!-- delta:begin layer=example-org name=commit-form operation=replace target=commit-style -->
## Commits

Make one commit for each theme, and say why.
<!-- delta:end layer=example-org name=commit-form -->

<!-- soorma:begin id=release-note kind=convention -->
Write a release note for each tag.
<!-- soorma:end id=release-note -->

## Files

<!-- soorma:in-fence id=state-example kind=convention text="an example" -->
```text
build-notes/state.md
<!-- base:begin id=an-example mode=default -->
```
