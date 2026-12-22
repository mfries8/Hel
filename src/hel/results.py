"""The results contract (``hel.results``): what Fenrir found for one run.

Fenrir writes one results file per finished run: the fitted terminus, each
radar blip's fragment mass and landing site, the forensics of the solved
masses, and the winds used. Other apps and Fenrir's own frontend read it.

Conventions (``docs/CONVENTIONS.md``): times are UTC ending in ``Z``; azimuth
is the direction of travel in degrees clockwise from true north; declination
is degrees below horizontal. Two choices differ from the input contracts
(Fenrir D28): **every altitude here is height above the WGS84 ellipsoid**
(the input contracts use mean sea level; displays convert back), and every
mass is in **kilograms** (displays show grams below 1000 g).

Version history:

- **1.0** (2026-10-15): first version (H-003, with Fenrir F-011b).
- **1.1** (2026-10-25): the optional ``uncertainty`` section (Level 1
  probability areas, search grid, error tables; H-004, with Fenrir F-025b),
  the search's ``cost`` and ``blips_behind_terminus``, and the
  uncertainty output files.
- **1.2** (2026-10-25): the wind's share of each mass class's landing error
  (``error_table[].wind_share``) and the wind ensemble's record
  (``uncertainty.wind``: the members and each one's re-fit; H-005, with
  Fenrir F-026a).
- **1.3** (2026-10-25): ``excluded``, the radar signatures the analyst
  unticked (``hel.radar`` 1.2 exclusions), which the run did not use
  (H-006, with Fenrir F-027).
- **1.4** (2026-10-26): ``uncertainty.fit_quality.approximate``: why the
  areas are approximate (too few blips to measure the fit's error), or
  absent (H-007, with Fenrir F-029).
- **1.5** (2026-11-16): the decadal series' areas over the whole strewn
  field (``uncertainty.strewn_regions``) and the series' largest mass
  (``uncertainty.largest_mass_kg``), and the easy KMZ
  (``files.easy_kmz``; H-009, with Fenrir F-050 and F-051).
- **1.6** (2026-11-18): ``inputs.search_ranges.*.as_searched``: the range
  is the one searched, clipped at the search's hard limits and with the
  azimuth wrapping through north (H-010, with Fenrir F-064).
- **1.7** (2026-11-29): values Fenrir calculated but did not save (H-011,
  with Fenrir F-065): ``inputs.cosmic_velocity_kms`` and
  ``inputs.density_mode``, ``terminus.at_search_limit``,
  ``search.final_cost``, ``forensics.toughness`` and
  ``forensics.decadal_series``.
- **1.8** (2026-11-29): ``find_match``, how far each recovered meteorite
  lies from where the fitted terminus lands its mass (H-012, with Fenrir
  F-068).
- **2.0** (2026-12-01): MAJOR. Each blip's ``landing_lat``/``landing_lon``
  is the blip-anchored site in every analysis mode (in 1.x, Centerline
  Alignment wrote the site flown from the fitted terminus there), and is
  required; ``radar_corrected_landing_lat``/``_lon`` is renamed
  ``blip_anchored_landing_lat``/``_lon`` (H-013, with Fenrir F-076).
  ``hel upgrade`` converts 1.x files.
- **2.1** (2026-12-22): each regime fit's size and scatter
  (``forensics.rayleigh_fit``/``mie_fit``: ``n_points``,
  ``slope_std_error``, ``rms_log10``), and the slope the Toughness Index
  uses (``forensics.toughness.fit``: ``rayleigh`` or ``power_law``, with
  that fit's ``slope``, ``n_points``, ``rms_log10`` and ``r2``; H-018, with
  Fenrir F-086).
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, field_validator

from hel._base import HelModel, UtcDatetime, check_contract_version

CONTRACT = "hel.results"
CONTRACT_VERSION = "2.1"
SUPPORTED_MAJOR = 2

AnalysisMode = Literal[
    "simple", "algebraic_surrogate", "centerline_alignment", "full_parameter_refinement"
]
BlipStatus = Literal["solved", "before_terminus", "solver_error"]
SearchedValue = Literal["lat", "lon", "altitude", "azimuth", "declination", "speed", "density"]

_ELLIPSOIDAL = "Height above the WGS84 ellipsoid, metres."
_LAT = "Latitude, degrees north (WGS84)."
_LON = "Longitude, degrees east (WGS84)."
_AZIMUTH = (
    "Direction of travel, degrees clockwise from true north (not the radiant "
    "direction, which differs by 180 degrees)."
)
_DECLINATION = "Trajectory angle below horizontal, degrees (90 = vertical)."


class ResultsRunInfo(HelModel):
    """Which run produced the file."""

    run_id: str = Field(min_length=1, description="The run's folder identifier.")
    generated_utc: UtcDatetime = Field(description="When the file was written (UTC).")
    fenrir_version: str = Field(description="Version of Fenrir that wrote the file.")
    analysis_mode: AnalysisMode = Field(
        description=(
            "Fit mode: 'simple' (the entered terminus), 'algebraic_surrogate', "
            "'centerline_alignment', or 'full_parameter_refinement' (all "
            "parameters fitted at once)."
        )
    )
    wind_source: str = Field(description="Wind data used, e.g. 'era5', 'raob' or 'raob_3_avg'.")
    wind_data_flagged: str | None = Field(
        default=None,
        description="Why the wind data were flagged, when the analyst accepted flagged data.",
    )
    seed: int | None = Field(default=None, description="Random seed of the searches.")
    anchor_blip_index: int | None = Field(
        default=None,
        ge=0,
        description="Centerline Alignment's anchor blip, counted among the blips with a mass.",
    )


class SearchRange(HelModel):
    """How one value was searched."""

    centre: float = Field(description="Centre of the search, in the value's unit.")
    half_width: float = Field(
        ge=0.0, description="Searched ± this much, in the value's unit (0 when fixed)."
    )
    fixed: bool = Field(description="True when the value was held fixed.")
    as_searched: bool | None = Field(
        default=None,
        description=(
            "True when centre and half_width are the range actually searched: altitude, "
            "declination and speed clipped at the search's hard limits, and the azimuth "
            "wrapping through north (its ends may lie past 0 or 360 degrees). Absent in "
            "files written before hel.results 1.6 (Fenrir F-064), whose ranges are the "
            "entered centre and half-width, which the search clipped (the azimuth at 0 "
            "and 360 degrees too)."
        ),
    )


class SearchRanges(HelModel):
    """How each value was searched (modes other than Simple)."""

    lat: SearchRange | None = Field(
        default=None, description="North-south position: centre and half-width as UTM northing, m."
    )
    lon: SearchRange | None = Field(
        default=None, description="East-west position: centre and half-width as UTM easting, m."
    )
    altitude: SearchRange | None = Field(default=None, description="Altitude, m (ellipsoidal).")
    azimuth: SearchRange | None = Field(default=None, description="Azimuth, degrees.")
    declination: SearchRange | None = Field(default=None, description="Declination, degrees.")
    speed: SearchRange | None = Field(default=None, description="Terminus speed, m/s.")
    density: SearchRange | None = Field(
        default=None,
        description="Bulk density, kg/m^3 (centre: mid-range; half-width: half the range).",
    )


class AnalysisInputs(HelModel):
    """What the analysis started from: the entered terminus and the material.

    The terminus is the event's, with the run's overrides: the fixed terminus
    in Simple mode, the centre of the search otherwise.
    """

    time_utc: UtcDatetime = Field(description="Terminus time (UTC).")
    lat: float = Field(ge=-90.0, le=90.0, description=_LAT)
    lon: float = Field(ge=-180.0, le=180.0, description=_LON)
    altitude_m: float = Field(description="Terminus altitude. " + _ELLIPSOIDAL)
    terminus_speed_mps: float = Field(gt=0.0, description="Terminus speed, m/s.")
    azimuth_deg: float = Field(ge=0.0, le=360.0, description=_AZIMUTH)
    declination_deg: float = Field(ge=0.0, le=90.0, description=_DECLINATION)
    density_kg_m3: float = Field(gt=0.0, description="Bulk density entered, kg/m^3.")
    k2_factor: float = Field(
        gt=0.0, description="Dielectric factor |K|^2 of the material (dimensionless)."
    )
    shape_factor: float = Field(
        ge=1.0, le=2.0, description="Sphere-to-cube drag blend, 1 (sphere) to 2 (cube)."
    )
    pre_atmospheric_mass_kg: float = Field(gt=0.0, description="Pre-atmospheric mass, kg.")
    mass_lost_pct: float = Field(
        ge=0.0, le=100.0, description="Share of the mass lost in bright flight, percent."
    )
    search_ranges: SearchRanges | None = None
    cosmic_velocity_kms: float | None = Field(
        default=None,
        gt=0.0,
        description="Cosmic (entry) velocity entered, km/s (1.7; the Toughness Index uses it).",
    )
    density_mode: Literal["known", "literature", "unknown"] | None = Field(
        default=None,
        description=(
            "How well the density was known (1.7): 'known' (fixed), 'literature' (searched "
            "within a band about the entered value) or 'unknown' (searched over the full range)."
        ),
    )


class FittedTerminus(HelModel):
    """The fitted terminus: where dark flight begins."""

    time_utc: UtcDatetime = Field(description="Terminus time (UTC; not fitted).")
    lat: float = Field(ge=-90.0, le=90.0, description=_LAT)
    lon: float = Field(ge=-180.0, le=180.0, description=_LON)
    utm_zone: int = Field(ge=1, le=60, description="UTM zone of the fall.")
    utm_northern: bool = Field(description="True for the northern-hemisphere UTM zone.")
    utm_easting_m: float = Field(description="UTM easting of the terminus, metres.")
    utm_northing_m: float = Field(description="UTM northing of the terminus, metres.")
    altitude_m: float = Field(description="Fitted altitude. " + _ELLIPSOIDAL)
    terminus_speed_mps: float = Field(gt=0.0, description="Terminus speed, m/s.")
    azimuth_deg: float = Field(ge=0.0, le=360.0, description=_AZIMUTH)
    declination_deg: float = Field(ge=0.0, le=90.0, description=_DECLINATION)
    density_kg_m3: float = Field(
        gt=0.0,
        description=(
            "Bulk density used for the masses, kg/m^3 (fitted in Full Parameter Refinement)."
        ),
    )
    at_search_edge: list[SearchedValue] = Field(
        description="Searched values that ended within 2% of their range's edge."
    )
    at_search_limit: list[SearchedValue] | None = Field(
        default=None,
        description=(
            "The at_search_edge values whose edge is a hard limit of the search (1.7): "
            "altitude at least 100 m above sea level, declination 0.1-89.9 degrees, speed "
            "100-30000 m/s. Absent in older files."
        ),
    )
    mean_blip_offset_east_m: float | None = Field(
        default=None,
        description=(
            "Mean eastward offset of the blips from where the fitted path "
            "crossed their altitudes, metres."
        ),
    )
    mean_blip_offset_north_m: float | None = Field(
        default=None, description="As mean_blip_offset_east_m, northward, metres."
    )
    offset_lat: float | None = Field(
        default=None,
        ge=-90.0,
        le=90.0,
        description="The terminus moved by the mean offset. " + _LAT,
    )
    offset_lon: float | None = Field(
        default=None,
        ge=-180.0,
        le=180.0,
        description="The terminus moved by the mean offset. " + _LON,
    )


class SearchDiagnostics(HelModel):
    """Full Parameter Refinement's search diagnostics."""

    parameters: list[str] = Field(
        description=(
            "Order of the values in every list below: UTM easting (m), UTM "
            "northing (m), altitude (m), azimuth (deg), declination (deg), "
            "density (kg/m^3), speed (m/s)."
        )
    )
    scout_samples: list[list[float]] = Field(
        description="The Latin-hypercube scout samples, one list per sample, in parameters order."
    )
    scout_costs: list[float] = Field(
        description="Each scout sample's spline cost, m^2 (summed squared misses)."
    )
    sobol_first_order: list[float] = Field(description="First-order Sobol indices of the cost.")
    sobol_total: list[float] = Field(description="Total-order Sobol indices of the cost.")
    sobol_first_order_conf: list[float] | None = Field(
        default=None,
        description=(
            "95% confidence half-widths of sobol_first_order. From an "
            "unseeded bootstrap, so they differ from run to run."
        ),
    )
    sobol_total_conf: list[float] | None = Field(
        default=None, description="As sobol_first_order_conf, for sobol_total."
    )
    cost: Literal["legacy", "direct", "weighted"] | None = Field(
        default=None,
        description=(
            "The search's cost (1.1): 'legacy' (the spline cost), 'direct' (each blip's "
            "nearest mass solved, optionally with blip times) or 'weighted' (in units of "
            "each blip's uncertainty). Absent: legacy."
        ),
    )
    blips_behind_terminus: int | None = Field(
        default=None,
        ge=0,
        description=(
            "Blips lying behind the fitted terminus's direction of travel, horizontally "
            "(1.1): reported, not penalized, by the direct and weighted costs."
        ),
    )
    final_cost: float | None = Field(
        default=None,
        ge=0.0,
        description="The fitted terminus's cost, in scout_costs' units (1.7).",
    )


