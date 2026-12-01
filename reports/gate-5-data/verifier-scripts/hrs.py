import sys; sys.path.insert(0,"/home/claude/capex-model/tests")
import numpy as np, pandas as pd, rts_compare as rc
CASE,VAR="rts_gmlc_px_cp","notx"
cd=rc.case_data(CASE)
def run(label, hr_col):
    cd.mc=cd.mc.copy()
    fp_ratio={}
    # rebuild MC with chosen heat-rate column: mc = HR*price + vom; recover price = (mc_secant - vom)/HR_secant is not needed; recompute from tables
    import pandas as pd
    return None
base_mc=cd.mc.copy()
res=cd.res.set_index("resource_id")
th=res[res["type"]=="TH"]
alt_mc=base_mc.copy()
for u,r in th.iterrows():
    hr=r["heat_rate_mmbtu_mwh"]; fl=r["x_hr_full_load_avg_mmbtu_mwh"]
    vom=float(r["vom_usd_mwh"] or 0)
    alt_mc[u]=(base_mc[u]-vom)/hr*fl+vom
rc.case_data.cache_clear() if False else None
def stats(mc,label):
    cd.mc=mc
    lp=rc.zonal_lp(CASE)   # lru_cache keyed by case: bypass
    return lp
import functools
out={}
for label,mc in (("secant",base_mc),("fullload",alt_mc)):
    cd.mc=mc
    lp=rc.zonal_lp.__wrapped__(CASE)
    gen=lp["gen"]; z=float((gen*mc[gen.columns]).to_numpy().sum())
    cpx=float((rc.ref_wide(VAR,"generation")[res.index.tolist()]*mc[res.index.tolist()]).to_numpy().sum())
    pxg=rc.ref_wide(VAR,"generation")[res.index.tolist()]
    g1=rc.g1_check(rc.tech_shares(gen,CASE),rc.tech_shares(pxg,CASE))
    # setter share: unit strictly inside (0,cap), |mc-price|<=0.01 ; price per zone (one zone-hour each)
    cap=cd.cap; cnt={}
    tot=0
    for h in range(len(gen)):
        for zn in cd.zones:
            us=[u for u in gen.columns if cd.zone_of[u]==zn and 1e-6<gen.iloc[h][u]<cap.iloc[h][u]-1e-6 and abs(mc.iloc[h][u]-lp["price"].iloc[h][zn])<=0.01]
            tot+=1
            for u in us: cnt[cd.tech[u]]=cnt.get(cd.tech[u],0)+1/len(us)
    sh=pd.Series(cnt)/tot
    out[label]=dict(Z=z,cpx=cpx,c1=(cpx-z)/cpx,g1=g1,setter=sh,unserved=float(lp["unserved"].sum().sum()))
    print(label,"Z=%.2f C_px_our=%.2f C1=%.4f%%"%(z,cpx,100*(cpx-z)/cpx))
    print(g1.round(2).to_string()); print("setter share of zone-hours (unit strictly inside, |mc-price|<=0.01):"); print((sh*100).round(2).to_string())
b,f=out["secant"],out["fullload"]
print("DELTA G1 ours pp (fullload - secant):"); print((f["g1"]["ours_pct"]-b["g1"]["ours_pct"]).round(2).to_string())
print("DELTA abs_pp vs PLEXOS:"); print((f["g1"]["abs_pp"]-b["g1"]["abs_pp"]).round(2).to_string())
