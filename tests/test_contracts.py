"""Tests for the contract models: what each contract accepts and rejects."""

from __future__ import annotations

import copy
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

import hel
from hel import ContractValidationError
from hel._base import check_contract_version
from hel.event import EventDocument
from hel.radar import PRODUCT_ALIASES, PRODUCTS, RadarDocument, excluded_sweeps
from hel.results import ResultsDocument
from hel.seismo import SeismoDocument

GOLDEN = Path(hel.__file__).parent / "golden"


def _golden(group: str, name: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((GOLDEN / group / name).read_text(encoding="utf-8"))
    return data


# --- Shared rules -----------------------------------------------------------------


@pytest.mark.parametrize("version", ["1.0", "1.7", "1.12"])
def test_reader_accepts_any_minor_of_its_major(version: str) -> None:
    assert check_contract_version("hel.event", version, 1) == version


@pytest.mark.parametrize("version", ["2.0", "0.9", "1", "1.0.0", "one"])
def test_reader_rejects_other_majors_and_bad_versions(version: str) -> None:
    with pytest.raises(ValueError):
        check_contract_version("hel.event", version, 1)


def test_newer_minor_with_unknown_fields_loads_and_warns() -> None:
    data = _golden("current", "event_minimal.json")
    data["contract_version"] = "1.3"
    data["new_optional_field"] = 5
    data["luminous_end"]["another_new_field"] = "x"
    document, warnings = hel.validate(data)
    assert document.contract_version == "1.3"
    assert "(top level): 'new_optional_field'" in warnings
    assert "luminous_end: 'another_new_field'" in warnings
    # Unknown fields survive a save, so newer files round-trip through old readers.
    assert json.loads(document.to_json())["new_optional_field"] == 5


def test_times_must_be_utc_with_zone() -> None:
    data = _golden("current", "event_minimal.json")
    data["luminous_end"]["time_utc"] = "2003-03-27T05:50:26.4"
    with pytest.raises(ContractValidationError, match="no time zone"):
        hel.validate(data)
    data["luminous_end"]["time_utc"] = "2003-03-27T00:50:26.4-05:00"
    with pytest.raises(ContractValidationError, match="not UTC"):
        hel.validate(data)


def test_times_serialize_with_z_and_trimmed_fraction() -> None:
    data = _golden("current", "event_minimal.json")
    document, _ = hel.validate(data)
    assert isinstance(document, EventDocument)
    assert document.luminous_end.time_utc == datetime(2003, 3, 27, 5, 50, 26, 400000, UTC)
    assert json.loads(document.to_json())["luminous_end"]["time_utc"] == "2003-03-27T05:50:26.4Z"
    document.luminous_end.time_utc = datetime(2003, 3, 27, 5, 50, 26, tzinfo=UTC)
    assert '"2003-03-27T05:50:26Z"' in document.to_json()


def test_to_json_omits_fields_never_set() -> None:
    document, _ = hel.validate(_golden("current", "event_minimal.json"))
    assert "luminous_start" not in json.loads(document.to_json())


def test_validate_requires_a_known_header() -> None:
    with pytest.raises(ContractValidationError, match="contract"):
        hel.validate({"event_id": "x"})
    with pytest.raises(ContractValidationError, match="contract"):
        hel.validate(["not", "an", "object"])


def test_validation_error_lists_every_problem() -> None:
    data = _golden("current", "event_minimal.json")
    data["luminous_end"]["lat"] = 95.0
    data["luminous_end"]["declination_deg"] = -3.0
    with pytest.raises(ContractValidationError) as info:
        hel.validate(data)
    assert len(info.value.problems) == 2
    assert any(p.startswith("luminous_end.lat:") for p in info.value.problems)


def test_validation_error_message_is_capped() -> None:
    error = ContractValidationError("hel.radar", [f"p{i}: bad" for i in range(25)])
    assert "... and 5 more" in str(error)


# --- hel.event ----------------------------------------------------------------------


@pytest.mark.parametrize("name", ["event_minimal.json", "event_full.json", "event_debris.json"])
def test_event_golden_files_validate(name: str) -> None:
    document, warnings = hel.validate(_golden("current", name))
    assert isinstance(document, EventDocument)
    assert warnings == []


def test_event_rejects_blank_id_and_bad_ranges() -> None:
    data = _golden("current", "event_full.json")
    bad = copy.deepcopy(data)
    bad["event_id"] = "   "
    with pytest.raises(ContractValidationError, match="event_id"):
        hel.validate(bad)
    for path, value in (
        (("luminous_end", "azimuth_deg"), 361.0),
        (("luminous_end", "terminus_speed_mps"), 0.0),
        (("meteorite_properties", "k2_factor"), 1.5),
        (("meteorite_properties", "density_mode"), "guessed"),
    ):
        bad = copy.deepcopy(data)
        bad[path[0]][path[1]] = value
        with pytest.raises(ContractValidationError, match=path[1]):
            hel.validate(bad)
    bad = copy.deepcopy(data)
    bad["mass_lost_pct"] = 101.0
    with pytest.raises(ContractValidationError, match="mass_lost_pct"):
        hel.validate(bad)


def test_a_debris_event_carries_its_initiation_point() -> None:
    # 1.2 (H-014): a debris reentry's first-located point, the start of its
    # track; optional, and absent from meteorite files.
    document, _ = hel.validate(_golden("current", "event_debris.json"))
    assert isinstance(document, EventDocument) and document.initiation_point is not None
    start = document.initiation_point
    assert start.initiation_speed_mps == 7800.0 and start.declination_deg == 1.2
    meteorite, _ = hel.validate(_golden("current", "event_full.json"))
    assert isinstance(meteorite, EventDocument) and meteorite.initiation_point is None
    older = _golden("current", "event_debris.json")
    older["contract_version"] = "1.1"
    older.pop("initiation_point")
    document, _ = hel.validate(older)
    assert isinstance(document, EventDocument) and document.initiation_point is None
    for key, value in (("initiation_speed_mps", 0.0), ("azimuth_deg", 400.0)):
        bad = _golden("current", "event_debris.json")
        bad["initiation_point"][key] = value
        with pytest.raises(ContractValidationError, match=key):
            hel.validate(bad)


def test_a_verified_mark_names_who_when_what_and_which_blocks() -> None:
    # 1.3 (H-017): the analyst's mark that blocks were checked against a source.
    document, warnings = hel.validate(_golden("current", "event_full.json"))
    assert isinstance(document, EventDocument) and document.verified is not None
    mark = document.verified
    assert mark.by == "Example Analyst" and mark.fields == ["luminous_end", "luminous_start"]
    assert mark.verified_utc.year == 2026 and warnings == []
    assert hel.CONTRACT_VERSIONS["hel.event"] == "1.3"
    unmarked, _ = hel.validate(_golden("current", "event_minimal.json"))
    assert isinstance(unmarked, EventDocument) and unmarked.verified is None
    for key, value in (("fields", []), ("fields", ["event_id"]), ("by", ""), ("source", "")):
        bad = _golden("current", "event_full.json")
        bad["verified"][key] = value
        with pytest.raises(ContractValidationError, match=key):
            hel.validate(bad)
    bad = _golden("current", "event_full.json")
    bad["verified"]["verified_utc"] = "2026-12-19T12:00:00"
    with pytest.raises(ContractValidationError, match="verified_utc"):
        hel.validate(bad)


def test_a_legacy_file_keeps_its_verified_mark_through_the_upgrade() -> None:
    legacy = _golden("legacy", "event_terminus.json")
    legacy["verified"] = {
        "by": "MF",
        "verified_utc": "2026-12-19T12:00:00Z",
        "source": "a paper",
        "fields": ["luminous_end"],
    }
    loaded = hel.upgrade_and_validate(legacy)
    assert isinstance(loaded.document, EventDocument)
    assert loaded.document.verified is not None and loaded.document.verified.source == "a paper"
    assert not any("verified" in change for change in loaded.upgrade.changes)


# --- hel.radar ----------------------------------------------------------------------


@pytest.mark.parametrize("name", ["radar_minimal.json", "radar_full.json"])
def test_radar_golden_files_validate(name: str) -> None:
    document, warnings = hel.validate(_golden("current", name))
    assert isinstance(document, RadarDocument)
    assert warnings == []


def test_radar_full_carries_metadata_quality_and_blips() -> None:
    document, _ = hel.validate(_golden("current", "radar_full.json"))
    assert isinstance(document, RadarDocument)
    sweep = document.sweeps[0]
    assert sweep.band == "S"
    assert sweep.detection_floor_dbz_at_1km == pytest.approx(
        sweep.calibration_constant_dbz0 + sweep.snr_threshold_db  # type: ignore[operator]
    )
    assert sweep.pixels[1].quality is not None and sweep.pixels[1].quality.near_detection_floor
    assert document.blips is not None
    blip = document.blips[0]
    assert all(0 <= i < len(sweep.pixels) for i in blip.pixel_indices)
    assert blip.uncertainty is not None and blip.uncertainty.semi_major_m == 410.0


def test_radar_exclusions_and_the_reader_rule() -> None:
    # 1.2 (H-006): an unticked sweep or blip stays in the file and is used
    # in no calculation; a sweep whose blips are all excluded counts too.
    data = _golden("current", "radar_full.json")
    document, warnings = hel.validate(data)
    assert isinstance(document, RadarDocument) and warnings == []
    assert document.blips is not None and document.blips[0].exclusion is not None
    assert document.blips[0].exclusion.reason == "bright_flight"
    assert excluded_sweeps(document) == {0}  # its only blip is excluded
    data["blips"][0].pop("exclusion")
    document, _ = hel.validate(data)
    assert isinstance(document, RadarDocument) and excluded_sweeps(document) == set()
    data["sweeps"][0]["exclusion"] = {
        "reason": "uncertain", "by": "Fenrir", "at": "2026-10-25T12:00:00Z"
    }  # fmt: skip
    document, _ = hel.validate(data)
    assert isinstance(document, RadarDocument) and excluded_sweeps(document) == {0}
    data["sweeps"][0]["exclusion"]["reason"] = "boring"
    with pytest.raises(ContractValidationError, match="reason"):
        hel.validate(data)
    # A 1.1 file still validates.
    old, _ = hel.validate(_golden("current", "radar_minimal.json"))
    assert isinstance(old, RadarDocument) and excluded_sweeps(old) == set()


def test_radar_altitude_source() -> None:
    # 1.3 (H-008): a sweep whose altitudes were recomputed or entered says so.
    data = _golden("current", "radar_full.json")
    document, warnings = hel.validate(data)
    assert isinstance(document, RadarDocument) and warnings == []
    source = document.sweeps[0].altitude_source
    assert source is not None and source.method == "manual" and source.altitude_m == 9800.0
    data["sweeps"][0]["altitude_source"] = {
        "method": "nominal_elevation", "pixels": 2, "by": "Gjallerhorn",
        "at": "2026-11-04T12:00:00Z",
    }  # fmt: skip
    document, _ = hel.validate(data)
    assert isinstance(document, RadarDocument)
    assert document.sweeps[0].altitude_source is not None
    assert document.sweeps[0].altitude_source.altitude_m is None
    data["sweeps"][0]["altitude_source"]["method"] = "manual"  # no height entered
    with pytest.raises(ContractValidationError, match="altitude_m"):
        hel.validate(data)
    data["sweeps"][0]["altitude_source"] |= {"method": "guessed", "altitude_m": 1.0}
    with pytest.raises(ContractValidationError, match="method"):
        hel.validate(data)
    # A file without it (any 1.x) still validates.
    old, _ = hel.validate(_golden("current", "radar_minimal.json"))
    assert isinstance(old, RadarDocument) and old.sweeps[0].altitude_source is None


def test_radar_requires_sweeps_and_pixel_geometry() -> None:
    data = _golden("current", "radar_minimal.json")
    empty = copy.deepcopy(data)
    empty["sweeps"] = []
    with pytest.raises(ContractValidationError, match="sweeps"):
        hel.validate(empty)
    for key in ("pixel_lat", "pixel_long", "pixel_altitude", "gate_size_m", "reflectivity_time"):
        missing = copy.deepcopy(data)
        del missing["sweeps"][0]["pixels"][0][key]
        with pytest.raises(ContractValidationError, match=key):
            hel.validate(missing)


def test_radar_rejects_unknown_band() -> None:
    data = _golden("current", "radar_minimal.json")
    data["sweeps"][0]["band"] = "L"
    with pytest.raises(ContractValidationError, match="band"):
        hel.validate(data)


def test_every_product_alias_maps_to_a_canonical_product() -> None:
    assert set(PRODUCT_ALIASES.values()) <= set(PRODUCTS)
    assert not set(PRODUCT_ALIASES) & set(PRODUCTS)
    pixel_fields = RadarDocument.model_fields["sweeps"].annotation
    assert pixel_fields is not None
    from hel.radar import Pixel

    assert set(PRODUCTS) <= set(Pixel.model_fields)


# --- hel.seismo ---------------------------------------------------------------------


def test_seismo_minimal_validates() -> None:
    document, warnings = hel.validate(_golden("current", "seismo_minimal.json"))
    assert isinstance(document, SeismoDocument)
    assert warnings == []
    assert document.solution is None


def test_seismo_backfills_declination_from_elevation() -> None:
    data = _golden("upgraded", "seismo_loki.json")
    trajectory = data["solution"]["trajectory"]
    trajectory.pop("travel_declination_deg", None)
    trajectory["travel_elevation_deg"] = -35.0
    document, _ = hel.validate(data)
    assert isinstance(document, SeismoDocument)
    assert document.solution is not None
    assert document.solution.trajectory.travel_declination_deg == 35.0


# --- hel.results --------------------------------------------------------------------


def test_results_minimal_validates() -> None:
    document, warnings = hel.validate(_golden("current", "results_minimal.json"))
    assert isinstance(document, ResultsDocument)
    assert warnings == []
    assert document.forensics is None and document.search is None
    assert document.blips[0].status == "solved"


def test_results_load_through_the_upgrader_unchanged(tmp_path: Path) -> None:
    path = tmp_path / "results.json"
    path.write_text(json.dumps(_golden("current", "results_minimal.json")), encoding="utf-8")
    loaded = hel.load(path)
    assert loaded.contract == "hel.results"
    assert loaded.upgrade.layout == "current" and loaded.upgrade.changes == []


def test_results_round_trip_leaves_absent_fields_out() -> None:
    data = _golden("current", "results_minimal.json")
    document, _ = hel.validate(data)
    assert json.loads(document.to_json()) == data


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("run", "analysis_mode"), "decadal_series"),
        (("blips", 0, "status"), "Solved"),
        (("terminus", "declination_deg"), 95.0),
        (("contract_version",), "1.8"),
        (("contract_version",), "3.0"),
    ],
)
def test_results_reject_bad_values(path: tuple[str | int, ...], value: object) -> None:
    data = copy.deepcopy(_golden("current", "results_minimal.json"))
    target: Any = data
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    with pytest.raises(ContractValidationError):
        hel.validate(data)


