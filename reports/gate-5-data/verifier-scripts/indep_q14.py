import sys; sys.path.insert(0,"/home/claude/capex-model/tests"); sys.path.insert(0,sys.argv[0].rsplit("/",1)[0])
import numpy as np, pandas as pd, itertools
from pathlib import Path
C=Path("/home/claude/capex-model/cases"); RUNS=Path(sys.argv[1])
def data(case):
    res=pd.read_csv(C/case/"resources.csv"); res=res.sort_values("resource_id")
    ld=pd.read_csv(C/case/"load.csv"); zones=sorted(ld.zone.unique()); pid=sorted(ld.period_id.unique())
    L={z:ld[ld.zone==z].pivot(index="period_id",columns="t",values="demand_mw").reindex(pid).to_numpy() for z in zones}
    vre=res[res.type=="VRE"]
    av=pd.read_csv(C/case/"availability.csv.gz"); av=av[av.resource_id.isin(vre.resource_id)]
    A={r:av[av.resource_id==r].pivot(index="period_id",columns="t",values="availability_frac").reindex(pid).to_numpy() for r in vre.resource_id}
    return zones,L,A,vre.set_index("resource_id")
def series(zones,L,A,vre,s_load,s_vre,Lsel,Asel):
    # L/A: dict -> arrays (N,72) already selected/scaled
    out={}; k0=vre.k0_mw
    for z in zones:
        out[f"load:{z}"]=Lsel[z]
        for grp,techs in (("wind",("wind","offshore_wind")),("solar",("solar_pv","solar_rtpv","csp"))):
            mem=vre[(vre.zone==z)&vre.tech.isin(techs)]
            if len(mem)==0: continue
            kap=mem.k0_mw if mem.k0_mw.sum()>0 else pd.Series(1.0,index=mem.index)
            out[f"{grp}:{z}"]=sum(kap[r]/kap.sum()*Asel[r] for r in mem.index)
        inz=vre[vre.zone==z]
        out[f"net_load:{z}"]=Lsel[z]-sum(k0[r]*Asel[r] for r in inz.index)
    out["system_load"]=sum(Lsel[z] for z in zones)
    out["system_net_load"]=out["system_load"]-sum(k0[r]*Asel[r] for r in vre.index)
    return out
def wcorr(a,b,w):
    p=w/w.sum(); da=a-(p*a).sum(); db=b-(p*b).sum(); va=(p*da*da).sum(); vb=(p*db*db).sum()
    return (p*da*db).sum()/np.sqrt(va*vb) if va>1e-24 and vb>1e-24 else np.nan
def q14(run,case):
    zones,L,A,vre=data(case); act=series(zones,L,A,vre,None,None,L,A)
    bm=pd.read_csv(RUNS/run/"block_map.csv"); per=pd.read_csv(RUNS/run/"periods.csv"); sr=pd.read_csv(RUNS/run/"ts_rescale.csv").set_index("series").s_q
    start={s:i for i,s in enumerate(bm.sort_values("block_j").block_start_date.str[:10])}
    Lm={z:[] for z in zones}; Am={r:[] for r in A}; w=[]
    for _,p in per.iterrows():
        j=start[str(p.source_start_date)[:10]]; forced=isinstance(p.forced_reason,str)
        for z in zones: Lm[z].append((1.0 if forced else float(sr[f"load:{z}"]))*L[z][j])
        for r in A: Am[r].append(np.minimum(1.0,(1.0 if forced else float(sr[f"vre:{r}"]))*A[r][j]))
        w.append(p.weight_blocks)
    Lm={z:np.array(v) for z,v in Lm.items()}; Am={r:np.array(v) for r,v in Am.items()}; w=np.repeat(np.array(w),72)
    mod=series(zones,L,A,vre,None,None,Lm,Am)
    worst=(0,None); rows=[]
    for a,b in itertools.combinations(act,2):
        ra=wcorr(act[a].ravel(),act[b].ravel(),np.ones(act[a].size)); rm=wcorr(mod[a].ravel(),mod[b].ravel(),w)
        if np.isnan(ra) or np.isnan(rm): rows.append((a,b,ra,rm,np.nan)); continue
        rows.append((a,b,ra,rm,abs(rm-ra)))
    df=pd.DataFrame(rows,columns=["a","b","rho_actual","rho_model","abs_diff"]).sort_values("abs_diff",ascending=False)
    return df
if __name__=="__main__":
    for spec in sys.argv[2:]:
        run,case=spec.split(":"); df=q14(run,case); f=pd.read_csv(RUNS/run/"ts_fit.csv"); f=f[f.metric=="corr_max_abs"].value.iloc[0]
        print(run,"indep corr_max_abs %.5f  ts_fit %.5f"%(df.abs_diff.max(),f)); print(df.head(3).round(4).to_string(index=False))