class RadarSweep(HelModel):
    """One sweep of the radar file."""

    sweep_id: str = Field(description="The blip identifier this sweep gives, e.g. 'KGRR_3_0'.")
    radar: str = Field(description="Radar station identifier.")
    sweep_number: int = Field(description="Sweep number in its volume scan.")
    volume_scan_start_utc: UtcDatetime | None = Field(
        default=None, description="Start of the sweep's volume scan (UTC)."
    )
    sweep_elevation: float | None = Field(
        default=None, description="Antenna elevation above horizontal, degrees."
    )
    selected: bool = Field(description="True when the sweep was used in this run.")


class ReverseDiagnostic(HelModel):
    """A blip's offset carried back to the terminus.

    The fitted mass is flown from the terminus to the blip's altitude; the
    blip's horizontal offset from that crossing, moved to the terminus,
    shows where the terminus would sit to match this blip alone.
    """

    status: str = Field(
        description=(
            "'ok', or why it is missing (e.g. 'missing_mass', 'crossing_state_unavailable')."
        )
    )
    method: str = Field(description="How it was computed, e.g. 'forward_offset_diagnostic'.")
    reference_speed_mps: float = Field(description="Terminus speed used, m/s.")
    lat: float | None = Field(default=None, ge=-90.0, le=90.0, description=_LAT)
    lon: float | None = Field(default=None, ge=-180.0, le=180.0, description=_LON)
    altitude_m: float | None = Field(default=None, description=_ELLIPSOIDAL)
    distance_to_terminus_m: float | None = Field(
        default=None, ge=0.0, description="Horizontal distance from the fitted terminus, metres."
    )
    time_s: float | None = Field(
        default=None, description="Flight time from the terminus to the blip's altitude, s."
    )


