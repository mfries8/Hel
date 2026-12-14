"""The seismo-acoustic contract (``hel.seismo``): Loki's ``seismo.json``.

Loki writes ``seismo.json``: the seismic and infrasound evidence for a fall,
the bolide trajectory it reconstructs from that evidence, and everything it
looked up along the way. Fenrir reads it to show Loki's trajectory beside its
own radar fit (Fenrir D22); Loki never feeds Fenrir's fit automatically.

This module adopts Loki's own contract, version 1.1.0, field for field
(decision D26). Two things differ from Loki's copy:

- the Hel header (``contract``, ``contract_version`` "1.1"). Loki's own
  ``schema_version`` ("1.1.0") is still accepted as a deprecated alias until
  Loki writes the Hel header itself;
- unknown fields are kept instead of rejected, per the Hel reader rule.

``source_event.luminous_end`` keeps Loki's own form (with ``speed_mps``)
rather than ``hel.event``'s; aligning it is a MAJOR change, left to Loki's
adoption of Hel.

Conventions (``docs/CONVENTIONS.md``): times are UTC ending in ``Z``;
distances and altitudes are metres, altitude above mean sea level; azimuth is
the direction of motion, degrees clockwise from north.

The human reference for every field is Loki's ``docs/seismo-contract.md``.
Each field's description here is taken from it (H-016); those of the
free-form blocks (``residual_summary``, ``diagnostics``,
``comparison_to_prior``, ``velocity.params``) list the keys Loki writes
(``loki.inversion.solve``).
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import Field, field_validator, model_validator

from hel._base import HelModel, UtcDatetime, check_contract_version

CONTRACT = "hel.seismo"
CONTRACT_VERSION = "1.1"
SUPPORTED_MAJOR = 1
# The version string Loki itself writes in ``schema_version``.
LOKI_SCHEMA_VERSION = "1.1.0"

PhaseKind = Literal[
    "ballistic",
    "fragmentation",
    "airwave-direct",
    "air-coupled-rayleigh",
    "unknown",
]
PathType = Literal["direct", "tropospheric", "stratospheric", "thermospheric", "unknown"]
ResponseStatus = Literal["removed", "nominal", "none"]
MetadataQuality = Literal["ok", "suspect", "missing"]
ReviewStatus = Literal["approved", "rejected", "auto", "pending"]
StationRole = Literal["used", "rejected", "no_data", "not_evaluated"]
TrackSegment = Literal["constrained", "extrapolated"]
Regime = Literal["front", "broadside", "back"]

# Descriptions shared by many fields.
_LAT = "Latitude, decimal degrees, WGS84."
_LON = "Longitude, decimal degrees, WGS84, in [-180, 180]."
_ALT = "Altitude above mean sea level, metres."
_TIME = "Time, UTC."
_SHA = "SHA-256 hash of the file, hex."
_BYTES = "The file's size, bytes."


# --- Source event and provenance --------------------------------------------------


class SeismoLuminousEnd(HelModel):
    """Loki's form of the luminous-flight end (the inversion prior)."""

    time_utc: UtcDatetime = Field(description="Time of the luminous-flight end, UTC.")
    lat: float = Field(ge=-90.0, le=90.0, description=_LAT)
    lon: float = Field(ge=-180.0, le=180.0, description=_LON)
    altitude_m: float = Field(gt=0.0, description="Altitude above mean sea level, metres.")
    speed_mps: float = Field(gt=0.0, description="Speed at the luminous-flight end, m/s.")
    azimuth_deg: float = Field(
        ge=0.0, le=360.0, description="Direction of travel, degrees clockwise from north."
    )
    declination_deg: float = Field(ge=0.0, le=90.0, description="Degrees below horizontal.")


class SeismoTrajectoryPoint(HelModel):
    """One point of an optional luminous trajectory, in Loki's form."""

    time_utc: UtcDatetime = Field(description=_TIME)
    lat: float = Field(ge=-90.0, le=90.0, description=_LAT)
    lon: float = Field(ge=-180.0, le=180.0, description=_LON)
    altitude_m: float = Field(gt=0.0, description="Altitude above mean sea level, metres.")
    speed_mps: float | None = Field(default=None, gt=0.0, description="Speed, m/s.")


