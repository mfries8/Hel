"""The ``event.json`` contract (``hel.event``): what is known about a fall.

An event file describes one meteorite fall as the analyst knows it before any
analysis: where and when the luminous flight ended, optionally where it began,
the assumed meteorite properties, and any recovered meteorites. Fenrir reads
it as the starting point of dark-flight analysis; Loki reads it as the prior
for its trajectory inversion.

Conventions (``docs/CONVENTIONS.md``): times are UTC ending in ``Z``; altitude
is metres above mean sea level; azimuth is the direction of travel in degrees
clockwise from true north; declination is degrees below horizontal.

Version history:

- **1.0** (2026-10-06): first version. Replaces the legacy un-versioned
  layouts (``terminus`` or ``luminous_end`` blocks, with an ambiguous
  ``speed_mps``); ``hel upgrade`` converts them.
- **1.1** (2026-11-29): ``meteorite_properties.classification``, the
  meteorite's published classification (H-012).
- **1.2** (2026-12-04): ``initiation_point``, where a space-debris reentry
  was first located: the start of its track, not the end of luminous flight
  (H-014).
- **1.3** (2026-12-19): ``verified``, a mark that the analyst checked the
  file's values against a source (H-017). Writers must not overwrite a
  verified block without the user's express permission.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, field_validator

from hel._base import HelModel, UtcDatetime, check_contract_version

CONTRACT = "hel.event"
CONTRACT_VERSION = "1.3"
SUPPORTED_MAJOR = 1


class LuminousEnd(HelModel):
    """The end of the luminous (bright) flight: where dark flight begins.

    This is the terminus that dark-flight analysis starts from, and the prior
    that Loki's inversion refines.
    """

    time_utc: UtcDatetime = Field(description="Time of the luminous-flight end (UTC).")
    lat: float = Field(ge=-90.0, le=90.0, description="Latitude, degrees north (WGS84).")
    lon: float = Field(ge=-180.0, le=180.0, description="Longitude, degrees east (WGS84).")
    altitude_m: float = Field(gt=0.0, description="Altitude above mean sea level, metres.")
    terminus_speed_mps: float = Field(
        gt=0.0,
        description=(
            "Speed at the luminous-flight end, m/s. Often an assumed value "
            "(conventionally 3000 m/s) rather than a measurement."
        ),
    )
    azimuth_deg: float = Field(
        ge=0.0,
        le=360.0,
        description=(
            "Direction of travel, degrees clockwise from true north (not the "
            "radiant direction, which differs by 180 degrees)."
        ),
    )
    declination_deg: float = Field(
        ge=0.0, le=90.0, description="Trajectory angle below horizontal, degrees (90 = vertical)."
    )


class LuminousStart(HelModel):
    """The beginning of the luminous flight, when it was observed."""

    time_utc: UtcDatetime = Field(description="Time of the luminous-flight start (UTC).")
    lat: float = Field(ge=-90.0, le=90.0, description="Latitude, degrees north (WGS84).")
    lon: float = Field(ge=-180.0, le=180.0, description="Longitude, degrees east (WGS84).")
    altitude_m: float = Field(gt=0.0, description="Altitude above mean sea level, metres.")
    entry_speed_mps: float | None = Field(
        default=None, gt=0.0, description="Speed at the luminous-flight start, m/s."
    )
    azimuth_deg: float | None = Field(
        default=None,
        ge=0.0,
        le=360.0,
        description="Direction of travel, degrees clockwise from true north.",
    )
    declination_deg: float | None = Field(
        default=None, ge=0.0, le=90.0, description="Trajectory angle below horizontal, degrees."
    )


class InitiationPoint(HelModel):
    """Where a space-debris reentry was first located: the start of its track.

    A debris event's known point is where the reentry was first seen, and the
    debris travels on down-range of it, so it is not a luminous-flight end
    (1.2). Readers that model debris (Loki-SpaceDebris, Fenrir-SpaceDebris)
    take this point as the track's start. ``luminous_end`` stays required in
    1.x, so a debris file also carries it for readers that predate this block.
    """

    time_utc: UtcDatetime = Field(description="Time the reentry was first located (UTC).")
    lat: float = Field(ge=-90.0, le=90.0, description="Latitude, degrees north (WGS84).")
    lon: float = Field(ge=-180.0, le=180.0, description="Longitude, degrees east (WGS84).")
    altitude_m: float = Field(gt=0.0, description="Altitude above mean sea level, metres.")
    initiation_speed_mps: float = Field(
        gt=0.0,
        description=(
            "Speed at the initiation point, m/s. For a reentry this is usually "
            "the orbital (inertial) speed, about 7800 m/s."
        ),
    )
    azimuth_deg: float = Field(
        ge=0.0,
        le=360.0,
        description="Direction of travel, degrees clockwise from true north.",
    )
    declination_deg: float = Field(
        ge=0.0, le=90.0, description="Trajectory angle below horizontal, degrees."
    )


class TrajectoryPoint(HelModel):
    """One observed point on the luminous trajectory."""

    time_utc: UtcDatetime = Field(description="Time at this point (UTC).")
    lat: float = Field(ge=-90.0, le=90.0, description="Latitude, degrees north (WGS84).")
    lon: float = Field(ge=-180.0, le=180.0, description="Longitude, degrees east (WGS84).")
    altitude_m: float = Field(gt=0.0, description="Altitude above mean sea level, metres.")
    speed_mps: float | None = Field(
        default=None, gt=0.0, description="Speed at this point along the trajectory, m/s."
    )


class MeteoriteProperties(HelModel):
    """Assumed or known properties of the meteoroid and its fragments."""

    density_kg_m3: float | None = Field(
        default=None, gt=0.0, description="Bulk density used for analysis, kg/m^3."
    )
    density_mode: Literal["literature", "known", "unknown"] | None = Field(
        default=None,
        description=(
            "Where density_kg_m3 comes from: 'known' (measured on recovered "
            "meteorites), 'literature' (a class average), or 'unknown' (a default)."
        ),
    )
    k2_factor: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Dielectric factor |K|^2 used for radar reflectivity (dimensionless).",
    )
    shape_factor: float | None = Field(
        default=None,
        gt=0.0,
        description="Shape factor A = area / volume^(2/3) (dimensionless; global value).",
    )
    pre_atmospheric_mass_kg: float | None = Field(
        default=None, gt=0.0, description="Estimated pre-atmospheric mass, kg."
    )
    solved_density_kg_m3: float | None = Field(
        default=None,
        gt=0.0,
        description="Density solved by a previous analysis, kg/m^3. A result, not an input.",
    )
    toughness_index: float | None = Field(
        default=None, description="Toughness index from a previous analysis (dimensionless)."
    )
    classification: str | None = Field(
        default=None,
        min_length=1,
        description=(
            "The meteorite's classification, as published (e.g. 'H5', 'L6', 'CM2', "
            "'LL3-6') (1.1). Absent when not yet classified."
        ),
    )


class Find(HelModel):
    """One recovered meteorite."""

    lat: float = Field(ge=-90.0, le=90.0, description="Latitude, degrees north (WGS84).")
    lon: float = Field(ge=-180.0, le=180.0, description="Longitude, degrees east (WGS84).")
    mass_kg: float = Field(ge=0.0, description="Recovered mass, kg.")


# The blocks a verified mark may cover: the event's own values, not its header.
VERIFIABLE_FIELDS = (
    "luminous_end",
    "initiation_point",
    "luminous_start",
    "luminous_trajectory",
    "entry_speed_mps",
    "meteorite_properties",
    "mass_lost_pct",
    "radar_duration_s",
    "radar_duration_nexrad_s",
    "tnt_equivalent_kt",
    "finds",
)


class Verified(HelModel):
    """The analyst's mark that the file's values were checked against a source (1.3).

    A writer that would change a covered block (for example, writing a
    fitted terminus over ``luminous_end``) must not do so without the user's
    express permission, and must remove the mark when it does: the values are
    then no longer the verified ones. The previous file keeps the mark.
    """

    by: str = Field(min_length=1, description="Who checked the values.")
    verified_utc: UtcDatetime = Field(description="When they were checked (UTC).")
    source: str = Field(
        min_length=1,
        description="What they were checked against: a paper, a catalogue entry, a data set.",
    )
    fields: list[str] = Field(
        min_length=1,
        description=(
            "The top-level blocks the mark covers, by their contract names "
            "(e.g. 'luminous_end'; a legacy 'terminus' block is 'luminous_end')."
        ),
    )
    note: str | None = Field(default=None, description="Anything else about the check.")

    @field_validator("fields")
    @classmethod
    def _fields(cls, value: list[str]) -> list[str]:
        unknown = [name for name in value if name not in VERIFIABLE_FIELDS]
        if unknown:
            raise ValueError(
                f"verified.fields: {', '.join(unknown)} not one of {', '.join(VERIFIABLE_FIELDS)}"
            )
        return value


class EventDocument(HelModel):
    """A complete ``event.json`` file."""

    contract: Literal["hel.event"] = Field(description="Contract name; always 'hel.event'.")
    contract_version: str = Field(description="Contract version, MAJOR.MINOR (e.g. '1.0').")
    event_id: str = Field(min_length=1, description="Short identifier for the fall.")
    luminous_end: LuminousEnd
    initiation_point: InitiationPoint | None = Field(
        default=None,
        description=(
            "Space-debris events only (1.2): where the reentry was first located, "
            "the start of the debris track."
        ),
    )
    luminous_start: LuminousStart | None = None
    luminous_trajectory: list[TrajectoryPoint] | None = None
    entry_speed_mps: float | None = Field(
        default=None, gt=0.0, description="Speed at atmospheric entry, m/s."
    )
    meteorite_properties: MeteoriteProperties | None = None
    mass_lost_pct: float | None = Field(
        default=None,
        ge=0.0,
        le=100.0,
        description="Share of the pre-atmospheric mass lost in bright flight, percent.",
    )
    radar_duration_s: float | None = Field(
        default=None,
        ge=0.0,
        description="Time after the terminus over which radar signatures are sought, s.",
    )
    radar_duration_nexrad_s: float | None = Field(
        default=None,
        ge=0.0,
        description="As radar_duration_s, for NEXRAD radars specifically, s.",
    )
    tnt_equivalent_kt: float | None = Field(
        default=None, ge=0.0, description="Energy of the fireball, kilotons of TNT."
    )
    finds: list[Find] | None = Field(
        default=None,
        description=(
            "Recovered meteorites. Absent means not recorded; an empty list means none recovered."
        ),
    )
    verified: Verified | None = Field(
        default=None,
        description=(
            "The analyst's mark that the listed blocks were checked against a source "
            "(1.3). Writers must not overwrite them without the user's express permission."
        ),
    )

    @field_validator("contract_version")
    @classmethod
    def _version(cls, value: str) -> str:
        return check_contract_version(CONTRACT, value, SUPPORTED_MAJOR)

    @field_validator("event_id")
    @classmethod
    def _event_id(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("event_id must not be blank")
        return value
