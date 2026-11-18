# H-010: Search Ranges As Searched in the Results Contract (`hel.results` 1.6)

## Status

Done (2026-11-18)

## Decisions

The maintainer, 2026-11-18 (Fenrir F-064): Fenrir's results record each
search range as it was searched, and the contract marks such ranges so a
reader can tell them from those of earlier files ("Change Hel").

## Context

Fenrir's geometry search clips altitude, declination and speed at hard
limits, and until Fenrir F-064 clipped the azimuth at 0° and 360°. Its
results stored the entered centre and half-width, not the range searched.
From F-064 the azimuth wraps through north and the stored ranges are the
ones searched. A reader needs to know which kind a file holds: an older
file's 355° ± 10° was searched over 345–360°, a newer one's over 345–5°.

## Scope

- `hel.results` **1.6** (MINOR: an optional field):
  `inputs.search_ranges.*.as_searched`, true when `centre` and
  `half_width` are the range searched. Absent in older files.
- Schema, TypeScript types, the full golden file, a test; package 1.10.0.

## Out Of Scope

- Fenrir's writing and reading of the field (Fenrir F-064).

## Affected Files

- `src/hel/results.py`, `src/hel/schemas/results.schema.json`,
  `src/hel/types/hel.d.ts`, `src/hel/golden/current/results_full.json`,
  `src/hel/__init__.py`, `pyproject.toml`, `tests/test_contracts.py`,
  `tests/test_scaffold.py`, `docs/CONVENTIONS.md`, `CHANGELOG.md`,
  `docs/KANBAN.md`, this SPEC

## Acceptance Criteria

- [x] The field validates; a 1.5 file without it still validates, with the
      field absent (tested).
- [x] `python tools/run_ci.py` passes.

## Verification Plan

- `python tools/run_ci.py`

## Verification Results

- `python tools/run_ci.py` (with `PYTHONPATH=src`): All checks passed
  (113 passed, coverage 98.28 %).

## Deviations

- `test_results_version_is_registered` and `test_package_exposes_version`
  pin the versions; updated to 1.6 and 1.10.0.

## Follow-Up Work Discovered

- In an environment where an app's pinned copy of `hel` is installed (for
  example Fenrir's), `tools/run_ci.py` and `tools/generate_artifacts.py`
  import that copy instead of this repository's unless `PYTHONPATH=src` is
  set: the first run here tested Fenrir's copy and regenerated nothing.

## Checks Skipped

- None
