<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# Workflow

No layer can change this line of the careful method, because it is outside every anchor.

## Tests

Write tests for every change.
<!-- delta:begin layer=example-org name=test-first operation=tighten target=code-tests -->
Write the test first, and see it fail.
<!-- delta:end layer=example-org name=test-first -->
<!-- delta:begin layer=example-team name=coverage operation=tighten target=code-tests -->
Record the coverage in `build-notes/state.md`.
<!-- delta:end layer=example-team name=coverage -->
<!-- delta:begin layer=example-team name=slow-tests operation=tighten target=code-tests -->
Mark a test that takes over a second as slow.
<!-- delta:end layer=example-team name=slow-tests -->
<!-- delta:begin layer=example-services name=service-tests operation=add target=code-tests -->
## Service tests

Test each service on its own.
<!-- delta:end layer=example-services name=service-tests -->

## Approval

Wait for a person to approve each stage.

<!-- delta:begin layer=example-org name=commit-form operation=replace target=commit-style -->
## Commits

Make one commit for each theme, and say why.
<!-- delta:end layer=example-org name=commit-form -->
<!-- delta:begin layer=example-team name=signed-commits operation=tighten target=commit-style -->
Sign each commit.
<!-- delta:end layer=example-team name=signed-commits -->

<!-- soorma:begin id=release-note kind=convention -->
Write a release note for each tag.
<!-- soorma:end id=release-note -->

## Files

<!-- soorma:in-fence id=state-example kind=convention text="an example" -->
```text
build-notes/state.md
<!-- base:begin id=an-example mode=default -->
```
