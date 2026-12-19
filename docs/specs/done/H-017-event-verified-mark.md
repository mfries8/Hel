# H-017: A Verified Mark on an Event File (`hel.event` 1.3)

## Status

Done (2026-12-19), released in v2.3.0

## Decisions

The maintainer, 2026-11-04, after the falls' termini were found overwritten
by fitted values: "we will need to install safeguards to ensure that a
master known-correct event.json file is only overwritten with express
permission of the user." On 2026-12-19: "Start with the full F-047 with its
Hel SPEC". Fenrir F-047 holds the app side.

## Context

- Fenrir writes a run's fitted terminus into `event.json` (its batch's
  `event` step and the browser's "Save Calculated Data to Files"). Loki can
  write its radiant into it. Nothing in the file says that its values were
  checked against the literature, so no writer can tell a checked value
  from a guess.
- 37 of the maintainer's 38 fall folders still use the legacy layout
  (`terminus` block, no header). Hel keeps unknown fields, and `hel
  upgrade` carries them over, so a mark written into a legacy file loads
  once the contract defines it.

## Scope

- `hel.event` **1.3** (MINOR: an optional block): `verified` (`Verified`):
  - `by` (who checked), `verified_utc` (when), `source` (against what),
    all required;
  - `fields`: the top-level blocks the mark covers, by their contract
    names (`VERIFIABLE_FIELDS`: `luminous_end`, `initiation_point`,
    `luminous_start`, `luminous_trajectory`, `entry_speed_mps`,
    `meteorite_properties`, `mass_lost_pct`, the two radar durations,
    `tnt_equivalent_kt`, `finds`); at least one. A legacy `terminus` block
    is `luminous_end`;
  - `note`, optional.
- The rule, in the docstrings and schema: a writer must not overwrite a
  covered block without the user's express permission, and removes the
  mark when it does; the previous file keeps it.
- `current/event_full.json` carries an example mark; the event golden files
  move to 1.3. Schemas, TypeScript types, tests; package 2.3.0.

## Out Of Scope

- Enforcing the rule: Hel defines the mark; each writer (Fenrir F-047, a
  Loki follow-up) enforces it.
- A mark per value (the mark covers whole blocks).

## Affected Files

- `src/hel/event.py`, `src/hel/schemas/event.schema.json`,
  `src/hel/types/hel.d.ts`, `src/hel/__init__.py`
- `src/hel/golden/current/event_full.json`, `event_debris.json`,
  `src/hel/golden/upgraded/event_*.json`
- `tests/test_contracts.py`, `tests/test_cli.py`, `tests/test_scaffold.py`
- `pyproject.toml`, `docs/CONVENTIONS.md`, `docs/KANBAN.md`, `CHANGELOG.md`

## Acceptance Criteria

- [x] `event_full.json` validates with its mark and no warnings; a file
      without one still validates.
- [x] An empty or unknown `fields`, a blank `by` or `source`, or a time
      without a zone is refused.
- [x] A legacy file's mark survives `hel upgrade` and validates.
- [x] `hel upgrade` writes 1.3.

## Verification Plan

- `python tools/run_ci.py`

## Verification Results

- See the handoff.

## Deviations

- None

## Follow-Up Work Discovered

- Loki: respect the mark in "apply radiant to event" (a Loki SPEC).

## Checks Skipped

- None
