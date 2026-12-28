<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->
<!-- The build method's rules derive in part from awslabs/aidlc-workflows (MIT-0): see the plugin's README, Third-party material. -->

# Build and Test

**Purpose**: Build all units and execute comprehensive testing strategy

## Prerequisites
- Code Generation must be complete for all units
- All code artifacts must be generated
- Project is ready for build and testing

---

## Recording Runs (MANDATORY)

Build and Test reports on runs, so a run that failed is part of the result. Every
later step follows this section.

- **Every run is recorded, including failed ones**: each run of each suite, setup
  sequence and stack check, with its result and where its log is. A rerun is a new
  run. It never replaces the one before it, and each run's log goes where a later
  run cannot overwrite it.
- **A failure's cause is established, or the failure reproduced, before the stage
  completes.** A rerun that passes does not explain a run that failed. Record the
  cause beside the failed run. A suite with an unexplained failed run is not Pass.
- **A rerun is allowed after the cause is established, never instead of
  establishing it.** A failure caused by the infrastructure rather than the change,
  such as a runner, network or registry failure, may be rerun once that cause is
  recorded. Any other failure is fixed, never rerun until it passes.
- **Setup steps' exit codes are checked, and their output is never discarded.**
  Teardown, initialization, migrations, fixtures and service start-up are steps like
  any other: capture each step's output in the run's log, and stop on a non-zero
  exit. A step whose result is not known has not run.

Code Generation's per-group gate follows this section too (`code-generation.md`,
Step 12a).

---

## Step 1: Analyze Testing Requirements

Analyze the project to determine appropriate testing strategy:
- **Unit tests**: Already generated per unit during code generation
- **Integration tests**: Test interactions between units/services
- **Performance tests**: Load, stress, and scalability testing
- **End-to-end tests**: Complete user workflows
- **Contract tests**: API contract validation between services
- **Security tests**: Vulnerability scanning, penetration testing
- **L1 conformance tests**: Verify applicable L1 entities/relationships/constraints are implemented and test-proven

---

## Step 1a: Follow the README From a Fresh Clone (MANDATORY)

This stage writes its instructions into `{{build-docs-folder}}/`, but a new developer starts
from the repository's README. Every test can pass while the README's own steps fail.

1. Clone the branch under test fresh, not the working tree, and follow the README's
   getting-started steps exactly as written. Record it as a run (*Recording Runs*)
2. Where the README falls short of what this stage's own instructions needed, such as
   a missing prerequisite, a service the tests need, or a step out of order, update
   the README so the steps work
3. **The README holds the steps itself**: the prerequisites, and the commands that get,
   build, run and test the repository. It links no instructions of this stage, nor any
   other document of one initiative. Those describe the repository as that initiative left
   it, and the next initiative would have to replace the link. If the README has such a
   link, move what a newcomer needs into the README, and remove the link

---

## Step 2: Generate Build Instructions

Create `{INITIATIVE_ROOT}/construction/build-and-test/build-instructions.md`:

```markdown
# Build Instructions

## Prerequisites
- **Build Tool**: [Tool name and version]
- **Dependencies**: [List all required dependencies]
- **Environment Variables**: [List required env vars]
- **System Requirements**: [OS, memory, disk space]

## Build Steps

### 1. Install Dependencies
\`\`\`bash
[Command to install dependencies]
# Example: npm install, mvn dependency:resolve, pip install -r requirements.txt
\`\`\`

### 2. Configure Environment
\`\`\`bash
[Commands to set up environment]
# Example: export variables, configure credentials
\`\`\`

### 3. Build All Units
\`\`\`bash
[Command to build all units]
# Example: mvn clean install, npm run build, brazil-build
\`\`\`

### 4. Verify Build Success
- **Expected Output**: [Describe successful build output]
- **Build Artifacts**: [List generated artifacts and locations]
- **Common Warnings**: [Note any acceptable warnings]

## Troubleshooting

### Build Fails with Dependency Errors
- **Cause**: [Common causes]
- **Solution**: [Step-by-step fix]

### Build Fails with Compilation Errors
- **Cause**: [Common causes]
- **Solution**: [Step-by-step fix]
```

---

## Step 3: Generate Unit Test Execution Instructions

Create `{INITIATIVE_ROOT}/construction/build-and-test/unit-test-instructions.md`:

```markdown
# Unit Test Execution

## Run Unit Tests

### 1. Execute All Unit Tests
\`\`\`bash
[Command to run all unit tests]
# Example: mvn test, npm test, pytest tests/unit
\`\`\`

### 2. Review Test Results
- **Expected**: [X] tests pass, 0 failures
- **Test Coverage**: [Expected coverage percentage]
- **Test Report Location**: [Path to test reports]

### 3. Fix Failing Tests
If tests fail:
1. Review test output in [location]
2. Identify failing test cases
3. Fix code issues
4. Rerun the tests. Record the failed run and its cause, per *Recording Runs*. A
   passing rerun does not replace it
```

