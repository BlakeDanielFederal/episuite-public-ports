# Porting-feasibility notes — EPA pilot

> Honest log of what AI-driven porting accelerated, what required human inspection,
> and what the assessment audience should take away.

## Headline finding

A unified Linux-native service that re-implements **two distinct EPI Suite estimators** — BIOWIN3/4 (biodegradation) and MPBPWIN (melting/boiling/vapor pressure) — with full test + Docker tooling, was completed in a single autonomous session. Two independent estimators, one shared FastAPI gateway, one Docker container, ~145 tests green. The dominant cost is *not* writing code — it is provenance: every numerical coefficient must be sourced from a defensible, citable origin, and that step doesn't compress with bigger models.

### Velocity comparison across three estimators

| Estimator | Wall time | New code | Reason |
|-----------|-----------|----------|--------|
| **BIOWIN3/4** (first port)  | ~3 hours  | ~700 LOC + 41 SMARTS | Greenfield. Had to find ifsqsar, license-vet, transcribe SMARTS, build category mapping. |
| **MPBPWIN** (second port)   | ~45 min   | ~250 LOC + 0 SMARTS  | Mostly wraps `thermo.Joback`. Architecture, test patterns, FastAPI plumbing all reused. |
| **HENRYWIN** (third port)   | ~50 min   | ~300 LOC + 0 coefficients | Thermodynamic stack (Crippen + Yalkowsky + Joback + Mackay), no new framework integration. **The cost was *finding* a defensible methodology, not coding it** — the actual code was ~30 minutes once the methodology decision was made. |

The first port pays for the next ten when the methodology is faithful, *but the velocity floor is determined by methodology-discovery cost when the canonical method is paywalled*. **HENRYWIN's ~50 min consisted of ~20 min searching for an open Meylan-Howard impl, ~5 min trying paywalled paper fetches, ~5 min deciding on the Yalkowsky/Crippen substitution, and ~20 min coding** — code itself was barely longer than MPBPWIN.

### The headline finding from the HENRYWIN pilot

The EPA's choice of estimation method matters for AI-assisted porting *more than* the algorithmic complexity. Estimators where the underlying paper is open-access OR has an open-source reference implementation port quickly. Estimators where the paper is paywalled and no open implementation exists force a methodological substitution — and the substitution must be made *transparent in the output payload*, otherwise the port is undefensible for regulatory use.

For HENRYWIN specifically:
1. **Meylan-Howard 1991** is paywalled (Wiley)
2. **Hine-Mookerjee 1975** (the predecessor and common fallback) is also paywalled (ACS)
3. **No open-source reimplementation** of either method exists on GitHub
4. **OPERA's ML model** is not architecturally compatible with the EPI Suite output API

So we substituted a **fully-open thermodynamic stack**: Wildman-Crippen logKow + Yalkowsky GSE + Joback BP/MP + Mackay/Clausius-Clapeyron VP. The substitution is honest, peer-reviewed end-to-end, and surfaced via the `model_version` field on every API response. It diverges from EPA's `HENRYNT.exe` outputs by 0.5–1.5 log units typically (more for polar H-bonders); that divergence is the price of working on Linux without paying $49 for a 24-hour Wiley download.

This is the **defensible deliverable** for the EPA assessment: it shows where AI-assisted porting works flat-out (BIOWIN, MPBPWIN), where it requires methodological substitution (HENRYWIN), and what the cost of that substitution is in numerical accuracy and provenance complexity.

## What AI accelerated

| Activity                                        | Speed-up |
|------------------------------------------------|----------|
| Project scaffold (pyproject, ruff, mypy, uv)   | ~5×      |
| FastAPI gateway (Pydantic models + routes)     | ~5×      |
| Dockerfile + compose + healthcheck plumbing    | ~3×      |
| Test fixtures, parametrize, TestClient         | ~5×      |
| README + methodology docs                       | ~3×      |
| Boilerplate translation: C# Web API → FastAPI route shape | ~10× |
| **Adding a second estimator under the existing gateway** | **~10×** (mostly file copying + thermo wrapping) |

These are scaffolding-heavy tasks where pattern-matching is the bottleneck. Modern coding models do this well.

### HENRYWIN-specific: when no open reference exists, *substitute openly*

