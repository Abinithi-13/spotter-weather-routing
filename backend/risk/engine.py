"""Deterministic weather risk engine (pure Python, no I/O).

Boundary convention (the assessment's ranges share endpoints, e.g. rain
"0.10-0.25" and "0.25-0.50"): a value equal to a shared boundary belongs to the
HIGHER level, except No Travel, which is strictly '>' for rain/snow and '>=' for
wind exactly as written. So rain 0.25 -> High, rain 1.00 -> Severe, rain 1.01 ->
No Travel; wind 55 -> No Travel; snow 3.0 -> Severe, 3.01 -> No Travel.
"""
from enum import IntEnum


class Risk(IntEnum):
    LOW = 0
    MODERATE = 1
    HIGH = 2
    SEVERE = 3
    NO_TRAVEL = 4


def wind_level(mph: float) -> Risk:
    if mph >= 55: return Risk.NO_TRAVEL
    if mph >= 45: return Risk.SEVERE
    if mph >= 35: return Risk.HIGH
    if mph >= 25: return Risk.MODERATE
    return Risk.LOW


def rain_level(in_hr: float) -> Risk:
    if in_hr > 1.00: return Risk.NO_TRAVEL
    if in_hr >= 0.50: return Risk.SEVERE
    if in_hr >= 0.25: return Risk.HIGH
    if in_hr >= 0.10: return Risk.MODERATE
    return Risk.LOW


def snow_level(in_hr: float) -> Risk:
    if in_hr > 3.0: return Risk.NO_TRAVEL
    if in_hr >= 2.0: return Risk.SEVERE
    if in_hr >= 1.0: return Risk.HIGH
    if in_hr >= 0.5: return Risk.MODERATE
    return Risk.LOW


def apply_load_rules(wind_mph: float, load_lbs: float, base: Risk) -> Risk:
    """Load rules only ever escalate risk."""
    if wind_mph >= 55:
        return Risk.NO_TRAVEL
    if 45 <= wind_mph < 55 and load_lbs > 30_000:
        return Risk.NO_TRAVEL
    if 35 <= wind_mph < 45 and load_lbs > 40_000:
        return max(base, Risk.SEVERE)
    return base


def classify_checkpoint(wind_mph, rain_in_hr, snow_in_hr, load_lbs):
    """Return (overall Risk | None, factors dict).

    Any missing (None) metric is never guessed: it is skipped. If ALL metrics
    are missing the result is None (unknown), never Low.
    """
    factors = {}
    if wind_mph is not None: factors["wind"] = wind_level(wind_mph)
    if rain_in_hr is not None: factors["rain"] = rain_level(rain_in_hr)
    if snow_in_hr is not None: factors["snow"] = snow_level(snow_in_hr)
    if not factors:
        return None, factors
    if wind_mph is not None:  # load rules only affect (and only escalate) wind
        factors["wind"] = apply_load_rules(wind_mph, load_lbs, factors["wind"])
    return max(factors.values()), factors


RISK_LABELS = {0: "Low", 1: "Moderate", 2: "High", 3: "Severe", 4: "No Travel"}
