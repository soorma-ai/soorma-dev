<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# Time report

**Version**: 1.1<br/>
**Status**: Approved — 2026-01-12, via PR #2<br/>
**Kind**: tool<br/>
**Upstream PRDs**: time-log at approved/time-log/1.0 (LOG)<br/>

## 1. Purpose

A person wants to see where their time went. The report shows the totals of the time log, LOG, for one period. This
document says what the person sees, line by line. What a log is, and what its totals are, is in LOG.

## 2. Terms

- **Report**: lines of plain text, in the order of the requirements below.
- **Row**: a line of the report with a name and a duration.

## 3. Functional requirements

- **FR-001** — The person names a log, and the first and the last day of a period. Entries of both days count. If the
  last day is before the first, this one line is the whole report, whatever else is said below:
  `The period ends before it starts.`
- **FR-002** — There is one row for each project with a valid entry in the period: its name, a colon, a space and its
  total, such as `garden: 1:30`. After them comes one row for the period's total, such as `Total: 1:30`. If the period
  has no valid entry, that row is `Total: 0:00`, and there is no other.
- **FR-003** — The project with the longest total comes first. Totals are compared to the minute, and not as they are
  shown. Projects with equal totals go by name, from A to Z.
- **FR-004** — A duration is shown in hours and minutes, such as `1:30` or `0:10`, with two digits for the minutes. It
  is rounded only when it is shown, and never before it is added up: to the nearest ten minutes, and five minutes go
  up. This holds for the row of the period's total too, so it can differ from the sum of the rows above it.
- **FR-005** — After the total comes one line for each line of the whole log that isn't valid, in the log's order:
  `Line 4 isn't valid.` It comes for every period that doesn't end before it starts, also if the line names a day
  outside the period. The log's first line is line 1, and notes count as lines.
- **FR-006** — On request, the report has rows by day in place of the rows by project.

## 4. Left to technical design

- What the tool says if it can't read the log, or if something else is given where a day belongs.

## 5. Out of scope

- Other formats than plain text, and charts.
- Sending the report to somebody, or keeping it.
