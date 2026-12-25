#!/usr/bin/env bash
# G8-10: download the stored runs the judge reads and lay them out as T/roots/<case>/{X0,X16,FY16} and T/stress/<job>/.
# Usage: scripts/g8/g810_roots.sh T      (env: XFAM_RUN, LCSTOR_RUN, G810_RUN, LCSTOR, ALT, GITHUB_REPOSITORY, GH_TOKEN)
set -uo pipefail
t="$1"; mkdir -p "$t/xfam" "$t/roots" "$t/g810" "$t/stress"
gh run download "$XFAM_RUN" -R "$GITHUB_REPOSITORY" -D "$t/xfam" -p 'g78-d77-*' -p 'g78-x0-*' || echo "xfam run not readable"
python scripts/gate5b/assemble_roots.py --k 4 "$t/roots" "$t/xfam" || echo "no X-family run folders"
gh run download "$LCSTOR_RUN" -R "$GITHUB_REPOSITORY" -D "$t/lcstor" -p 'g710a-x*' || echo "lcstor run not readable"
for c in $LCSTOR; do
  rm -rf "$t/roots/$c"; mkdir -p "$t/roots/$c"
  for d in "$t"/lcstor/*/"$c"/*/; do
    if [ -f "$d/run.json" ]; then ln -sfn "$(realpath "$d")" "$t/roots/$c/$(basename "$d")"; fi
  done
  for x0 in X0_presolve X0_ipm; do
    if [ ! -e "$t/roots/$c/X0" ] && [ -e "$t/roots/$c/$x0" ]; then ln -sfn "$t/roots/$c/$x0" "$t/roots/$c/X0"; fi
  done
done
gh run download "$G810_RUN" -R "$GITHUB_REPOSITORY" -D "$t/g810" -p 'g810-altyear' || echo "alt-year artifact not ready"
if [ -d "$t/g810/g810-altyear/$ALT" ]; then ln -sfn "$t/g810/g810-altyear/$ALT" "$t/roots/$ALT"; fi
gh run download "$G810_RUN" -R "$GITHUB_REPOSITORY" -D "$t/g810" -p 'g810-stress-*' -p 'g810-profile-*' || echo "no stress artifacts yet"
for d in "$t"/g810/g810-stress-*/* "$t"/g810/g810-profile-*/*; do
  if [ -d "$d" ]; then ln -sfn "$d" "$t/stress/$(basename "$d")"; fi
done
ls -l "$t"/roots/* "$t/stress" || true
