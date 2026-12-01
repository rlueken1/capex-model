import json,sys,os
from pathlib import Path
D=Path(sys.argv[1])
CI={"C12":401674811,"C16":402484180,"C24":403421172,"C32":401472542,"C4":384887375,"C48":401220486,"C61":401390280,"C8":403499810,"FY16":533485477,"R0":400789152,"R0c":400788145,"X0":533485477,"X12":536040484,"X16":535153965,"X24":538102426,"X32":534413375,"X4":521305281,"X48":533917229,"X61":533950600,"X8":548229965}
CIw={"C12":(8,415,3),"C16":(11,502,5),"C24":(21,667,13),"C32":(25,840,19),"C4":(6,293,1),"C48":(41,1175,33),"C61":(56,1444,47),"C8":(7,337,2),"FY16":(233,2782,219),"R0":(135,2382,124),"R0c":(218,2729,198),"X0":(1218,3316,1194),"X12":(15,469,11),"X16":(21,573,15),"X24":(46,776,38),"X32":(70,986,63),"X4":(8,327,3),"X48":(137,1399,129),"X61":(174,1721,164),"X8":(12,365,7)}
rows=[]
for k,v in CI.items():
    p=D/k/"run.json"
    if not p.exists(): rows.append((k,None)); continue
    r=json.loads(p.read_text()); perf=json.loads((D/f"{k}.perf.json").read_text())
    z=r["z_total_usd_yr"]; rows.append((k,z,(z-v)/v,perf["wall_s"],perf["peak_rss_mb"],r["solve_time_s"],r.get("health"),r["fingerprint"][:12],r["rows"],r["cols"],r["nnz"]))
print("| run | local Z total USD/yr | CI Z | rel diff | local wall s (CI) | local RSS MB (CI) | local solve s (CI) | health | fingerprint | rows | cols | nnz |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
mx=0
for r in rows:
    if r[1] is None: print("| %s | not reproduced |"%r[0]); continue
    k=r[0]; w=CIw[k]; mx=max(mx,abs(r[2]))
    print("| %s | %s | %s | %.2e | %.0f (%d) | %.0f (%d) | %.0f (%d) | %s | %s | %s | %s | %s |"%(k,f"{r[1]:,.0f}",f"{CI[k]:,}",r[2],r[3],w[0],r[4],w[1],r[5],w[2],r[6],r[7],f"{r[8]:,}",f"{r[9]:,}",f"{r[10]:,}"))
print("max abs rel diff",mx)