class ExcludedSignature(HelModel):
    """A radar signature the analyst unticked, which the run did not use (1.3)."""

    blip_id: str = Field(min_length=1, description="The signature's id, as the blips' ids.")
    radar_name: str = Field(min_length=1, description="Radar station identifier.")
    sweep_number: int = Field(ge=1, description="1-based sweep number.")
    reason: str = Field(description="The ``hel.radar`` exclusion reason.")
    note: str | None = Field(default=None, description="The analyst's note.")


class BlipResult(HelModel):
    """One radar blip: what was observed, and the fragment that explains it."""

    blip_id: str = Field(description="Radar, sweep and index, e.g. 'KGRR_3_0'.")
    label: str = Field(
        description="Display name: radar, volume start HHMM, elevation (e.g. 'KGRR_0551_1.50')."
    )
    radar: str = Field(description="Radar station identifier.")
    sweep_number: int = Field(description="Sweep number in its volume scan.")
    observed_time_utc: UtcDatetime = Field(
        description="Reflectivity-weighted time of the blip (UTC)."
    )
    volume_scan_start_utc: UtcDatetime | None = Field(
        default=None, description="Start of the sweep's volume scan (UTC)."
    )
    volume_file_start_utc: UtcDatetime | None = Field(
        default=None, description="Start of the radar file holding the sweep (UTC)."
    )
    sweep_elevation: float | None = Field(
        default=None, description="Antenna elevation above horizontal, degrees."
    )
    sweep_mode: str | None = Field(
        default=None, description="Sweep type, e.g. 'single' or 'doppler'."
    )
    is_tdwr: bool = Field(description="True for a TDWR (C-band) station.")
    vcp_mode: str | None = Field(default=None, description="Volume coverage pattern.")
    lat: float = Field(ge=-90.0, le=90.0, description="Observed position. " + _LAT)
    lon: float = Field(ge=-180.0, le=180.0, description="Observed position. " + _LON)
    altitude_m: float = Field(description="Observed altitude. " + _ELLIPSOIDAL)
    range_to_radar_m: float = Field(ge=0.0, description="Distance from the radar, metres.")
    reflectivity_dbz: float | None = Field(
        default=None, description="The blip's strongest pixel reflectivity, dBZ."
    )
    z_min_dbz: float | None = Field(
        default=None,
        description=(
            "Mean detection floor of the blip's pixels, dBZ (dBZ0 + 20 log10 of the range in km)."
        ),
    )
    delta_z_db: float | None = Field(
        default=None, description="Largest margin of a pixel above its detection floor, dB."
    )
    time_after_terminus_s: float = Field(
        description="Observed time minus terminus time, s (negative before the terminus)."
    )
    status: BlipStatus = Field(
        description=(
            "'solved'; 'before_terminus' (observed before the terminus time); or 'solver_error'."
        )
    )
    status_detail: str | None = Field(default=None, description="Why the blip was not solved.")
    mass_kg: float | None = Field(
        default=None, ge=0.0, description="Fitted fragment mass, kg (0 when not solved)."
    )
    fragment_count: float | None = Field(
        default=None,
        ge=0.0,
        description=(
            "Fragments of that mass the blip's reflectivity implies "
            "(dimensionless). Absent for Doppler sweeps and TDWR."
        ),
    )
    fall_time_s: float | None = Field(
        default=None, description="Flight time from the terminus to the ground, s."
    )
    time_residual_s: float | None = Field(
        default=None, description="Model arrival at the blip's altitude minus observed, s."
    )
    distance_residual_m: float | None = Field(
        default=None, ge=0.0, description="Horizontal miss at the blip's altitude, metres."
    )
    fit_cost: float | None = Field(
        default=None,
        ge=0.0,
        description="(time residual / 2 s)^2 + (distance residual / 250 m)^2 (dimensionless).",
    )
    crossing_utm_easting_m: float | None = Field(
        default=None,
        description="Where the fitted mass crossed the blip's altitude: UTM easting, m.",
    )
    crossing_utm_northing_m: float | None = Field(
        default=None, description="As crossing_utm_easting_m: UTM northing, m."
    )
    landing_lat: float = Field(
        ge=-90.0,
        le=90.0,
        description=(
            "The blip's landing site, in every analysis mode (2.0): its fitted "
            "mass flown to the ground from the blip's own observed position, "
            "as blip_anchored_landing_lat. " + _LAT
        ),
    )
    landing_lon: float = Field(ge=-180.0, le=180.0, description="As landing_lat. " + _LON)
    blip_anchored_landing_lat: float = Field(
        ge=-90.0,
        le=90.0,
        description=(
            "Landing flown on from the blip's observed position, with the velocity "
            "the fitted mass had at the blip's altitude (2.0; 1.x "
            "radar_corrected_landing_lat). " + _LAT
        ),
    )
    blip_anchored_landing_lon: float = Field(
        ge=-180.0, le=180.0, description="As blip_anchored_landing_lat. " + _LON
    )
    reverse: ReverseDiagnostic | None = None


