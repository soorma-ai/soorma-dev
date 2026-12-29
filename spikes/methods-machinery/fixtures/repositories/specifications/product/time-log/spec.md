<!-- SPDX-License-Identifier: FSL-1.1-ALv2 -->

# Time log

**Version**: 1.0<br/>
**Status**: Approved — 2026-01-05, via PR #1<br/>
**Kind**: tool<br/>

## 1. Purpose

A person writes down in a text file what they spent their time on: the *log*. A tool reads the log and adds it up. This
document says what a log is, which of its lines count, and which totals follow from it. What the person sees is in the
time report's document.

## 2. Terms

- **Entry**: one line of the log, for one stretch of time on one project.
- **Project**: whatever the person calls the thing that they worked on. There is no list of projects.
- **Period**: a first day, a last day and all days between them. Both ends belong to it.

## 3. Functional requirements

- **FR-001** — An entry has a day, a start, an end and a project, in this form:
  `2026-03-02 09:00-10:30 garden`. The day is `YYYY-MM-DD`. The times are `HH:MM`, from `00:00` to `23:59`, with a
  hyphen between them. There is one space after the day and one after the end. The project is the rest of the line. It
  can hold spaces, but doesn't begin or end with one.
- **FR-002** — A line that is empty, or holds only spaces, or starts with `#`, is a note. It is ignored.
- **FR-003** — An entry is valid if it has that form, its day and its times exist, and its end is later than its start.
  An entry never goes past the end of its day.
- **FR-004** — Any other line, if it isn't a note, isn't valid. It adds to no total, and doesn't keep the other lines
  from counting. Its line number is reported.
- **FR-005** — The total of a project is the time spent on it in the period, to the minute, by its valid entries. Two
  names are the same project only if they are the same letter for letter.
- **FR-006** — The total of a period is the time spent in it, to the minute, by all valid entries.
- **FR-007** — The total of a day is the time spent on that day, to the minute, by all its valid entries.

## 4. Non-functional requirements

- **NFR-001** — A log can grow for years. How long a log the tool can read, at the most, is fixed in technical
  design. It is at least 750 entries.

## 5. Out of scope

- Changing a log. A tool only reads it.
- Timers, or any other way to record time than by writing a line.
- Logs of more than one person.

## 6. Open questions

They are in `open-questions.md`, beside this document.
