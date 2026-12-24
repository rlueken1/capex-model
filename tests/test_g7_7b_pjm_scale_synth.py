"""G7-7b: the synthetic PJM-scale stress case (gate-7.md section 4 C7-2): deterministic generator, counts, provenance,
loads at N_y = 1 and 2. No solve (the solve and health of y1 are in the dashboard export; N_y > 1 runs on Actions)."""
import gzip
import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

from capex.data import load_case

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import gen_pjm_scale_synth as gen  # noqa: E402

COMMITTED = ROOT / "cases" / "pjm_scale_synth_y1"


def _content(path: Path) -> bytes:
    data = path.read_bytes()
    return gzip.decompress(data) if path.suffix == ".gz" else data    # compressed bytes depend on the zlib build


def _manifest(case_dir: Path) -> dict:
    m = yaml.safe_load((case_dir / "case.yaml").read_text())
    for name, entry in m["tables"].items():
        if name in ("sources", "deflator"):                            # relative to the output directory
            entry["file"] = Path(entry["file"]).name
        if entry["file"].endswith(".gz"):
            entry.pop("sha256")
    return m


def test_regeneration_reproduces_the_committed_case(tmp_path):
    out = gen.generate(1, tmp_path / "y1")
    names = sorted(p.name for p in COMMITTED.iterdir())
    assert sorted(p.name for p in out.iterdir()) == names
    for name in names:
        if name != "case.yaml":
            assert _content(out / name) == _content(COMMITTED / name), name
    assert _manifest(out) == _manifest(COMMITTED)


def test_counts():
    case = load_case(COMMITTED)
    res = case.tables["resources"]
    assert len(case.zones) == 20 and len(case.periods) == 16
    assert case.w.sum() == pytest.approx(365 / 3, abs=1e-9)
    assert (res["type"] == "TH").sum() == 60
    cand = res[res["status"] == "candidate"]
    for tech in ("wind", "solar_pv", "battery_4h"):
        assert sorted(cand.loc[cand["tech"] == tech, "zone"]) == sorted(case.zones), tech
    assert case.my.cfg.years == (2025,) and case.prm is not None
    reach, links = {case.zones[0]}, case.tables["links"]
    for _ in case.zones:
        for a, b in zip(links["zone_from"], links["zone_to"]):
            if a in reach or b in reach:
                reach |= {a, b}
    assert reach == set(case.zones)


def test_every_provenance_cell_is_filled_and_assumed():
    manifest = yaml.safe_load((COMMITTED / "case.yaml").read_text())
    seen = 0
    for name, entry in manifest["tables"].items():
        if name in ("sources", "deflator"):
            continue
        df = pd.read_csv(COMMITTED / entry["file"])
        if "source_id" not in df.columns:
            assert name in ("periods", "load", "availability", "fuel_prices", "fuel_map"), name    # series: meta tables
            continue
        prov = df[["source_id", "vintage", "retrieved", "method", "basis", "confidence"]]
        assert prov.notna().all().all(), name
        assert set(df["source_id"]) == {gen.SRC} and set(df["method"]) == {"assumed"}, name
        assert df["basis"].str.startswith("SYNTHETIC").all(), name
        seen += 1
    assert seen >= 12
    res, avail = (pd.read_csv(COMMITTED / f) for f in ("resources.csv", "availability.csv.gz"))
    meta = pd.read_csv(COMMITTED / "availability_meta.csv")
    assert set(avail["resource_id"]) == set(meta["resource_id"]) == set(res.loc[res["type"] != "ST", "resource_id"])
    assert load_case(COMMITTED).resolved_provenance[["source_id", "method", "basis"]].notna().all().all()


def test_two_years_loads(tmp_path):
    case = load_case(gen.generate(2, tmp_path / "y2"))
    assert case.my.cfg.years == (2025, 2030) and case.prm is not None
    assert len(case.zones) == 20 and len(case.periods) == 16


def test_years_outside_the_spec_are_rejected(tmp_path):
    with pytest.raises(ValueError):
        gen.generate(3, tmp_path / "y3")
