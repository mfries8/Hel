"""Tests for the Multi-Parameter Radar score (``hel.mpr``) and ``hel.radar`` 1.4 (H-015)."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import pytest

import hel
from hel import ContractValidationError, mpr
from hel.radar import RadarDocument

GOLDEN = Path(hel.__file__).parent / "golden"


def _golden(name: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((GOLDEN / "current" / name).read_text(encoding="utf-8"))
    return data


def test_a_typical_blip_scores_zero() -> None:
    values = {name: ref.mean for name, ref in mpr.REFERENCE["NEXRAD"].items()}
    result = mpr.score(values, "NEXRAD")
    assert result is not None
    assert result.score == pytest.approx(0.0) and not result.outside
    assert set(result.moments) == set(mpr.MOMENTS["NEXRAD"])
    assert result.threshold == mpr.THRESHOLD["NEXRAD"]
    assert result.reference == mpr.REFERENCE_NAME


def test_each_side_uses_its_own_spread_and_the_score_is_the_rms() -> None:
    ref = mpr.REFERENCE["TDWR"]
    below = ref["reflectivity"].mean - 2 * ref["reflectivity"].sd_below
    above = ref["spectrum_width"].mean + 1 * ref["spectrum_width"].sd_above
    result = mpr.score({"reflectivity": below, "spectrum_width": above}, "TDWR")
    assert result is not None
    assert result.moments["reflectivity"].z == pytest.approx(-2.0)
    assert result.moments["spectrum_width"].z == pytest.approx(1.0)
    assert result.score == pytest.approx(math.sqrt((4 + 1) / 2))
    assert not result.outside  # 1.58 < 1.85


def test_tdwr_uses_only_reflectivity_and_spectrum_width() -> None:
    values = {"reflectivity": -14.0, "differential_reflectivity": 9.0, "velocity": 40.0}
    result = mpr.score(values, "TDWR")
    assert result is not None and set(result.moments) == {"reflectivity"}
    assert mpr.score({"velocity": 1.0}, "NEXRAD") is None  # velocity is never used


def test_far_from_a_fall_is_outside() -> None:
    result = mpr.score({"reflectivity": 40.0, "correlation_coefficient": 0.3}, "NEXRAD")
    assert result is not None and result.outside and result.score > mpr.THRESHOLD["NEXRAD"]


def test_differential_phase_wraps() -> None:
    mean = mpr.REFERENCE["NEXRAD"]["differential_phase"].mean
    near = mpr.score({"differential_phase": (mean - 10 + 360) % 360}, "NEXRAD")
    assert near is not None
    assert near.moments["differential_phase"].z == pytest.approx(
        -10 / mpr.REFERENCE["NEXRAD"]["differential_phase"].sd_below
    )
    north = mpr.circular_mean_deg([350.0, 10.0])
    assert north is not None and abs(mpr.deviation("differential_phase", north, 0.0)) < 1e-9
    assert mpr.circular_mean_deg([]) is None
    assert mpr.deviation("differential_phase", 10.0, 350.0) == pytest.approx(20.0)


def test_blip_values_are_pixel_medians_skipping_blanks() -> None:
    pixels: list[dict[str, Any]] = [
        {"reflectivity": 10.0, "spectrum_width": None, "differential_phase": 350.0},
        {"reflectivity": 20.0, "spectrum_width": 3.0, "differential_phase": 10.0},
        {"reflectivity": 40.0, "spectrum_width": float("nan")},
    ]
    values = mpr.blip_values(pixels)
    assert values["reflectivity"] == 20.0 and values["spectrum_width"] == 3.0
    assert abs(mpr.deviation("differential_phase", values["differential_phase"], 0.0)) < 1e-9
    assert "correlation_coefficient" not in values
    assert mpr.score_pixels([], "NEXRAD") is None


def test_the_golden_sweep_carries_the_score_hel_computes() -> None:
    data = _golden("radar_full.json")
    document, warnings = hel.validate(data)
    assert isinstance(document, RadarDocument) and warnings == []
    sweep = document.sweeps[0]
    assert sweep.mpr is not None and sweep.mpr.outside
    computed = mpr.score_pixels(sweep.pixels, "NEXRAD")
    assert computed is not None
    assert sweep.mpr.score == pytest.approx(computed.score, abs=1e-4)
    for name, moment in sweep.mpr.moments.items():
        assert moment.value == pytest.approx(computed.moments[name].value, abs=1e-4)
        assert moment.z == pytest.approx(computed.moments[name].z, abs=1e-4)


def test_radar_1_4_validates_the_block_and_older_files_still_load() -> None:
    data = _golden("radar_full.json")
    data["sweeps"][0]["mpr"]["radar_type"] = "DWD"
    with pytest.raises(ContractValidationError, match="radar_type"):
        hel.validate(data)
    data = _golden("radar_full.json")
    data["sweeps"][0]["mpr"]["moments"] = {}
    with pytest.raises(ContractValidationError, match="moments"):
        hel.validate(data)
    old, _ = hel.validate(_golden("radar_minimal.json"))
    assert isinstance(old, RadarDocument) and old.sweeps[0].mpr is None
    assert hel.CONTRACT_VERSIONS["hel.radar"] == "1.4"
