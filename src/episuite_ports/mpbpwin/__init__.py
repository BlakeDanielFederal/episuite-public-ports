"""MPBPWIN — melting point, boiling point, vapor pressure estimators (EPI Suite port)."""

from .joback import JobackError, JobackResult
from .joback import estimate as joback_estimate
from .melting import averaged_tm, gold_ogle_tm
from .mpbpwin import MODEL_VERSION, MpBpVpPrediction, predict
from .vapor import VaporPressureResult, estimate_vp

__all__ = [
    "MODEL_VERSION",
    "JobackError",
    "JobackResult",
    "MpBpVpPrediction",
    "VaporPressureResult",
    "averaged_tm",
    "estimate_vp",
    "gold_ogle_tm",
    "joback_estimate",
    "predict",
]
