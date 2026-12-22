# Hel KANBAN

Workflow rules: [CONTRIBUTING.md](../CONTRIBUTING.md).

## In Progress

- None.

## Ready

- None.

## Done

- `H-018` The Rayleigh fit's size and scatter, and the Toughness Index's
  slope, `hel.results` 2.1 (released in v2.4.0; Fenrir F-086 writes them).
- `H-017` A verified mark on an event file, `hel.event` 1.3 (released in
  v2.3.0; Fenrir F-047 writes and respects it).
  Archive: [H-017](specs/done/H-017-event-verified-mark.md)
- `H-016` Every `hel.seismo` field described, and the fits' slope and
  intercept (released in v2.2.1; Kvasir K-029 shows them).
  Archive: [H-016](specs/done/H-016-seismo-field-descriptions.md)
- `H-015` The Multi-Parameter Radar score: `hel.mpr` (frozen reference from
  the recovered falls, NEXRAD and TDWR) and `hel.radar` 1.4's optional
  `sweep.mpr` (released in v2.2.0; Gjallerhorn G-028 writes it, Kvasir
  K-025 computes it). Archive: [H-015](specs/done/H-015-radar-mpr.md)
- `H-014` A debris reentry's initiation point, `hel.event` 1.2 (released in
  v2.1.0; Loki-SpaceDebris SPEC-071 reads it; Fenrir-SpaceDebris reads it).
  Archive: [H-014](specs/done/H-014-event-initiation-point.md)
- `H-013` `hel.results` 2.0 (MAJOR): each blip's landing is the
  blip-anchored site in every mode, and `radar_corrected_landing_*` is
  `blip_anchored_landing_*`; `hel upgrade` converts 1.x (released in
  v2.0.0; Fenrir F-076 writes it; Kvasir K-014 reads it).
  Archive: [H-013](specs/done/H-013-results-blip-anchored-landing.md)
- `H-012` The meteorite's classification (`hel.event` 1.1) and how well a
  fit lands the finds (`hel.results` 1.8) (released in v1.12.0; Fenrir
  F-068 writes `find_match`; Kvasir reads both).
  Archive: [H-012](specs/done/H-012-classification-and-find-match.md)

- `H-011` The calculations Fenrir made but did not save, `hel.results` 1.7
  (released in v1.11.0; Fenrir F-065 writes them).
  Archive: [H-011](specs/done/H-011-results-saved-calculations.md)
- `H-010` Search ranges as searched, `hel.results` 1.6 (released in
  v1.10.0; Fenrir F-064 writes it).
  Archive: [H-010](specs/done/H-010-results-search-ranges-as-searched.md)
- `H-009` The decadal series' areas and the easy KMZ, `hel.results` 1.5
  (released in v1.9.0; Fenrir F-050 and F-051 write them).
  Archive: [H-009](specs/done/H-009-results-decadal-series-areas.md)
- `H-008` How a sweep's altitudes were obtained, `hel.radar` 1.3 (released
  in v1.8.0; Gjallerhorn G-019 writes it).
  Archive: [H-008](specs/done/H-008-radar-altitude-source.md)
- `H-007` Approximate probability areas, `hel.results` 1.4 (released in
  v1.7.0; Fenrir F-029). Archive: [H-007](specs/done/H-007-approximate-areas.md)
- `H-006` Unticked signatures in the radar contract, `hel.radar` 1.2
  (released in v1.6.0; Fenrir F-027 writes them).
  Archive: [H-006](specs/done/H-006-radar-exclusions.md)
- `H-005` The wind's share in the results contract, `hel.results` 1.2
  (released in v1.5.0; Fenrir F-026a writes it).
  Archive: [H-005](specs/done/H-005-results-wind-uncertainty.md)
- `H-004` Probability areas in the results contract, `hel.results` 1.1
  (released in v1.4.2; Fenrir F-025b writes them).
  Archive: [H-004](specs/done/H-004-results-uncertainty.md)
- `H-002` Shared widget kit (released in v1.3.0; Fenrir F-013a pins it).
  Archive: [H-002](specs/done/H-002-widget-kit.md)
- `H-003` Fenrir results contract, `hel.results` 1.0 (released in v1.2.0).
  Archive: [H-003](specs/done/H-003-results-contract.md)
- `H-001` Hel v1: the event, radar and seismo contracts, conventions,
  upgrader, validator, generated schemas and TypeScript types, and golden
  files. Delivered under Fenrir SPEC F-003, which holds the full record.