class PowerLawFit(HelModel):
    """Least-squares fit of log10 fragment count on log10 mass in grams.

    Each valid blip is one point: its fragment count N and fragment mass m.
    """

    slope_b: float = Field(description="Slope b of N = k * m^b (m in grams).")
    log10_intercept: float = Field(
        description="log10 k: the line's log10 N at m = 1 g (its intercept)."
    )
    slope_std_error: float = Field(ge=0.0, description="Standard error of the slope.")
    r2: float = Field(description="Coefficient of determination.")
    r2_adjusted: float = Field(description="R^2 adjusted for the fit's degrees of freedom.")
    n_points: int = Field(ge=3, description="Blips in the fit.")


class RegimeFit(HelModel):
    """A log10 count on log10 mass (grams) line for one scattering regime.

    As ``PowerLawFit``, over the blips of one regime: Rayleigh below the
    transition mass, Mie at and above it.
    """

    slope: float = Field(
        description="Slope of log10 N on log10 m: N a blip's fragment count, m its mass in grams."
    )
    log10_intercept: float = Field(
        description="The line's log10 N at m = 1 g (its intercept), m in grams."
    )
    r2: float = Field(description="Coefficient of determination.")
    n_points: int | None = Field(
        default=None, ge=2, description="Blips in the fit (2.1; absent in older files)."
    )
    slope_std_error: float | None = Field(
        default=None,
        ge=0.0,
        description="Standard error of the slope (2.1; absent with two blips and in older files).",
    )
    rms_log10: float | None = Field(
        default=None,
        ge=0.0,
        description="RMS of the fit's residuals in log10 N, dex (2.1; absent in older files).",
    )