class SoftwareInfo(HelModel):
    """Software versions that affect the result, for reproducibility."""

    python: str | None = Field(default=None, description="Python version Loki ran under.")
    platform: str | None = Field(default=None, description="Operating system and machine.")
    packages: dict[str, str] = Field(
        default_factory=dict,
        description="Version of each package that affects the result (numpy, obspy, ...).",
    )


class RunInfo(HelModel):
    """What is needed to reproduce the Loki run."""

    invocation: str | None = Field(default=None, description="The command line Loki ran.")
    rng_seed: int | None = Field(
        default=None, description="Random-number seed of the run (the Monte Carlo resample)."
    )
    stage_timestamps: dict[str, str] = Field(
        default_factory=dict, description="When each stage ran, by stage name (UTC)."
    )
    config: dict[str, Any] = Field(
        default_factory=dict, description="Each stage's configuration, by stage name."
    )


class ManifestEntry(HelModel):
    """One file of the ``Loki_output/`` bundle, with its integrity hash."""

    relative_path: str = Field(description="The file's path inside Loki_output/.")
    role: str = Field(description="What the file is (waveform, response, cache, sidecar, ...).")
    sha256: str = Field(description=_SHA)
    bytes: int = Field(ge=0, description=_BYTES)
    media_type: str | None = Field(default=None, description="The file's media type.")


class SourceEvent(HelModel):
    """The ``event.json`` prior Loki started from."""

    luminous_end: SeismoLuminousEnd = Field(
        description="The luminous-flight end from event.json: the solve's prior."
    )
    luminous_start: SeismoLuminousEnd | None = Field(
        default=None, description="The luminous-flight start from event.json, when recorded."
    )
    luminous_trajectory: list[SeismoTrajectoryPoint] | None = Field(
        default=None, description="The luminous trajectory from event.json, when recorded."
    )
    priors_used: list[str] = Field(
        default_factory=list,
        description="The prior's fields held fixed in the solve (the others were left free).",
    )
    sigmas: dict[str, float] = Field(
        default_factory=dict, description="Each prior field's 1-sigma, in that field's units."
    )
    raw: dict[str, Any] = Field(default_factory=dict, description="event.json, verbatim.")
    raw_sha256: str | None = Field(default=None, description="SHA-256 hash of event.json, hex.")


class Provenance(HelModel):
    """What Loki looked up: data centres, atmosphere and ray tracing."""

    fdsn: dict[str, Any] | None = Field(
        default=None,
        description="The seismic data centres asked (name, URL, server version), the query "
        "(centre, radius, channels, time window) and each centre's station count.",
    )
    atmosphere: dict[str, Any] | None = Field(
        default=None,
        description="The atmosphere used: the embedded profile on the 0-150 km grid "
        "(altitude, temperature, pressure, density, winds, sound speed), and the ERA5, "
        "NRLMSIS and wind models it was built from.",
    )
    ray_tracer: dict[str, Any] | None = Field(
        default=None,
        description="The acoustic ray tracer, its configuration and ray table, and each used "
        "station's chosen ray (path type, travel time, range, celerity, turning height, "
        "back-azimuth).",
    )
    run_config: dict[str, Any] = Field(default_factory=dict, description="The run's settings.")


# --- Stations ------------------------------------------------------------------


class ChannelDetail(HelModel):
    """Metadata for one recording channel."""

    channel: str = Field(description="SEED channel code (e.g. 'HHZ').")
    location: str = Field(default="", description="SEED location code.")
    sample_rate_hz: float | None = Field(default=None, description="Sample rate, Hz.")
    orientation_azimuth_deg: float | None = Field(
        default=None, description="Sensor axis azimuth, degrees clockwise from north."
    )
    orientation_dip_deg: float | None = Field(
        default=None, description="Sensor axis dip, degrees below horizontal."
    )
    gain: float | None = Field(default=None, description="Overall sensitivity (gain).")
    epoch_start: str | None = Field(default=None, description="Start of the metadata epoch.")
    epoch_end: str | None = Field(default=None, description="End of the metadata epoch.")


