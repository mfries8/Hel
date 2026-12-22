# H-018: The Rayleigh Fit's Size and Scatter, and the Toughness Index's Slope (`hel.results` 2.1)

## Status

Done (2026-12-22), released in v2.4.0

## Decisions

The maintainer, 2026-12-22: "let's focus on updating the toughness index
using only the Rayleigh slope. [...] Let's keep track of how many blips are
present in each Rayleigh region as part of data reporting for that
parameter. Also make sure the RMS values for the Rayleigh slope fits are
recorded, for the same reason." Fenrir F-086 holds the app side.

## Context

- `forensics.toughness` (1.7) is v^2 sin(gamma) / |b| with b the whole
  power law's slope. Above the Rayleigh/Mie transition the counts are noisy
  (few blips, a heterogeneous response), so the maintainer wants the
  Rayleigh regime's slope instead.
- `RegimeFit` (`rayleigh_fit`, `mie_fit`) has the slope, intercept and R^2,
  but not how many blips the line was fitted to, its slope's standard error,
  or its scatter.

## Scope

`hel.results` **2.1** (MINOR: optional fields):

- `RegimeFit`: `n_points` (blips in the fit, at least 2),
  `slope_std_error` (absent with two blips) and `rms_log10` (the RMS of the
  residuals in log10 N, dex).
- `Toughness`: `fit` (`rayleigh` or `power_law`: the slope the value uses;
  absent means `power_law`, as before 2.1), and that fit's `slope`,
  `n_points`, `rms_log10` and `r2`.
- Goldens, schema, TypeScript types, CONVENTIONS, CHANGELOG; package 2.4.0.

## Out Of Scope

- When a writer gives a Toughness Index (Fenrir F-086 sets its own rule).
- Any change to an existing field.

## Acceptance Criteria

- [x] A 2.0 file still loads; a 2.1 file with the new fields loads; a
      `fit` other than the two is rejected; negative counts or RMS are
      rejected.
- [x] `current/results_full.json` carries the new fields.
- [x] `python tools/run_ci.py` passes.

## Verification Plan

- `python tools/run_ci.py`

## Verification Results

- `python tools/run_ci.py`: all checks passed (151 passed, 98.28 %
  coverage; 15 TypeScript checks).
- New tests: a 2.1 file's regime fits and toughness load with the new
  fields; a 2.0 file without them loads with no warnings; a `fit` of
  `mie`, fewer than 2 blips, or a negative RMS or slope error is refused.
- The upgrader's own version test now expects 2.1 (it writes the current
  version), as each MINOR release does.

## Deviations

- None

## Follow-Up Work Discovered

- None yet

## Checks Skipped

- None
