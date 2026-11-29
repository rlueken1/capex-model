"""G5-8 verifier: Q1-Q15 from the independent G5-4 harness (tests/test_gate5_comparison.py + tests/g5pdc.py), real runs."""
import sys, json, os
sys.path.insert(0,"/home/claude/capex-model/tests")
os.environ["CAPEX_GATE5_RUNS"]=sys.argv[1]
import numpy as np, pandas as pd
import test_gate5_comparison as T
from pathlib import Path
D=Path(sys.argv[1]); ns=[int(x) for x in sys.argv[2].split(",")]
what=sys.argv[3]  # C or X
def need(n,case): return T._need(n,case)
out={}
if what=="C":
    r0=need("R0","rts_gmlc")
    for n in ns:
        if not (D/f"C{n}").exists(): continue
        c=need(f"C{n}","rts_gmlc")
        q6=T.q6(c,r0); q7=T.q7(c,r0); q8=T.q8(c,r0); q9=T.q9(c,r0); q10=T.q10(c,r0); q11=T.q11(c,r0); q12=T.q12(c,r0)
        out[n]=dict(
          Q1=T.q1(c,r0), Q4=T.q4(c), Q5=T.q5(c), Q14=T.q14(c),
          Q6=dict(max_pp=float(q6.abs_pp.max()), worst=q6.abs_pp.idxmax(), ok=bool(q6.ok.all())),
          Q7=dict(system=float(q7.loc["system","w1_rel_trim"]), max_zone=float(q7.drop("system").w1_rel_trim.astype(float).max()),
                  worst=str(q7.drop("system").w1_rel_trim.astype(float).idxmax()), full_w1_system=float(q7.loc["system","w1_rel"]),
                  p95=float(q7.loc["system","q_err_p95"]), p99=float(q7.loc["system","q_err_p99"]), ok=bool(q7.ok.all())),
          Q8=q8, Q9=q9, Q10=dict(value_pp=q10["value_pp"],by_group=q10["by_group"],ok=q10["ok"]),
          Q11=dict(ok=bool(q11.ok.all()), judged=int(q11.judged.sum()), maxrel=float(q11.rel.max()) if q11.judged.any() else None, rows=q11.reset_index().to_dict("records")),
          Q12=dict(ok=bool(q12.ok.all()), judged=int(q12.judged.sum()), maxrel=float(q12.rel.max()) if q12.judged.any() else None),
          Q13=T.q13(c,r0))
        out[n]["all_ok"]=bool(all([out[n]["Q1"]["ok"],out[n]["Q4"]["ok"],out[n]["Q5"]["ok"],out[n]["Q14"]["ok"],out[n]["Q6"]["ok"],out[n]["Q7"]["ok"],q8["ok"],q9["ok"],q10["ok"],q11.ok.all(),q12.ok.all(),out[n]["Q13"]["ok"]]))
else:
    x0=need("X0","rts_gmlc_x")
    for n in ns:
        if not (D/f"X{n}").exists(): continue
        x=need(f"X{n}","rts_gmlc_x")
        q3=T.q3(x,x0); q7=T.q7(x,x0); q8=T.q8(x,x0); q9=T.q9(x,x0); q11=T.q11(x,x0); q12=T.q12(x,x0)
        out[n]=dict(Q2=T.q2(x,x0), Q3=dict(ok=bool(q3.ok.all()), table=q3.reset_index().to_dict("records")),
          Q4=T.q4(x), Q5=T.q5(x), Q14=T.q14(x), Q8=q8,
          Q7X=dict(system=float(q7.loc["system","w1_rel_trim"]), max_zone=float(q7.drop("system").w1_rel_trim.astype(float).max()), full=float(q7.loc["system","w1_rel"])),
          Q9X=q9,
          Q11=dict(ok=bool(q11.ok.all()), judged=int(q11.judged.sum()), rows=q11.reset_index().to_dict("records")),
          Q12=dict(ok=bool(q12.ok.all()), judged=int(q12.judged.sum()), rows=q12.reset_index().to_dict("records")),
          Q13=T.q13(x,x0))
        out[n]["all_ok"]=bool(all([out[n]["Q2"]["ok"],q3.ok.all(),out[n]["Q4"]["ok"],out[n]["Q5"]["ok"],out[n]["Q14"]["ok"],q8["ok"],q11.ok.all(),q12.ok.all(),out[n]["Q13"]["ok"]]))
        fy=D/f"FY{n}"
        if fy.exists(): out[n]["Q15"]=T.q15(x, need(f"FY{n}","rts_gmlc_x"))
print(json.dumps(out,default=str,indent=1))
json.dump(out,open(f"{sys.argv[1]}/evalq_{what}.json","w"),default=str,indent=1)
