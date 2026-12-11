"""Performance record (formulation 8 hook 15): stage clock with peak RSS, machine description. Non-canonical, never fingerprinted."""
from __future__ import annotations

import os
import platform
import time
from contextlib import contextmanager
from importlib.metadata import version
from pathlib import Path
from typing import Iterator

NAN = float("nan")


def _proc_field(path: str, key: str) -> str | None:
    """Value text of the first `key<sep>value` line of a /proc file; None when the file or the key is absent."""
    try:
        for line in Path(path).read_text().splitlines():
            name, _, value = line.partition(":")
            if name.strip() == key:
                return value.strip()
    except OSError:
        pass
    return None


def vm_hwm_mb() -> float:
    """Peak resident set size of this process in MB (`VmHWM`); NaN where /proc is unavailable (never an error)."""
    text = _proc_field("/proc/self/status", "VmHWM")
    return int(text.split()[0]) / 1024.0 if text else NAN


def os_image() -> str:
    try:
        for line in Path("/etc/os-release").read_text().splitlines():
            if line.startswith("PRETTY_NAME="):
                return line.partition("=")[2].strip().strip('"')
    except OSError:
        pass
    return platform.platform()


def machine(threads: object) -> dict:
    """Host and software description for `run.json` `machine`."""
    mem_kb = _proc_field("/proc/meminfo", "MemTotal")
    cpus = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count()
    return {"nproc": cpus, "cpu_model": _proc_field("/proc/cpuinfo", "model name") or platform.processor() or "unknown",
            "mem_total_mb": int(mem_kb.split()[0]) // 1024 if mem_kb else None, "os_image": os_image(),
            "python": platform.python_version(), "highs": version("highspy"), "threads": threads}


class Stages:
    """Wall time and `VmHWM` after each named stage of one run."""

    def __init__(self) -> None:
        self.seconds: dict[str, float] = {}
        self.rss_mb: dict[str, float] = {}

    @contextmanager
    def stage(self, name: str) -> Iterator[None]:
        t0 = time.perf_counter()
        yield
        self.seconds[name] = time.perf_counter() - t0
        self.rss_mb[name] = vm_hwm_mb()
