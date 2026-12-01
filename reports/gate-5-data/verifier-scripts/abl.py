import sys; sys.path.insert(0,"/home/claude/capex-model/scripts"); sys.path.insert(0,"/home/claude/capex-model/src")
from pathlib import Path
import gate5_fullyear as G
out=Path(sys.argv[1]); n=int(sys.argv[2])
base={"ts.mode":"clustered","ts.n_periods":n}
abl={"inter_off":{"storage.inter_period":"off"},"inter_all":{"storage.inter_period":"all"},
 "feat_load0":{"ts.features.load":0},"feat_wind0":{"ts.features.wind":0},"feat_solar0":{"ts.features.solar":0},"feat_netload0":{"ts.features.net_load":0},
 "forced_peakload_off":{"ts.forced.peak_load":False},"forced_peaknet_off":{"ts.forced.peak_net_load":False},"forced_minvre_off":{"ts.forced.min_vre":False},"forced_maxfuel_off":{"ts.forced.max_fuel_price":False},
 "forced_all_off":{"ts.forced.peak_load":False,"ts.forced.peak_net_load":False,"ts.forced.min_vre":False,"ts.forced.max_fuel_price":False},
 "rescale_load_off":{"ts.rescale.load":False},"rescale_vre_off":{"ts.rescale.vre":False},"rescale_fuel_off":{"ts.rescale.fuel":False},"rescale_all_off":{"ts.rescale.load":False,"ts.rescale.vre":False,"ts.rescale.fuel":False},
 "zw_equal":{"ts.zone_weighting":"equal"}}
for case,pre in (("rts_gmlc","C"),("rts_gmlc_x","X")):
    for k,sw in abl.items():
        if k.startswith("inter") and False: pass
        lab=f"{pre}{n}__{k}"
        if (out/lab).exists(): continue
        try: G.solve_label(case,lab,{**base,**sw},out)
        except BaseException as e: print("FAILED",lab,e,flush=True)
