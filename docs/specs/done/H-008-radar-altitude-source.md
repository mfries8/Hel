# H-008: How a Sweep's Altitudes Were Obtained (`hel.radar` 1.3)

## Status

Done (2026-11-04)

## Decisions

Gjallerhorn G-019 (the maintainer, 2026-11-04): "If there is no other way
to extract the correct altitude, we can have Gjallerhorn ask the user for
manual altitude inputs." Gjallerhorn G5: an exported format changes in Hel
first. D10/D26 (one suite data contract).

## Context

Gjallerhorn computes each pixel's altitude from its ray's elevation angle.
G-017 now refuses an export whose altitudes no beam reaches. G-019
recovers such a sweep, from the sweep's nominal elevation or from a height
the analyst enters, and the radar file must say so: a reader (Fenrir) and a
later reviewer need to know an altitude was not measured the usual way.
`hel.radar` 1.2 has no field for it.

## Scope

- `hel.radar` **1.3** (MINOR: an optional field): `AltitudeSource` on
  `Sweep`, with:
  - `method`: `nominal_elevation` (recomputed from the sweep's fixed angle
    because its rays' own elevations were bad) or `manual` (entered by the
    analyst);
  - `pixels`: how many of the sweep's pixels it applies to;
  - `altitude_m`: the entered height, m above mean sea level (manual only,
    required there);
  - `note`, `by` (the app), `at` (UTC).
  Absent means every altitude came from its ray's own elevation, as before.
- Upgraded legacy files are stamped 1.3 (the expected upgrade outputs
  follow); the full golden file shows a manual sweep; schema, types,
  tests; package 1.8.0.

## Out Of Scope

- Gjallerhorn writing the field (G-019); Fenrir reading it.

## Affected Files

- `src/hel/radar.py`, `src/hel/schemas/radar.schema.json`,
  `src/hel/types/hel.d.ts`, `src/hel/golden/current/radar_full.json`,
  `src/hel/golden/upgraded/radar_*.json`, `src/hel/__init__.py`,
  `pyproject.toml`, `docs/CONVENTIONS.md`
- `tests/test_contracts.py`, `tests/test_cli.py`
- `CHANGELOG.md`, `docs/KANBAN.md`, this SPEC

## Acceptance Criteria

- [x] An altitude source validates on a sweep; a manual one without a
      height, or an unknown method, is refused; a 1.2 file still validates.
- [x] `python tools/run_ci.py` passes.

## Verification Plan

- `python tools/run_ci.py`

## Verification Results

- `python tools/run_ci.py` (with `PYTHONPATH=src`): All checks passed (111
  tests, coverage 98 %; schemas and types current; widget kit 15 tests).

## Deviations

- Updated the expected upgrade outputs, the CLI test's version line
  (1.2 → 1.3) and the package-version test, as the version change intends.
- CI must run against this checkout's `src/` (`PYTHONPATH=src`): an
  environment with an app installed (e.g. Fenrir's) imports that app's
  pinned Hel copy instead.

## Follow-Up Work Discovered

- Gjallerhorn G-019 writes the field after syncing v1.8.0.

## Checks Skipped

- None
