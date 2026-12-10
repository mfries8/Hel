# H-015: The Multi-Parameter Radar Score (`hel.radar` 1.4, `hel.mpr`)

## Status

Done (2026-12-09)

## Decisions

The maintainer, 2026-12-09:

- Name: the Multi-Parameter Radar score (MPR). It appears in Gjallerhorn for
  each blip, in red and bold when "significantly outside of the range of
  values for a meteorite fall", and is saved for every blip.
- Moments: "Five for NEXRAD omitting velocity since velocity is not an
  identifier for meteorites, and two (reflectivity and spectrum width) for
  TDWR data. Also preserve the fact that NEXRAD and TDWR means, standard
  deviations, and thus their scores use different ranges. Use only the
  recovered meteorite falls to build the MPR score but omit Portales Valley."
- Combination: the root mean square of the moments' z values; outside when
  above the 95th percentile of the recovered falls' own blips, per radar type.
- Saved: an optional block on each sweep of the radar export (a MINOR
  version), written by Gjallerhorn; Kvasir computes it for every blip.
- Reference: frozen in Hel, versioned; Kvasir regenerates it.

## Context

The recovered falls' radar values cluster: a blip whose values sit far from
theirs is less likely to be a meteorite fall. One number per blip lets the
analyst see that while collecting sweeps, and lets the catalog compare
every fall's blips.

## Scope

- `hel.mpr` (new): the moments per radar type, the frozen reference (mean,
  standard deviation below and above the mean, blip and fall counts) and
  thresholds, and the score: a blip's value per moment is its pixels'
  median (differential phase: circular mean); z is the distance from the
  mean over the spread on that side (phase wrapped to ±180°); the MPR is
  the RMS of the z values present; outside when MPR > threshold.
- `hel.radar` **1.4** (MINOR: an optional block): `Sweep.mpr`
  (`MprScore`: `score`, `radar_type` NEXRAD or TDWR, `reference`,
  `threshold`, `outside`, `moments` name to `MprMoment` `value` and `z`).
- Golden `current/radar_full.json` carries a block matching what `hel.mpr`
  computes from its pixels; upgraded radar goldens move to 1.4.
- Schemas, TypeScript types, tests; package 2.2.0.

## Out Of Scope

- `hel upgrade` adding MPR to old files (readers compute it from pixels).
- Networks other than NEXRAD and TDWR (no reference).
- Fenrir reading the score.

## Affected Files

- `src/hel/mpr.py` (new), `src/hel/radar.py`, `src/hel/__init__.py`,
  `src/hel/schemas/radar.schema.json`, `src/hel/types/hel.d.ts`
- `src/hel/golden/current/radar_full.json`, `src/hel/golden/upgraded/radar_*.json`
- `tests/test_mpr.py` (new), `tests/test_cli.py`, `tests/test_scaffold.py`
- `pyproject.toml`, `docs/CONVENTIONS.md`, `docs/KANBAN.md`, `CHANGELOG.md`

## Acceptance Criteria

- [x] A blip at the reference means scores 0; each side uses its own spread;
  the score is the RMS of the z values.
- [x] TDWR uses only reflectivity and spectrum width; velocity is never
  used; no scored moment gives no score.
- [x] Differential phase is averaged and compared on the circle.
- [x] The golden sweep's block equals what `hel.mpr` computes from its
  pixels (within 1e-4) and validates; a bad radar type or empty moments is
  refused; a file without the block still validates.

## Verification Plan

- `python tools/run_ci.py`

## Verification Results

- `python tools/run_ci.py` (kvasir_env Python, `PYTHONPATH=src`): all checks
  passed (repository rules, ruff lint and format, strict mypy, generated
  artifacts current, widget kit, pytest 141 passed at 98.25 % coverage).
- The reference values are measured, not estimated: computed from the
  catalog of 2026-12-09 (recovered falls' solved blips in each default run,
  Portales Valley left out). Of those blips, 7.9 % of NEXRAD and 3.6 % of
  TDWR blips (fall-weighted: 5 %) score above the threshold.

## Deviations

- The CLI test and the upgraded goldens' `contract_version` move from 1.3
  to 1.4, as in H-008: the upgrader writes the current version.

## Follow-Up Work Discovered

- 2.1.0 (H-014) was never tagged; v2.2.0 includes it.

## Checks Skipped

- None
