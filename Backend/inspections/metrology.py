"""
Metrology helpers.

MPE for non-automatic weighing instruments at initial verification,
per OIML R 76-1 (Table 6). Loads are expressed in verification scale
intervals (e); the MPE is 0.5e, 1e or 1.5e depending on the band.
In-service MPE is twice these values — not used here.
"""

from decimal import Decimal

# accuracy class → [(upper load limit in e, MPE in e), ...]; None = no upper limit
MPE_BANDS = {
    "I":    [(50_000, Decimal("0.5")), (200_000, Decimal("1")), (None, Decimal("1.5"))],
    "II":   [(5_000,  Decimal("0.5")), (20_000,  Decimal("1")), (None, Decimal("1.5"))],
    "III":  [(500,    Decimal("0.5")), (2_000,   Decimal("1")), (None, Decimal("1.5"))],
    "IIII": [(50,     Decimal("0.5")), (200,     Decimal("1")), (None, Decimal("1.5"))],
}


def weighing_mpe(accuracy_class, scale_interval, load):
    """
    Return the MPE (in the instrument's unit) for `load`, or None when it
    cannot be derived (no accuracy class / e, or e is zero).
    """
    bands = MPE_BANDS.get(accuracy_class or "")
    if not bands or not scale_interval:
        return None
    e = Decimal(scale_interval)
    load_in_e = Decimal(load) / e
    for upper, factor in bands:
        if upper is None or load_in_e <= upper:
            return factor * e
    return None


# Multiplier on the initial-verification MPE per verification type (OIML R 76:
# subsequent verification = same MPE, in-service inspection = twice the MPE)
MPE_FACTOR = {"initial": 1, "subsequent": 1, "in_service": 2}


def default_mpe_for(instrument, load, verification_type="initial"):
    """MPE for a reading on this instrument, if it can be computed automatically."""
    if instrument.category != "weighing":
        return None
    mpe = weighing_mpe(instrument.accuracy_class, instrument.scale_interval, load)
    return None if mpe is None else mpe * MPE_FACTOR.get(verification_type, 1)
