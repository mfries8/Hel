# H-014: A Debris Reentry's Initiation Point (`hel.event` 1.2)

## Status

Done (2026-12-04)

## Decisions

The maintainer, 2026-12-04, for Loki-SpaceDebris: "Relabel 'terminus' as
initiation_point throughout the code, event.json and other files, and Hel
if needed". Of the options offered, the maintainer chose to add the block as
a MINOR version and keep the old key in the files. Making `luminous_end`
optional would be a MAJOR version that every app must adopt.

## Context

A space-debris event's known point is where the reentry was first located;
the debris travels hundreds of km down-range of it. The debris apps stored it
as `terminus` or `luminous_end`, the names for where a meteorite's luminous
flight *ends*. So the files said the opposite of what the point is.

## Scope

- `hel.event` **1.2** (MINOR: an optional block): `initiation_point`
  (`InitiationPoint`): `time_utc`, `lat`, `lon`, `altitude_m`,
  `initiation_speed_mps`, `azimuth_deg`, `declination_deg`, with the same
  ranges as `luminous_end`.
- `luminous_end` stays required in 1.x. A debris file carries both blocks,
  and readers that model debris take `initiation_point`.
- Golden file `current/event_debris.json` (Shenzhou-15, trimmed); the
  upgraded golden files and `event_full.json` move to 1.2.
- Schemas, TypeScript types, tests; package 2.1.0.

## Out Of Scope

- Making `luminous_end` optional for debris files (a MAJOR version).
- Debris-specific `meteorite_properties`.
- `hel.seismo`'s `source_event.luminous_end`: Loki-SpaceDebris's output keeps
  its name.

## Affected Files

- `src/hel/event.py`, `src/hel/schemas/event.schema.json`,
  `src/hel/types/hel.d.ts`
- `src/hel/golden/current/event_debris.json` (new),
  `src/hel/golden/current/event_full.json`, `src/hel/golden/upgraded/event_*.json`
- `tests/test_contracts.py`, `tests/test_cli.py`, `tests/test_scaffold.py`
- `pyproject.toml`, `src/hel/__init__.py`, `docs/CONVENTIONS.md`,
  `docs/KANBAN.md`, `CHANGELOG.md`

## Acceptance Criteria

- [x] `event_debris.json` validates with no warnings; its `initiation_point`
  loads with its speed and angle.
- [x] A 1.1 file without the block still validates; meteorite files have no
  `initiation_point`.
- [x] A zero speed or an azimuth over 360° in the block is refused.
- [x] `hel upgrade` writes 1.2.

## Verification Plan

- `python tools/run_ci.py`

## Verification Results

- `python tools/run_ci.py`: all checks passed (repository rules, ruff lint
  and format, strict mypy, generated artifacts current, widget kit type check
  and 15 tests, pytest 133 passed at 98.2 % coverage).
- `test_an_event_carries_its_classification` no longer pins the event
  version at 1.1; the new `test_a_debris_event_carries_its_initiation_point`
  pins 1.2.

## Deviations

- None

## Follow-Up Work Discovered

- A MAJOR version could make `luminous_end` optional when
  `initiation_point` is given, so debris files need not carry a
  luminous end at all.

## Checks Skipped

- None
