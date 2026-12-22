# Changelog

All notable changes to Hel. Versions follow `MAJOR.MINOR.PATCH` for the
package. Each release lists the contract versions it defines.

## 2.4.0 (2026-12-22)

Contracts: `hel.results` 2.1 (`hel.event` 1.3, `hel.radar` 1.4,
`hel.seismo` 1.1 unchanged).

### Added

- `hel.results` 2.1, a MINOR version (H-018, with Fenrir F-086): each
  regime fit (`forensics.rayleigh_fit`, `mie_fit`) may give its blips
  (`n_points`, at least 2), its slope's standard error (`slope_std_error`)
  and its scatter (`rms_log10`, the RMS residual in log10 N). The Toughness
  Index names the slope it uses (`forensics.toughness.fit`: `rayleigh` or
  `power_law`; absent means `power_law`, as in 2.0) and gives that fit's
  `slope`, `n_points`, `rms_log10` and `r2`. `current/results_full.json`
  carries them.

## 2.3.0 (2026-12-19)

Contracts: `hel.event` 1.3 (`hel.radar` 1.4, `hel.seismo` 1.1,
`hel.results` 2.0 unchanged).

### Added

- `hel.event` 1.3, a MINOR version (H-017, with Fenrir F-047): an optional
  `verified` block (`Verified`), the analyst's mark that the file's values
  were checked against a source: `by`, `verified_utc`, `source`, `fields`
  (the top-level blocks it covers, by contract name; at least one) and an
  optional `note`. Writers must not overwrite a covered block without the
  user's express permission, and remove the mark when they do. A legacy
  file's `verified` block is kept by `hel upgrade`, which writes 1.3.
  `current/event_full.json` carries an example mark.

## 2.2.1 (2026-12-13)

Contracts: unchanged (`hel.event` 1.2, `hel.radar` 1.4, `hel.seismo` 1.1,
`hel.results` 2.0). Descriptions only: no field's type, bound or default
changes.

### Changed

- Every `hel.seismo` field has a description, with its units (H-016),
  taken from Loki's `docs/seismo-contract.md`; the free-form blocks
  (`residual_summary`, `diagnostics`, `comparison_to_prior`,
  `velocity.params`) list the keys Loki writes. The schema and the
  TypeScript types carry them; Kvasir's parameter table shows them.
- `hel.results`: the power-law and Rayleigh and Mie fits say what their
  slope and intercept are (log10 N at m = 1 g), and which blips each fit
  holds (H-016).
- A comment in `hel.radar` names Gjallerhorn G-028, the SPEC that writes
  the MPR (was G-027).

## 2.2.0 (2026-12-09)

Contracts: `hel.radar` 1.4 (`hel.event` 1.2, `hel.seismo` 1.1,
`hel.results` 2.0 unchanged).

### Added

