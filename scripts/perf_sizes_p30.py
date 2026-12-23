"""P30 helper: rows/cols/nnz, load and LP build time of runs whose solve timed out (no solve). Run from the repo root
with PYTHONPATH=src on a checkout that has the gate-5b X-family cases; writes /tmp/p30_sizes.json."""
import sys, json, tempfile, time
from pathlib import Path
sys.path.insert(0, "scripts")
import capex.data as cdata
from capex.config import Scaling
from capex.model import build_lp
from gate5_fullyear import stage_variant
out = {}
for case, n, extra in [("rts_gmlc_x_rep4",12,{}),("rts_gmlc_x_rep7",12,{}),("rts_gmlc_x_tr8",12,{}),("rts_gmlc_x_nodal",8,{}),("rts_gmlc_x_nodal",12,{}),("rts_gmlc_x_nodal",12,{"tx.model":"transport"})]:
    with tempfile.TemporaryDirectory() as tmp:
        d = stage_variant(case, f"X{n}", {"ts.mode":"clustered","ts.n_periods":n, **extra}, Path(tmp))
        t0=time.perf_counter(); cs = cdata.load_case(d); tl=time.perf_counter()-t0
        t0=time.perf_counter(); lp = build_lp(cs, Scaling() if cs.switches.get("scaling", True) else Scaling.off())
        out[f"{case}_X{n}{extra}"] = dict(rows=int(lp.n_rows), cols=int(lp.n_cols), nnz=int(lp.a.nnz), load_s=round(tl,2), build_s=round(time.perf_counter()-t0,3))
        print(case, out[f"{case}_X{n}{extra}"], flush=True)
Path("/tmp/p30_sizes.json").write_text(json.dumps(out, indent=1))
