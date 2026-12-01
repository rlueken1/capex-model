import sys; sys.argv=[sys.argv[0],sys.argv[1]]; 
sys.path.insert(0,"/tmp/claude-0/-home-claude-capex-model/583aa55b-bbdf-5228-99f0-3797b5301089/scratchpad"); sys.path.insert(0,"/home/claude/capex-model/tests")
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import indep_q4 as I
from pathlib import Path
R=Path(sys.argv[1]); I.RUNS=R
fig,ax=plt.subplots(1,2,figsize=(11,4))
for a,(run,case) in zip(ax,[("C12","rts_gmlc"),("X12","rts_gmlc_x")]):
    zones,L,A,k0,pid=I.data(case)
    act=(sum(L.values())-sum(k0[r]*A[r] for r in A)).ravel()
    bm=pd.read_csv(R/run/"block_map.csv"); per=pd.read_csv(R/run/"periods.csv"); sr=pd.read_csv(R/run/"ts_rescale.csv").set_index("series").s_q
    start={s[:10]:i for i,s in enumerate(bm.sort_values("block_j").block_start_date.str[:10])}
    v=[];w=[]
    for _,p in per.iterrows():
        j=start[str(p.source_start_date)[:10]]; f=isinstance(p.forced_reason,str); s=(lambda k:1.0) if f else (lambda k:float(sr[k]))
        net=sum(s(f"load:{z}")*L[z][j] for z in zones)-sum(k0[r]*np.minimum(1.0,s(f"vre:{r}")*A[r][j]) for r in A); v.append(net); w.append(np.full(72,p.weight_blocks))
    v=np.concatenate(v); w=np.concatenate(w); o=np.argsort(v)[::-1]
    a.plot(np.cumsum(w[o])/w.sum(),v[o],color="C0",label=f"{run} (weighted reps, rescaled)"); a.plot(np.arange(1,act.size+1)/act.size,np.sort(act)[::-1],color="k",lw=1,label="actual 8784 h")
    a.set_title(f"system net-load duration curve, {run} vs actual (independent recompute)",fontsize=8); a.set_xlabel("fraction of year"); a.set_ylabel("MW"); a.legend(fontsize=7); a.grid(alpha=.3)
fig.tight_layout(); fig.savefig("/home/claude/capex-model/reports/gate-5-figs/netload_duration_n12.png",dpi=110)
