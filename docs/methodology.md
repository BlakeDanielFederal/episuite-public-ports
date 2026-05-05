# Methodology + per-method provenance

## BIOWIN3 / BIOWIN4 — aerobic biodegradation

BIOWIN3 (ultimate aerobic biodegradation) and BIOWIN4 (primary aerobic biodegradation) are linear regression models trained on a survey of 17 EPA biodegradation experts who classified ~200 chemicals by degradation timeframe. The published method is:

```
biowin_score = intercept
             + (mw_coefficient × molecular_weight)
             + Σ_i (fragment_weight_i × fragment_count_i)
```

Where each `fragment_count_i` is the number of non-overlapping SMARTS matches in the input molecule.

Score ranges (per Boethling 1994 and EPI Suite UI):

| Score range  | Timeframe label      |
|--------------|----------------------|
| < 1.5        | longer than months   |
| 1.5 – 2.5    | months               |
| 2.5 – 3.5    | weeks                |
| 3.5 – 4.5    | days                 |
| ≥ 4.5        | hours to days        |

## Coefficient provenance

All 41 fragment SMARTS patterns and their BIOWIN3 (`ultimate_weight`) and BIOWIN4 (`primary_weight`) coefficients in `src/episuite_ports/biowin/coefficients/boethling1994.json` are transcribed verbatim from:

> [`tnbrowncontam/ifsqsar`](https://github.com/tnbrowncontam/ifsqsar) v1.1.1
>
> Files: `models/other_qsar_biowin3_usm_mlrx.py` and `models/other_qsar_biowin4_psm_mlrx.py`

ifsqsar describes those files as a "partial approximate clone" of the Boethling 1994 method. The coefficient values match the ones reported in the 1994 paper's Table 1.

### Intercepts and MW coefficients

| Quantity                           | Value          |
|------------------------------------|----------------|
| BIOWIN3 (ultimate) intercept       | 3.19917051     |
| BIOWIN3 (ultimate) MW coefficient  | -0.00220987    |
| BIOWIN4 (primary) intercept        | 3.847737       |
| BIOWIN4 (primary) MW coefficient   | -0.001442756   |

### Fragment categories

The 41 SMARTS entries cover these chemical-class buckets:

- **Heteroatom functional groups**: aliphatic/aromatic alcohol, aliphatic/aromatic acid, aldehyde, ester, amide (2 forms), aliphatic/aromatic ether, ketone, nitro, nitroso, nitrile, azo
- **Nitrogen substituents**: aliphatic amine, aromatic amine (2 forms), tertiary amine
- **Halogens**: aliphatic/aromatic chloride, aliphatic/aromatic bromide, aromatic iodide, aromatic fluoride, trifluoromethyl
- **Sulfur/phosphorus**: aromatic/aliphatic sulfonic acid, phosphate ester
- **Carbocyclic / aromatic ring systems**: unsubstituted benzene, naphthalene, 7:5 naphthalene (acenaphthylene-like), anthracene, phenanthrene, unsubstituted phenyl substituent, alkyl-on-aromatic, triazine ring, pyridine ring
- **Saturated carbon environments**: linear C4 terminal chain, quaternary carbon
- **Specialty groups**: carbamate / thiocarbamate

## Validation set (16 compounds, all currently passing within ±0.05)

| Compound | SMILES | B3 | B3 cat | B4 | B4 cat |
|----------|--------|----|--------|----|--------|
| methane | `C` | 3.16 | weeks | 3.82 | days |
| ethanol | `CCO` | 3.26 | weeks | 3.91 | days |
| acetic acid | `CC(=O)O` | 3.43 | weeks | 4.15 | days |
| n-octane | `CCCCCCCC` | 3.54 | days | 4.22 | days |
| benzene | `c1ccccc1` | 2.44 | months | 3.39 | weeks |
| toluene | `Cc1ccccc1` | 2.94 | weeks | 3.65 | days |
| phenol | `Oc1ccccc1` | 3.07 | weeks | 3.76 | days |
| aniline | `Nc1ccccc1` | 2.88 | weeks | 3.61 | days |
| chlorobenzene | `Clc1ccccc1` | 2.77 | weeks | 3.52 | days |
| naphthalene | `c1ccc2ccccc2c1` | 2.33 | months | 3.32 | weeks |
| acetonitrile | `CC#N` | 3.03 | weeks | 3.72 | days |
| atrazine | `CCNc1nc(NC(C)C)nc(Cl)n1` | 2.00 | months | 3.10 | weeks |
| PCB-1 | `Clc1ccc(-c2ccccc2)cc1` | 2.60 | weeks | 3.42 | weeks |
| triethylamine | `CCN(CC)CC` | 2.72 | weeks | 3.41 | weeks |
| benzaldehyde | `O=Cc1ccccc1` | 3.01 | weeks | 3.90 | days |
| diethyl phthalate | `CCOC(=O)c1ccccc1C(=O)OCC` | 2.99 | weeks | 3.98 | days |

These are stable regression baselines, not external "ground truth". Cross-validation against the original `BIOWINNT.exe` running under Wine is the next milestone (Phase 5 docker-compose has the placeholder service).

## Known divergences from EPA EPI Suite binary

1. **PAH 4-ring post-processing rule** — BIOWIN3 in EPI Suite includes a special-case adjustment of -0.79934 if the molecule contains a fused 4+ ring aromatic system. ifsqsar implements this in a separate file (`other_qsar_biowin3_usm_mlra.py`) with 11 SMARTS patterns. **This pilot does not yet implement that rule.** Effect: predictions for benz[a]pyrene, fluoranthene, etc. will be ~0.8 score units higher than the EPA binary outputs.

2. **EPI Suite v4.11 binary may include undocumented coefficient updates** beyond Boethling 1994. Expect ±0.5 score deviations on edge-of-applicability inputs even after the PAH rule lands.

3. **Applicability-domain reporting** — the original `BIOWINNT.exe` reports "outside applicability domain" warnings for chemicals far from the training set. This pilot does not yet implement that diagnostic.

These are documented in `docs/porting-notes.md` as findings from the EPA porting-feasibility assessment.

---

## MPBPWIN — melting point + boiling point + vapor pressure

The MPBPWIN port pipes a SMILES string through three independent estimators and returns all three results in one call.

### Boiling point

Implemented via **Joback & Reid (1987)** group contributions, as exposed by the `thermo` Python package's `Joback` class:

```
Tb = 198.2 + Σ ΔTb_i (K)
```

where ΔTb_i are tabulated contributions for each Joback group (CH₃, CH₂, OH, COOH, etc.). The 41-group Joback set is fully published in:

> Joback, K. G.; Reid, R. C. (1987). *Estimation of pure-component properties from group
> contributions.* Chem. Eng. Comm. **57**: 233–243.

EPI Suite's MPBPWIN extends this with the **Stein-Brown (1994)** broader group set + an empirical correction for very high boiling points:

> Stein, S. E.; Brown, R. L. (1994). *Estimation of normal boiling points from group
> contributions.* J. Chem. Inf. Comput. Sci. **34**(3): 581–587.

This pilot uses the original Joback set only (via thermo). The Stein-Brown extensions and EPI Suite's high-temperature correction live in EPI Suite help-file appendices, not in peer-reviewed literature; they are deferred to a follow-on phase.

### Melting point

EPI Suite's MPBPWIN reports two MP estimates and returns their unweighted average. We replicate that:

- **Method 1 — Joback & Reid (1987)**: Tm = 122.5 + Σ ΔTm_i (K). Implemented via thermo.
- **Method 2 — Gold & Ogle (1969)**: empirical Tm = 0.5839 × Tb (K).
  > Gold, P. I.; Ogle, G. J. (1969). *Estimating thermophysical properties of liquids.*
  > Chem. Eng. **76**(13): 119–122.

The 50/50 averaging logic is documented in EPI Suite's UI but never validated in a peer-reviewed paper. We implement it for output parity and document the caveat here.

### Vapor pressure (at 25 °C)

EPI Suite's MPBPWIN averages three methods (Modified Antoine, Modified Grain, Mackay) and applies a melting-point correction for solids. Of those, only the Mackay-style Clausius-Clapeyron equation is fully published in peer-reviewed literature; the EPI Suite Antoine constants live in help-file appendices.

This pilot implements the **Clausius-Clapeyron** form:

```
ln(P / P_ref) = -ΔHvap / R × (1/T - 1/Tb)
```

where:
- P_ref = 1 atm (101,325 Pa)
- T = 298.15 K
- Tb = boiling point in K (from Joback)
- ΔHvap = heat of vaporization at Tb (from Joback's tabulated ΔHvap, or Trouton's rule fallback ΔSv = 88 J/mol/K when Hvap is unavailable)

For solids (T < Tm) we apply **Walden's rule** for the entropy of fusion:

```
log10(P_solid / P_liquid) = -ΔSf / (2.303·R) × (Tm/T - 1)
```

with ΔSf ≈ 56.5 J/mol/K (average for organics).

Both equations are documented in:

> Lyman, W. J.; Reehl, W. F.; Rosenblatt, D. H. (1990). *Handbook of Chemical Property
> Estimation Methods.* American Chemical Society. Chapter 14.
>
> Mackay, D. (1991, 2nd ed. 2001). *Multimedia Environmental Models: The Fugacity Approach.*
> Lewis Publishers / CRC Press.

### Validation set (14 compounds; all currently passing as regression baselines)

The fixture lives at `tests/fixtures/mpbpwin_reference.csv`. Each row records both the prediction (regression baseline) and the literature-reference value, separated by a `notes` column documenting Joback's known limitations. Tolerances:

- BP: ±0.5 °C from regression baseline
- MP: ±0.5 °C from regression baseline
- VP: ±2 % relative

### Known limitations

| Limitation | Effect |
|---|---|
| Joback fails for water, methane, sulfur-rich, organometallic | API returns 422 with `joback_unsupported` |
| Joback under-estimates aromatic MP | Benzene predicted MP −82 °C (literature 5.5 °C) |
| Joback under-estimates long-alkane BP | n-octane predicted BP 109 °C (literature 126 °C) |
| Joback over-predicts BP for compounds that decompose before boiling | Caffeine predicted BP 367 °C (literature 178 °C, but caffeine sublimes) |
| Phase classification depends on predicted MP | Compounds with ambiguous MP (phenol, naphthalene predicted MP < 25 °C) get classified as "liquid" when actually solid at 25 °C |
| EPI Suite's specific Antoine + Modified Grain constants | Not implemented — would require parsing EPI Suite's help-file appendix or reverse-engineering the binary |
| EPI Suite's high-temperature BP correction (Stein-Brown extension) | Not implemented — also in help-file appendix only |

These are documented in `docs/porting-notes.md` as findings for the EPA assessment.

---

## HENRYWIN — Henry's Law constant (substitution methodology)

### What EPI Suite does

EPA's `HENRYNT.exe` uses the **Meylan & Howard 1991** 59-bond contribution method:

> Meylan, W. M.; Howard, P. H. (1991). *Bond contribution method for estimating Henry's law
> constants.* Environ. Toxicol. Chem. **10**(10): 1283–1293.
> DOI: [10.1002/etc.5620101007](https://doi.org/10.1002/etc.5620101007).

### What we tried

For this pilot we attempted, in order:
1. **Meylan-Howard 1991 directly** via the Wiley + Oxford Academic DOI pages — paywalled
2. **Open-source reimplementations on GitHub** — none found (`tnbrowncontam/ifsqsar` only has a Brown-2021 PPLFER model for Henry's Law; OPERA ships ML models, not bond contributions)
3. **Hine & Mookerjee 1975** (the methodological predecessor and common fallback) — also paywalled at ACS

This is itself an important EPA-assessment finding: **the canonical method behind one of EPI Suite's most-used estimators has no open reference implementation accessible to AI-assisted porting.**

### What this pilot actually does — the thermodynamic substitution

Rather than vendoring values we could not legitimately source, we substituted a transparent, fully-open thermodynamic stack:

```
log H (atm·m³/mol) = log P_vap (atm) − log S_w (mol/L) − 3
```

with the four constituent quantities sourced from openly published methods we already had:

| Quantity | Method | Reference |
|---|---|---|
| log K_ow | Wildman-Crippen 1999 atom contributions | *JCICS* **39**: 868–873; via `rdkit.Chem.Crippen.MolLogP` |
| T_b, T_m, ΔH_vap | Joback & Reid 1987 group contributions | *Chem. Eng. Comm.* **57**: 233–243; via `thermo` |
| log S_w | Yalkowsky General Solubility Equation (1980) | *J. Pharm. Sci.* **69**(8): 912–922 |
| log P_vap (25 °C) | Mackay/Clausius-Clapeyron from T_b | Mackay (1991), *Multimedia Environmental Models* |

The orchestrator at `src/episuite_ports/henrywin/henrywin.py` chains these into a single `predict(smiles) → HenryPrediction` call. Every intermediate quantity (logKow, BP, MP, Sw, VP, phase) is surfaced in the response payload so the caller can audit the calculation.

### `model_version` makes the substitution explicit

The response `model_version` is a literal description of the methodology stack:

```
yalkowsky-gse + crippen-logp + joback-vp + mackay-clausius-clapeyron
```

If a future contributor obtains the Meylan-Howard 1991 paper and ports it faithfully, that handler should set `model_version = "meylan-howard1991"`. Existing API consumers can branch on the string to apply different post-processing or confidence weighting.

### 15-compound regression set

`tests/fixtures/henrywin_reference.csv` contains 15 compounds with both predicted (regression baseline, ±0.05 log unit tolerance) and literature Henry's Law values. Typical observations:

- Hydrophobic non-H-bonders (benzene, toluene, naphthalene, PCB-1, atrazine): predicted log H within ±0.5 log unit of literature
- Long alkanes (octane, hexane): predicted log H ~1.5 log units low (Joback under-estimates BP for long chains)
- Polar H-bonders (ethanol, acetone, phenol, aniline): predicted log H 1–2 log units high (Yalkowsky GSE under-estimates aqueous solubility for strong H-bonders)

These divergences are expected for a four-stage thermodynamic estimator and are documented in `docs/porting-notes.md` as findings, not as bugs to fix.

### Known limitations

| Limitation | Effect |
|---|---|
| Joback fails for water, methane, aldehyde-on-aromatic | API returns 422 `joback_unsupported` |
| Crippen logKow is systematically low for hydrocarbons | Henry's Law estimates skew low for paraffins by ~1 log unit |
| Yalkowsky GSE was trained on rigid molecules | Flexible polar molecules show 1–2 log unit deviations |
| No dissociation / ionization handling | Acids and bases at non-zero pH are not corrected |
| Single temperature (25 °C) | No T-dependent model implemented yet |
| EPI Suite's tabulated experimental fallback (used when measured data exists) is not implemented | Every input goes through the estimation path |
