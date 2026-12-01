import sys; sys.path.insert(0,"/home/claude/capex-model/tests")
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from pathlib import Path
R=Path(sys.argv[1]); OUT=Path("/home/claude/capex-model/reports/gate-5-figs"); NS=sys.argv[2]
import g5pdc as g
def pdc(run,loc="system"):
    p=pd.read_csv(R/"scoreboard"/run/"pdc.csv"); return p[p.location==loc]
# 1 PDC overlays (system)
fig,ax=plt.subplots(1,2,figsize=(11,4))
for a,(c,ref,fy,title) in zip(ax,[(f"C{NS}","R0",None,"fixed fleet: C(%s) vs R0"%NS),(f"X{NS}","X0",f"FY{NS}","expansion case: X(%s) vs X0 and FY(%s)"%(NS,NS))]):
    p=pdc(c)
    for cv,st in (("reference",dict(color="k",lw=2,label="reference (%s)"%ref)),("model",dict(color="C0",lw=1.2,label="model %s"%c)),("model_lo",dict(color="C1",lw=0.8,ls="--",label="lo envelope")),("model_hi",dict(color="C3",lw=0.8,ls=":",label="hi envelope"))):
        q=p[p.curve==cv]; 
        if len(q): a.plot(q.u,q.price,**st)
    if fy:
        q=pdc(fy); q=q[q.curve=="model"]; a.plot(q.u,q.price,color="C2",lw=1,ls="-.",label="FY%s"%NS)
    a.set_title(title,fontsize=9); a.set_xlabel("exceedance-complement u"); a.set_ylabel("system price USD/MWh"); a.legend(fontsize=7); a.grid(alpha=.3)
fig.tight_layout(); fig.savefig(OUT/f"pdc_overlay_n{NS}.png",dpi=110); plt.close(fig)
# 2 SOC chronology
def soc_ref(run):
    s=pd.read_csv(R/run/"soc_chron.csv"); s=s[s.resource_id=="313_storage_1"].sort_values(["block_j","t"]); return s["soc_mwh"].to_numpy()
def soc_clu(run):
    bm=pd.read_csv(R/run/"block_map.csv").sort_values("block_j"); st=pd.read_csv(R/run/"storage.csv")
    st=st[st.resource=="313_storage_1"].pivot(index="period",columns="t",values="soc_mwh")
    return np.concatenate([st.loc[p].to_numpy() for p in bm.period_id])
fig,ax=plt.subplots(2,2,figsize=(12,6))
for row,(r0,c) in zip(ax,[("R0",f"C{NS}"),("X0",f"X{NS}")]):
    a0,a1=soc_ref(r0),soc_clu(c); H=np.arange(a0.size)
    row[0].plot(H[3000:3336],a0[3000:3336],color="k",lw=1,label=r0); row[0].plot(H[3000:3336],a1[3000:3336],color="C0",lw=1,ls="--",label=c)
    row[0].set_title("313_storage_1 SOC (MWh), hours 3000-3335 (blocks 42-46)",fontsize=8); row[0].legend(fontsize=7)
    d0=a0.reshape(-1,24); d1=a1.reshape(-1,24)
    row[1].plot(d0.mean(axis=1),color="k",lw=.8,label=r0+" daily mean"); row[1].plot(d1.mean(axis=1),color="C0",lw=.8,alpha=.8,label=c+" daily mean")
    row[1].set_title("daily mean SOC over the year (%s vs %s; %s: 3-h unit, no inter-period link under flagged)"%(r0,c,c),fontsize=8); row[1].legend(fontsize=7); row[1].set_xlabel("day")
fig.tight_layout(); fig.savefig(OUT/f"soc_chronology_n{NS}.png",dpi=110); plt.close(fig)
print("ok")
