"""Exception types shared by the loader, the time-series aggregation and the model/solver."""
from __future__ import annotations


class DataError(ValueError):
    """Raised by the loader for any validation failure (no LP is built)."""


class ModelError(ValueError):
    """Raised before a solve when the LP breaks a model rule (L1: no integer or binary column anywhere, DECISIONS 77)."""
