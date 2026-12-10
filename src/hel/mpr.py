"""The Multi-Parameter Radar score (MPR): how meteorite-like a blip's radar values are.

A blip's value for each radar moment is the median of its pixels' values
(differential phase: their circular mean, as it wraps at 360 degrees). Each
value is compared with the recovered meteorite falls' blips: its distance
from their mean, divided by their standard deviation on that side of the
mean (below or above), is the moment's z. The MPR is the root mean square of
the z values of the moments the blip has: 0 is exactly typical of a
meteorite fall, and larger is less like one. A blip is ``outside`` the
meteorite-fall range when its MPR exceeds the 95th percentile of the
recovered falls' own blips (``THRESHOLD``).

NEXRAD and TDWR are scored against their own references and thresholds
(the maintainer, 2026-12-09): NEXRAD on reflectivity, spectrum width,
differential reflectivity, correlation coefficient and differential phase;
TDWR, which has no dual-polarization moments, on reflectivity and spectrum
width. Radial velocity is not used: it describes the viewing geometry and
the wind, not the target. Other networks have no reference and no MPR.

The reference is frozen here so that a blip's MPR can always be reproduced.
It was computed by Kvasir (K-025, ``kvasir mpr-reference``) on 2026-12-09
from the solved blips of the recovered falls in each fall's default run,
Portales Valley left out (its radar data are untrustworthy, the maintainer,
2026-10-26), each fall weighted equally. A new reference is a new Hel
release (H-015).
"""

from __future__ import annotations

import math
import statistics
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Final, Literal

from hel.radar import MprMoment, MprScore

RadarType = Literal["NEXRAD", "TDWR"]

# The moments each radar type is scored on.
MOMENTS: Final[dict[RadarType, tuple[str, ...]]] = {
    "NEXRAD": (
        "reflectivity",
        "spectrum_width",
        "differential_reflectivity",
        "correlation_coefficient",
        "differential_phase",
    ),
    "TDWR": ("reflectivity", "spectrum_width"),
}

# Moments that are angles, compared by their wrapped difference.
CIRCULAR: Final = frozenset({"differential_phase"})

REFERENCE_NAME: Final = "recovered falls 2026-12-09"


@dataclass(frozen=True)
class MomentReference:
    """The recovered falls' blips for one moment.

    Attributes:
        mean: Their mean, in the moment's unit (``hel.radar.PRODUCTS``); for
            differential phase, the circular mean in degrees.
        sd_below: Root-mean-square distance below the mean of the blips
            below it, same unit.
        sd_above: The same above the mean.
        blips: How many blips had the moment.
        falls: How many falls they came from.
    """

    mean: float
    sd_below: float
    sd_above: float
    blips: int
    falls: int


REFERENCE: Final[dict[RadarType, dict[str, MomentReference]]] = {
    "NEXRAD": {
        "reflectivity": MomentReference(0.5574, 7.2928, 6.2994, 292, 37),
        "spectrum_width": MomentReference(4.6341, 2.0769, 2.9850, 150, 29),
        "differential_reflectivity": MomentReference(0.4258, 1.3377, 2.7327, 157, 23),
        "correlation_coefficient": MomentReference(0.8905, 0.1025, 0.0939, 146, 22),
        "differential_phase": MomentReference(54.4011, 26.4798, 31.9298, 158, 23),
    },
    "TDWR": {
        "reflectivity": MomentReference(-14.3697, 5.5610, 4.5184, 84, 7),
        "spectrum_width": MomentReference(1.9423, 0.7413, 0.8864, 72, 7),
    },
}

# The 95th percentile of the recovered falls' own blips' MPR (each fall
# weighted equally): above it, a blip is outside the meteorite-fall range.
THRESHOLD: Final[dict[RadarType, float]] = {"NEXRAD": 1.8165, "TDWR": 1.8523}


def _value(pixel: object, name: str) -> float | None:
    """A pixel's value of a moment, from a mapping or a model; None if absent."""
    raw = pixel.get(name) if isinstance(pixel, Mapping) else getattr(pixel, name, None)
    if raw is None:
        return None
    number = float(raw)
    return None if math.isnan(number) else number


def circular_mean_deg(angles: Iterable[float]) -> float | None:
    """The circular mean of angles, degrees in [0, 360); None for none."""
    values = [math.radians(a) for a in angles]
    if not values:
        return None
    s = sum(math.sin(a) for a in values)
    c = sum(math.cos(a) for a in values)
    return math.degrees(math.atan2(s, c)) % 360.0


def blip_values(pixels: Iterable[object]) -> dict[str, float]:
    """A blip's value of each moment its pixels have.

    Args:
        pixels: The blip's pixels: ``hel.radar.Pixel`` models or mappings
            with the canonical product names.

    Returns:
        Moment name to value: the pixels' median, or for a circular moment
        their circular mean. Moments no pixel has are left out.
    """
    rows = list(pixels)
    names = {name for moments in MOMENTS.values() for name in moments}
    out: dict[str, float] = {}
    for name in sorted(names):
        values = [v for v in (_value(p, name) for p in rows) if v is not None]
        if not values:
            continue
        if name in CIRCULAR:
            mean = circular_mean_deg(values)
            if mean is not None:
                out[name] = mean
        else:
            out[name] = float(statistics.median(values))
    return out


def deviation(name: str, value: float, mean: float) -> float:
    """The signed distance of a value from the mean (wrapped to ±180° if circular)."""
    difference = value - mean
    if name in CIRCULAR:
        difference = (difference + 180.0) % 360.0 - 180.0
    return difference


def score(values: Mapping[str, float], radar_type: RadarType) -> MprScore | None:
    """A blip's MPR from its moment values.

    Args:
        values: Moment name to the blip's value (``blip_values``); other
            names are ignored.
        radar_type: ``"NEXRAD"`` or ``"TDWR"``: which reference to use.

    Returns:
        The score, its threshold, whether it is outside the meteorite-fall
        range, and each moment's value and z; None when the blip has none of
        the radar type's moments.
    """
    moments: dict[str, MprMoment] = {}
    for name in MOMENTS[radar_type]:
        value = values.get(name)
        if value is None or math.isnan(value):
            continue
        reference = REFERENCE[radar_type][name]
        difference = deviation(name, value, reference.mean)
        spread = reference.sd_below if difference < 0 else reference.sd_above
        moments[name] = MprMoment(value=value, z=difference / spread)
    if not moments:
        return None
    mpr = math.sqrt(sum(m.z**2 for m in moments.values()) / len(moments))
    threshold = THRESHOLD[radar_type]
    return MprScore(
        score=mpr,
        radar_type=radar_type,
        reference=REFERENCE_NAME,
        threshold=threshold,
        outside=mpr > threshold,
        moments=moments,
    )


def score_pixels(pixels: Iterable[object], radar_type: RadarType) -> MprScore | None:
    """A blip's MPR from its pixels (``blip_values`` then ``score``)."""
    return score(blip_values(pixels), radar_type)
