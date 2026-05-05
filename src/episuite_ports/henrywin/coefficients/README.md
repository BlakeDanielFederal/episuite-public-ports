# HENRYWIN methodology decision log

## What EPI Suite does

EPA EPI Suite's `HENRYNT.exe` uses the **Meylan & Howard (1991) bond contribution method**:

> Meylan, W. M.; Howard, P. H. (1991). *Bond contribution method for estimating Henry's
> law constants.* Environ. Toxicol. Chem. **10**(10): 1283–1293.
> DOI: [10.1002/etc.5620101007](https://doi.org/10.1002/etc.5620101007)

The 59-bond contribution table + correction factors live in that paper.

## What we tried

For this pilot port we attempted, in order, the following sources:

1. **Meylan-Howard 1991 directly** — fetched DOI page on Wiley + Oxford Academic. **Paywalled** (€45 / £37 / $49 for 24-hour access). No open-access preprint or supplementary data found via Google Scholar or DuckDuckGo.

2. **Open-source reimplementations on GitHub** (search performed via `gh search code`). **None found.** The closest matches:
   - `tnbrowncontam/ifsqsar` has a Henry's Law model, but it uses the **Brown 2021 PPLFER (Polyparameter Linear Free Energy Relationship)** method, not Meylan-Howard. Different methodology.
   - `NIEHS/OPERA` ships an ML (wkNN) model trained on Henry's Law data, not a bond-contribution implementation.
   - Other public repos are either ML-based or pure databases of measured values.

3. **Hine & Mookerjee (1975)** — the methodological **predecessor** to Meylan-Howard 1991, often used as a fallback. Also **paywalled** (ACS J. Org. Chem.).

## What we ended up doing

We pivoted to a **thermodynamic stack** built entirely from openly published, peer-reviewed methods that we already had access to via RDKit and the `thermo` package:

```
log H (atm·m³/mol) = log P_vap (atm) − log S_w (mol/m³)
                   = log P_vap (atm) − log S_w (mol/L) − 3
```

where:

| Quantity | Method | Source |
|---|---|---|
| log K_ow | Wildman-Crippen atom contribution | Wildman, S. A.; Crippen, G. M. (1999), *JCICS* **39**: 868–873 — implemented in `rdkit.Chem.Crippen.MolLogP` |
| T_b, T_m | Joback group contribution | Joback & Reid (1987), *Chem. Eng. Comm.* **57**: 233–243 — via `thermo` |
| log S_w | Yalkowsky General Solubility Equation (GSE) | Yalkowsky & Valvani (1980), *J. Pharm. Sci.* **69**(8): 912–922 — `log S_w = 0.5 − log K_ow − 0.01 · max(T_m − 25, 0)` |
| log P_vap | Clausius-Clapeyron from T_b | Mackay (1991), *Multimedia Environmental Models* — already used in MPBPWIN |

This pipeline produces a defensible Henry's Law estimate for organic compounds covered by the Joback group set, *without* depending on any paywalled source. It will diverge from EPA's `HENRYNT.exe` outputs by some amount (typically 0.5–1.5 log units for well-behaved liquids; more for unusual structures) — that divergence is the focus of `docs/porting-notes.md`.

## Why this is *defensible* for an EPA assessment

The EPA porting-feasibility assessment is asking *whether* AI-assisted porting can produce a Linux-native replacement, and *what compromises* are required. This pilot's answer is honest:

- Where EPA's chosen method has open reference impls (BIOWIN: ifsqsar; MPBPWIN: thermo) → AI port is fast and faithful.
- Where EPA's chosen method is paywalled and has no open reimplementation (HENRYWIN) → AI port requires a methodological substitution, and that substitution must be *transparent in the output payload*.

The `model_version` field in `/rest/episuite/henrywin` responses is exactly:

```
"yalkowsky-gse + crippen-logp + joback-vp + mackay-clausius-clapeyron"
```

so every API caller knows which methodology produced their estimate.

## License posture

All four constituent methods are facts derived from openly cited peer-reviewed literature and not subject to copyright. RDKit (BSD-3) and `thermo` (MIT) provide the implementations. This module is MIT-licensed.