class Confidence(HelModel):
    """Informational confidence in the result (never gates a calculation)."""

    score: float = Field(ge=0.0, le=1.0, description="Product of the factors, 0 to 1.")
    tier: Literal["low", "medium", "high"] = Field(description="low < 0.2 <= medium < 0.5 <= high.")
    n_blips: int = Field(ge=0, description="Blips with a landing site.")
    n_radars: int = Field(ge=1, description="Radars counted.")
    centerline_ssr_m2: float | None = Field(
        default=None, ge=0.0, description="Squared cross-track misses of the landings, m^2."
    )
    centerline_rmse_m: float | None = Field(
        default=None, ge=0.0, description="Root-mean-square cross-track miss, metres."
    )
    blip_count_factor: float = Field(ge=0.0, le=1.0, description="From the number of blips.")
    spatial_consistency_factor: float | None = Field(
        default=None, ge=0.0, le=1.0, description="From the landings' scatter about the centreline."
    )
    radar_diversity_factor: float = Field(ge=0.0, le=1.0, description="From the number of radars.")


class Toughness(HelModel):
    """The Toughness Index v^2 sin(gamma) / |b| (1.7; its slope named in 2.1)."""

    value: float = Field(
        ge=0.0,
        description=(
            "v^2 sin(gamma) / |b|, with v the cosmic velocity in km/s, gamma the fitted "
            "declination and b the slope of the fit named by fit."
        ),
    )
    error: float = Field(ge=0.0, description="Its error from the slope's standard error.")
    cosmic_velocity_kms: float = Field(gt=0.0, description="The cosmic velocity used, km/s.")
    declination_deg: float = Field(
        ge=0.0, le=90.0, description="The declination used. " + _DECLINATION
    )
    fit: Literal["rayleigh", "power_law"] | None = Field(
        default=None,
        description=(
            "The slope b used (2.1): 'rayleigh', the Rayleigh regime's fit "
            "(forensics.rayleigh_fit), or 'power_law', the fit over every valid blip "
            "(forensics.power_law). Absent: 'power_law', as before 2.1."
        ),
    )
    slope: float | None = Field(default=None, description="That fit's slope b (2.1).")
    n_points: int | None = Field(default=None, ge=2, description="That fit's blips (2.1).")
    rms_log10: float | None = Field(
        default=None, ge=0.0, description="That fit's RMS residual in log10 N, dex (2.1)."
    )
    r2: float | None = Field(default=None, description="That fit's R^2 (2.1).")


class DecadeCount(HelModel):
    """Expected meteorites in one tenfold mass range."""

    lower_kg: float = Field(
        gt=0.0, description="Lower bound, kg (the smallest mass for the first)."
    )
    upper_kg: float = Field(gt=0.0, description="Upper bound, kg.")
    expected_count: float = Field(ge=0.0, description="Expected meteorites in the range.")
    expected_mass_kg: float = Field(ge=0.0, description="Their mass, kg.")
    cumulative_count: float = Field(ge=0.0, description="Expected meteorites of at least lower_kg.")
    observed_count: float | None = Field(
        default=None,
        ge=0.0,
        description="Sum of the solved blips' fragment counts in the range.",
    )


class DecadalSeries(HelModel):
    """Expected meteorites per decade of mass for one total (1.7)."""

    total: Literal["radar", "findable", "global"] = Field(
        description=(
            "The total spread over the series: radar_total_mass_kg, findable_mass_kg or "
            "global_total_mass_kg."
        )
    )
    total_kg: float = Field(ge=0.0, description="That total, kg.")
    index_s: float | None = Field(default=None, description="Cumulative population index s = -b.")
    smallest_mass_kg: float | None = Field(
        default=None,
        gt=0.0,
        description="The smallest mass counted (the smallest solved blip's), kg.",
    )
    largest_mass_kg: float | None = Field(
        default=None, gt=0.0, description="The largest mass, where the total is reached, kg."
    )
    decades: list[DecadeCount] = Field(description="The decades, smallest first ([] for none).")
    reason: str | None = Field(
        default=None, description="Why there are no decades (no fit, or a poor one)."
    )


