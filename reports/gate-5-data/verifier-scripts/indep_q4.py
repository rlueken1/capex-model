import sys; sys.path.insert(0,"/home/claude/capex-model/tests")
import numpy as np, pandas as pd, g5pdc as g
from pathlib import Path
C=Path("/home/claude/capex-model/cases"); RUNS=Path(sys.argv[1])
def data(case):
    res=pd.read_csv(C/case/"resources.csv")
    ld=pd.read_csv(C/case/"load.csv"); zones=sorted(ld.zone.unique())
    pid=sorted(ld.period_id.unique()); pj={p:i for i,p in enumerate(pid)}
    L={z:ld[ld.zone==z].pivot(index="period_id",columns="t",values="demand_mw").reindex(pid).to_numpy() for z in zones}
    vre=res[res.type=="VRE"]
    av=pd.read_csv(C/case/"availability.csv.gz"); av=av[av.resource_id.isin(vre.resource_id)]
    A={r:av[av.resource_id==r].pivot(index="period_id",columns="t",values="availability_frac").reindex(pid).to_numpy() for r in vre.resource_id}
    k0=dict(zip(vre.resource_id,vre.k0_mw)); return zones,L,A,k0,pid
def q4q5(run,case):
    zones,L,A,k0,pid=data(case)
    act=sum(L.values())-sum(k0[r]*A[r] for r in A)
    bm=pd.read_csv(RUNS/run/"block_map.csv"); per=pd.read_csv(RUNS/run/"periods.csv"); sr=pd.read_csv(RUNS/run/"ts_rescale.csv").set_index("series").s_q
    start={s:i for i,s in enumerate(bm.sort_values("block_j").block_start_date.str[:10])}
    out={}
    for mode in ("pre","rescaled"):
        vals=[];ws=[]
        for _,p in per.iterrows():
            j=start[str(p.source_start_date)[:10]]; forced=isinstance(p.forced_reason,str)
            s=(lambda k:1.0) if (mode=="pre" or forced) else (lambda k:float(sr[k]))
            net=sum(s(f"load:{z}")*L[z][j] for z in zones)-sum(k0[r]*np.minimum(1.0,s(f"vre:{r}")*A[r][j]) for r in A)
            vals.append(net); ws.append(np.full(72,p.weight_blocks))
        v=np.concatenate(vals); w=np.concatenate(ws)
        out[mode]=dict(dc_w1_rel=g.w1((act.ravel(),np.ones(act.size)),(v,w))/np.abs(act).mean(), peak_err=(v.max()-act.max())/act.max())
    return out
if __name__=="__main__":
    for run,case in [(a.split(":")[0],a.split(":")[1]) for a in sys.argv[2:]]:
        o=q4q5(run,case); f=pd.read_csv(RUNS/run/"ts_fit.csv"); f=f[f.series=="system_net_load"].set_index("metric").value
        print(run,"indep pre-rescale",{k:round(v,5) for k,v in o["pre"].items()},"indep rescaled",{k:round(v,5) for k,v in o["rescaled"].items()},"ts_fit dc_w1_rel %.5f peak_err %.5f"%(f.dc_w1_rel,f.peak_err))
