# episuite-ports

Modern Linux-native port of EPA EPI Suite chemistry estimators.

**Pilot status (v0.3.0)**:
- **BIOWIN3 / BIOWIN4** — ultimate + primary aerobic biodegradation (Boethling et al. 1994)
- **MPBPWIN** — melting point + boiling point + vapor pressure (Joback & Reid 1987 + Gold & Ogle 1969 + Mackay/Clausius-Clapeyron)
- **HENRYWIN** — Henry's Law constant via thermodynamic stack (Wildman-Crippen logKow + Yalkowsky GSE + Mackay/Clausius-Clapeyron VP). The canonical EPA method (Meylan-Howard 1991) is paywalled with no open reimplementation, so this pilot substitutes a transparent open methodology surfaced via `model_version`. See `docs/methodology.md` for the detailed substitution rationale.

This repo is an artifact of an EPA porting-feasibility assessment — it ports closed-source Win32 calculation engines (`BIOWINNT.exe`, `MPBPNT.exe`, `HENRYNT.exe`) to a fully open Python service that runs on Linux without Wine.

## Quickstart

### Local (uv)

```bash
uv sync
uv run pytest                          # 189 tests, ~1s
uv run python -m episuite_ports        # serves on http://0.0.0.0:8003
```

### Docker

```bash
docker compose up -d gateway           # builds + starts on http://localhost:8003
docker compose ps                       # should report (healthy)
```

### Curl

```bash
curl -s http://localhost:8003/health
# {"status":"ok","rdkit":"2026.03.1","service":"episuite-ports","version":"0.2.0"}

curl -s -X POST http://localhost:8003/rest/episuite/biowin \
  -H 'Content-Type: application/json' \
  -d '{"structure":"c1ccccc1","name":"benzene"}' \
  | python3 -m json.tool

curl -s -X POST http://localhost:8003/rest/episuite/mpbpwin \
  -H 'Content-Type: application/json' \
  -d '{"structure":"c1ccccc1","name":"benzene"}' \
  | python3 -m json.tool

curl -s -X POST http://localhost:8003/rest/episuite/henrywin \
  -H 'Content-Type: application/json' \
  -d '{"structure":"c1ccccc1","name":"benzene"}' \
  | python3 -m json.tool
```

OpenAPI docs at `http://localhost:8003/docs`.

## API surface

Mirrors the legacy `[RoutePrefix("rest/episuite")]` shape from `USEPA/EPISuiteAPI.Net`.

| Method | Path                       | Purpose                                                    |
|--------|----------------------------|------------------------------------------------------------|
| GET    | `/health`                  | Liveness + RDKit version                                   |
| POST   | `/rest/episuite/biowin`    | BIOWIN3 + BIOWIN4 from a SMILES                            |
| POST   | `/rest/episuite/mpbpwin`   | MP, BP, vapor pressure (at 25 °C) from a SMILES            |
| POST   | `/rest/episuite/henrywin`  | Henry's Law constant (atm·m³/mol + dimensionless) from a SMILES |
| GET    | `/docs`                    | Interactive OpenAPI explorer (Swagger)                     |

Both endpoints accept the same `Chemical` payload:

```json
{ "structure": "<SMILES>", "name": "optional", "cas": "optional" }
```

### `/rest/episuite/biowin` response

```json
{
  "smiles": "c1ccccc1",
  "canonical_smiles": "c1ccccc1",
  "molecular_weight": 78.11,
  "b3_score": 2.44,
  "b3_category": "months",
  "b4_score": 3.39,
  "b4_category": "weeks",
  "fragment_counts": { "...": 0 },
  "model_version": "boethling1994-via-ifsqsar-1.1.1"
}
```

### `/rest/episuite/mpbpwin` response

```json
{
  "smiles": "c1ccccc1",
  "canonical_smiles": "c1ccccc1",
  "molecular_weight": 78.05,
  "boiling_point_c": 85.43,
  "boiling_point_method": "joback1987",
  "melting_point_c": -82.82,
  "melting_point_method": "average(joback1987, gold-ogle1969)",
  "melting_point_joback_c": -101.87,
  "melting_point_gold_ogle_c": -63.78,
  "vapor_pressure_pa_25c": 12694.0,
  "vapor_pressure_mmhg_25c": 95.21,
  "vapor_pressure_method": "clausius-clapeyron-from-Tb",
  "phase_at_25c": "liquid",
  "model_version": "joback1987 + gold-ogle1969 + mackay-clausius-clapeyron"
}
```

