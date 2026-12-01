import sys, tempfile, yaml, json; sys.path.insert(0,"/home/claude/capex-model/scripts"); sys.path.insert(0,"/home/claude/capex-model/src")
from pathlib import Path
import pandas as pd, gate5_fullyear as G
out=Path(sys.argv[1]); out.mkdir(exist_ok=True)
for m in (1.1,1.3):
    lab=f"X12__load{int(round(m*100))}"
    with tempfile.TemporaryDirectory() as tmp:
        cd=G.stage_variant("rts_gmlc_x",lab,{"ts.mode":"clustered","ts.n_periods":12},Path(tmp))
        f=cd/"load.csv"; df=pd.read_csv(f.resolve()); df["demand_mw"]*=m
        f.unlink(); df.to_csv(f,index=False)
        cfg=yaml.safe_load((cd/"case.yaml").read_text()); cfg["tables"]["load"].update(file=str(f),sha256=G._pin(f)); (cd/"case.yaml").write_text(yaml.safe_dump(cfg,sort_keys=False))
        code=G.run_cli(cd,out/lab,lab,out)
    c=pd.read_csv(out/lab/"capacity.csv"); o=pd.read_csv(out/lab/"objective.csv").groupby("component").value_usd_yr.sum(); zh=pd.read_csv(out/lab/"zone_hourly.csv")
    print(lab,"exit",code,"builds MW",c[c.new_mw>0].set_index("resource_id").new_mw.round(1).to_dict(),"new_mwh",c[c.new_mwh>0].set_index("resource_id").new_mwh.round(1).to_dict(),"Z",o.round(0).to_dict(),"unserved",zh.unserved_mw.sum(),"max lmp",zh.lmp_usd_mwh.max(),flush=True)
