import sys, tempfile; sys.path.insert(0,"/home/claude/capex-model/tests"); sys.path.insert(0,"/home/claude/capex-model/src")
from pathlib import Path
import pandas as pd, numpy as np
import test_gate5_known_answers as T, g5lib as g
rows=[]
def go(label,**kw):
    tmp=Path(tempfile.mkdtemp()); name=kw.pop("name")
    sv,h,_=T.run(g.toy(tmp/"c",name,**kw),tmp/"o"); gas,dis_b,d,zh,w=T.t5_numbers(sv,tmp/"o")
    rents=pd.read_csv(tmp/"o"/"rents.csv").set_index("resource_id")
    return sv,gas,dis_b,rents,tmp
for name in ("T5a","T5b","T5c"):
    s=g.TABLE[name]; sv,gas,dis,rents,_=go(name,name=name)
    re=rents.loc["sto","rent_en"]
    print(f"{name} linked Z exp {s['z']:.2f} got {sv.z_total:.2f} rel {abs(sv.z_total-s['z'])/s['z']:.2e} (tol 1e-7); gas exp {s['gas']} got {gas:.6f} absdiff {abs(gas-s['gas']):.2e} (tol 1e-3)"+(f"; R^E exp {s['re']} got {re:.6f} rel {abs(re-s['re'])/s['re']:.2e}; cycles {dis/s['e0']:.6f}" if 're' in s else ""))
    sv,gas,dis,rents,_=go(name+"off",name=name,inter="off")
    print(f"{name} off Z exp {g.T5D_Z:.0f} got {sv.z_total:.2f} rel {abs(sv.z_total-g.T5D_Z)/g.T5D_Z:.2e}; gas exp {g.T5D_GAS} got {gas:.6f}")
    sv_c,gas_c,_,_,_=go(name+"c",name=name,mode="clustered",n=2)
    print(f"{name} clustered n=2 Z {sv_c.z_total:.2f} vs full {s['z']:.2f} rel {abs(sv_c.z_total-s['z'])/s['z']:.2e} (tol 1e-9)")
sv,gas,dis,rents,_=go("T5f",name="T5f"); ref=g.TABLE["T5f"]["z"]; print(f"T5f Z indep {ref} model {sv.z_total:.2f} excess {(sv.z_total-ref)/ref:.3e} (bound >= -1e-9, <= 1e-2)")
sv0,_,_,_,_=go("a",name="T5a"); sv,gas,_,_,_=go("g",name="T5a",dcpf=True); print(f"T5g dcpf Z {sv.z_total:.2f} vs transport {sv0.z_total:.2f} rel {abs(sv.z_total-sv0.z_total)/sv0.z_total:.2e}")
