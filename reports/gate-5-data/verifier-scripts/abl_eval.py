import sys, json, os
sys.path.insert(0,"/home/claude/capex-model/tests")
import numpy as np, pandas as pd
from pathlib import Path
import test_gate5_comparison as T
REF=Path(sys.argv[1]); ABL=Path(sys.argv[2]); n=sys.argv[3]
os.environ["CAPEX_GATE5_RUNS"]=str(REF)
def mk(d,case): 
    res=pd.read_csv(Path("/home/claude/capex-model/cases")/case/"resources.csv"); return T.Run(Path(d),res[["resource_id","zone","type","tech"]])
refs={"C":mk(REF/"R0","rts_gmlc"),"X":mk(REF/"X0","rts_gmlc_x")}
def row(d,kind):
    case="rts_gmlc" if kind=="C" else "rts_gmlc_x"; r=mk(d,case); ref=refs[kind]
    rj=json.loads((Path(d)/"run.json").read_text()); perf=json.loads(Path(str(d)+".perf.json").read_text()) if Path(str(d)+".perf.json").exists() else {}
    o=dict(label=Path(d).name, rows=rj["rows"],cols=rj["cols"],nnz=rj["nnz"],solve_s=rj["solve_time_s"],rss=perf.get("peak_rss_mb"),
           Ztot=r.z("total"), Zvar=r.z("Z_var"), Q4=T.q4(r)["value"], Q5=T.q5(r)["value"], Q14=T.q14(r)["value"])
    q7=T.q7(r,ref); q8=T.q8(r,ref); q9=T.q9(r,ref)
    o.update(Q7=float(q7.loc["system","w1_rel_trim"]), Q7z=float(q7.drop("system").w1_rel_trim.astype(float).max()), Q8=q8["value"], Q9b=q9["bias"], Q9r=q9["r"])
    if kind=="C":
        o.update(Q1=T.q1(r,ref)["value"], Q6=float(T.q6(r,ref).abs_pp.max()), Q10=T.q10(r,ref)["value_pp"])
        st=r.storage(); sr=ref.storage(); o.update(st_rev=float(st.revenue.sum()), st_rev_ref=float(sr.revenue.sum()), st_cyc=float(st.cycles.sum()), st_cyc_ref=float(sr.cycles.sum()))
    else:
        o.update(Q2=T.q2(r,ref)["value"])
    h=pd.read_csv(Path(d)/"health.csv"); o["health"]="fail" if (h.status=="fail").any() else ("warn" if (h.status=="warn").any() else "pass")
    o["unexpl"]=float(h[h.check_id=="price_setter.unexplained"].value.iloc[0])
    return o
rows=[]
for kind in ("C","X"):
    base=REF/f"{kind}{n}"
    if base.exists(): rows.append(row(base,kind))
    for d in sorted(ABL.glob(f"{kind}{n}__*")):
        if d.is_dir() and (d/"run.json").exists():
            try: rows.append(row(d,kind))
            except Exception as e: rows.append(dict(label=d.name,error=str(e)))
pd.DataFrame(rows).to_csv(ABL/"abl_eval.csv",index=False); print(pd.DataFrame(rows).round(5).to_string())
