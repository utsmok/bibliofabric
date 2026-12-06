"""External contract monitor for scholarly metadata APIs (private, never published)."""

from bibliofabric_monitor.classify import (
    Classification,
    ClientOutcome,
    RawOutcome,
    RawRecord,
    SilentKind,
    classify_raw,
    client_returned,
    detect_quota_headers,
)
from bibliofabric_monitor.spec import (
    ApiBattery,
    AuthResult,
    BatteryCase,
    ClientObservation,
    ErrorConvention,
    Observation,
    Probe,
    ProbeContext,
    Req,
    TargetedProbe,
)

__version__ = "0.1.0"

__all__ = [
    "ApiBattery",
    "AuthResult",
    "BatteryCase",
    "Classification",
    "ClientObservation",
    "ClientOutcome",
    "ErrorConvention",
    "Observation",
    "Probe",
    "ProbeContext",
    "RawOutcome",
    "RawRecord",
    "Req",
    "SilentKind",
    "TargetedProbe",
    "__version__",
    "classify_raw",
    "client_returned",
    "detect_quota_headers",
]