class WaveformFile(HelModel):
    """A raw waveform file in the bundle."""

    path: str = Field(description="The file's path inside Loki_output/.")
    sha256: str | None = Field(default=None, description=_SHA)
    bytes: int | None = Field(default=None, description=_BYTES)
    format: str = Field(default="MSEED", description="File format (MiniSEED).")
    actual_start: str | None = Field(default=None, description="Start of the data, UTC.")
    actual_end: str | None = Field(default=None, description="End of the data, UTC.")
    npts: int | None = Field(default=None, description="Number of samples.")
    sample_rate_hz: float | None = Field(default=None, description="Sample rate, Hz.")
    gap_count: int = Field(default=0, description="Gaps in the data.")
    requested_window: tuple[str, str] | None = Field(
        default=None, description="The time window requested, start and end, UTC."
    )


class Instrument(HelModel):
    """The station's instrument and its response status."""

    model: str | None = Field(default=None, description="Instrument model.")
    channels: list[str] = Field(default_factory=list, description="Channels recorded.")
    response_status: ResponseStatus = Field(
        default="none",
        description="Instrument response: removed (data in physical units), nominal (a "
        "nominal gain applied) or none.",
    )
    metadata_quality: MetadataQuality = Field(
        default="missing", description="Quality of the station metadata: ok, suspect or missing."
    )


class StationAspect(HelModel):
    """Where a station sits relative to the fireball before the solve.

    ``front`` is ahead of the fireball, ``broadside`` beside it, ``back``
    behind it; ``borderline`` when the label changes within the assumed
    azimuth tolerance.
    """

    regime: Regime = Field(
        description="Where the station sits relative to the fireball: front (ahead), "
        "broadside (beside) or back (behind); what its waveform should look like."
    )
    aspect_deg: float = Field(
        ge=0.0,
        le=180.0,
        description="Angle between the direction of motion and the direction from the "
        "terminus to the station, degrees.",
    )
    borderline: bool = Field(
        default=False,
        description="Whether the regime changes within ±30° of event.json's azimuth.",
    )


class SeismoStation(HelModel):
    """One discovered seismic or infrasound station."""

    id: str = Field(description="Station id, NET.STA.")
    network: str = Field(description="Network code.")
    station: str = Field(description="Station code.")
    location: str = Field(default="", description="SEED location code.")
    lat: float = Field(ge=-90.0, le=90.0, description=_LAT)
    lon: float = Field(ge=-180.0, le=180.0, description=_LON)
    elevation_m: float = Field(default=0.0, description="Elevation above mean sea level, metres.")
    site_name: str | None = Field(default=None, description="The station's site name.")
    instrument: Instrument = Field(
        default_factory=Instrument, description="The station's instrument."
    )
    channels_detail: list[ChannelDetail] = Field(
        default_factory=list, description="Each channel's metadata."
    )
    role: StationRole = Field(
        default="not_evaluated",
        description="The station's part in the solve: used, rejected, no_data or not_evaluated.",
    )
    distance_km: float | None = Field(
        default=None, description="Distance from event.json's luminous-flight end, km."
    )
    azimuth_deg: float | None = Field(
        default=None,
        description="Direction from event.json's luminous-flight end to the station, degrees "
        "clockwise from north.",
    )
    distance_to_trajectory_km: float | None = Field(
        default=None, description="Distance to the solved trajectory, km."
    )
    distance_to_ground_track_km: float | None = Field(
        default=None, description="Distance to the solved trajectory's ground track, km."
    )
    waveform_files: dict[str, WaveformFile | str] = Field(
        default_factory=dict, description="Each channel's raw waveform file."
    )
    stationxml_file: dict[str, Any] | None = Field(
        default=None, description="The station's StationXML response file (path, sha256)."
    )
    noise: dict[str, Any] | None = Field(
        default=None, description="Pre-event noise: its RMS and frequency band."
    )
    usable: bool = Field(default=True, description="Whether the station's data can be used.")
    exclusion_reason: str | None = Field(
        default=None, description="Why the station was left out, when it was."
    )
    aspect: StationAspect | None = Field(
        default=None,
        description="Where the station sits relative to the fireball, set before the solve "
        "from event.json's terminus and azimuth.",
    )