def _as_1x(data: dict[str, Any], version: str) -> dict[str, Any]:
    """A current results file as a 1.x writer wrote it (radar_corrected_landing_*)."""
    for blip in data["blips"]:
        blip["radar_corrected_landing_lat"] = blip.pop("blip_anchored_landing_lat")
        blip["radar_corrected_landing_lon"] = blip.pop("blip_anchored_landing_lon")
    data["contract_version"] = version
    return data


def test_results_1x_load_only_through_the_upgrader() -> None:
    # 2.0 (H-013) is a MAJOR version: a 1.x file is refused as it stands and
    # loads once upgraded, with the landing fields renamed.
    older = _as_1x(_golden("current", "results_full.json"), "1.8")
    with pytest.raises(ContractValidationError, match="supports 2.x only"):
        hel.validate(older)
    loaded = hel.upgrade_and_validate(older)
    assert isinstance(loaded.document, ResultsDocument) and loaded.warnings == []
    assert loaded.document.contract_version == "2.1"
    assert loaded.document == hel.validate(_golden("current", "results_full.json"))[0]


def test_results_require_the_fitted_terminus() -> None:
    data = _golden("current", "results_minimal.json")
    del data["terminus"]
    with pytest.raises(ContractValidationError, match="terminus"):
        hel.validate(data)


