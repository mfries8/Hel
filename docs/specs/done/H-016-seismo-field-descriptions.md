# H-016: Every `hel.seismo` Field Described

## Status

Done (2026-12-13), released in v2.2.1

## Decisions

The maintainer, 2026-12-13, on Kvasir's parameter table (Kvasir K-027),
whose seismic rows were blank: "Yes, do that" (add the descriptions to Hel).
CONTRIBUTING rule 3 (Fenrir D7): every field's description gives its units.

## Context

`hel.seismo` adopted Loki's contract field for field (D26) but without
Loki's field descriptions, which live in Loki's prose
`docs/seismo-contract.md`. Of its fields, only a handful carry a
description, so the generated schema, the TypeScript types and every
reader (Kvasir's parameter table) show nothing for the rest. The Rayleigh
and Mie fits' `log10_intercept` reads "Intercept (m in grams)", which does
not say what is intercepted.

## Scope

- A `description` (with units and reference direction) on every field of
  every `hel.seismo` model, from Loki's `docs/seismo-contract.md` and, for
  the free-form blocks (`residual_summary`, `diagnostics`,
  `comparison_to_prior`, `velocity.params`), the keys Loki writes
  (`loki.inversion.solve`).
- `hel.results.RegimeFit` and `PowerLawFit`: what the slope and intercept
  are; the Rayleigh and Mie fits say which blips each holds (below and above
  Fenrir's transition mass m_c = ρλ³/(6π²)).
- The schemas and types regenerated (`tools/generate_artifacts.py`).
- A test that every `hel.seismo` field has a description.
- Release v2.2.1.

## Out Of Scope

- Any change to a field, type, bound or default: no contract version
  changes (`hel.seismo` stays 1.1; descriptions are not data).
- Loki's `arrival_class` and `train_id` (Loki SPEC-054, written within its
  1.1.0) are not in Hel's model; adding them is a MINOR `hel.seismo` change,
  for a separate SPEC. Readers keep them as unknown fields.

## Affected Files

- `src/hel/seismo.py`, `src/hel/results.py`
- `src/hel/schemas/seismo.schema.json`, `src/hel/schemas/results.schema.json`,
  `src/hel/types/hel.d.ts` (generated)
- `tests/test_contracts.py`
- `pyproject.toml`, `src/hel/__init__.py` (2.2.1)
- `CHANGELOG.md`, `docs/KANBAN.md`

## Acceptance Criteria

- [x] Every `hel.seismo` field has a description.
- [x] No field's type, bound or default changes: the golden files and
  upgrade tests pass unchanged.
- [x] The generated artifacts are current.

## Verification Plan

- `python tools/run_ci.py`

## Verification Results

- `python tools/run_ci.py`: all checks passed (repository rules, ruff lint
  and format, strict mypy, generated artifacts current, widget kit type
  check and 15 tests, pytest 142 passed at 98.26% coverage).
- The JSON schemas of `SeismoDocument` and `ResultsDocument` before and
  after, with every `description` removed, are identical: no type, bound or
  default changed. Every `hel.seismo` field has a description
  (`test_every_seismo_field_is_described`).

## Deviations

- `tests/test_scaffold.py`'s pinned package version moves to 2.2.1, as in
  every release.

## Follow-Up Work Discovered

- Loki's `arrival_class` and `train_id` are not in `hel.seismo` (a MINOR
  change, 1.2).
- Some `hel.results` blocks (`Forensics.confidence`, `Uncertainty.regions`,
  ...) have no description of their own; their fields do.

## Checks Skipped

- None