# --- Picks ----------------------------------------------------------------------


class Detector(HelModel):
    """The automatic detector's verdict on a pick."""

    confidence: float = Field(
        ge=0.0, le=1.0, description="The detector's confidence in the arrival, 0 to 1."
    )
    method: str = Field(default="", description="The detection method.")
    features: dict[str, Any] = Field(
        default_factory=dict, description="The features the detector computed."
    )


class Review(HelModel):
    """The analyst's review of a pick."""

    status: ReviewStatus = Field(
        default="pending", description="Review decision: approved, rejected, auto or pending."
    )
    reviewer: str | None = Field(default=None, description="Who reviewed the pick.")
    reviewed_utc: UtcDatetime | None = Field(default=None, description="When, UTC.")
    notes: str | None = Field(default=None, description="The reviewer's notes.")


class PointTime(HelModel):
    """A point in space and (optionally) time."""

    lat: float = Field(ge=-90.0, le=90.0, description=_LAT)
    lon: float = Field(ge=-180.0, le=180.0, description=_LON)
    alt_m: float = Field(description="Altitude above mean sea level, metres.")
    time_utc: UtcDatetime | None = Field(default=None, description=_TIME)


class PickPrediction(HelModel):
    """What the solved trajectory predicts for one pick.

    Set as a placeholder when the review is applied (``source_point`` a copy
    of event.json's terminus) and replaced by the station's own prediction
    once a solve succeeds.
    """

    time_utc: UtcDatetime | None = Field(default=None, description="Predicted arrival, UTC.")
    residual_s: float | None = Field(
        default=None, description="Observed minus predicted arrival time, s."
    )
    celerity_mps: float | None = Field(
        default=None,
        description="Celerity of the predicted path: ground distance over travel time, m/s.",
    )
    source_point: PointTime | None = Field(
        default=None,
        description="Where on the solved trajectory the arrival was released (the point "
        "that explains the station's arrival in the least travel time).",
    )
    turning_height_m: float | None = Field(
        default=None, description="Highest altitude the acoustic ray reaches, metres."
    )
    ground_distance_m: float | None = Field(
        default=None,
        ge=0.0,
        description="Horizontal distance from the station to the release point, metres.",
    )
    slant_distance_m: float | None = Field(
        default=None,
        ge=0.0,
        description="Straight-line (3-D) distance from the station to the release point, "
        "metres; set only when the release altitude is ray-traced.",
    )
    path_type: str | None = Field(
        default=None,
        description="The ray tracer's path type; 'none' when the ray table had no entry, so "
        "the release altitude is rough and only the ground distance is reliable.",
    )