class Forensics(HelModel):
    """What the solved masses add up to."""

    radar_total_mass_kg: float = Field(
        ge=0.0, description="Sum of mass times fragment count over valid blips, kg."
    )
    findable_mass_kg: float = Field(
        ge=0.0, description="As radar_total_mass_kg, for fragments of 1 g and more, kg."
    )
    global_total_mass_kg: float = Field(
        ge=0.0, description="Pre-atmospheric mass times (1 - loss), kg."
    )
    power_law: PowerLawFit | None = Field(
        default=None, description="Fragment count on mass, over every valid blip."
    )
    rayleigh_fit: RegimeFit | None = Field(
        default=None,
        description="Fragment count on mass, over the blips below the transition mass "
        "(Rayleigh scattering).",
    )
    mie_fit: RegimeFit | None = Field(
        default=None,
        description="Fragment count on mass, over the blips at and above the transition mass "
        "(Mie scattering).",
    )
    transition_mass_kg: float = Field(
        gt=0.0,
        description="Rayleigh/Mie transition mass rho * lambda^3 / (6 pi^2) at S band, kg.",
    )
    empirical_transition_mass_kg: float | None = Field(
        default=None, gt=0.0, description="Where the two regime lines cross, kg."
    )
    empirical_density_kg_m3: float | None = Field(
        default=None, gt=0.0, description="The density that crossing implies, kg/m^3."
    )
    empirical_transition_in_sample: bool | None = Field(
        default=None,
        description="True when the crossing lies between the regimes' observed masses.",
    )
    largest_fragment_statistical_kg: float = Field(
        ge=0.0,
        description=(
            "Mass at which the power law reaches one fragment, kg (0 when the fit is poor)."
        ),
    )
    largest_fragment_radar_budget_kg: float = Field(
        ge=0.0,
        description="Largest fragment for which the power law holds the radar total, kg.",
    )
    largest_fragment_global_budget_kg: float = Field(
        ge=0.0,
        description="Largest fragment for which the power law holds the global total, kg.",
    )
    confidence: Confidence | None = None
    toughness: Toughness | None = None
    decadal_series: list[DecadalSeries] | None = None


class ReverseOffsets(HelModel):
    """Spread of the solved blips' reverse-diagnostic distances to the terminus."""

    median_m: float | None = Field(default=None, ge=0.0, description="Median, metres.")
    p90_m: float | None = Field(default=None, ge=0.0, description="90th percentile, metres.")
    max_m: float | None = Field(default=None, ge=0.0, description="Maximum, metres.")
    success_count: int = Field(ge=0, description="Solved blips with a diagnostic.")
    failed_count: int = Field(ge=0, description="Solved blips without one.")


class WindLevel(HelModel):
    """The wind at one altitude above the fitted terminus."""

    altitude_m: float = Field(description=_ELLIPSOIDAL)
    east_mps: float = Field(description="Eastward wind component (toward the east), m/s.")
    north_mps: float = Field(description="Northward wind component (toward the north), m/s.")
    speed_mps: float = Field(ge=0.0, description="Horizontal wind speed, m/s.")
    direction_from_deg: float = Field(
        ge=0.0,
        lt=360.0,
        description="Direction the wind blows from, degrees clockwise from true north.",
    )


class ScatteringModel(HelModel):
    """The fragment-count model's provenance."""

    name: str = Field(description="Model identifier, e.g. 'rayleigh_geometric_optics_v1'.")
    wavelength_m: float = Field(gt=0.0, description="Radar wavelength, metres.")
    band: str | None = Field(default=None, description="Radar band, e.g. 'S'.")
    k2_material: float = Field(gt=0.0, description="Dielectric factor |K|^2 of the material.")
    k2_water: float = Field(gt=0.0, description="Dielectric factor |K|^2 of water.")


class ProbabilityEllipse(HelModel):
    """An area holding a probability of a blip's fragment landing (1.1)."""

    probability: float = Field(gt=0.0, lt=1.0, description="The probability it holds, 0-1.")
    lat: float = Field(ge=-90.0, le=90.0, description="Centre latitude, degrees north.")
    lon: float = Field(ge=-180.0, le=180.0, description="Centre longitude, degrees east.")
    semi_major_m: float = Field(ge=0.0, description="Semi-major axis, m.")
    semi_minor_m: float = Field(ge=0.0, description="Semi-minor axis, m.")
    major_azimuth_deg: float = Field(
        ge=0.0,
        lt=180.0,
        description="The major axis's direction, degrees clockwise from true north.",
    )


class BlipAreas(HelModel):
    """One blip's landing areas (1.1)."""

    blip_id: str = Field(description="The blip, as in ``blips``.")
    mass_class: str = Field(description="Its decadal mass class, e.g. '10 g-100 g'.")
    areas: list[ProbabilityEllipse] = Field(description="Its areas, by probability.")


class ProbabilityRegion(HelModel):
    """A highest-density region holding a probability, for a mass class or the fall (1.1)."""

    mass_class: str = Field(description="The decadal mass class, or 'fall' for all blips.")
    probability: float = Field(gt=0.0, lt=1.0, description="The probability it holds, 0-1.")
    area_km2: float = Field(ge=0.0, description="Its area, km^2.")
    outlines: list[list[list[float]]] = Field(
        description=(
            "Its outlines, each a list of [latitude, longitude] points, degrees (plain "
            "lists, not tuples, so generated clients agree on the type)."
        )
    )