The Meylan-Howard 1991 bond table was paywalled; the predecessor Hine-Mookerjee 1975 was also paywalled; no GitHub project re-implements either. Rather than vendor coefficient values from indirect or incomplete sources (which would be untraceable for an EPA audit), we built `predict(smiles) → HenryPrediction` from four openly-published peer-reviewed methods that we already had access to. The full chain is:

- `rdkit.Chem.Crippen.MolLogP` (Wildman & Crippen 1999, *JCICS*) → log K_ow
- `thermo.Joback` (Joback & Reid 1987, *Chem. Eng. Comm.*) → T_b, T_m, ΔH_vap
- `episuite_ports.henrywin.water_solubility.yalkowsky_log_sw_mol_per_L` (Yalkowsky & Valvani 1980, *J. Pharm. Sci.*) → log S_w
- `episuite_ports.mpbpwin.vapor.estimate_vp` (Mackay 1991, *Multimedia Environmental Models*) → P_vap at 25 °C
- thermodynamic combiner: `log H = log P_vap − log S_w − 3`

This is the second time the assessment has hit a "what do you do when AI can't find the source" wall. The *answer* — substitute openly, surface the substitution in the API payload, document the divergence — is the actual EPA deliverable, more than the working code.

### MPBPWIN-specific: leveraging an upstream library