class Pick(HelModel):
    """One approved arrival used in the solve."""

    pick_id: str = Field(
        description="Pick id; a fragmentation pulse's is the trace's id with ':frag', "
        "':frag2', ... added."
    )
    station_id: str = Field(description="The station's id, NET.STA.")
    channels: list[str] = Field(default_factory=list, description="Channels picked.")
    phase: PhaseKind = Field(
        default="unknown",
        description="Arrival kind: ballistic, fragmentation, airwave-direct, "
        "air-coupled-rayleigh or unknown.",
    )
    path_type: PathType = Field(
        default="unknown",
        description="Acoustic path: direct, tropospheric, stratospheric, thermospheric or unknown.",
    )
    time_utc: UtcDatetime = Field(description="Arrival time, UTC.")
    time_uncertainty_s: float = Field(ge=0.0, description="Arrival time's 1-sigma, s.")
    back_azimuth_deg: float | None = Field(
        default=None,
        ge=0.0,
        le=360.0,
        description="Direction the arrival came from, degrees clockwise from north.",
    )
    back_azimuth_uncertainty_deg: float | None = Field(
        default=None, ge=0.0, description="Back-azimuth's 1-sigma, degrees."
    )
    back_azimuth_ambiguous: bool | None = Field(
        default=None,
        description="Whether the back-azimuth's 180° sense could not be resolved; the solve "
        "then uses only the arrival time.",
    )
    incidence_deg: float | None = Field(
        default=None, ge=0.0, le=180.0, description="Incidence angle, degrees from vertical."
    )
    incidence_uncertainty_deg: float | None = Field(
        default=None, ge=0.0, description="Incidence angle's 1-sigma, degrees."
    )
    rectilinearity: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="How linear the particle motion is, 0 to 1 (1: linear).",
    )
    amplitude: float | None = Field(default=None, description="Peak amplitude, in amplitude_unit.")
    amplitude_unit: str | None = Field(default=None, description="The amplitude's unit.")
    dominant_freq_hz: float | None = Field(
        default=None, ge=0.0, description="Dominant frequency, Hz."
    )
    snr_db: float | None = Field(default=None, description="Signal-to-noise ratio, dB.")
    detector: Detector = Field(description="The automatic detector's verdict.")
    review: Review = Field(default_factory=Review, description="The analyst's review.")
    predicted: PickPrediction | None = Field(
        default=None, description="What the solved trajectory predicts for this pick."
    )
    associated_source: str | None = Field(
        default=None,
        description="What the pick supports: 'trajectory', or a fragmentation's id.",
    )


# --- Solution -------------------------------------------------------------------


class Velocity(HelModel):
    """Speed at the reference point and the deceleration model."""

    at_reference_mps: float = Field(gt=0.0, description="Speed at the reference point, m/s.")
    deceleration_model: str = Field(
        default="none", description="Deceleration model: none, linear or quadratic-drag."
    )
    params: dict[str, Any] = Field(
        default_factory=dict,
        description="The model's parameters: decel, the constant deceleration (m/s², linear) "
        "or the drag coefficient (1/m, quadratic-drag).",
    )


class PathSample(HelModel):
    """One sample along the solved trajectory."""

    t_utc: UtcDatetime = Field(description=_TIME)
    lat: float = Field(ge=-90.0, le=90.0, description=_LAT)
    lon: float = Field(ge=-180.0, le=180.0, description=_LON)
    alt_m: float = Field(description=_ALT)
    velocity_mps: float | None = Field(default=None, description="Speed, m/s.")
    mach: float | None = Field(default=None, description="Mach number.")


class AltitudeMarker(HelModel):
    """A fixed-altitude waypoint (20/30/40/50 km) along the solved trajectory."""

    altitude_km: float = Field(ge=0.0, description="The marker's altitude (20 to 50), km.")
    lat: float = Field(ge=-90.0, le=90.0, description=_LAT)
    lon: float = Field(ge=-180.0, le=180.0, description=_LON)
    alt_m: float = Field(description=_ALT)
    time_utc: UtcDatetime | None = Field(default=None, description=_TIME)
    velocity_mps: float | None = Field(default=None, description="Speed, m/s.")
    extrapolated: bool = Field(
        default=False,
        description="Whether the point lies past the data-constrained segment.",
    )


class DarkFlightTerminus(HelModel):
    """Where a fragment of one mass slows to the dark-flight target speed.

    Loki reports these per mass as alternative starting points for Fenrir's
    coarse scan when the true fragment mass is unknown.
    """

    mass_kg: float = Field(gt=0.0, description="The assumed fragment mass, kg.")
    lat: float = Field(ge=-90.0, le=90.0, description=_LAT)
    lon: float = Field(ge=-180.0, le=180.0, description=_LON)
    alt_m: float = Field(description=_ALT)
    time_utc: UtcDatetime | None = Field(default=None, description=_TIME)
    velocity_mps: float | None = Field(default=None, description="Speed there, m/s.")
    extrapolated: bool = Field(
        default=True,
        description="Whether the point comes from the ballistic model, past the "
        "data-constrained segment (always, for these).",
    )


