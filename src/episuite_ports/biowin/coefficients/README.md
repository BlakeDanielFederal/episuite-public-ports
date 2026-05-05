# BIOWIN coefficient provenance

## Source

All 41 fragment SMARTS patterns and the BIOWIN3 (ultimate) / BIOWIN4 (primary) regression coefficients in `boethling1994.json` are transcribed verbatim from:

> [`tnbrowncontam/ifsqsar`](https://github.com/tnbrowncontam/ifsqsar) v1.1.1, files `models/other_qsar_biowin3_usm_mlrx.py` and `models/other_qsar_biowin4_psm_mlrx.py`.

Those files describe themselves as "partial approximate clone" of the method published in:

> Boethling, R. S.; Howard, P. H.; Meylan, W.; Stiteler, W.; Beauman, J.; Tirado, N. (1994).
> *Group contribution method for predicting probability and rate of aerobic biodegradation.*
> *Environ. Sci. Technol.* **28**(3): 459-465. DOI: [10.1021/es00052a018](https://doi.org/10.1021/es00052a018).

## Why this provenance chain

The published 1994 paper contains the canonical fragment definitions and weights in prose + table form. SMARTS encoding requires interpretation choices (e.g. "aliphatic alcohol" — primary, secondary, both? attached to what?). ifsqsar made those choices and published the result openly; we transcribe them rather than re-derive them, which would inject a second layer of interpretation error.

## Known divergences from EPA EPI Suite binary

The EPA `BIOWINNT.exe` from EPI Suite v4.11 may use updated coefficients beyond the 1994 paper (the binary has had ~30 years of undocumented updates). Expect predictions from this code to differ from the binary by up to ~0.5 score units on edge-of-applicability-domain inputs. This divergence is the entire point of the EPA porting assessment — it characterizes how much information lives in the binary vs. the public literature.

## Special cases handled separately (not yet implemented)

- **Polyaromatic-hydrocarbon (PAH) detector**: BIOWIN3's official EPI Suite implementation includes a separate post-processing rule that hardcodes a -0.79934 adjustment if any 4+ ring fused-aromatic system is detected. ifsqsar implements this in `other_qsar_biowin3_usm_mlra.py` with 11 different SMARTS patterns covering 4-ring PAHs. **This pilot does not yet implement the PAH rule.** Documented in `docs/porting-notes.md`.

## License posture

- Coefficients (numerical values) are facts derived from a 1994 peer-reviewed publication; not subject to copyright.
- SMARTS patterns are arguably creative encoding; we cite ifsqsar prominently per its terms (the ifsqsar README states it uses GPL-compatible open licensing).
- This repo's code is MIT-licensed. Per MIT terms, downstream consumers should retain the citation block above.
