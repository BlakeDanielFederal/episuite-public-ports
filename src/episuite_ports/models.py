"""Pydantic request/response schemas for the EPI Suite ports API."""

from __future__ import annotations

from pydantic import BaseModel, Field


class Chemical(BaseModel):
    """Inbound payload mirrors the legacy USEPA/EPISuiteAPI.Net Chemical model."""

    structure: str = Field(
        ..., min_length=1, description="SMILES representation of the chemical"
    )
    name: str | None = Field(
        default=None, description="Optional friendly name for logging"
    )
    cas: str | None = Field(default=None, description="Optional CAS registry number")


class BiowinResult(BaseModel):
    """BIOWIN3 + BIOWIN4 prediction response."""

    smiles: str
    canonical_smiles: str
    molecular_weight: float
    b3_score: float = Field(description="BIOWIN3 ultimate biodegradation score")
    b3_category: str
    b4_score: float = Field(description="BIOWIN4 primary biodegradation score")
    b4_category: str
    fragment_counts: dict[str, int]
    model_version: str


class MpBpVpResult(BaseModel):
    """MPBPWIN melting + boiling + vapor pressure response."""

    smiles: str
    canonical_smiles: str
    molecular_weight: float

    boiling_point_c: float = Field(description="Estimated boiling point in °C")
    boiling_point_method: str

    melting_point_c: float = Field(
        description="Average of Joback and Gold-Ogle melting-point methods, °C"
    )
    melting_point_method: str
    melting_point_joback_c: float
    melting_point_gold_ogle_c: float

    vapor_pressure_pa_25c: float = Field(description="Vapor pressure at 25 °C in Pascal")
    vapor_pressure_mmhg_25c: float = Field(description="Vapor pressure at 25 °C in mmHg")
    vapor_pressure_method: str
    phase_at_25c: str = Field(description="One of: solid, liquid, gas")

    model_version: str


class HenryResult(BaseModel):
    """HENRYWIN — Henry's Law constant air/water partition response."""

    smiles: str
    canonical_smiles: str
    molecular_weight: float

    log_kow_crippen: float = Field(description="Wildman-Crippen 1999 log K_ow")
    boiling_point_c: float
    melting_point_c: float
    log_sw_mol_per_L: float = Field(description="Yalkowsky GSE log10 aqueous solubility, mol/L")
    sw_mol_per_L: float
    vapor_pressure_pa_25c: float
    phase_at_25c: str

    log_h_atm_m3_per_mol: float = Field(
        description="log10 Henry's Law constant in atm·m³/mol at 25 °C"
    )
    h_atm_m3_per_mol: float
    h_dimensionless: float = Field(description="H / (R·T) at 25 °C — air/water concentration ratio")

    model_version: str


class HealthResponse(BaseModel):
    status: str
    rdkit: str
    service: str
    version: str


class ErrorResponse(BaseModel):
    error: str
    detail: str | None = None