class TrajectoryUncertainty(HelModel):
    """Uncertainty of the solved trajectory.

    ``radiant_sigma_deg`` is the azimuth component only, despite its name
    (kept for compatibility with Loki).
    """

    method: str = Field(default="monte-carlo", description="How the uncertainty was found.")
    n_samples: int | None = Field(default=None, description="Monte Carlo samples.")
    param_names: list[str] = Field(
        default_factory=list, description="The solved parameters, in covariance order."
    )
    param_covariance: list[list[float]] = Field(
        default_factory=list, description="The parameters' covariance, in their units."
    )
    ground_track_sigma_m: list[float] = Field(
        default_factory=list,
        description="Horizontal 1-sigma along the constrained ground track, metres.",
    )
    radiant_sigma_deg: float | None = Field(
        default=None, description="Travel azimuth's 1-sigma, degrees (azimuth only)."
    )
    declination_sigma_deg: float | None = Field(
        default=None, description="Declination's 1-sigma, degrees."
    )
    velocity_sigma_mps: float | None = Field(default=None, description="Speed's 1-sigma, m/s.")
    ensemble: list[dict[str, Any]] = Field(
        default_factory=list, description="The Monte Carlo samples (when not in a sidecar)."
    )
    ensemble_file: str | None = Field(
        default=None, description="The sidecar file holding the Monte Carlo samples."
    )


class Trajectory(HelModel):
    """The solved bolide trajectory."""

    model: str = Field(
        default="constrained-line-with-deceleration", description="The trajectory model."
    )
    reference_point: PointTime = Field(description="The trajectory's reference point.")
    travel_azimuth_deg: float = Field(
        ge=0.0, le=360.0, description="Direction of travel, degrees clockwise from north."
    )
    travel_elevation_deg: float = Field(
        ge=-90.0,
        le=90.0,
        description="Angle of travel above horizontal, degrees (negative when descending).",
    )
    travel_declination_deg: float | None = Field(
        default=None,
        ge=0.0,
        le=90.0,
        description="Angle of travel below horizontal, degrees (0 horizontal, 90 vertical); "
        "the negative of the elevation.",
    )
    velocity: Velocity = Field(description="Speed and deceleration.")
    constrained_altitude_range_m: tuple[float, float] = Field(
        description="Altitudes the data resolve, low and high, metres above mean sea level; "
        "the rest is extrapolated."
    )
    endpoints: dict[str, PointTime] = Field(
        default_factory=dict, description="The trajectory's ends (upper and lower)."
    )
    path_samples: list[PathSample] = Field(
        default_factory=list, description="Samples along the trajectory."
    )
    uncertainty: TrajectoryUncertainty = Field(
        default_factory=TrajectoryUncertainty, description="The trajectory's uncertainty."
    )
    dark_flight_speed_mps: float | None = Field(
        default=None,
        ge=0.0,
        description="The target speed of the Dark Flight Terminus, m/s (3000 by default).",
    )
    dark_flight_speed_point: PointTime | None = Field(
        default=None,
        description="Dark Flight Terminus: where the object slows to the target speed; "
        "absent when even the ballistic model never reaches it.",
    )
    dark_flight_speed_point_extrapolated: bool | None = Field(
        default=None,
        description="Whether the Dark Flight Terminus comes from the ballistic model (past "
        "the data-constrained segment) rather than the fitted deceleration.",
    )
    altitude_markers: list[AltitudeMarker] = Field(
        default_factory=list, description="Points at 20, 30, 40 and 50 km altitude."
    )
    dark_flight_termini: list[DarkFlightTerminus] = Field(
        default_factory=list,
        description="The Dark Flight Terminus for each assumed fragment mass; only when the "
        "main one came from the ballistic model.",
    )
    azimuth_at_bound: bool = Field(
        default=False,
        description="Whether the fitted azimuth is pinned at its search bound (±4 sigma from "
        "the prior): the data disagree with the prior.",
    )
    declination_at_bound: bool = Field(
        default=False,
        description="Whether the fitted declination is pinned at its search bound (±4 sigma "
        "from the prior): the data disagree with the prior.",
    )

    @model_validator(mode="after")
    def _backfill_declination(self) -> Trajectory:
        # Files written before travel_declination_deg existed get it from the
        # elevation angle, exactly as Loki does when it loads them.
        if self.travel_declination_deg is None:
            self.travel_declination_deg = min(max(-self.travel_elevation_deg, 0.0), 90.0)
        return self


