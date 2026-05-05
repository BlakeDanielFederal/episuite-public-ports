"""Melting-point estimators used by EPI Suite MPBPWIN.

EPI Suite reports Joback (Method 1) and Gold-Ogle (Method 2), then averages.
"""

from __future__ import annotations


def gold_ogle_tm(tb_kelvin: float) -> float:
    """Gold & Ogle (1969) empirical: T_m = 0.5839 × T_b (both in K)."""
    return 0.5839 * tb_kelvin


def averaged_tm(joback_tm_k: float, tb_k: float) -> float:
    """50/50 average of Joback Tm and Gold-Ogle Tm (matches EPI Suite UI behavior).

    Note: per EPI Suite documentation, this unweighted average has never been
    independently validated in peer-reviewed literature — it is an EPI Suite
    convention. We replicate it for parity, but document the caveat in
    docs/methodology.md.
    """
    return 0.5 * (joback_tm_k + gold_ogle_tm(tb_k))