---

## Step 4: Generate Integration Test Instructions

Create `{INITIATIVE_ROOT}/construction/build-and-test/integration-test-instructions.md`:

```markdown
# Integration Test Instructions

## Purpose
Test interactions between units/services to ensure they work together correctly.

## Test Scenarios

### Scenario 1: [Unit A] → [Unit B] Integration
- **Description**: [What is being tested]
- **Setup**: [Required test environment setup]
- **Test Steps**: [Step-by-step test execution]
- **Expected Results**: [What should happen]
- **Cleanup**: [How to clean up after test]

### Scenario 2: [Unit B] → [Unit C] Integration
[Similar structure]

## Setup Integration Test Environment

### 1. Start Required Services
\`\`\`bash
[Commands to start services]
# Example: docker-compose up, start test database
\`\`\`

### 2. Configure Service Endpoints
\`\`\`bash
[Commands to configure endpoints]
# Example: export API_URL=http://localhost:8080
\`\`\`

## Run Integration Tests

### 1. Execute Integration Test Suite
\`\`\`bash
[Command to run integration tests]
# Example: mvn integration-test, npm run test:integration
\`\`\`

### 2. Verify Service Interactions
- **Test Scenarios**: [List key integration test scenarios]
- **Expected Results**: [Describe expected outcomes]
- **Logs Location**: [Where to check logs]

### 3. Cleanup
\`\`\`bash
[Commands to clean up test environment]
# Example: docker-compose down, stop test services
\`\`\`
```

---

## Step 5: Generate Performance Test Instructions (If Applicable)

Create `{INITIATIVE_ROOT}/construction/build-and-test/performance-test-instructions.md`:

```markdown
# Performance Test Instructions

## Purpose
Validate system performance under load to ensure it meets requirements.

## Performance Requirements
- **Response Time**: < [X]ms for [Y]% of requests
- **Throughput**: [X] requests/second
- **Concurrent Users**: Support [X] concurrent users
- **Error Rate**: < [X]%

## Setup Performance Test Environment

### 1. Prepare Test Environment
\`\`\`bash
[Commands to set up performance testing]
# Example: scale services, configure load balancers
\`\`\`

### 2. Configure Test Parameters
- **Test Duration**: [X] minutes
- **Ramp-up Time**: [X] seconds
- **Virtual Users**: [X] users

## Run Performance Tests

### 1. Execute Load Tests
\`\`\`bash
[Command to run load tests]
# Example: jmeter -n -t test.jmx, k6 run script.js
\`\`\`

### 2. Execute Stress Tests
\`\`\`bash
[Command to run stress tests]
# Example: gradually increase load until failure
\`\`\`

### 3. Analyze Performance Results
- **Response Time**: [Actual vs Expected]
- **Throughput**: [Actual vs Expected]
- **Error Rate**: [Actual vs Expected]
- **Bottlenecks**: [Identified bottlenecks]
- **Results Location**: [Path to performance reports]

## Performance Optimization

If performance doesn't meet requirements:
1. Identify bottlenecks from test results
2. Optimize code/queries/configurations
3. Rerun tests to validate improvements
```

---

## Step 6: Generate Additional Test Instructions (As Needed)

Based on project requirements, generate additional test instruction files:

### Contract Tests (For Microservices)
Create `{INITIATIVE_ROOT}/construction/build-and-test/contract-test-instructions.md`:
- API contract validation between services
- Consumer-driven contract testing
- Schema validation

### Security Tests
Create `{INITIATIVE_ROOT}/construction/build-and-test/security-test-instructions.md`:
- Vulnerability scanning
- Dependency security checks
- Authentication/authorization testing
- Input validation testing

### End-to-End Tests
Create `{INITIATIVE_ROOT}/construction/build-and-test/e2e-test-instructions.md`:
- Complete user workflow testing
- Cross-service scenarios
- UI testing (if applicable)

### L1 Domain Conformance Tests (MANDATORY when L1 coverage matrix exists)
Create `{INITIATIVE_ROOT}/construction/build-and-test/l1-conformance-test-instructions.md`:
- Enumerate all applicable rows from each unit `l1-coverage-matrix.md`
- Define exact verification query/assertion per row (entity presence, relationship label, constraint behavior)
- Mark each row pass/fail with evidence path
- **Blocking rule**: Build and Test cannot be marked complete while any applicable L1 row is failing or unverified

---

## Step 7: Generate Test Summary

Create `{INITIATIVE_ROOT}/construction/build-and-test/build-and-test-summary.md`:

```markdown
# Build and Test Summary

## Build Status
- **Build Tool**: [Tool name]
- **Build Status**: [Success/Failed]
- **Build Artifacts**: [List artifacts]
- **Build Time**: [Duration]

## Runs

| # | Suite or sequence | Result | Cause, if it failed | Log |
|---|---|---|---|---|

Every run, in order, including failed ones. A suite's status is Pass only when each
of its failed runs has an established cause.

## README
- **Followed from a fresh clone at**: [commit]
- **Result**: [Pass/Fail], run [#] in *Runs*
- **README updated**: [Yes: what changed / No]
- **Holds the steps itself**, and links no initiative's documents: [Yes/No]

## Test Execution Summary

### Unit Tests
- **Total Tests**: [X]
- **Passed**: [X]
- **Failed**: [X]
- **Coverage**: [X]%
- **Status**: [Pass/Fail]

### Integration Tests
- **Test Scenarios**: [X]
- **Passed**: [X]
- **Failed**: [X]
- **Status**: [Pass/Fail]

### Performance Tests
- **Response Time**: [Actual] (Target: [Expected])
- **Throughput**: [Actual] (Target: [Expected])
- **Error Rate**: [Actual] (Target: [Expected])
- **Status**: [Pass/Fail]

### L1 Domain Conformance
- **Total Applicable L1 Rows**: [X]
- **Passed**: [X]
- **Failed**: [X]
- **Unverified**: [X]
- **Status**: [Pass/Fail]

### Open Obligations (from `{{build-state-file}}`)
- **Deferred Questions targeting this initiative, still Open**: [X] — **must be 0**
- **Deferred Questions targeting other initiatives**: [X] — listed, not blocking
- **PRD Specification Gaps, Open** *(if a PRD is in play)*: [X] — **must be 0**, or each recorded as deliberately left unbuilt
- **PRD Specification Gaps, Awaiting PRD** *(if a PRD is in play)*: [X], each with its subject — counted separately: each waits on a PRD that does not exist yet. **Each must record what was deliberately left unbuilt or how it was worked around**
- **Contract-Backed Questions, Open — contract** *(if a consumed contract left a question open)*: [X], by owning repository — counted separately: each waits on another repository's contract revision. **Each must record what was deliberately left unbuilt or how it was worked around**
- **Carried security obligations** *(security baseline, `local-only`)*: [X], listed by rule and clause from `## Carried Security Obligations`. Not blocking; owed by the first hosted deployment
- **Status**: [Pass/Fail]

Tests passing does not make an initiative complete while it still owes an answer.

### Slice Brief: This Repository's *Proves* Items *(if the entry point is a slice brief)*

| *Done when* item | Proved by | Result | Evidence |
|---|---|---|---|
| [n — text from the brief] | [test or demonstration] | [Pass/Fail/Not run] | [test name, log, or recording] |

{{build-method-name}} never edits the brief. This table is what lets a human move it to `Done`,
once every repository's session has reported its items.

### Additional Tests
- **Contract Tests**: [Pass/Fail/N/A]
- **Security Tests**: [Pass/Fail/N/A]
- **E2E Tests**: [Pass/Fail/N/A]

## Overall Status
- **Build**: [Success/Failed]
- **All Tests**: [Pass/Fail]
- **Ready for Operations**: [Yes/No]

## Next Steps
[If all pass]: Ready to proceed to Operations phase for deployment planning
[If failures]: Address failing tests and rebuild
```

---

## Step 8: Update State Tracking

Update `{INITIATIVE_ROOT}/{{build-state-file}}`:
- Mark Build and Test stage as complete
- Update current status

---

## Step 9: Present Results to User

Present comprehensive message:

```
"🔨 Build and Test Complete!

**Build Status**: [Success/Failed]

**Test Results**:
✅ Unit Tests: [X] passed
✅ Integration Tests: [X] scenarios passed
✅ Performance Tests: [Status]
✅ Additional Tests: [Status]
✅ Proves items (slice brief): [X] of [Y] pass — [list any not passing]
✅ README followed from a fresh clone: [Pass/Fail]

**Runs**: [n], of which [n] failed, each with its cause

**Generated Files**:
1. ✅ build-instructions.md
2. ✅ unit-test-instructions.md
3. ✅ integration-test-instructions.md
4. ✅ performance-test-instructions.md (if applicable)
5. ✅ [additional test files as needed]
6. ✅ build-and-test-summary.md

Review the summary in {INITIATIVE_ROOT}/construction/build-and-test/build-and-test-summary.md

**Ready to proceed to Operations stage for deployment planning?""
```

---

## Step 10: Log Interaction

**MANDATORY**: Log the phase completion in `{INITIATIVE_ROOT}/audit.md`:

```markdown
## Build and Test Stage
**Timestamp**: [ISO timestamp]
**Build Status**: [Success/Failed]
**Test Status**: [Pass/Fail]
**Files Generated**:
- build-instructions.md
- unit-test-instructions.md
- integration-test-instructions.md
- performance-test-instructions.md
- build-and-test-summary.md

---
```
