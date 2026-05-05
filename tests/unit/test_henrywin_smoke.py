"""Phase 13 smoke test for HENRYWIN scaffold."""

from __future__ import annotations


def test_subpackage_importable() -> None:
    import episuite_ports.henrywin  # noqa: F401


def test_methodology_doc_present() -> None:
    """The coefficients/README.md must explicitly call out the Meylan/Hine paywall fallback."""
    from importlib import resources

    doc = resources.files("episuite_ports.henrywin.coefficients").joinpath("README.md")
    text = doc.read_text(encoding="utf-8")
    assert "Meylan" in text
    assert "Yalkowsky" in text
    assert "Crippen" in text
