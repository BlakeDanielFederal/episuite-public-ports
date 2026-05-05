"""BIOWIN biodegradability estimators (EPI Suite port)."""

from .biowin34 import MODEL_VERSION, BiowinPrediction, predict
from .categories import score_to_category
from .fragments import Fragment, load_coefficients, load_fragments
from .matcher import InvalidSmilesError, MatchResult, analyze

__all__ = [
    "MODEL_VERSION",
    "BiowinPrediction",
    "Fragment",
    "InvalidSmilesError",
    "MatchResult",
    "analyze",
    "load_coefficients",
    "load_fragments",
    "predict",
    "score_to_category",
]
