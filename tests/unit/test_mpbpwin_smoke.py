"""Phase 7 smoke test — verify thermo + Joback are importable and benzene parses."""

from __future__ import annotations


def test_thermo_importable() -> None:
    from thermo import Joback

    j = Joback("c1ccccc1")
    assert j.success, f"Joback failed for benzene: {j.status}"
    assert j.MW > 77.0
    assert j.MW < 79.0
    tb = Joback.Tb(j.counts)
    tm = Joback.Tm(j.counts)
    # Sanity: Tb > Tm, both in K
    assert tb > tm > 0.0
    # Benzene Tb is ~80°C; allow Joback's known ~5K overestimate
    assert 350.0 < tb < 365.0


def test_subpackage_importable() -> None:
    import episuite_ports.mpbpwin  # noqa: F401