def test_results_version_is_registered() -> None:
    assert hel.CONTRACT_VERSIONS["hel.results"] == "2.1"


def test_results_uncertainty_section() -> None:
    # 1.1 (H-004): Level 1's probability areas; a 1.0 file stays valid without them.
    document, warnings = hel.validate(_golden("current", "results_full.json"))
    assert isinstance(document, ResultsDocument) and warnings == []
    u = document.uncertainty
    assert u is not None and u.samples == 200 and u.area_scale == 1.0
    assert [a.probability for a in u.blip_areas[0].areas] == [0.5, 0.9]
    assert u.regions[0].mass_class == "fall" and u.search_grid is not None
    assert document.search is not None and document.search.cost == "direct"
    minimal, _ = hel.validate(_golden("current", "results_minimal.json"))
    assert isinstance(minimal, ResultsDocument) and minimal.uncertainty is None


def test_results_say_when_the_areas_are_approximate() -> None:
    # 1.4 (H-007): one blip, six free parameters: the error is a typical one.
    document, _ = hel.validate(_golden("current", "results_full.json"))
    assert isinstance(document, ResultsDocument) and document.uncertainty is not None
    note = document.uncertainty.fit_quality.approximate
    assert note is not None and "typical" in note


def test_results_carry_the_decadal_series_areas() -> None:
    # 1.5 (H-009): the decadal series' regions, its largest mass, the easy KMZ.
    document, _ = hel.validate(_golden("current", "results_full.json"))
    assert isinstance(document, ResultsDocument) and document.uncertainty is not None
    u = document.uncertainty
    assert u.largest_mass_kg == 10.0
    assert [r.mass_kg for r in u.strewn_regions] == [1.0, None]
    assert u.strewn_regions[0].probability == 0.5 and u.strewn_regions[0].outlines[0][0] == [
        41.48,
        -87.68,
    ]
    assert document.files.easy_kmz == "outputs/easy.kmz"
    minimal, _ = hel.validate(_golden("current", "results_minimal.json"))
    assert isinstance(minimal, ResultsDocument) and minimal.files.easy_kmz is None


