<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# First report

**Kind**: Slice brief<br/>
**Status**: Ready — 2026-01-19<br/>
**Milestone**: First report<br/>

## Developer-visible outcome

A person runs one command on their time log and sees how much time each project took in a period.

**Done when**

1. On an example log, the command prints the report for a period, with a row for each project and the total.
2. On a log with lines that aren't valid, the report names them, and the other lines still count.

## Draws on

| Key | PRD | Tag | Kind |
|---|---|---|---|
| LOG | time-log | `approved/time-log/1.0` | tool |
| RPT | time-report | `approved/time-report/1.0` | tool |

## Scope

### In — LOG v1.0

- LOG FR-001: the form of an entry
- LOG FR-002: notes
- LOG FR-003: which entries are valid
- LOG FR-004: lines that aren't
- LOG FR-005: the total of a project
- LOG FR-006: the total of a period
- LOG NFR-001: the longest log

### In — RPT v1.0

- RPT FR-001: the period
- RPT FR-002: the rows
- RPT FR-003: their order
- RPT FR-004: how a duration is shown
- RPT FR-005: the lines that aren't valid

### Out — LOG v1.0

- LOG FR-007: the total of a day

### Out — RPT v1.0

- RPT FR-006: rows by day

### Decide at intake

- `service`: whether this slice is delivered in one change or in two.

## Rules for this slice

- Tests and documents use invented logs, never a person's own.

## Questions to watch at classification

1. How is a duration rounded, and is that done before or after adding up?
2. How does the command take its arguments?
3. What do two entries count for if their times overlap?

## Repositories and sessions

| | `service` |
|---|---|
| **Builds** | One small command, which reads a time log and prints the report for a period |
| **Requirements** | LOG FR-001, LOG FR-002, LOG FR-003, LOG FR-004, LOG FR-005, LOG FR-006, LOG NFR-001, RPT FR-001, RPT FR-002, RPT FR-003, RPT FR-004, RPT FR-005 |
| **Owns** | — |
| **Consumes** | — |
| **Proves** (*done when*) | 1, 2 |
| **Initiative docs** | `build-notes/time-tracking/first-report/` |

### Order and the shared contract

There is one session, in `service`. It waits for no other, and shares no contract.