class StrewnRegion(HelModel):
    """A highest-density region of the decadal series' landings (1.5).

    The decadal masses are flown from every Monte Carlo sample's terminus,
    whether or not the radar saw that mass, so these regions cover the whole
    strewn field.
    """

    mass_kg: float | None = Field(
        default=None,
        gt=0.0,
        description="The decadal mass, kg; absent for all the series' masses pooled.",
    )
    probability: float = Field(gt=0.0, lt=1.0, description="The probability it holds, 0-1.")
    area_km2: float = Field(ge=0.0, description="Its area, km^2.")
    outlines: list[list[list[float]]] = Field(
        description="Its outlines, each a list of [latitude, longitude] points, degrees."
    )


class SearchGridCell(HelModel):
    """One search-grid cell (1.1)."""

    lat: float = Field(ge=-90.0, le=90.0, description="Cell centre latitude, degrees north.")
    lon: float = Field(ge=-180.0, le=180.0, description="Cell centre longitude, degrees east.")
    probability: float = Field(
        ge=0.0, le=1.0, description="The cell's share of the fall's landings, 0-1."
    )


class SearchGrid(HelModel):
    """Where to search, cell by cell (1.1): the cells of the fall's 90 % region."""

    cell_m: float = Field(gt=0.0, description="Cell size, m (square, in UTM).")
    cells: list[SearchGridCell] = Field(description="The cells, most probable first.")


class ParameterUncertainty(HelModel):
    """One fitted parameter's uncertainty (1.1)."""

    name: Literal["utm_e", "utm_n", "alt", "az", "dec", "rho", "v0"] = Field(
        description=(
            "UTM easting (m), UTM northing (m), terminus height above sea level (m), "
            "azimuth (deg), declination (deg), density (kg/m^3) or speed (m/s)."
        )
    )
    value: float = Field(description="The fitted value, in the name's unit.")
    sigma: float = Field(ge=0.0, description="Its 1-sigma uncertainty, in the name's unit.")
    capped_at_search_range: bool = Field(
        description="True when the blips do not constrain it and sigma is the search half-range."
    )


class MassClassErrors(HelModel):
    """The error table's row for one decadal mass class (1.1; Fenrir D5a draft)."""

    mass_class: str = Field(description="The decadal mass class, e.g. '10 g-100 g'.")
    blips: int = Field(ge=0, description="Blips in the class.")
    along_track_sigma_m: float = Field(
        ge=0.0, description="Median 1-sigma landing error along the direction of travel, m."
    )
    cross_track_sigma_m: float = Field(
        ge=0.0, description="Median 1-sigma landing error across the direction of travel, m."
    )
    area_50_km2: float | None = Field(default=None, ge=0.0, description="Its 50 % region, km^2.")
    area_90_km2: float | None = Field(default=None, ge=0.0, description="Its 90 % region, km^2.")
    wind_share: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description=(
            "The share of the class's landing variance from the wind (1.2): the spread "
            "between the wind ensemble's members over the total, median of its blips."
        ),
    )


class MemberFit(HelModel):
    """One wind ensemble member's re-fit (1.2)."""

    member: int = Field(ge=0, description="The member's number.")
    shift_m: float = Field(
        ge=0.0, description="The re-fitted terminus's horizontal distance from the main fit's, m."
    )
    altitude_shift_m: float = Field(
        description="The re-fitted terminus height minus the main fit's, m."
    )
    cost: float | None = Field(default=None, description="The re-fit's cost (None: not re-fitted).")


class WindUncertainty(HelModel):
    """How the wind entered the uncertainty (1.2; Fenrir D20)."""

    source: str = Field(description="The wind samples' source, e.g. 'ERA5 ensemble'.")
    members: int = Field(ge=1, description="Members sampled.")
    refit: bool = Field(description="True when the fit was re-run for each member.")
    member_fits: list[MemberFit] = Field(default_factory=list)


class UncertaintyFitQuality(HelModel):
    """How well the fit explains the blips (1.1)."""

    residual_m: float = Field(
        ge=0.0,
        description="RMS residual per blip of the fit's cost (with blip times), m-equivalent.",
    )
    spatial_residual_m: float | None = Field(
        default=None, ge=0.0, description="RMS horizontal miss of the blips, m."
    )
    blips: int = Field(ge=0, description="Blips reached.")
    free_parameters: int = Field(ge=0, description="Parameters the search left free.")
    approximate: str | None = Field(
        default=None,
        description=(
            "Why the areas are approximate (1.4): no more blips than free parameters, so "
            "the fit's error could not be measured and a typical one was used; absent when "
            "measured."
        ),
    )


