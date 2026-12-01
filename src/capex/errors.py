"""Exception types shared by the loader and the time-series aggregation."""
from __future__ import annotations


class DataError(ValueError):
    """Raised by the loader for any validation failure (no LP is built)."""