- `hel.mpr` (H-015): the Multi-Parameter Radar score of a blip, how far its
  radar values are from the recovered meteorite falls' blips. NEXRAD is
  scored on five moments, TDWR on reflectivity and spectrum width, each
  against its own frozen reference (`recovered falls 2026-12-09`) and
  threshold (the 95th percentile of the falls' own blips).
- `hel.radar` 1.4, a MINOR version (H-015, with Gjallerhorn G-028 and Kvasir
  K-025): an optional `mpr` block on a sweep. `hel upgrade` writes 1.4 and
  adds no score.

### Notes

- 2.1.0 was not tagged; v2.2.0 is the first tag with `hel.event` 1.2.

## 2.1.0 (2026-12-04)

Contracts: `hel.event` 1.2 (`hel.radar` 1.3, `hel.seismo` 1.1,
`hel.results` 2.0 unchanged).

### Added

- `hel.event` 1.2, a MINOR version (H-014, with Loki-SpaceDebris SPEC-071):
  an optional `initiation_point` block (`InitiationPoint`) for space-debris
  events. It is where the reentry was first located: the start of the
  debris track, not the end of luminous flight. It has the luminous end's
  fields, with `initiation_speed_mps` for the speed. `luminous_end` stays
  required, so a debris file carries both until a MAJOR version. New golden
  file `current/event_debris.json` (Shenzhou-15). `hel upgrade` writes 1.2.

## 2.0.0 (2026-12-01)

Contracts: `hel.results` 2.0 (`hel.event` 1.1, `hel.radar` 1.3,
`hel.seismo` 1.1 unchanged).

### Changed

- `hel.results` 2.0, a MAJOR version (H-013, with Fenrir F-076): each
  blip's `landing_lat`/`landing_lon` is the blip-anchored landing site in
  every analysis mode, and is required. In 1.x, Centerline Alignment wrote
  the site flown from the fitted terminus there. `radar_corrected_landing_lat`
  and `_lon` are renamed `blip_anchored_landing_lat` and `_lon`. Readers on
  2.0 refuse 1.x files as they stand.

### Added

- `hel upgrade` (and `hel.load`) converts 1.x results files to 2.0, and
  says on how many blips it replaced a terminus-flown landing site.

## 1.12.0 (2026-11-29)

Contracts: `hel.event` 1.1, `hel.results` 1.8 (`hel.radar` 1.3,
`hel.seismo` 1.1 unchanged).

### Added

- `hel.event` 1.1 (H-012): `meteorite_properties.classification`, the
  meteorite's published classification (for example `H5`, `CM2`). Kvasir
  groups falls by it.
- `hel.results` 1.8 (H-012, with Fenrir F-068): `find_match`, how far each
  recovered meteorite lies from where the fitted terminus lands its mass,
  along and across the direction of travel, with the median, RMS and
  largest miss and whether the finds were in the fit's cost.

### Changed

- `hel upgrade` writes `hel.event` 1.1.

## 1.11.0 (2026-11-29)

Contracts: `hel.results` 1.7 (`hel.event` 1.0, `hel.radar` 1.3,
`hel.seismo` 1.1 unchanged).

### Added

- `hel.results` 1.7 (H-011, with Fenrir F-065): values Fenrir calculated
  but did not save. `forensics.toughness` (the Toughness Index with its
  error and inputs), `forensics.decadal_series` (expected meteorites per
  mass decade for the radar, findable and global totals),
  `search.final_cost`, `terminus.at_search_limit` (hard-limit hits), and
  `inputs.cosmic_velocity_kms` and `inputs.density_mode`.

## 1.10.0 (2026-11-18)

Contracts: `hel.results` 1.6 (`hel.event` 1.0, `hel.radar` 1.3,
`hel.seismo` 1.1 unchanged).

### Added

- `hel.results` 1.6 (H-010, with Fenrir F-064):
  `inputs.search_ranges.*.as_searched`, true when a range is the one
  searched (clipped at the search's hard limits, the azimuth wrapping
  through north).

## 1.9.0 (2026-11-16)

Contracts: `hel.results` 1.5 (`hel.event` 1.0, `hel.radar` 1.3,
`hel.seismo` 1.1 unchanged).

### Added

- `hel.results` 1.5 (H-009, with Fenrir F-050 and F-051):
  `uncertainty.strewn_regions`, the decadal series' 50 % and 90 % regions
  over the whole strewn field (each mass's and all masses'), and
  `uncertainty.largest_mass_kg`, the series' largest mass; and
  `files.easy_kmz`, the simplified KMZ.

## 1.8.0 (2026-11-04)

Contracts: `hel.radar` 1.3 (`hel.event` 1.0, `hel.seismo` 1.1,
`hel.results` 1.4 unchanged).

### Added

- `hel.radar` 1.3 (H-008, with Gjallerhorn G-019): an optional
  `altitude_source` on a sweep whose altitudes were recomputed from its
  nominal elevation or entered by the analyst (method, pixel count, the
  entered height, note, app, time). A manual source must give its height.

## 1.7.0 (2026-10-26)

Contracts: `hel.results` 1.4 (`hel.event` 1.0, `hel.radar` 1.2, `hel.seismo`
1.1 unchanged).

### Added

- `hel.results` 1.4 (H-007, with Fenrir F-029): `uncertainty.fit_quality.
  approximate`, why the probability areas are approximate (too few blips to
  measure the fit's error).

## 1.6.0 (2026-10-25)

Contracts: `hel.radar` 1.2, `hel.results` 1.3 (`hel.event` 1.0,
`hel.seismo` 1.1 unchanged).

### Added

- `hel.radar` 1.2 (H-006, with Fenrir F-027): an optional `exclusion` on a
  sweep or blip the analyst unticked (reason, note, app, time), kept in the
  file and left out of every calculation; `hel.radar.excluded_sweeps` is
  the rule every reader applies.
- `hel.results` 1.3: `excluded`, the unticked signatures a run did not use.

## 1.5.0 (2026-10-25)

Contracts: `hel.results` 1.2 (`hel.event` 1.0, `hel.radar` 1.1, `hel.seismo`
1.1 unchanged).

### Added

- `hel.results` 1.2 (H-005, with Fenrir F-026a): the wind's share of each
  mass class's landing error (`uncertainty.error_table[].wind_share`) and
  the wind ensemble's record (`uncertainty.wind`: the members, whether the
  fit was re-run in each, and each re-fit's shift and cost).

## 1.4.2 (2026-10-25)

Contracts: as 1.4.0 (`hel.results` 1.1); the files are unchanged.

### Fixed

- `uncertainty.regions[].outlines` is typed as lists of `[lat, lon]` lists
  instead of tuples: generated TypeScript clients typed the same field as a
  tuple in one place and an array in another (found in Fenrir F-025b).

## 1.4.1 (2026-10-25)

Contracts: as 1.4.0 (`hel.results` 1.1).

### Fixed

- The package-version test, left at 1.3.0 in the 1.4.0 release (its CI
  failed on that test alone; the contracts are unchanged). Apps pin 1.4.1.

## 1.4.0 (2026-10-25)

Contracts: `hel.results` 1.1 (`hel.event` 1.0, `hel.radar` 1.1, `hel.seismo`
1.1 unchanged).

### Added

- `hel.results` 1.1 (H-004, with Fenrir F-025b): the optional `uncertainty`
  section (Level 1 probability areas per blip, per decadal mass class and
  for the fall; the search grid; parameter uncertainties and correlations;
  the error table; fit quality; the sources included and excluded), the
  search's `cost` and `blips_behind_terminus`, and the `uncertainty_kmz`
  and `areas_geojson` output files.

## 1.3.0 (2026-10-19)

Contracts: unchanged (`hel.event` 1.0, `hel.radar` 1.1, `hel.seismo` 1.1,
`hel.results` 1.0).

### Added

- The widget kit (H-002; `widgets/`): the suite's shared React components
  and dark theme, started from the legacy radar app's components, with a
  `hel-` class prefix and new `NumberInput`, `Tabs`, `Expander` and
  `StatusPill`. Strict TypeScript and Vitest checks in `tools/run_ci.py`.
  Apps copy `widgets/src/` from a tagged release and pin it.

## 1.2.0 (2026-10-15)

Contracts: `hel.event` 1.0, `hel.radar` 1.1, `hel.seismo` 1.1, `hel.results` 1.0.

### Added

- `hel.results` 1.0: Fenrir's results file (H-003, with Fenrir F-011b): the
  run, the entered inputs, the fitted terminus, Full Parameter Refinement's
  search diagnostics, the radar sweeps, every blip's mass, landing and
  diagnostics, forensics, the wind profile and the output files. Altitudes
  are heights above the WGS84 ellipsoid and masses kilograms (Fenrir D28).
  Minimal and full (Park Forest) golden examples.

### Changed

- The upgrader dispatches on a file's own `contract` header before guessing
  a legacy layout from its keys, so a results file (which has a `terminus`)
  is not mistaken for a legacy event file. A file whose header names an
  unknown contract is now rejected instead of being guessed from its keys.

## 1.1.0 (2026-10-06)

Contracts: `hel.event` 1.0, `hel.radar` 1.1, `hel.seismo` 1.1.

### Added

- `hel.radar` 1.1: optional pixel fields `velocity_time` and `dual_pol_time`
  (the oldest exports timed each product group separately) and
  `sweep_elevation` (a per-pixel copy some exports carry).
- The upgrader converts the oldest exports' per-product-group times (`timeR`,
  `timeV`, `timeD`, in seconds after midnight). Found in Fenrir's frozen
  Sutter's Mill and Park Forest inputs, which the archive survey had not
  covered. Both are now legacy golden samples.

## 1.0.0 (2026-10-06)

Contracts: `hel.event` 1.0, `hel.radar` 1.0, `hel.seismo` 1.1.

### Added

- The three contracts as pydantic models, with JSON Schemas and TypeScript
  types generated from them (H-001, under Fenrir F-003).
- The upgrader for every legacy layout in the recovered-falls archive, and
  the validator.
- The `hel` command (`validate`, `upgrade`, `versions`).
- Golden files: current examples, plus real legacy files with their expected
  upgrades.
- The conventions document, repository rules and CI.
