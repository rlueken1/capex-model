#!/usr/bin/env bash
# P35: one solve of MPS by the HiGHS binary, timed. Prints the HiGHS log and one "RESULT {json}" line.
#   solve.sh HIGHS_BIN MPS LABEL LIMIT_MIN key=value [key=value ...]
set -uo pipefail
bin=$1; mps=$2; label=$3; limit=$4; shift 4
d=$(mktemp -d); opts="$d/opts.txt"
printf '%s\n' presolve=on primal_feasibility_tolerance=1e-9 dual_feasibility_tolerance=1e-9 random_seed=0 "$@" \
  | sed 's/=/ = /' > "$opts"
echo "::group::$label options"; cat "$opts"; echo "::endgroup::"
status=0
/usr/bin/time -v -o "$d/time.txt" timeout -k 30 "${limit}m" "$bin" "$mps" --options_file "$opts" > "$d/log.txt" 2>&1 || status=$?
if [ "$status" -ne 124 ] && ! grep -q "^Model *status" "$d/log.txt" && grep -q "^solver = ipx" "$opts"; then
  echo "$label: solver=ipx gave no model status (exit $status); retrying as solver=ipm"; head -n 20 "$d/log.txt"
  sed -i 's/^solver = ipx/solver = ipm/' "$opts"; status=0
  /usr/bin/time -v -o "$d/time.txt" timeout -k 30 "${limit}m" "$bin" "$mps" --options_file "$opts" > "$d/log.txt" 2>&1 || status=$?
fi
echo "::group::$label HiGHS log (exit $status; 124 = time-out at $limit min)"; cat "$d/log.txt"; echo "::endgroup::"
python3 - "$label" "$status" "$d/log.txt" "$d/time.txt" "$*" "$opts" <<'PY'
import json, re, sys
label, status, log, tim, opts = sys.argv[1], int(sys.argv[2]), open(sys.argv[3]).read(), open(sys.argv[4]).read(), sys.argv[5]
Z = 292532.8550395519  # run 51662232300 profile_y4_ipm (IPX + crossover, highspy 1.16.0)
def last(pat, text=log):
    m = re.findall(pat, text, re.M)
    return m[-1] if m else None
obj = last(r"^Objective value\s*:\s*(\S+)")
wall = last(r"Elapsed \(wall clock\) time.*?: (\S+)$", tim)
parts = [float(x) for x in wall.split(":")] if wall else []
rec = {
    "label": label, "exit": status, "options": open(sys.argv[6]).read().split("\n"),
    "model_status": last(r"^Model\s+status\s*:\s*(.+)$"),
    "objective": float(obj) if obj else None,
    "rel_gap_vs_Z": abs(float(obj) - Z) / abs(Z) if obj else None,
    "wall_s": sum(p * 60 ** i for i, p in enumerate(reversed(parts))) if parts else None,
    "highs_run_s": last(r"^HiGHS run time\s*:\s*(\S+)"),
    "ipm_iterations": last(r"^IPM\s+iterations\s*:\s*(\d+)"),
    "crossover_iterations": last(r"^Crossover iterations\s*:\s*(\d+)"),
    "simplex_iterations": last(r"^Simplex\s+iterations\s*:\s*(\d+)"),
    "peak_rss_gib": round(int(last(r"Maximum resident set size \(kbytes\): (\d+)", tim) or 0) / 2**20, 3),
    "user_s": last(r"User time \(seconds\): (\S+)", tim),
}
print("RESULT", json.dumps(rec))
PY
exit 0