class Ellipse(HelModel):
    """A horizontal 1-sigma error ellipse."""

    semi_major_m: float = Field(ge=0.0, description="Semi-major axis, metres.")
    semi_minor_m: float = Field(ge=0.0, description="Semi-minor axis, metres.")
    azimuth_deg: float = Field(
        ge=0.0, le=360.0, description="Semi-major axis direction, degrees clockwise from north."
    )


class FragmentationUncertainty(HelModel):
    """Uncertainty of a located fragmentation."""

    horizontal_sigma_m: float | None = Field(
        default=None, description="Horizontal 1-sigma, metres."
    )
    vertical_sigma_m: float | None = Field(default=None, description="Vertical 1-sigma, metres.")
    time_sigma_s: float | None = Field(default=None, description="Time 1-sigma, s.")
    ellipse: Ellipse | None = Field(
        default=None, description="The horizontal 1-sigma error ellipse."
    )


class Fragmentation(HelModel):
    """One located fragmentation burst."""

    id: str = Field(description="The burst's id.")
    lat: float = Field(ge=-90.0, le=90.0, description=_LAT)
    lon: float = Field(ge=-180.0, le=180.0, description=_LON)
    alt_m: float = Field(description=_ALT)
    time_utc: UtcDatetime = Field(description="Time of the burst, UTC.")
    uncertainty: FragmentationUncertainty = Field(
        default_factory=FragmentationUncertainty, description="The burst's uncertainty."
    )
    supporting_picks: list[str] = Field(
        default_factory=list, description="The picks that locate the burst."
    )
    n_stations: int = Field(default=0, description="Stations behind the supporting picks.")
    confidence: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Confidence in the burst, 0 to 1."
    )
    relative_energy: float | None = Field(
        default=None, ge=0.0, description="Rough energy relative to the other bursts."
    )
    is_terminal: bool = Field(
        default=False,
        description="Whether this is the latest burst solved: the candidate for the "
        "fireball's terminal disruption (the true one may not have been located).",
    )


class GroundTrackPoint(HelModel):
    """One point of the trajectory's ground track."""

    lat: float = Field(ge=-90.0, le=90.0, description=_LAT)
    lon: float = Field(ge=-180.0, le=180.0, description=_LON)
    t_utc: UtcDatetime | None = Field(default=None, description=_TIME)
    alt_m_above: float | None = Field(
        default=None, description="Altitude of the trajectory above this point, metres."
    )
    segment: TrackSegment | None = Field(
        default=None,
        description="constrained (the straight-line fit to the data) or extrapolated (a "
        "simple ballistic integration beyond it).",
    )
    horizontal_sigma_m: float | None = Field(
        default=None,
        ge=0.0,
        description="Horizontal 1-sigma, metres (constrained segment only).",
    )