Joback fails for compounds it cannot classify (water, methane, transition metals) — the endpoint returns 422 with `{"error": "joback_unsupported", "detail": "..."}`.

### `/rest/episuite/henrywin` response

```json
{
  "smiles": "c1ccccc1",
  "canonical_smiles": "c1ccccc1",
  "molecular_weight": 78.05,
  "log_kow_crippen": 1.69,
  "boiling_point_c": 85.43,
  "melting_point_c": -82.82,
  "log_sw_mol_per_L": -1.19,
  "sw_mol_per_L": 0.065,
  "vapor_pressure_pa_25c": 12686,
  "phase_at_25c": "liquid",
  "log_h_atm_m3_per_mol": -2.72,
  "h_atm_m3_per_mol": 0.00192,
  "h_dimensionless": 0.0786,
  "model_version": "yalkowsky-gse + crippen-logp + joback-vp + mackay-clausius-clapeyron"
}
```

The HENRYWIN endpoint surfaces every intermediate quantity (logKow, BP, MP, Sw, VP, phase) so callers can audit how each Henry's Law estimate was derived. The `model_version` string makes the chosen methodology explicit — important because we substituted a thermodynamic stack for the paywalled Meylan-Howard 1991 bond-contribution method.

## Scope

| Component | Status |
|-----------|--------|
| BIOWIN3 / BIOWIN4 (Boethling 1994)  | ✅ implemented |
| MPBPWIN — BP (Joback)               | ✅ implemented |
| MPBPWIN — MP (Joback + Gold-Ogle avg) | ✅ implemented |
| MPBPWIN — VP (Mackay/Clausius-Clapeyron) | ✅ implemented |
| BIOWIN1 / BIOWIN2 (Howard 1992)     | ⏳ follow-on |
| BIOWIN5 / BIOWIN6 (Tunkel 2000 MITI) | ⏳ follow-on |
| BIOWIN7 (anaerobic)                 | ⏳ follow-on |
| MPBPWIN BP via Stein-Brown (extended Joback) | ⏳ follow-on |
| MPBPWIN VP via Modified Antoine     | ⏳ follow-on (constants in EPI Suite help-file appendix) |
| HENRYWIN — thermodynamic stack       | ✅ implemented (substitution methodology — see `docs/methodology.md`) |
| HENRYWIN — Meylan-Howard 1991 bond table | ⏳ follow-on (requires paywalled paper access) |
| Wine-hosted regression oracle       | placeholder in `docker-compose.yml` (`profiles: oracle`) |
| OPERA cross-check service           | ⏳ follow-on |
| PAH (4+ ring) post-processing rule  | ⏳ documented in `docs/porting-notes.md` |

## Tech stack

- **Python 3.12** (strict mypy, ruff lint)
- **RDKit 2026.3** — SMILES parsing, SMARTS substructure matching
- **thermo 0.6** + **chemicals** — Joback group-contribution implementation
- **FastAPI** + **Pydantic 2** — HTTP gateway
- **uvicorn** — ASGI server
- **uv** — project + lockfile management
- **pytest** — unit + integration suite (189 tests)
- **Docker** + **Docker Compose v2** — deployment
- **Wine** (deferred) — running original EPA `.exe`s as a regression oracle

## Repo layout

```
episuite-ports/
├── README.md                        # this file
├── pyproject.toml + uv.lock         # dependency pin
├── ruff.toml                        # lint config
├── Dockerfile + docker-compose.yml  # deployment
├── docs/
│   ├── methodology.md               # per-method citation map + provenance
│   └── porting-notes.md             # AI-velocity assessment for the EPA pilot
├── src/episuite_ports/
│   ├── api.py + models.py           # FastAPI gateway (both routes)
│   ├── __main__.py                  # uvicorn entry
│   ├── biowin/
│   │   ├── coefficients/
│   │   │   ├── boethling1994.json   # 41 fragments + intercepts (BIOWIN3 + BIOWIN4)
│   │   │   └── README.md            # license + provenance
│   │   ├── fragments.py             # JSON loader
│   │   ├── matcher.py               # RDKit SMARTS counter
│   │   ├── biowin34.py              # predict(smiles) -> BiowinPrediction
│   │   └── categories.py            # score → 7-point timeframe label
│   ├── mpbpwin/
│   │   ├── joback.py                # thermo.Joback wrapper (BP + MP + Hvap)
│   │   ├── melting.py               # Gold-Ogle + averaging
│   │   ├── vapor.py                 # Mackay/Clausius-Clapeyron VP at 25 °C
│   │   └── mpbpwin.py               # predict(smiles) -> MpBpVpPrediction
│   └── henrywin/
│       ├── coefficients/README.md   # methodology decision log (Meylan paywall + Yalkowsky/Crippen substitution)
│       ├── water_solubility.py      # Crippen logKow + Yalkowsky GSE
│       ├── henry.py                 # log H = log P_vap - log Sw - 3 (thermodynamic combiner)
│       └── henrywin.py              # predict(smiles) -> HenryPrediction
└── tests/
    ├── unit/                         # ~165 unit tests
    ├── integration/                  # FastAPI TestClient (all 3 routes)
    └── fixtures/
        ├── biowin34_reference.csv
        ├── mpbpwin_reference.csv
        └── henrywin_reference.csv
```

