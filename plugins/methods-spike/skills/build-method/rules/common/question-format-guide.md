<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->
<!-- The build method's rules derive in part from awslabs/aidlc-workflows (MIT-0): see the plugin's README, Third-party material. -->

# Question Format Guide

## MANDATORY: All Questions Must Use This Format

### Rule: Never Ask Questions in Chat
**CRITICAL**: You must NEVER ask questions directly in the chat. ALL questions must be placed in dedicated question files.

### Question File Format

#### File Naming Convention
- Use descriptive names: `{phase-name}-questions.md`
- Examples:
  - `classification-questions.md`
  - `requirements-questions.md`
  - `story-planning-questions.md`
  - `design-questions.md`

#### Question Structure
Every question must include meaningful options plus "Other" as the last option:

```markdown
## Question [Number]
**Status**: Awaiting Answer

[Clear, specific question text]

A) [First meaningful option]

B) [Second meaningful option]

[...additional options as needed...]

X) Other (please describe after [Answer]: tag below)

[Answer]: 
```

The `**Status**:` line is maintained by the AI, not the user. See
[Question Status Semantics](#question-status-semantics).

**CRITICAL**: 
- "Other" is MANDATORY as the LAST option for every question
- Only include meaningful options - don't make up options to fill slots
- Use as many or as few options as make sense (minimum 2 + Other)

### Complete Example

```markdown
# Requirements Clarification Questions

Please answer the following questions to help clarify the requirements.

## Question 1
What is the primary user authentication method?

A) Username and password

B) Social media login (Google, Facebook)

C) Single Sign-On (SSO)

D) Multi-factor authentication

E) Other (please describe after [Answer]: tag below)

[Answer]: 

## Question 2
Will this be a web or mobile application?

A) Web application

B) Mobile application

C) Both web and mobile

D) Other (please describe after [Answer]: tag below)

[Answer]: 

## Question 3
Is this a new project or existing codebase?

A) New project (greenfield)

B) Existing codebase (brownfield)

C) Other (please describe after [Answer]: tag below)

[Answer]: 
```

### User Response Format
Users will answer by filling in the letter choice after [Answer]: tag:

```markdown
## Question 1
What is the primary user authentication method?

A) Username and password

B) Social media login (Google, Facebook)

C) Single Sign-On (SSO)

D) Multi-factor authentication

[Answer]: C
```

### Reading User Responses
After user confirms completion:
1. Read the question file
2. Extract answers after [Answer]: tags
3. Set each question's `**Status**:` (see [Question Status Semantics](#question-status-semantics))
4. **MANDATORY — log every answer in `audit.md`** (see [Answers Must Reach audit.md](#answers-must-reach-auditmd))
5. **MANDATORY — register every `Deferred` question in `{{build-state-file}}`**
6. Validate no question is still `Awaiting Answer`
7. Proceed with analysis based on responses

### Multiple Choice Guidelines

#### Option Count
- Minimum: 2 meaningful options + "Other" (A, B, C)
- Typical: 3-4 meaningful options + "Other" (A, B, C, D, E)
- Maximum: 5 meaningful options + "Other" (A, B, C, D, E, F)
- **CRITICAL**: Don't make up options just to fill slots - only include meaningful choices

#### Option Quality
- Make options mutually exclusive
- Cover the most common scenarios
- Only include meaningful, realistic options
- **ALWAYS include "Other" as the LAST option** (MANDATORY)
- Be specific and clear
- **Don't make up options to fill A, B, C, D slots**

#### Good Example:
```markdown
## Question 5
What database technology will be used?

A) Relational (PostgreSQL, MySQL)

B) NoSQL Document (MongoDB, DynamoDB)

C) NoSQL Key-Value (Redis, Memcached)

D) Graph Database (Neo4j, Neptune)

E) Other (please describe after [Answer]: tag below)

[Answer]: 
```

#### Bad Example (Avoid):
```markdown
## Question 5
What database will you use?

A) Yes

B) No

C) Maybe

[Answer]: 
```

### Workflow Integration

#### Step 1: Create Question File
```markdown
Create {INITIATIVE_ROOT}/{phase-name}-questions.md with all questions
```

#### Step 2: Inform User
```
"I've created {phase-name}-questions.md with [X] questions. 
Please answer each question by filling in the letter choice after the [Answer]: tag. 
If none of the options match your needs, choose the last option (Other) and describe your preference. Let me know when you're done."
```

#### Step 3: Wait for Confirmation
Wait for user to say "done", "completed", "finished", or similar.

#### Step 4: Read and Analyze
```
Read {INITIATIVE_ROOT}/{phase-name}-questions.md
Extract all answers and set each question's Status
Log every answer verbatim in audit.md, keyed by file and question ID
Register every Deferred question in {{build-state-file}}
Validate no question is still Awaiting Answer
Proceed with analysis
```

### Question Status Semantics

<!-- soorma:begin id=question-status-shared kind=convention -->
Aligned with `soorma-prd`'s open-question rules, so a question means the same thing
on both sides of the PRD boundary.
<!-- soorma:end id=question-status-shared -->

| Status | Meaning | Blocks the stage gate? |
|---|---|---|
| `Awaiting Answer` | Not yet answered | **Yes** |
| `Answered` | Answer recorded and acted on | No |
| `Deferred` | Deliberately not answered now — **with a reason and a target** | No |

A deferral with no reason or no target is still `Awaiting Answer`. A deferral is a
decision about *when*, never a way to skip a question.

**Deferring**: a user defers a question by writing after `[Answer]:` —
`Defer to {target}: {reason}`. Valid targets in {{build-method-name}}:

- a later stage of this initiative — e.g. `Defer to Functional Design`
<!-- soorma:begin id=question-defer-examples kind=history -->
- a named unit — e.g. `Defer to unit identity-data-face`
- another initiative — e.g. `Defer to initiative platform/access-policy`
<!-- soorma:end id=question-defer-examples -->

**Not a valid target: the PRD.** A question the approved PRD should have answered
is a specification gap, not a deferral. Route it through
`inception/prd-gap-classification.md`, which raises it against the PRD's repository
with the tag. Nor is another repository's contract: a question a consumed contract
leaves open is contract-backed, and the same rule raises it against the contract's
owning repository, citing the contract tag. Deferral stays inside engineering.

**File header roll-up**: the top of every question file carries one of —
`Awaiting Answers` / `Partially Answered` / `All Answered` / `All Deferred`.
`All Answered` means every question is either answered or deferred with a reason.

### Answers Must Reach audit.md

Question files are **git-ignored session artifacts** (see
[artifact-durability.md](artifact-durability.md)). Users answer *inside* the file
and usually tell the chat only "done". So unless the answers are copied into
`audit.md`, they're lost once the session ends.

**MANDATORY**: when reading a question file, append one audit entry recording, for
every question:

```markdown
**Answers Recorded** ({phase-name}-questions.md):
- Q1 — {question title}: C
- Q2 — {question title}: X — "{the user's Other text, verbatim}"
- Q3 — {question title}: Deferred to Functional Design — "{reason, verbatim}"
```

- Record the letter **and** what it chose. A bare letter means nothing once the
  options are gone
- Record `Other` text and deferral reasons **verbatim**, never summarized
- If the user changes an answer later, log the new answer as a new entry; never
  edit the earlier one

### Deferred Questions Register

A `Deferred` question is an **open obligation**, and its question file is
git-ignored. Without a durable record, the obligation disappears with the file.

When a question becomes `Deferred`, append it to `{INITIATIVE_ROOT}/{{build-state-file}}`:

<!-- soorma:in-fence id=question-register-example kind=history text="| PF OQ-7 |" -->
```markdown
## Deferred Questions

| ID | Question | Deferred To | Reason | Source | Status |
|---|---|---|---|---|---|
| RA-Q4 | {title} | Functional Design | {reason} | requirement-verification-questions.md | Open |
| PF OQ-7 | {title} | {engineering, by the name that the contract gives} | {reason} | soorma-prd PF @ {tag} | Open |
```

<!-- soorma:begin id=question-id-example kind=history -->
- IDs are `{stage-abbrev}-Q{n}` for {{build-method-name}} questions; PRD questions keep their PRD
  ID, qualified by the PRD's key (`PF OQ-7`, `PF P3-OQ-1`), so they can be traced
  back to the right PRD when an initiative draws on several (see
  `inception/prd-intake.md`, Step 1.5)
<!-- soorma:end id=question-id-example -->
- When the target stage or unit starts, it loads the open rows addressed to it and
  answers them. Mark the row `Answered — {where}`, and log the answer in `audit.md`
- **Blocking**: a stage cannot complete while an `Open` row targets it. Build and
  Test cannot complete while any `Open` row targets this initiative. Rows targeting
  another initiative may stay open; list them in the Build and Test summary

### Error Handling

#### Missing Answers
If any [Answer]: tag is empty, the question is `Awaiting Answer`:
```
"I noticed Question [X] is not answered. Please provide an answer using one of the letter choices 
for all questions before proceeding."
```

#### Invalid Answers
An answer of the form `Defer to {target}: {reason}` is **valid** — it is a deferral,
not an invalid choice. A `Defer` with no reason or no target is incomplete, so ask
for the missing part.

If answer is not a valid letter choice or a complete deferral:
```
"Question [X] has an invalid answer '[answer]'. 
Please use only the letter choices provided in the question."
```

#### Ambiguous Answers
If user provides explanation instead of letter:
```
"For Question [X], please provide the letter choice that best matches your answer. 
If none match, choose 'Other' and add your description after the [Answer]: tag."
```

### Contradiction and Ambiguity Detection

**MANDATORY**: After reading user responses, you MUST check for contradictions and ambiguities.

#### Detecting Contradictions
Look for logically inconsistent answers:
- Scope mismatch: "Bug fix" but "Entire codebase affected"
- Risk mismatch: "Low risk" but "Breaking changes"
- Timeline mismatch: "Quick fix" but "Multiple subsystems"
- Impact mismatch: "Single component" but "Significant architecture changes"

#### Detecting Ambiguities
Look for unclear or borderline responses:
- Answers that could fit multiple classifications
- Responses that lack specificity
- Conflicting indicators across multiple questions

#### Creating Clarification Questions
If contradictions or ambiguities detected:

1. **Create clarification file**: `{phase-name}-clarification-questions.md`
2. **Explain the issue**: Clearly state what contradiction/ambiguity was detected
3. **Ask targeted questions**: Use multiple choice format to resolve the issue
4. **Reference original questions**: Show which questions had conflicting answers

**Example**:
```markdown
# [Phase Name] Clarification Questions

I detected contradictions in your responses that need clarification:

## Contradiction 1: [Brief Description]
You indicated "[Answer A]" (Q[X]:[Letter]) but also "[Answer B]" (Q[Y]:[Letter]).
These responses are contradictory because [explanation].

### Clarification Question 1
[Specific question to resolve contradiction]

A) [Option that resolves toward first answer]

B) [Option that resolves toward second answer]

C) [Option that provides middle ground]

D) [Option that reframes the question]

[Answer]: 

## Ambiguity 1: [Brief Description]
Your response to Q[X] ("[Answer]") is ambiguous because [explanation].

### Clarification Question 2
[Specific question to clarify ambiguity]

A) [Clear option 1]

B) [Clear option 2]

C) [Clear option 3]

D) [Clear option 4]

[Answer]: 
```

#### Workflow for Clarifications

1. **Detect**: Analyze all responses for contradictions/ambiguities
2. **Create**: Generate clarification question file if issues found
3. **Inform**: Tell user about the issues and clarification file
4. **Wait**: Do not proceed until user provides clarifications
5. **Re-validate**: After clarifications, check again for consistency
6. **Proceed**: Only move forward when all contradictions are resolved

#### Example User Message
```
"I detected 2 contradictions in your responses:

1. Bug fix scope vs. codebase impact (Q1 vs Q2)
2. Low risk vs. breaking changes (Q7 vs Q4)

I've created classification-clarification-questions.md with 2 questions to resolve these.
Please answer these clarifying questions before I can proceed with classification."
```

### Best Practices

1. **Be Specific**: Questions should be clear and unambiguous
2. **Be Comprehensive**: Cover all necessary information
3. **Be Concise**: Keep questions focused on one topic
4. **Be Practical**: Options should be realistic and actionable
5. **Be Consistent**: Use same format throughout all question files

### Phase-Specific Examples

#### Example with 2 meaningful options:
```markdown
## Question 1
Is this a new project or existing codebase?

A) New project (greenfield)

B) Existing codebase (brownfield)

C) Other (please describe after [Answer]: tag below)

[Answer]: 
```

#### Example with 3 meaningful options:
```markdown
## Question 2
What is the deployment target?

A) Cloud (AWS, Azure, GCP)

B) On-premises servers

C) Hybrid (both cloud and on-premises)

D) Other (please describe after [Answer]: tag below)

[Answer]: 
```

#### Example with 4 meaningful options:
```markdown
## Question 3
What architectural pattern should be used?

A) Monolithic architecture

B) Microservices architecture

C) Serverless architecture

D) Event-driven architecture

E) Other (please describe after [Answer]: tag below)

[Answer]: 
```

## Summary

**Remember**: 
- ✅ Always create question files
- ✅ Always use multiple choice format
- ✅ **Always include "Other" as the LAST option (MANDATORY)**
- ✅ Only include meaningful options - don't make up options to fill slots
- ✅ Always use [Answer]: tags
- ✅ Always wait for user completion
- ✅ Always validate responses for contradictions
- ✅ Always create clarification files if needed
- ✅ Always resolve contradictions before proceeding
- ❌ Never ask questions in chat
- ❌ Never make up options just to have A, B, C, D
- ❌ Never proceed without answers
- ❌ Never proceed with unresolved contradictions
- ❌ Never make assumptions about ambiguous responses
