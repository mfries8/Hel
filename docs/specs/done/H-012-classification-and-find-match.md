# H-012: The Meteorite's Classification and How Well a Fit Lands the Finds (`hel.event` 1.1, `hel.results` 1.8)

## Status

Done (2026-11-29)

## Decisions

The maintainer, 2026-11-29, on the Kvasir plan (Kvasir
`docs/planning/KVASIR-PLAN.md`):
- decision 5: "Yes, include meteorite type";
- decision 6: "Yes - the run must match the find locations when they are
  available."

## Context

Kvasir, the suite's all-falls catalog, groups falls by meteorite type and
asks how well each run's fit agrees with the recovered meteorites. The event
contract had no field for the type. Fenrir's results recorded nothing about
the finds, though Full Parameter Refinement can put them in its cost.

## Scope

- `hel.event` **1.1** (MINOR: an optional field):
  `meteorite_properties.classification`, the published classification as
  text (for example `H5`, `CM2`, `LL3-6`).
- `hel.results` **1.8** (MINOR: an optional block): `find_match`
  (`FindMatch`):
  - where the finds came from, and whether they were in the cost, with
    their weight;
  - each find (`FindLanding`): its position and mass, where the fitted
    terminus lands that mass, the miss, and the miss split along and across
    the direction of travel;
  - the median, RMS and largest miss.
- `hel upgrade` writes event 1.1, so the upgraded golden files move to 1.1.
- Schemas, TypeScript types, golden files, tests; package 1.12.0.

## Out Of Scope

- Fenrir's writing of `find_match` (Fenrir F-068).
- Whether a find lies inside the uncertainty stage's areas. Kvasir derives
  that from the saved landing points and `uncertainty.strewn_regions`.

## Affected Files

- `src/hel/event.py`, `src/hel/results.py`
- `src/hel/schemas/event.schema.json`, `src/hel/schemas/results.schema.json`,
  `src/hel/types/hel.d.ts`
- `src/hel/golden/current/event_full.json`,
  `src/hel/golden/current/results_full.json`,
  `src/hel/golden/upgraded/event_*.json`
- `src/hel/__init__.py`, `pyproject.toml`
- `tests/test_contracts.py`, `tests/test_scaffold.py`, `tests/test_cli.py`
- `docs/CONVENTIONS.md`, `CHANGELOG.md`, `docs/KANBAN.md`, this SPEC

## Acceptance Criteria

- [x] An event with a classification validates; a 1.0 event without one
      still does; a blank classification is rejected (tested).
- [x] `find_match` validates; a 1.7 file without it still does; bad values
      are rejected (tested).
- [x] `PYTHONPATH=src python tools/run_ci.py` passes.

## Verification Plan

- `PYTHONPATH=src python tools/run_ci.py`

## Verification Results

- `PYTHONPATH=src python tools/run_ci.py`: All checks passed (123 passed,
  coverage 98.33 %).

## Deviations

- Three tests pin versions and were updated:
  - `test_results_version_is_registered` (1.8);
  - `test_package_exposes_version` (1.12.0);
  - `test_load_upgrades_and_validates_a_legacy_file`, which checks the
    version `hel upgrade` writes (event 1.1).