## Citations

### BIOWIN3 / BIOWIN4
- **Boethling, R. S.; Howard, P. H.; Meylan, W.; Stiteler, W.; Beauman, J.; Tirado, N.** (1994).
  *Group contribution method for predicting probability and rate of aerobic biodegradation.*
  Environ. Sci. Technol. **28**(3): 459–465.
  DOI: [10.1021/es00052a018](https://doi.org/10.1021/es00052a018).
- **Brown, T. N.** *ifsqsar* v1.1.1 (https://github.com/tnbrowncontam/ifsqsar) — open-source
  partial reference implementation. SMARTS encoding and rounded coefficients in this repo are
  transcribed from ifsqsar's `models/other_qsar_biowin{3,4}_*_mlrx.py`.

### MPBPWIN
- **Joback, K. G.; Reid, R. C.** (1987). *Estimation of pure-component properties from group
  contributions.* Chem. Eng. Comm. **57**: 233–243.
- **Stein, S. E.; Brown, R. L.** (1994). *Estimation of normal boiling points from group
  contributions.* J. Chem. Inf. Comput. Sci. **34**(3): 581–587.
  DOI: [10.1021/ci00019a016](https://doi.org/10.1021/ci00019a016).
- **Gold, P. I.; Ogle, G. J.** (1969). *Estimating thermophysical properties of liquids.*
  Chem. Eng. **76**(13): 119–122.
- **Mackay, D.** (1991, 2nd ed. 2001). *Multimedia Environmental Models: The Fugacity Approach.*
  Lewis Publishers / CRC Press.
- **Bell, C.** *thermo* (https://github.com/CalebBell/thermo) — Python implementation of the
  Joback group-contribution method used as the BP/MP backend.

### HENRYWIN (substituted methodology)
- **Wildman, S. A.; Crippen, G. M.** (1999). *Prediction of physicochemical parameters by atomic
  contributions.* J. Chem. Inf. Comput. Sci. **39**(5): 868–873. — implemented in
  `rdkit.Chem.Crippen.MolLogP`.
- **Yalkowsky, S. H.; Valvani, S. C.** (1980). *Solubility and partitioning. I. Solubility of
  nonelectrolytes in water.* J. Pharm. Sci. **69**(8): 912–922. — General Solubility Equation.
- *Note*: EPA's canonical HENRYWIN method (Meylan, W. M.; Howard, P. H. (1991). *Bond contribution
  method for estimating Henry's law constants.* Environ. Toxicol. Chem. **10**(10): 1283–1293.
  DOI: 10.1002/etc.5620101007) was unavailable for this pilot — paywalled with no open
  reimplementation found. See `docs/methodology.md`.

### Legacy code being ported
- **USEPA/EPISuiteAPI.Net** (https://github.com/USEPA/EPISuiteAPI.Net) — the closed-source
  Win32 binaries (`BIOWINNT.exe`, `MPBPNT.exe`, `HENRYNT.exe`, etc.) and .NET Framework 4.8 web
  API that this project replaces.

## License

MIT (this codebase). Numerical coefficients used in BIOWIN3/4, MPBPWIN, and HENRYWIN are facts
derived from peer-reviewed publications and are not copyrightable. SMARTS encodings (BIOWIN)
are credited to ifsqsar per its open-licensing posture; see
`src/episuite_ports/biowin/coefficients/README.md` and
`src/episuite_ports/henrywin/coefficients/README.md` for the per-estimator provenance log.
