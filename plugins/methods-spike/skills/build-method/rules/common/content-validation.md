<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->
<!-- The build method's rules derive in part from awslabs/aidlc-workflows (MIT-0): see the plugin's README, Third-party material. -->

# Content Validation Rules

## MANDATORY: Content Validation Before File Creation

**CRITICAL**: All generated content MUST be validated before writing to files to prevent parsing errors.

## ASCII Diagram Standards

**CRITICAL**: Before creating ANY file with ASCII diagrams:

1. **LOAD** `common/ascii-diagram-standards.md`
2. **VALIDATE** each diagram:
   - Count characters per line (all lines MUST be same width)
   - Use ONLY: `+` `-` `|` `^` `v` `<` `>` and spaces
   - NO Unicode box-drawing characters
   - Spaces only (NO tabs)
3. **TEST** alignment by verifying box corners align vertically

**See `common/ascii-diagram-standards.md` for patterns and validation checklist.**

## Mermaid Diagram Validation

### Required Validation Steps
1. **Syntax Check**: Validate Mermaid syntax before file creation
2. **Character Escaping**: Ensure special characters are properly escaped
3. **Fallback Content**: Provide text alternative if Mermaid fails validation

### Mermaid Validation Rules
```markdown
## BEFORE creating any file with Mermaid diagrams:

1. Check for invalid characters in node IDs (use alphanumeric + underscore only)
2. Escape special characters in labels: " → \" and ' → \'
3. Use `<br/>` for line breaks inside node labels — NEVER use `\n` (not valid Mermaid syntax)
4. Validate flowchart syntax: node connections must be valid
5. Test diagram parsing with simple validation


## FALLBACK: If Mermaid validation fails, use text-based workflow representation
```

### Implementation Pattern
```markdown
## Workflow Visualization

### Mermaid Diagram (if syntax valid)
```mermaid
[validated diagram content]
```
```markdown
### Text Alternative (always include)
Phase 1: INCEPTION
- Stage 1: Workspace Detection (COMPLETED)
- Stage 2: Requirements Analysis (COMPLETED)
[continue with text representation]
```

## General Content Validation

### Pre-Creation Validation Checklist
- [ ] Validate embedded code blocks (Mermaid, JSON, YAML)
- [ ] Check special character escaping
- [ ] Verify markdown syntax correctness
- [ ] Test content parsing compatibility
- [ ] Include fallback content for complex elements

### Error Prevention Rules
<!-- base:begin id=error-prevention mode=default -->
1. **Always validate before using tools/commands to write files**: Never write unvalidated content
2. **Escape special characters**: Particularly in diagrams and code blocks
3. **Provide alternatives**: Include text versions of visual content
4. **Test syntax**: Validate complex content structures
<!-- base:end id=error-prevention -->

## Validation Failure Handling

### When Validation Fails
1. **Log the error**: Record what failed validation
2. **Use fallback content**: Switch to text-based alternative
3. **Continue workflow**: Don't block on content validation failures
4. **Inform user**: Mention simplified content was used due to parsing constraints

## Closing Keywords in Text Posted to GitHub

**This check blocks.** *Validation Failure Handling* above does not apply to it: a hit
is reworded before the text is posted, never worked around.

GitHub closes an issue when a pull request whose description references it with a
closing keyword merges into the default branch, and when a commit whose message does
so lands there. The keywords are `close`, `closes`, `closed`, `fix`, `fixes`, `fixed`,
`resolve`, `resolves` and `resolved`, in any case, before `#N`, `owner/repo#N` or an
issue URL. **Negation does not stop it**: `doesn't close #37` closes #37. Nor does a
line break between the keyword and the reference.

<!-- soorma:begin id=closing-keywords-evidence kind=history -->
*Evidence*: soorma-prd#25, a specification gap still open, was closed by the merge of
soorma-prd#35. Two soorma-core PR descriptions, each saying it did not close an issue,
were reworded by hand before merging.
<!-- soorma:end id=closing-keywords-evidence -->

**Scope**: every PR description, PR or issue comment, and commit message the session
writes, **whether or not the `pr-checkpoint` extension is enabled**: the PR
descriptions that extension writes, Code Generation's commits
(`construction/code-generation.md` Step 12a), the commits that record {{build-method-name}}
artifacts (`audit.md`, `{{build-state-file}}`, gap entries), and anything else posted with
the host's CLI.

### Check the Text Before Posting

Write the text to a file, check it, and post that file (`gh pr create --body-file`,
`gh pr comment --body-file`, `git commit -F`), so what is posted is what was checked.
Check it twice: as it is, and with its line breaks joined, since a keyword at the end
of one line and a reference at the start of the next still close the issue:

```bash
P='(close[sd]?|fix(e[sd])?|resolve[sd]?)[^[:alnum:]#/]{0,3}(([[:alnum:]_.-]+/[[:alnum:]_.-]+)?#[0-9]+|https?://github\.com/[^[:space:]]+/issues/[0-9]+)'
grep -inE "$P" {file}
tr '\n' ' ' < {file} | grep -oiE "$P"
```

Both print nothing when the text is clean.

- Reword every hit, negated or not. Refer to an issue as **for #N**
- Close an issue by keyword only when the user asked for that close
- Before a PR is opened, check every commit message it carries the same two ways:
  `git log --format=%B {base}..{head} > {file}`. A commit that reaches the default
  branch closes issues as the PR would. A hit in a pushed commit is reported to the
  user, who decides whether to reword it (a history rewrite) or accept the close

### Show What a PR Will Close Before a Gate

Before presenting any PR gate or stop, and before any merge, run

```bash
gh pr view {N} --json closingIssuesReferences
```

and show the result. Anything other than an empty list blocks the gate, unless every
issue listed is one the user asked to close: reword, run it again, and show it again.
The result may not reflect commit messages, which is why they are checked separately.

Where the developer opens the PR (the `pr-checkpoint` extension's Inception and
Construction Design gates), its instruction file carries this check as a step before
merging, and the session runs it on confirmation when the host's CLI is available.
