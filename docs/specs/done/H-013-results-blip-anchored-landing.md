# H-013: The Blip-Anchored Landing Site (`hel.results` 2.0)

## Status

Done (2026-12-01)

## Decisions

The maintainer, 2026-12-01, in Fenrir: "Remove the 'Landing Lat' and
'Landing Lon' columns. Those are values for internal calculations and are
just confusing to the user." Then, asked which site `landing_lat`/`_lon`
should mean in Centerline Alignment runs: "Radar-corrected everywhere"; and
on the second site: "The landing lat/long for the blips should be named
blip_anchored_landing_lat and _long. Keep landing lat/lon as the main
site." And: "update the names in the most recent runs for the 38 recovered
falls."

`_lon`, not `_long`: every longitude in the contracts ends `_lon`.

## Context

In `hel.results` 1.x each blip carried two landing sites:
`landing_lat`/`_lon`, the "canonical" one, and
`radar_corrected_landing_lat`/`_lon`, flown on from the blip's observed
position. Fenrir wrote the radar-corrected site into both in every mode but
Centerline Alignment, where `landing_*` was the site flown from the fitted
terminus (and absent for an unsolved blip).

## Scope

- `hel.results` **2.0** (MAJOR: a rename and a changed meaning):
  - `landing_lat`/`_lon` is the blip-anchored site in every mode, and is
    required;
  - `radar_corrected_landing_lat`/`_lon` is renamed
    `blip_anchored_landing_lat`/`_lon`.
- `hel upgrade` converts 1.x results (layout `1.x`): the rename, the
  landing set to the blip-anchored site, and a change line saying on how
  many blips a terminus-flown site was replaced. Other versions pass
  through for validation to judge.
- Golden files: the current results files at 2.0; a 1.x sample with the
  three cases (identical sites, a terminus-flown site, no site) and its
  expected upgrade.
- Schemas, TypeScript types, tests; package 2.0.0.

## Out Of Scope

- Fenrir's writer, browser and data set (Fenrir F-076), Kvasir (K-014).
- Keeping the terminus-flown site anywhere in the contract (the
  maintainer's choice above).

## Affected Files

- `src/hel/results.py`, `src/hel/upgrade.py`
- `src/hel/schemas/results.schema.json`, `src/hel/types/hel.d.ts`
- `src/hel/golden/current/results_full.json`,
  `src/hel/golden/current/results_minimal.json`,
  `src/hel/golden/legacy/results_1_x.json`,
  `src/hel/golden/upgraded/results_1_x.json`
- `src/hel/__init__.py`, `pyproject.toml`
- `tests/test_contracts.py`, `tests/test_upgrade.py`, `tests/test_scaffold.py`
- `docs/CONVENTIONS.md`, `CHANGELOG.md`, `docs/KANBAN.md`, this SPEC

## Acceptance Criteria

- [x] A 2.0 file validates; a 1.x file is refused by `validate` and loads
      through the upgrader, renamed (tested).
- [x] The upgrade sets each blip's landing to the blip-anchored site and
      reports the replaced terminus-flown sites (tested on the golden
      sample).
- [x] `PYTHONPATH=src python tools/run_ci.py` passes.

## Verification Plan

- `PYTHONPATH=src python tools/run_ci.py`

## Verification Results

- `PYTHONPATH=src python tools/run_ci.py`: All checks passed (131 passed,
  coverage 98.19 %).

## Deviations

- Tests that checked a 1.5, 1.6 or 1.7 file without a later optional
  field now load it through `hel.upgrade_and_validate`, as every app does:
  under 2.0, `validate` alone refuses any 1.x file. What they check is
  unchanged.
- `test_results_reject_bad_values` used "2.0" as its example of a refused
  version; it now uses "1.8" and "3.0".
- Version pins updated: `test_results_version_is_registered` (2.0),
  `test_package_exposes_version` (2.0.0).
