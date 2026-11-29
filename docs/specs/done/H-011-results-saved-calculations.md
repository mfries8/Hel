# H-011: The Calculations Fenrir Made but Did Not Save (`hel.results` 1.7)

## Status

Done (2026-11-29)

## Decisions

The maintainer, 2026-11-29: "Is the toughness parameter not stored in Fenrir
output? If not, we need to add it to the standard Fenrir output files.
Identify any other calculations that are not included in Fenrir's output
files and add them in." The values feed Kvasir, the suite's all-falls
catalog (Kvasir `docs/planning/FIELD-INVENTORY.md`).

## Context

Fenrir calculated the Toughness Index (for its chart and reference files),
the expected meteorites per mass decade (for its screen and data-set CSV),
the fit's final cost, and which edge hits were hard limits (for its
warnings), but its results file kept none of them. The cosmic velocity and
density mode it used were only in its internal settings file.

## Scope

- `hel.results` **1.7** (MINOR: optional fields only):
  - `inputs.cosmic_velocity_kms`, `inputs.density_mode`;
  - `terminus.at_search_limit`;
  - `search.final_cost`;
  - `forensics.toughness` (`Toughness`: value, error, cosmic velocity,
    declination);
  - `forensics.decadal_series` (`DecadalSeries` per total, each with its
    `DecadeCount` decades; masses in kg as the contract's convention).
- Schema, TypeScript types, the full golden file, tests; package 1.11.0.

## Out Of Scope

- Fenrir's writing of the fields (Fenrir F-065).

## Affected Files

- `src/hel/results.py`, `src/hel/schemas/results.schema.json`,
  `src/hel/types/hel.d.ts`, `src/hel/golden/current/results_full.json`,
  `src/hel/__init__.py`, `pyproject.toml`, `tests/test_contracts.py`,
  `tests/test_scaffold.py`, `docs/CONVENTIONS.md`, `CHANGELOG.md`,
  `docs/KANBAN.md`, this SPEC

## Acceptance Criteria

- [x] The fields validate; a 1.6 file without them still validates, with
      the fields absent (tested); bad values are rejected (tested).
- [x] `python tools/run_ci.py` passes.

## Verification Plan

- `PYTHONPATH=src python tools/run_ci.py`

## Verification Results

- `PYTHONPATH=src python tools/run_ci.py`: All checks passed (118 passed,
  coverage 98.31 %).

## Deviations

- `test_results_version_is_registered` and `test_package_exposes_version`
  pin the versions; updated to 1.7 and 1.11.0.
- The decadal series' masses are in kilograms (`lower_kg`, `upper_kg`,
  `expected_mass_kg`), following the contract's convention, where Fenrir's
  screen shows grams.
