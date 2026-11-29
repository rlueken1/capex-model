import sys, pandas as pd, numpy as np
from pathlib import Path
D=Path(sys.argv[1]); C=Path("/home/claude/capex-model/cases")
def zvar(run, case):
    res=pd.read_csv(C/case/"resources.csv").set_index("resource_id")
    fp=pd.read_csv(C/"rts_gmlc/fuel_prices.csv"); fm=pd.read_csv(C/"rts_gmlc/fuel_map.csv").set_index("fuel")["fuel_hub"]
    hub=fp.groupby("fuel_hub").price_usd_mmbtu.agg(["min","max"]); assert (hub["max"]-hub["min"]).abs().max()<1e-12
    px=fp.groupby("fuel_hub").price_usd_mmbtu.first()
    per=pd.read_csv(D/run/"periods.csv").set_index("period_id")["weight_blocks"]
    d=pd.read_csv(D/run/"dispatch.csv"); d=d[d.g_mw.notna()]
    r=res.loc[d.resource]
    mc=np.where(r["type"].to_numpy()=="TH", r.heat_rate_mmbtu_mwh.fillna(0).to_numpy()*r.fuel.map(fm).map(px).fillna(0).to_numpy(), 0.0)+r.vom_usd_mwh.fillna(0).to_numpy()
    zz=(d.g_mw.to_numpy()*mc*d.period.map(per).to_numpy()).sum()
    # storage vom on discharge
    s=pd.read_csv(D/run/"dispatch.csv"); s=s[s.discharge_mw.notna()]
    zz+= (s.discharge_mw.to_numpy()*res.loc[s.resource].vom_usd_mwh.fillna(0).to_numpy()*s.period.map(per).to_numpy()).sum()
    o=pd.read_csv(D/run/"objective.csv"); zm=o[o.component=="Z_var"].value_usd_yr.sum()
    return zz,zm
for run,case in (("R0","rts_gmlc"),("R0c","rts_gmlc"),("C12","rts_gmlc"),("C16","rts_gmlc"),("X0","rts_gmlc_x"),("X12","rts_gmlc_x")):
    a,b=zvar(run,case); print(run,"indep Z_var %.2f model %.2f rel %.2e"%(a,b,(a-b)/b))