def test_results_say_a_range_is_as_searched() -> None:
    # 1.6 (H-010): the ranges as searched, marked so; older files leave it out.
    document, _ = hel.validate(_golden("current", "results_full.json"))
    assert isinstance(document, ResultsDocument) and document.inputs.search_ranges is not None
    assert document.inputs.search_ranges.declination is not None
    assert document.inputs.search_ranges.declination.as_searched is True
    older = _golden("current", "results_full.json")
    older = _as_1x(older, "1.5")
    for rng in older["inputs"]["search_ranges"].values():
        rng.pop("as_searched")
    document = hel.upgrade_and_validate(older).document
    assert isinstance(document, ResultsDocument) and document.inputs.search_ranges is not None
    assert document.inputs.search_ranges.declination is not None
    assert document.inputs.search_ranges.declination.as_searched is None


def test_results_carry_the_calculations_fenrir_made() -> None:
    # 1.7 (H-011): the toughness, decadal series, final cost, limit hits and
    # two inputs; older files leave them out.
    document, _ = hel.validate(_golden("current", "results_full.json"))
    assert isinstance(document, ResultsDocument) and document.forensics is not None
    assert document.forensics.toughness is not None
    assert document.forensics.toughness.value > 0.0
    series = document.forensics.decadal_series
    assert series is not None and [s.total for s in series] == ["radar", "findable", "global"]
    assert series[0].decades[0].lower_kg < series[0].decades[0].upper_kg
    assert document.search is not None and document.search.final_cost is not None
    assert document.terminus.at_search_limit == []
    assert document.inputs.cosmic_velocity_kms is not None
    assert document.inputs.density_mode == "known"
    older = _golden("current", "results_full.json")
    older = _as_1x(older, "1.6")
    for key in ("toughness", "decadal_series"):
        older["forensics"].pop(key)
    older["search"].pop("final_cost")
    older["terminus"].pop("at_search_limit")
    for key in ("cosmic_velocity_kms", "density_mode"):
        older["inputs"].pop(key)
    document = hel.upgrade_and_validate(older).document
    assert isinstance(document, ResultsDocument) and document.forensics is not None
    assert document.forensics.toughness is None and document.forensics.decadal_series is None
    assert document.terminus.at_search_limit is None


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("forensics", "toughness", "value"), -1.0),
        (("forensics", "decadal_series", 0, "total"), "custom"),
        (("inputs", "density_mode"), "fitted"),
        (("terminus", "at_search_limit"), ["mass"]),
    ],
)
def test_results_reject_bad_new_values(path: tuple[str | int, ...], value: object) -> None:
    data = _golden("current", "results_full.json")
    target: Any = data
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    with pytest.raises(ContractValidationError):
        hel.validate(data)