class Solution(HelModel):
    """Loki's inversion result."""

    converged: bool = Field(default=False, description="Whether the solve converged.")
    method: str = Field(default="", description="The solver.")
    trajectory: Trajectory = Field(description="The solved trajectory.")
    fragmentations: list[Fragmentation] = Field(
        default_factory=list, description="The located fragmentation bursts."
    )
    ground_track: list[GroundTrackPoint] = Field(
        default_factory=list, description="The trajectory's ground track."
    )
    residual_summary: dict[str, Any] = Field(
        default_factory=dict,
        description="The fit's residuals: rms_s (arrival times, s), baz_rms_deg "
        "(back-azimuths, degrees), n_picks_used, n_picks_rejected, n_stations_used, "
        "azimuthal_gap_deg (largest gap in station azimuths, degrees), condition_number "
        "(of the Jacobian; infinite when a direction is undetermined) and linearized_sigma "
        "(1-sigma of azimuth_deg, declination_deg, cross_m and alt_m; null when "
        "unconstrained).",
    )
    diagnostics: dict[str, Any] = Field(
        default_factory=dict,
        description="The solver's diagnostics: rejected_station_ids, dt0_sigma_s (1-sigma of "
        "the timing offset, s), cost (sum of squared weighted residuals) and decel_model.",
    )
    comparison_to_prior: dict[str, Any] | None = Field(
        default=None,
        description="How far Loki moved event.json's luminous-flight end: position_offset_m "
        "(metres), radiant_offset_deg (degrees), speed_delta_mps (solved minus prior, m/s), "
        "dt0_s (the reference time's offset from the prior's, s) and agreement (good: under "
        "3 km and 3°; fair: under 10 km and 8°; else poor).",
    )
    strewn_field_handoff: PointTime | None = Field(
        default=None,
        description="The lowest constrained trajectory point, where a dark-flight model "
        "takes over.",
    )


# --- Wavefronts and the document -----------------------------------------------------


class WavefrontFrame(HelModel):
    """One animation frame of wavefront rings."""

    t_offset_s: float = Field(description="Time after the reference time, s.")
    polygons: list[list[tuple[float, float]]] = Field(
        default_factory=list,
        description="Each point source's first-arriving wavefront ring, as (lon, lat) "
        "vertices, degrees.",
    )


class Wavefronts(HelModel):
    """Optional wavefront animation keyframes."""

    reference_time_utc: UtcDatetime = Field(description="The frames' reference time, UTC.")
    frames: list[WavefrontFrame] = Field(
        default_factory=list, description="The frames (when not in a sidecar)."
    )
    frames_file: str | None = Field(
        default=None, description="The sidecar file holding the frames."
    )


class SeismoDocument(HelModel):
    """A complete ``seismo.json`` file."""

    contract: Literal["hel.seismo"] = Field(description="Contract name; always 'hel.seismo'.")
    contract_version: str = Field(description="Contract version, MAJOR.MINOR (e.g. '1.1').")
    schema_version: str | None = Field(
        default=None, description="Deprecated: Loki's own version string ('1.1.0')."
    )
    event_id: str = Field(description="The event's id.")
    generated_utc: UtcDatetime | None = Field(
        default=None, description="When Loki wrote the file, UTC."
    )
    loki_version: str | None = Field(default=None, description="The Loki version that wrote it.")
    software: SoftwareInfo = Field(
        default_factory=SoftwareInfo, description="Software versions, for reproducibility."
    )
    run: RunInfo = Field(default_factory=RunInfo, description="How to reproduce the run.")
    bundle_manifest: list[ManifestEntry] = Field(
        default_factory=list, description="Every other file of the Loki_output/ bundle."
    )
    source_event: SourceEvent = Field(description="The event.json prior Loki started from.")
    provenance: Provenance = Field(default_factory=Provenance, description="What Loki looked up.")
    stations: list[SeismoStation] = Field(
        default_factory=list, description="Every station discovered, used or not."
    )
    candidates: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Every detection candidate before review, with its features and the "
        "review decision.",
    )
    picks: list[Pick] = Field(
        default_factory=list, description="The approved arrivals used in the solve."
    )
    solution: Solution | None = Field(
        default=None, description="The inversion result; absent until the solve has run."
    )
    wavefronts: Wavefronts | None = Field(
        default=None, description="Wavefront animation keyframes, when asked for."
    )
    geojson: dict[str, Any] = Field(
        default_factory=dict,
        description="A GeoJSON FeatureCollection map view, regenerated from the other fields.",
    )

    @field_validator("contract_version")
    @classmethod
    def _version(cls, value: str) -> str:
        return check_contract_version(CONTRACT, value, SUPPORTED_MAJOR)
