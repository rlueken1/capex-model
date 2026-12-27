"""G9-8e verifier: the non-solver speed-up leaves every output identical (DECISIONS 158 (3): "keeps Z and canonical outputs
identical", "no LP change"; formulation 8 hooks 10, 10a, 15; data-schema 5). Written from the spec; the source change was not read.

What is compared, per case, between the code under test and commit ac265f4 (the commit before G9-8e):
  * every file of the run folder (windows/, pf/, eval/ too) byte by byte (sha256), CSV as written. Two exceptions of hook 10: the
    `- run_id: ` line of assumptions.md, and its `- fingerprint: ` line, because the fingerprint hashes the git commit;
  * run.json: hook 10 calls it non-canonical as a whole. Its fields that are a pure function of case and LP (Z, Z_net, status,
    pool, sizes, iterations, price_range, ...) must still be equal; VOLATILE names the fields left out;
  * the LP of every solve of the run, in order (matrix, bounds, costs, row and column labels, scaling);
  * the names of the files written.
Exact equality everywhere, health values too: DECISIONS 158 asks for identical, so the 1e-12 allowance of hook 10a is not used.

The baseline is tests/golden/g9_8e/pins.json (sha256 only), written by running the code of ac265f4, never the code under test:
    python tests/test_g9_8e_identity.py --pin <checkout of ac265f4>
Last bits of a float can depend on the machine (DECISIONS 88). When a hash differs AND this machine or its package versions are not
those of the pins, the case is run again here with the code of ac265f4 (CAPEX_G98E_BASE=<checkout>, else `git archive`, fetched if
the clone is shallow) and the result of that run is the baseline. On the pinning machine a difference is a failure at once.
Do not regenerate the pins to make a test pass. A later item that changes an output on purpose says so and retires the case.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PINS = REPO / "tests" / "golden" / "g9_8e" / "pins.json"
BASE_COMMIT = "ac265f4"

# ================================================================ cases
FAST = ["T1", "T2a", "T3a", "T3b", "T4", "T5b_vres", "T5b_2zone", "T7b", "T7f", "T7h", "T7i", "T7p_a", "T7q", "T8b", "T8f",
        "T9a", "T9b", "T9c", "T9d", "T9e", "T9g", "T9h", "T9i", "T9k", "T9l", "T9m", "T9n", "pjm5bus", "genx_3zone"]
AS_BUILT = {"pool.identical": "off", "reserves.ramp_form": "row", "reserves.tiebreak_eps": 0}


def _rep(n: int) -> dict:
    return {"ts.mode": "clustered", "ts.n_periods": n}


# name -> (case, reserve set or None, switches)
STAGED = {
    "lcstor_1z_res_n4": ("rts_gmlc_x_lcstor_1z_res", "S1", _rep(4)),                    # builds, pools, linked storage
    "x_res_S3_n4": ("rts_gmlc_x_res", "S3", _rep(4)),                                   # three zones, three products
    "x_res_S3_asbuilt_n4": ("rts_gmlc_x_res", "S3", _rep(4) | AS_BUILT),                # unpooled, ramp rows, no tie-break cost
    "rts_res_n12": ("rts_gmlc_res", "S1", _rep(12)),                                    # fixed fleet
    "my_res_n5": ("rts_gmlc_x_my_res", "S1", _rep(5) | {"ts.shoulder.k": 1}),            # multi-year
    "nodal_px_n4": ("rts_gmlc_nodal_px", None, _rep(4)),                                # DC power flow, loop price setters
    "T9i_myopic": ("T9i", None, {"my.foresight": "myopic"}),                            # window chain with reserves
    "T9b_scaling_off": ("T9b", None, {"scaling": False}),
}
STAGED_FAST = ["T9i_myopic", "T9b_scaling_off"]
PLAIN_CI = ["genx_3zone_ms_growth_myopic"]                                              # myopic chain on a real-size case
RUNNER = {"runner_T9b": ("T9b", "case"), "runner_T9i": ("T9i", "case"), "runner_T9b_off": ("T9b", "off")}
FAST += STAGED_FAST
CI = [*(n for n in STAGED if n not in STAGED_FAST), *PLAIN_CI]
CASES = [*FAST, *RUNNER, *CI]

# ================================================================ what is left out of run.json / summary.json
VOLATILE = {
    "run_id", "timestamp",                                                              # hook 10, per run
    "git_commit", "dirty_diff_hash", "fingerprint", "fingerprint_sha256", "window_fingerprints", "input_fingerprint",   # code state
    "python", "packages", "solver_version",                                             # environment (pins.json `env`)
    "solve_time_s", "stage_s", "stage_rss_mb", "machine", "cpu_model",                  # hook 15, performance record
    "wall_s", "peak_rss_mb", "block_solve_s", "worker_peak_rss_mb", "partition_s"}      # summary.json and its `blocks` record


def stable(x):
    """`x` without the VOLATILE keys, at any depth."""
    if isinstance(x, dict):
        return {k: stable(v) for k, v in x.items() if k not in VOLATILE}
    return [stable(v) for v in x] if isinstance(x, list) else x


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_bytes(path: Path) -> bytes:
    """The bytes compared: the file as written; a .gz by its content (its header holds a time stamp)."""
    data = path.read_bytes()
    if path.suffix == ".gz":
        return gzip.decompress(data)
    if path.name == "assumptions.md":
        return b"".join(ln for ln in data.splitlines(keepends=True) if not ln.startswith((b"- run_id: ", b"- fingerprint: ")))
    if path.name == "case.staged.yaml":                                       # the runner's staged input names the folder of the repo
        return re.sub(rb"/\S*?/(cases|data)/", rb"<repo>/\1/", data)
    if path.name in ("run.json", "summary.json"):
        return json.dumps(stable(json.loads(data)), indent=1).encode()
    return data


NOT_HASHED = ("basis.npz", "run.log")                    # non-canonical (data-schema 5) / a log with seconds; presence is checked


def files_of(out: Path) -> dict[str, str]:
    paths = sorted(p for p in out.rglob("*") if p.is_file())
    return {p.relative_to(out).as_posix(): "" if p.name in NOT_HASHED else sha(file_bytes(p)) for p in paths}


def health_rows(out: Path) -> dict[str, list]:
    """Row -> [status, value as written, sha of the whole row]: readable when a check moves."""
    import csv
    path = out / "health.csv"
    if not path.exists():
        path = out / "run" / "health.csv.gz"
    rows = list(csv.DictReader(file_bytes(path).decode().splitlines(keepends=True)))
    return {f"{i}:{r['check_id']}": [r["status"], r["value"], sha(json.dumps(r).encode())[:12]] for i, r in enumerate(rows)}


def lp_hash(lp) -> str:
    import numpy as np
    h = hashlib.sha256()
    a = lp.a.tocsr()
    for name, v in (("shape", np.array(a.shape)), ("data", a.data), ("indices", a.indices), ("indptr", a.indptr), ("c", lp.c),
                    ("row_lo", lp.row_lo), ("row_hi", lp.row_hi), ("col_lo", lp.col_lo), ("col_hi", lp.col_hi)):
        v = np.asarray(v)
        v = v.astype(np.int64) if v.dtype.kind in "iu" else v.astype(np.float64)
        h.update(f"{name}{v.shape}".encode() + v.tobytes())
    for side in (lp.rows, lp.cols):
        for family, block in side.items():
            h.update(f"|{family}|".encode() + block.frame().to_csv(index=False).encode())
    s = lp.scaling
    h.update(repr((float(s.k_p), float(s.k_c), float(s.s_obj), lp.integrality is None)).encode())
    return h.hexdigest()


# ================================================================ worker: runs cases with the code of `root` in this process
def _run_folder(root: Path, name: str, out: Path, tmp: Path) -> list[str]:
    from capex.run import run_case
    from capex.solver import HighsSolver
    lps, original = [], HighsSolver.solve

    def solve(self, lp, *a, **k):
        lps.append(lp_hash(lp))
        return original(self, lp, *a, **k)

    if name in STAGED:
        import gate5b_run
        import res_run
        case, pset, switches = STAGED[name]
        if pset:
            switches = switches | res_run.switches_for(pset, "O2", "case")
        case_dir = gate5b_run.stage_case(case, "case", switches, {}, tmp / "staged", None)
    else:
        case_dir = root / "cases" / name
    HighsSolver.solve = solve
    try:
        run_case(case_dir, out)
    finally:
        HighsSolver.solve = original
    return lps


def _run_runner(root: Path, name: str, out: Path) -> None:
    case, pset = RUNNER[name]
    r = subprocess.run([sys.executable, str(root / "scripts" / "g9" / "res_run.py"), "run", case, pset, "na", "--out", str(out),
                        "--jobs", "1"], capture_output=True, text=True, cwd=root, timeout=300)
    if not (out / "run").exists():
        raise RuntimeError(r.stdout[-1500:] + r.stderr[-1500:])


def record_of(root: Path, name: str, out: Path) -> dict:
    """Everything compared for one case; the run folder stays in `out`."""
    with tempfile.TemporaryDirectory() as tmp:
        lps = _run_runner(root, name, out) if name in RUNNER else _run_folder(root, name, out, Path(tmp))
    main = json.loads((out / ("summary.json" if name in RUNNER else "run.json")).read_text())
    z = {k: repr(v) for k, v in main.items() if k.startswith("z") and isinstance(v, (int, float))}
    return {"z": z, "lp": lps, "files": files_of(out), "health": health_rows(out), "reserves": reserve_content(out)}


def reserve_content(out: Path) -> dict | None:
    """Rows, priced rows (lambda > 0.025 $/MW per h, formulation 7.3.16 B.5), total award of `reserve_prices`."""
    import pandas as pd
    found = [p for p in (out / "reserve_prices.csv", out / "run" / "reserve_prices.csv.gz") if p.exists()]
    if not found:
        return None
    t = pd.read_csv(found[0])
    return {"rows": len(t), "priced": int((t.price_usd_mwh > 0.025).sum()), "award_mw": round(float(t.award_mw.sum()), 3)}


def worker(root: Path, names: list[str], out: Path) -> None:
    sys.path[:0] = [str(root / "src"), str(root / "scripts"), str(root / "scripts" / "g9")]
    import capex
    assert Path(capex.__file__).resolve().parent == (root / "src" / "capex").resolve(), f"wrong code: {capex.__file__}"
    for name in names:
        try:
            rec = record_of(root, name, out / name)
        except Exception as exc:                                             # reported by the tests of this case only
            rec = {"error": f"{type(exc).__name__}: {exc}"}
        (out / f"{name}.record.json").write_text(json.dumps(rec))


def run_with(root: Path, names: list[str], out: Path) -> dict[str, dict]:
    """The records of `names`, solved by the code under `root` in a fresh process."""
    out.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith("CAPEX_")} | {"PYTHONPATH": str(root / "src")}
    r = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(root), "--cases", ",".join(names), "--out", str(out)],
                       capture_output=True, text=True, cwd=root, env=env)
    if r.returncode:
        raise RuntimeError(r.stdout[-3000:] + r.stderr[-3000:])
    return {n: json.loads((out / f"{n}.record.json").read_text()) for n in names}


def environment() -> dict:
    from importlib.metadata import version
    cpu = next((ln.split(":", 1)[1].strip() for ln in Path("/proc/cpuinfo").read_text().splitlines() if ln.startswith("model name")),
               "") if Path("/proc/cpuinfo").exists() else platform.processor()
    return {"python": platform.python_version(), "cpu": cpu, **{p: version(p) for p in ("numpy", "scipy", "pandas", "highspy")}}


def head_of(root: Path) -> str:
    git = lambda *a: subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, check=True).stdout.strip()
    dirty = git("status", "--porcelain", "--", "src", "scripts", "cases", "data")
    return git("rev-parse", "HEAD") + ("-dirty" if dirty else "")


def export(repo: Path, commit: str, dest: Path) -> Path:
    """The files of `commit` in `dest`, without git."""
    tar = subprocess.run(["git", "-C", str(repo), "archive", commit, "src", "scripts", "cases", "data", "tests"], capture_output=True)
    assert not tar.returncode, f"baseline commit not available here: {tar.stderr.decode()[-300:]}"
    dest.mkdir()
    subprocess.run(["tar", "-x", "-C", str(dest)], input=tar.stdout, check=True)
    return dest


def pin(root: Path, names: list[str]) -> None:
    """Write pins.json from `root`. A second run from an exported copy (another folder, no git, so commit "unknown") must agree:
    nothing random, dated, or dependent on the folder or the code state is in a hash."""
    head = head_of(root)
    assert head.startswith(BASE_COMMIT) and "dirty" not in head, f"the baseline is a clean {BASE_COMMIT}, not {head}"
    with tempfile.TemporaryDirectory() as tmp:
        one = run_with(root, names, Path(tmp) / "one")
        two = run_with(export(root, "HEAD", Path(tmp) / "copy"), names, Path(tmp) / "two")
    bad = {n: one[n].get("error") or two[n].get("error") or differences(one[n], two[n]) for n in names if "error" in one[n] or one[n] != two[n]}
    assert not bad, f"failed, or two runs of the same code differ: {bad}"
    PINS.parent.mkdir(parents=True, exist_ok=True)
    lines = ",\n".join(f"{json.dumps(n)}: {json.dumps(one[n], separators=(',', ':'))}" for n in names)
    PINS.write_text(f'{{"commit": "{head}",\n"env": {json.dumps(environment())},\n"cases": {{\n{lines}\n}}}}\n')


def differences(a: dict, b: dict) -> list[str]:
    out = [k for k in ("z", "lp", "health", "reserves") if a.get(k) != b.get(k)]
    fa, fb = a.get("files", {}), b.get("files", {})
    return out + sorted(f for f in fa.keys() | fb.keys() if fa.get(f) != fb.get(f))


def first_diff(old: Path, new: Path, n: int = 4) -> str:
    """The first differing lines of two files, for a failure message."""
    if not (old.exists() and new.exists()):
        return f"old exists {old.exists()}, new exists {new.exists()}"
    a, b = (file_bytes(p).decode(errors="replace").splitlines() for p in (old, new))
    rows = [f"  line {i + 1}\n    - {x[:300]}\n    + {y[:300]}" for i, (x, y) in enumerate(zip(a, b)) if x != y]
    return f"{len(rows)} differing lines, {len(a)} -> {len(b)} lines\n" + "\n".join(rows[:n])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("--pin", type=Path)
    cli.add_argument("--worker", type=Path)
    cli.add_argument("--cases", default=",".join(CASES))
    cli.add_argument("--out", type=Path)
    opts = cli.parse_args()
    if opts.worker:
        worker(opts.worker.resolve(), opts.cases.split(","), opts.out.resolve())
    elif opts.pin:
        pin(opts.pin.resolve(), opts.cases.split(","))
    else:
        cli.error("--pin or --worker")
    sys.exit(0)

# ================================================================ tests
import pytest  # noqa: E402

PINNED = json.loads(PINS.read_text()) if PINS.exists() else {"commit": "", "env": {}, "cases": {}}


def _params(per_file: bool):
    for name in CASES:
        marks = [pytest.mark.ci] if name in CI else []
        if not per_file:
            yield pytest.param(name, marks=marks, id=name)
            continue
        for f in PINNED["cases"].get(name, {}).get("files", {}):
            if not f.endswith(NOT_HASHED):
                yield pytest.param(name, f, marks=marks, id=f"{name}-{f}")


each_case = pytest.mark.parametrize("name", list(_params(False)))
each_file = pytest.mark.parametrize("name,file", list(_params(True)))


class Runs:
    """Lazy runs: the fast cases in one process, every other case in its own."""

    def __init__(self, root: Path):
        self.root, self.new, self.old, self.base = root, {}, {}, None

    @staticmethod
    def group(name: str) -> list[str]:
        return FAST if name in FAST else [name]

    def got(self, name: str) -> dict:
        if name not in self.new:
            self.new |= run_with(REPO, self.group(name), self.root / "new")
        assert "error" not in self.new[name], f"{name} did not run: {self.new[name]['error']}"
        return self.new[name]

    def base_code(self) -> Path:
        """A checkout of the baseline commit; the clone of CI is shallow, so the commit may have to be fetched."""
        if self.base is None:
            if os.environ.get("CAPEX_G98E_BASE"):
                self.base = Path(os.environ["CAPEX_G98E_BASE"]).resolve()
                assert head_of(self.base) == PINNED["commit"], "CAPEX_G98E_BASE is not a clean checkout of the baseline commit"
            else:
                git = lambda *a: subprocess.run(["git", "-C", str(REPO), *a], capture_output=True)
                if git("cat-file", "-e", PINNED["commit"] + "^{tree}").returncode:
                    git("fetch", "--depth=1", "origin", PINNED["commit"])
                self.base = export(REPO, PINNED["commit"], self.root / "base_code")
        return self.base

    def rerun_base(self, name: str) -> dict:
        if name not in self.old:
            self.old[name] = run_with(self.base_code(), [name], self.root / "old")[name]
            assert "error" not in self.old[name], self.old[name]
        return self.old[name]

    def check(self, name: str, pick, what: str, show=None):
        """`pick(record)` equal to the pins, or, on another machine, to a run of the baseline code here."""
        new, old = pick(self.got(name)), pick(PINNED["cases"][name])
        if new == old:
            return
        source = "pins"
        if environment() != PINNED["env"]:
            old, source = pick(self.rerun_base(name)), f"{BASE_COMMIT} run on this machine"
            if new == old:
                return
        pytest.fail(f"{name}: {what} differs from {source}\n{show(old, new) if show else f'- {old}{chr(10)}+ {new}'}", pytrace=False)

    def show_file(self, name: str, file: str) -> str:
        try:
            self.rerun_base(name)
        except Exception as exc:
            return f"(no baseline run to show the lines: {exc})"
        return first_diff(self.root / "old" / name / file, self.root / "new" / name / file)


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    return Runs(tmp_path_factory.mktemp("g98e"))


def test_pins_are_the_baseline_and_complete():
    assert PINNED["commit"].startswith(BASE_COMMIT) and "dirty" not in PINNED["commit"]
    assert list(PINNED["cases"]) == CASES


@each_file
def test_file_identical(name, file, runs):
    runs.check(name, lambda r: r["files"].get(file), file, lambda *_: runs.show_file(name, file))


@each_case
def test_no_file_added_or_dropped(name, runs):
    runs.check(name, lambda r: sorted(r["files"]), "the set of files",
               lambda old, new: f"dropped {sorted(set(old) - set(new))}, added {sorted(set(new) - set(old))}")


@each_case
def test_z_identical(name, runs):
    assert PINNED["cases"][name]["z"], "vacuous: no Z recorded"
    runs.check(name, lambda r: r["z"], "Z")


@pytest.mark.parametrize("name", [p for p in _params(False) if p.id not in RUNNER])
def test_lp_identical(name, runs):
    """Every LP handed to HiGHS, in order: a window, perfect-foresight or evaluation LP too."""
    assert PINNED["cases"][name]["lp"], "vacuous: no LP recorded"
    runs.check(name, lambda r: r["lp"], "the LPs solved")


@each_case
def test_health_identical(name, runs):
    def show(old, new):
        keys = [k for k in dict.fromkeys([*old, *new]) if old.get(k) != new.get(k)]
        return "\n".join(f"  {k}: {old.get(k)} -> {new.get(k)}" for k in keys[:20])
    assert PINNED["cases"][name]["health"], "vacuous: no health row recorded"
    runs.check(name, lambda r: r["health"], "health (status, value, row hash)", show)


# ---------------------------------------------------------------- the comparison itself
def test_reserve_tables_are_not_trivial():
    """The tables this item touches hold prices and awards, in every kind of reserve run that is pinned."""
    res = {n: r["reserves"] for n, r in PINNED["cases"].items() if r["reserves"]}
    priced = {n for n, r in res.items() if r["priced"] and r["award_mw"] > 0}
    assert {"T9a", "T9b", "T9c", "T9d", "T9e", "T9g", "T9h", "T9i", "T9l", "T9m", "T9n", "T9i_myopic"} <= priced
    assert {"runner_T9b", "runner_T9i", "lcstor_1z_res_n4", "x_res_S3_n4", "x_res_S3_asbuilt_n4", "my_res_n5"} <= priced
    assert res["rts_res_n12"]["award_mw"] > 0                                             # awards at price 0: a fleet with slack
    for n in ("T9i", "lcstor_1z_res_n4"):
        assert {"reserve_prices.csv", "reserve_price_setter.csv", "price_setter.csv", "duals_raw.csv"} <= set(PINNED["cases"][n]["files"])


def _edit(path: Path, change) -> None:
    lines = path.read_bytes().split(b"\n")
    head = lines[0].decode().split(",")
    for i, line in enumerate(lines[1:], start=1):
        cells = line.decode().split(",")
        if len(cells) == len(head) and (new := change(dict(zip(head, cells)))) is not None:
            lines[i] = ",".join(new.values()).encode()
            path.write_bytes(b"\n".join(lines))
            return
    raise AssertionError("no row to change")


def _last_bit(row):
    import math
    v = float(row["price_usd_mwh"])
    return row | {"price_usd_mwh": repr(math.nextafter(v, math.inf))} if v > 0 else None


def _format(row):
    v = row["award_mw"]
    return row | {"award_mw": v + "0"} if v.endswith(".0") and float(v) > 0 else None


@pytest.mark.parametrize("change", [_last_bit, _format], ids=["one cell, last bit", "same value, other format"])
def test_a_changed_cell_is_caught(change, runs, tmp_path):
    import shutil
    before = runs.got("T9b")["files"]
    out = shutil.copytree(runs.root / "new" / "T9b", tmp_path / "copy")
    assert files_of(out) == before                                                      # a copy as such changes nothing
    _edit(out / "reserve_prices.csv", change)
    after = files_of(out)
    assert [f for f in before if before[f] != after[f]] == ["reserve_prices.csv"]


def test_other_changes_are_caught(runs, tmp_path):
    """Row order, line ends, a run.json result, a health text, a dropped file; and the volatile fields are really left out."""
    import shutil
    before = runs.got("T9b")["files"]

    def changed(edit) -> list[str]:
        out = shutil.copytree(runs.root / "new" / "T9b", tmp_path / "copy", dirs_exist_ok=True)
        edit(out)
        after = files_of(out)
        shutil.rmtree(out)
        return sorted(f for f in before.keys() | after.keys() if before.get(f) != after.get(f))

    def swap(out):
        a = (p := out / "dispatch.csv").read_bytes().split(b"\n")
        a[1], a[2] = a[2], a[1]
        p.write_bytes(b"\n".join(a))

    def run_field(**kv):
        def edit(out):
            p = out / "run.json"
            assert set(kv) <= set(d := json.loads(p.read_text()))
            p.write_text(json.dumps(d | kv))
        return edit

    crlf = lambda out: (p := out / "rents.csv").write_bytes(p.read_bytes().replace(b"\n", b"\r\n"))
    text = lambda out: (p := out / "health.csv").write_bytes(p.read_bytes().replace(b"pass", b"warn", 1))
    assert changed(swap) == ["dispatch.csv"]
    assert changed(crlf) == ["rents.csv"]
    assert changed(text) == ["health.csv"]
    assert changed(lambda out: (out / "storage.csv").unlink()) == ["storage.csv"]
    assert changed(run_field(z_total_usd_yr=1.0)) == ["run.json"]
    assert changed(run_field(run_id="x", timestamp="x", git_commit="x", fingerprint="x", solve_time_s=9, stage_s={})) == []


def _hostile(n: int):
    """A table of `n` rows with the values on which a faster CSV writer can part from `DataFrame.to_csv(index=False)`."""
    import numpy as np
    import pandas as pd
    rng = np.random.default_rng(0)
    pick = lambda values: [values[i] for i in rng.integers(0, len(values), n)]
    floats = [0.0, -0.0, float("nan"), float("inf"), -float("inf"), 1.0, -1.0, 1e-17, -2.5e-9, 1e-5, 1e-4, 0.1, 1 / 3, 1e15, 1e16, 1e17, 1.5e22,
              1e100, 5e-324, 1.7976931348623157e308, 2.0**53, 299.99999999999994, 0.1 + 0.2, 121.66666666666667]
    text = ["a", "", "a,b", 'say "x"', "line\nbreak", "cr\rhere", " lead", "ZONE;1", "None", "nan", "1.0", "é", "'q'", "#x"]
    return pd.DataFrame({
        "f": pick(floats), "f_random": rng.normal(size=n) * 10.0 ** rng.integers(-12, 12, n), "f_const": np.full(n, -0.0),
        "f_no_nan": pick([0.0, -0.0, 1.0]), "f_all_nan": np.full(n, np.nan), "i": rng.integers(-5, 5, n), "i_big": pick([2**53 + 1, -(2**62), 0]),
        "b": rng.integers(0, 2, n).astype(bool), "s": pick(text), "with,comma": pick(text[:3]), 'with"quote': 1,
        "mixed": pd.Series(pick([1, 1.0, True, "1", 0, 0.0, -0.0, False, None, float("nan"), "", 2.5, np.float64(1.0), np.int64(1), np.bool_(True)]),
                           dtype=object),
        "text_or_none": pd.Series(pick(["x", None, float("nan"), "y,z"]), dtype=object),
        "category": pd.Categorical(pick(["u", "v,w"])), "f32": np.array(pick([0.1, 1e-7, -0.0]), dtype=np.float32),
        "nullable": pd.array(pick([1, None, 3]), dtype="Int64")})


def test_tables_are_written_as_to_csv_writes_them(monkeypatch, tmp_path):
    """The rule behind the hashes, for values and sizes that no pinned case holds: a table file is `to_csv(index=False)` of the
    table (what the baseline writes). Tables are handed in through `output_tables`; sizes around likely chunk limits."""
    import capex.run as cr
    import numpy as np
    import pandas as pd
    extra = {f"hostile_{n}": _hostile(n) for n in (0, 1, 2, 200, 50_001)}
    shuffled = extra["hostile_200"].sample(frac=1, random_state=1)                      # an index that is not 0..n-1
    extra |= {"hostile_index": shuffled, "hostile_dup_index": pd.concat([shuffled, shuffled]), "no_columns": pd.DataFrame(index=range(3)),
              "empty": pd.DataFrame(), "dup_columns": pd.DataFrame(np.array([[1.0, -0.0], [np.nan, 2.0]]), columns=["a", "a"]),
              "one_empty_column": pd.DataFrame({"a": ["", None, "x"]}), "int_columns": pd.DataFrame({0: [1.5], 1: ["x"]})}
    original, seen = cr.output_tables, {}

    def tables(sv, health):
        seen.update(original(sv, health) | extra)
        return dict(seen)

    monkeypatch.setattr(cr, "output_tables", tables)
    cr.run_case(REPO / "cases" / "T9b", tmp_path)
    assert set(extra) < set(seen)
    bad = []
    for name, t in seen.items():
        want = tmp_path / "want.csv"
        t.to_csv(want, index=False)
        if (tmp_path / f"{name}.csv").read_bytes() != want.read_bytes():
            bad.append(f"{name}: {first_diff(want, tmp_path / f'{name}.csv', 2)}")
    assert not bad, "\n".join(bad)


def test_lp_hash_sees_every_part():
    import dataclasses
    import numpy as np
    from capex.data import load_case
    from capex.model import build_lp
    from capex.config import Scaling
    lp = build_lp(load_case(REPO / "cases" / "T9b"), Scaling())
    ref, seen = lp_hash(lp), set()
    assert lp_hash(build_lp(load_case(REPO / "cases" / "T9b"), Scaling())) == ref
    for part in ("c", "row_lo", "row_hi", "col_lo", "col_hi", "a"):
        v = getattr(lp, part).copy()
        target = v.data if part == "a" else v
        i = int(np.flatnonzero(np.isfinite(target))[0])
        target[i] = np.nextafter(target[i], np.inf)
        seen.add(lp_hash(dataclasses.replace(lp, **{part: v})))
    assert len(seen) == 6 and ref not in seen