def test_results_name_the_toughness_slope_and_the_regime_fits_size() -> None:
    # 2.1 (H-018): each regime fit's blips, slope error and scatter, and the
    # fit the Toughness Index uses; 2.0 files leave them out.
    document, _ = hel.validate(_golden("current", "results_full.json"))
    assert isinstance(document, ResultsDocument) and document.forensics is not None
    rayleigh = document.forensics.rayleigh_fit
    assert rayleigh is not None and rayleigh.n_points == 6 and rayleigh.rms_log10 == 0.1478
    toughness = document.forensics.toughness
    assert toughness is not None and toughness.fit == "rayleigh"
    assert toughness.slope == rayleigh.slope and toughness.n_points == rayleigh.n_points
    older = _golden("current", "results_full.json")
    older["contract_version"] = "2.0"
    for fit in ("rayleigh_fit", "mie_fit"):
        for key in ("n_points", "slope_std_error", "rms_log10"):
            older["forensics"][fit].pop(key)
    for key in ("fit", "slope", "n_points", "rms_log10", "r2"):
        older["forensics"]["toughness"].pop(key)
    document, warnings = hel.validate(older)
    assert isinstance(document, ResultsDocument) and document.forensics is not None
    assert warnings == []
    assert document.forensics.rayleigh_fit is not None
    assert document.forensics.rayleigh_fit.n_points is None
    assert document.forensics.toughness is not None and document.forensics.toughness.fit is None


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("forensics", "toughness", "fit"), "mie"),
        (("forensics", "toughness", "n_points"), 1),
        (("forensics", "toughness", "rms_log10"), -0.1),
        (("forensics", "rayleigh_fit", "n_points"), 1),
        (("forensics", "rayleigh_fit", "slope_std_error"), -0.1),
        (("forensics", "rayleigh_fit", "rms_log10"), -0.1),
    ],
)
def test_results_reject_bad_regime_fit_values(path: tuple[str, ...], value: object) -> None:
    data = _golden("current", "results_full.json")
    target: Any = data
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    with pytest.raises(ContractValidationError):
        hel.validate(data)