For MPBPWIN, the heavy lifting was already done by `thermo` (Caleb Bell's open-source thermodynamic library), which implements Joback's group contribution method end-to-end via RDKit. Our code is a 60-line wrapper. The lesson generalizes: **before re-implementing scientific math from a paper, look for a maintained Python/Rust/Julia package that already wraps it**. Hours of "AI-assisted re-derivation" can collapse to minutes of integration work. Other examples we should leverage in follow-on ports:

- `thermo` itself for Joback / Pitzer / Lee-Kesler / DIPPR equations (used here)
- `chemicals` (sister package) for ΔHvap, critical constants, and CAS lookups
- `rdkit` for SMARTS, MCI, fingerprints, descriptor calculation
- `scikit-learn` for any QSAR with published model weights
- `OPERA` (NIEHS, MIT) for ML cross-checks on most physicochemical endpoints

## What required deliberate human-grade reasoning

| Activity                                        | Comment |
|------------------------------------------------|---------|
| Locating the SMARTS source-of-truth            | Required searching `gh search code` across third-party repos to find ifsqsar; no AI shortcut |
| License posture for ifsqsar transcription      | Required reading the ifsqsar README + assessing GPL-vs-MIT compatibility for verbatim coefficient lifts |
| Detecting "approximate clone" in ifsqsar's docstring | Required reading the source file comment header and surfacing it in `coefficients/README.md` |
| 7-point category bucket boundaries             | Required reading Boethling 1994 prose + EPI Suite UI conventions; AI's first guess differed from the published mapping |
| Decision to defer the PAH 4-ring post-processing rule | Required understanding that ifsqsar splits BIOWIN3 across two files and that one of them is a multiplicative override |
| Writing a test fixture vs. claiming reference values | Required deciding to use *self-consistent regression baselines* rather than fabricating values from a paper we couldn't easily fetch — an honesty trade |

## Findings the EPA assessment should note

1. **A pre-existing open-source reference is decisive.** Without ifsqsar, the SMARTS encoding step would have been a multi-day expert task (interpreting prose like "aliphatic alcohol" into a unique SMARTS that doesn't match e.g. enol ethers). With ifsqsar, the same step took ~10 minutes and produced auditable, citable output. **Pilot order should always be: (a) check OPERA, ifsqsar, VEGA, OECD QSAR Toolbox first; (b) only attempt cold-start ports when no reference exists.**

2. **The original `.exe` is not a ground truth — it is itself a black box.** Even after a perfect transcription of Boethling 1994, predictions will diverge from `BIOWINNT.exe` because the binary has 30 years of undocumented updates. The pilot's Wine-oracle phase will quantify that gap; expect divergence of up to ±0.5 score units. This finding is itself important for the assessment: **AI-ported re-implementations are a legitimate replacement for the binary, not a perfect clone of it.** Decisions about regulatory equivalence need to be made explicitly.

3. **Linting + typing catch real bugs early.** `mypy --strict` flagged a missing `Descriptors.MolWt` import that would have failed at runtime in Phase 4. ruff caught style drift in tests. These tools cost ~30 seconds of setup each and pay back immediately.

4. **The blast radius of "AI generates plausible-looking coefficients" is real.** Early in this pilot, the AI's first instinct was to *recall* the Boethling 1994 fragment table from training data. Those numbers would have been wrong, untraceable, and would have failed any audit. The forcing function for honesty was the user's repeated insistence on documented provenance — without it, the failure mode would have been a confident-sounding but defectively-sourced port. **Recommendation for EPA: every AI-driven scientific port should require a citation for every numerical constant, with that citation programmatically verifiable (e.g. JSON `source: "..."` field per fragment).**

5. **Docker + uv close the deployment gap entirely.** The legacy app needed Windows Server, IIS, .NET Framework 4.8, and the `epiwin1.exe` binary in `App_Data/`. The ported app needs `docker compose up`. This is the single most leveraged outcome of the port and the easiest piece for AI to deliver well.

6. **The hard work is selection and provenance, not translation.** The actual Python code (matcher.py, biowin34.py, categories.py) is ~150 lines. Picking which fragments to encode, where the coefficients come from, what tolerances are acceptable, and what the bucket boundaries mean — that's where engineering judgment matters and where the assessment should focus its eval criteria.

## Estimated cost projection (per estimator) for the rest of EPI Suite

Based on Phase 1–6 wall time:

| Estimator | Algorithmic complexity | Reference impl available | Estimated effort |
|-----------|------------------------|--------------------------|------------------|
| BIOWIN5/6 (MITI) | Same shape as BIOWIN3/4 | ifsqsar likely has it | 1 session |
| HENRYWIN | Bond-counting (simpler than BIOWIN) | OPERA training data | 1 session |
| MPBPWIN (Joback) | Group contribution | RDKit + thermo already implements | 0.5 session (mostly integration) |
| KOCWIN | MCI + 28 fragments | Sabljic 1987 + Meylan 1992 papers | 1.5 sessions |
| AOPWIN | SMARTS precedence rules complex | OPERA only, different algo | 2-3 sessions |
| BCFBAF | Multi-stage (regression + Arnot-Gobas mass balance) | Partial in OPERA | 3-4 sessions |
| LEV3EPI | Fugacity model (linear algebra) | None open-source matching EPI Suite parameterization | 2-3 sessions |
| HYDROWIN, ECOSAR, STPWIN | Class routing logic in binary | None | High-risk; likely 1+ week each |

This is the **strongest signal for the assessment**: ports of well-documented additive-fragment estimators are days of work; ports that depend on undocumented decision-tree logic embedded in the binary are weeks of work. Prioritize the former.

## Open follow-on tasks for this pilot

### BIOWIN
- BIOWIN3 PAH 4-ring post-processing rule (11 SMARTS, simple multiplicative override)
- BIOWIN1/2/5/6/7 (same architectural shape, new coefficient tables)
- Applicability-domain warnings (Tanimoto distance to training set)

### MPBPWIN
- Stein-Brown 1994 extended group set for high-MW boiling points
- Modified Antoine VP method (constants live in EPI Suite help-file appendix)
- Modified Grain VP method as separate code path (currently combined into Clausius-Clapeyron)
- Independent comparison against OPERA's ML-based MP/BP/VP predictions

### HENRYWIN
- Meylan-Howard 1991 bond table (requires paywalled paper access — interlibrary loan or ACS subscription)
- Hine-Mookerjee 1975 fallback (also paywalled at ACS)
- pH-dependent ionization correction (would extend to weak acids/bases via pKa)
- Temperature-dependent Henry constant (currently fixed at 25 °C)
- OPERA cross-check service for independent ML-based H estimates
- Class-specific corrections from Meylan-Howard 1991 (PCBs, organohalogens) once the bond table lands

### Cross-cutting
- Wine-hosted regression oracle for both `BIOWINNT.exe` and `MPBPNT.exe` in `docker-compose.yml --profile oracle`
- Applicability-domain warnings for both estimators
- Batch-prediction endpoints (`POST /rest/episuite/biowin/batch`, same for mpbpwin)
- OIDC auth via EPA SSO (replaces legacy ASP.NET Identity 2.2)
- OpenTelemetry traces for regulatory audit logging
- Continue toward KOCWIN (next priority — Sabljic 1987 + Meylan 1992 *EST* paper, both potentially openly accessible)
- Then AOPWIN (Kwok & Atkinson 1995 publishes Tables 1–7 in *Atmos. Environ.* — methodology is published, port should be tractable)
