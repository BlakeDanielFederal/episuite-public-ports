"""FastAPI gateway for EPI Suite ports.

Mirrors the legacy USEPA/EPISuiteAPI.Net route shape (`/rest/episuite/...`).
"""

from __future__ import annotations

import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import rdkit
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from . import __version__
from .biowin import InvalidSmilesError
from .biowin import predict as biowin_predict
from .henrywin import predict as henrywin_predict
from .models import (
    BiowinResult,
    Chemical,
    ErrorResponse,
    HealthResponse,
    HenryResult,
    MpBpVpResult,
)
from .mpbpwin import JobackError
from .mpbpwin import predict as mpbpwin_predict

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logger.info(
        "episuite-ports v%s starting; rdkit=%s",
        __version__,
        rdkit.__version__,
    )
    yield
    logger.info("episuite-ports shutdown complete")


app = FastAPI(
    title="EPI Suite Ports — BIOWIN + MPBPWIN + HENRYWIN",
    version=__version__,
    description=(
        "Linux-native re-implementation of EPA EPI Suite estimators. "
        "BIOWIN3/4: aerobic biodegradation (Boethling et al. 1994). "
        "MPBPWIN: melting point + boiling point + vapor pressure "
        "(Joback & Reid 1987 + Gold & Ogle 1969 + Mackay/Clausius-Clapeyron). "
        "HENRYWIN: Henry's Law air/water partition via thermodynamic stack "
        "(Wildman-Crippen logKow + Yalkowsky GSE + Mackay/Clausius-Clapeyron VP). "
        "Mirrors the legacy USEPA/EPISuiteAPI.Net route shape."
    ),
    lifespan=lifespan,
)

_cors_origins = os.environ.get("CORS_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse, tags=["meta"])
async def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        rdkit=rdkit.__version__,
        service="episuite-ports",
        version=__version__,
    )


@app.post(
    "/rest/episuite/biowin",
    response_model=BiowinResult,
    responses={422: {"model": ErrorResponse}},
    tags=["episuite"],
    summary="BIOWIN3 + BIOWIN4 aerobic biodegradation",
)
async def biowin(chemical: Chemical) -> BiowinResult:
    try:
        pred = biowin_predict(chemical.structure)
    except InvalidSmilesError as exc:
        raise HTTPException(
            status_code=422,
            detail={"error": "invalid_smiles", "detail": str(exc)},
        ) from exc

    return BiowinResult(
        smiles=pred.smiles,
        canonical_smiles=pred.canonical_smiles,
        molecular_weight=pred.molecular_weight,
        b3_score=pred.b3_score,
        b3_category=pred.b3_category,
        b4_score=pred.b4_score,
        b4_category=pred.b4_category,
        fragment_counts=pred.fragment_counts,
        model_version=pred.model_version,
    )


@app.post(
    "/rest/episuite/mpbpwin",
    response_model=MpBpVpResult,
    responses={422: {"model": ErrorResponse}},
    tags=["episuite"],
    summary="MPBPWIN — melting point + boiling point + vapor pressure",
)
async def mpbpwin(chemical: Chemical) -> MpBpVpResult:
    try:
        pred = mpbpwin_predict(chemical.structure)
    except JobackError as exc:
        raise HTTPException(
            status_code=422,
            detail={"error": "joback_unsupported", "detail": str(exc)},
        ) from exc

    return MpBpVpResult(
        smiles=pred.smiles,
        canonical_smiles=pred.canonical_smiles,
        molecular_weight=pred.molecular_weight,
        boiling_point_c=pred.boiling_point_c,
        boiling_point_method=pred.boiling_point_method,
        melting_point_c=pred.melting_point_c,
        melting_point_method=pred.melting_point_method,
        melting_point_joback_c=pred.melting_point_joback_c,
        melting_point_gold_ogle_c=pred.melting_point_gold_ogle_c,
        vapor_pressure_pa_25c=pred.vapor_pressure_pa_25c,
        vapor_pressure_mmhg_25c=pred.vapor_pressure_mmhg_25c,
        vapor_pressure_method=pred.vapor_pressure_method,
        phase_at_25c=pred.phase_at_25c,
        model_version=pred.model_version,
    )


@app.post(
    "/rest/episuite/henrywin",
    response_model=HenryResult,
    responses={422: {"model": ErrorResponse}},
    tags=["episuite"],
    summary="HENRYWIN — Henry's Law constant air/water partition",
)
async def henrywin(chemical: Chemical) -> HenryResult:
    try:
        pred = henrywin_predict(chemical.structure)
    except JobackError as exc:
        raise HTTPException(
            status_code=422,
            detail={"error": "joback_unsupported", "detail": str(exc)},
        ) from exc

    return HenryResult(
        smiles=pred.smiles,
        canonical_smiles=pred.canonical_smiles,
        molecular_weight=pred.molecular_weight,
        log_kow_crippen=pred.log_kow_crippen,
        boiling_point_c=pred.boiling_point_c,
        melting_point_c=pred.melting_point_c,
        log_sw_mol_per_L=pred.log_sw_mol_per_L,
        sw_mol_per_L=pred.sw_mol_per_L,
        vapor_pressure_pa_25c=pred.vapor_pressure_pa_25c,
        phase_at_25c=pred.phase_at_25c,
        log_h_atm_m3_per_mol=pred.log_h_atm_m3_per_mol,
        h_atm_m3_per_mol=pred.h_atm_m3_per_mol,
        h_dimensionless=pred.h_dimensionless,
        model_version=pred.model_version,
    )