def test_an_event_carries_its_classification() -> None:
    # 1.1 (H-012): the meteorite's published classification; optional.
    document, _ = hel.validate(_golden("current", "event_full.json"))
    assert isinstance(document, EventDocument) and document.meteorite_properties is not None
    assert document.meteorite_properties.classification == "L5"
    older = _golden("current", "event_full.json")
    older["contract_version"] = "1.0"
    older["meteorite_properties"].pop("classification")
    document, _ = hel.validate(older)
    assert isinstance(document, EventDocument) and document.meteorite_properties is not None
    assert document.meteorite_properties.classification is None
    older["meteorite_properties"]["classification"] = ""
    with pytest.raises(ContractValidationError):
        hel.validate(older)


def test_results_say_how_well_the_fit_lands_the_finds() -> None:
    # 1.8 (H-012): each find's miss from its mass's landing; absent before.
    document, _ = hel.validate(_golden("current", "results_full.json"))
    assert isinstance(document, ResultsDocument) and document.find_match is not None
    match = document.find_match
    assert match.source == "event" and not match.in_cost and match.weight is None
    assert [round(f.miss_m) for f in match.finds] == [500, 200]
    for find in match.finds:
        assert abs(find.miss_m - (find.along_track_m**2 + find.cross_track_m**2) ** 0.5) < 1e-9
    assert match.max_miss_m == max(f.miss_m for f in match.finds)
    older = _golden("current", "results_full.json")
    older = _as_1x(older, "1.7")
    older.pop("find_match")
    document = hel.upgrade_and_validate(older).document
    assert isinstance(document, ResultsDocument) and document.find_match is None


