# H-009: The Decadal Series' Areas and the Easy KMZ in the Results Contract (`hel.results` 1.5)

## Status

Done (2026-11-16)

## Decisions

Fenrir D5 (probability areas), D19 (Level 1). The maintainer, 2026-11-16
(Fenrir F-050, F-051):
- the decadal series' areas go on Fenrir's main map, behind a toggle;
- the series runs up to a largest mass the analyst chooses (10 kg by
  default);
- every run also writes a simplified "easy" KMZ.

## Context

Fenrir's Level 1 already computes the decadal series' areas over the whole
strewn field (Fenrir F-037), but only draws them in the Full KMZ: the
results file had no place for them, so the main map couldn't show them.

## Scope

- `hel.results` **1.5** (MINOR: optional fields):
  - `uncertainty.strewn_regions`: each region's mass (absent for all masses
    pooled), probability, area and outlines;
  - `uncertainty.largest_mass_kg`, the series' largest mass;
  - `files.easy_kmz`, the simplified KMZ.
- Schema, TypeScript types, the full golden file, a test; package 1.9.0.

## Out Of Scope

- Fenrir's writing of the fields (Fenrir F-050, F-051).

## Affected Files

- `src/hel/results.py`, `src/hel/schemas/results.schema.json`,
  `src/hel/types/hel.d.ts`, `src/hel/golden/current/results_full.json`,
  `src/hel/__init__.py`, `pyproject.toml`, `tests/test_contracts.py`,
  `tests/test_scaffold.py`, `docs/CONVENTIONS.md`, `CHANGELOG.md`,
  `docs/KANBAN.md`, this SPEC

## Acceptance Criteria

- [x] The fields validate; an older file (the minimal golden file, 1.0) still
      validates.
- [x] `python tools/run_ci.py` passes.

## Verification Plan

- `python tools/run_ci.py`

## Verification Results

- `python tools/run_ci.py`: All checks passed (112 passed, coverage 98.28 %).

## Deviations

- `docs/CONVENTIONS.md`'s table still gave `hel.results` 1.0; it now gives 1.5.
- `test_results_version_is_registered` pins the contract version; updated
  to 1.5.

## Follow-Up Work Discovered

- None

## Checks Skipped

- None