class Uncertainty(HelModel):
    """Level 1 probability areas, search grid and error tables (1.1; Fenrir D19, D5a)."""

    method: str = Field(description="How they were computed.")
    samples: int = Field(ge=1, description="Monte Carlo samples.")
    area_scale: float = Field(
        default=1.0,
        gt=0.0,
        description="The calibration factor applied to the areas' linear size (1: none).",
    )
    fit_quality: UncertaintyFitQuality
    parameters: list[ParameterUncertainty]
    correlations: list[list[float]] = Field(
        description="The parameters' correlation matrix, in ``parameters`` order."
    )
    error_table: list[MassClassErrors]
    blip_areas: list[BlipAreas]
    regions: list[ProbabilityRegion]
    search_grid: SearchGrid | None = None
    strewn_regions: list[StrewnRegion] = Field(
        default_factory=list,
        description=(
            "The decadal series' regions over the whole strewn field (1.5): each mass's "
            "and all masses' (empty: not computed)."
        ),
    )
    largest_mass_kg: float | None = Field(
        default=None,
        gt=0.0,
        description="The decadal series' largest mass, kg (1.5).",
    )
    wind: WindUncertainty | None = Field(
        default=None, description="The wind ensemble (1.2); absent when the wind was not sampled."
    )
    sources_included: list[str] = Field(description="Uncertainty sources sampled.")
    sources_excluded: list[str] = Field(description="Known sources not sampled.")


class FindLanding(HelModel):
    """One recovered meteorite and where the fitted terminus lands its mass (1.8)."""

    lat: float = Field(ge=-90.0, le=90.0, description="The find's latitude. " + _LAT)
    lon: float = Field(ge=-180.0, le=180.0, description="The find's longitude. " + _LON)
    mass_kg: float = Field(gt=0.0, description="Its recovered mass, kg.")
    landing_lat: float = Field(
        ge=-90.0, le=90.0, description="Where that mass lands from the fitted terminus. " + _LAT
    )
    landing_lon: float = Field(ge=-180.0, le=180.0, description="Where that mass lands. " + _LON)
    miss_m: float = Field(
        ge=0.0, description="Horizontal distance from the landing to the find, m (UTM)."
    )
    along_track_m: float = Field(
        description=(
            "The find's offset from the landing along the terminus's direction of "
            "travel, m: positive is farther downrange."
        )
    )
    cross_track_m: float = Field(
        description=(
            "Its offset across the direction of travel, m: positive is to the right "
            "of the direction of travel."
        )
    )


class FindMatch(HelModel):
    """How well the fitted terminus lands the recovered meteorites (1.8).

    Each find's mass is flown from the fitted terminus to the ground with the
    run's wind, density and shape factor (the landing Full Parameter
    Refinement's find term uses), and its miss measured.
    """

    source: Literal["event", "finds.json"] = Field(
        description="Where the finds came from: the event file or a finds.json beside it."
    )
    in_cost: bool = Field(
        description="Whether the finds were part of Full Parameter Refinement's cost."
    )
    weight: float | None = Field(
        default=None, ge=0.0, description="Their weight in that cost, when they were part of it."
    )
    finds: list[FindLanding] = Field(description="The finds with a mass, in the file's order.")
    median_miss_m: float = Field(ge=0.0, description="The finds' median miss, m.")
    rms_miss_m: float = Field(ge=0.0, description="Their root-mean-square miss, m.")
    max_miss_m: float = Field(ge=0.0, description="Their largest miss, m.")


class OutputFiles(HelModel):
    """The run's output files, as paths relative to the run folder."""

    full_kmz: str = Field(description="The full science KMZ.")
    contours_geojson: str | None = Field(
        default=None, description="Concentration contours (when the map layers were on)."
    )
    legacy_results: str | None = Field(
        default=None, description="The legacy-layout results file (Phase 1)."
    )
    uncertainty_kmz: str | None = Field(
        default=None, description="The probability areas for Google Earth (1.1)."
    )
    areas_geojson: str | None = Field(default=None, description="The probability areas (1.1).")
    easy_kmz: str | None = Field(
        default=None,
        description="The simplified KMZ: the strewn field by mass, and the flight paths (1.5).",
    )


class ResultsDocument(HelModel):
    """A complete Fenrir results file."""

    contract: Literal["hel.results"] = Field(description="Contract name; always 'hel.results'.")
    contract_version: str = Field(description="Contract version, MAJOR.MINOR (e.g. '1.0').")
    event_id: str = Field(min_length=1, description="The fall's identifier, as in its event.json.")
    run: ResultsRunInfo
    inputs: AnalysisInputs
    terminus: FittedTerminus
    search: SearchDiagnostics | None = None
    radar_sweeps: list[RadarSweep]
    blips: list[BlipResult]
    forensics: Forensics | None = Field(default=None, description="Absent when no blip was solved.")
    reverse_offsets: ReverseOffsets
    wind_profile: list[WindLevel] = Field(
        description="The wind above the fitted terminus, from the ground up, every 250 m."
    )
    radar_detection_span_s: float | None = Field(
        default=None,
        ge=0.0,
        description="Time from the first to the last sweep start in the radar file, s.",
    )
    scattering_model: ScatteringModel
    files: OutputFiles
    uncertainty: Uncertainty | None = Field(
        default=None, description="Level 1 probability areas (1.1); absent when not computed."
    )
    excluded: list[ExcludedSignature] | None = Field(
        default=None, description="Unticked radar signatures, not used (1.3)."
    )
    find_match: FindMatch | None = Field(
        default=None,
        description="How well the fit lands the recovered meteorites (1.8); absent without finds.",
    )

    @field_validator("contract_version")
    @classmethod
    def _version(cls, value: str) -> str:
        return check_contract_version(CONTRACT, value, SUPPORTED_MAJOR)