@pytest.mark.parametrize(
    ("key", "value"),
    [("source", "survey"), ("median_miss_m", -1.0), ("in_cost", None)],
)
def test_results_reject_a_bad_find_match(key: str, value: object) -> None:
    data = _golden("current", "results_full.json")
    data["find_match"][key] = value
    with pytest.raises(ContractValidationError):
        hel.validate(data)


def test_results_list_the_excluded_signatures() -> None:
    # 1.3 (H-006): the unticked signatures the run did not use.
    document, _ = hel.validate(_golden("current", "results_full.json"))
    assert isinstance(document, ResultsDocument) and document.excluded is not None
    assert document.excluded[0].reason == "bright_flight"
    minimal, _ = hel.validate(_golden("current", "results_minimal.json"))
    assert isinstance(minimal, ResultsDocument) and minimal.excluded is None


def test_results_wind_uncertainty() -> None:
    # 1.2 (H-005): the wind's share per mass class and the ensemble's re-fits.
    document, _ = hel.validate(_golden("current", "results_full.json"))
    assert isinstance(document, ResultsDocument)
    u = document.uncertainty
    assert u is not None and u.error_table[0].wind_share == 0.35
    assert u.wind is not None and u.wind.refit and u.wind.members == 10
    assert u.wind.member_fits[0].shift_m == 62.0
    bad = _golden("current", "results_full.json")
    bad["uncertainty"]["error_table"][0]["wind_share"] = 1.5
    with pytest.raises(ContractValidationError, match="wind_share"):
        hel.validate(bad)


def test_results_full_example_validates() -> None:
    # A real Park Forest Full Parameter Refinement run (Fenrir F-011b).
    document, warnings = hel.validate(_golden("current", "results_full.json"))
    assert isinstance(document, ResultsDocument)
    assert warnings == []
    assert document.run.analysis_mode == "full_parameter_refinement"
    assert document.search is not None and len(document.search.scout_samples) == 250
    assert document.forensics is not None and document.forensics.confidence is not None
    statuses = {blip.status for blip in document.blips}
    assert statuses == {"solved", "before_terminus"}


def test_every_seismo_field_is_described() -> None:
    # H-016: each field says what it is and its units (CONTRIBUTING rule 3),
    # so the schema, the types and every reader can show it.
    from hel import seismo
    from hel._base import HelModel

    models = [
        value
        for value in vars(seismo).values()
        if isinstance(value, type) and issubclass(value, HelModel) and value is not HelModel
    ]
    assert len(models) > 20
    missing = [
        f"{model.__name__}.{name}"
        for model in models
        for name, info in model.model_fields.items()
        if not info.description
    ]
    assert missing == []
