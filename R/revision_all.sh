#!/bin/sh
# Measures every opened set, a few side by side (about half a minute on 15 cores), then collects the tables.  sh R/revision_all.sh
L=$(mktemp -d); export L
printf '%s\n' open134 chat142 chat142c redux134 hosted42 gsm_direct gsm_steps livebench livecodebench swebench_verified swebench_lite cifar_v4 cifar_v6 |
  xargs -P 4 -n 1 sh -c 'Rscript R/revision_run.R "$1" > "$L/$1.log" 2>&1 || { echo "FAILED $1"; tail -3 "$L/$1.log"; }' _
grep -L "done" "$L"/*.log
Rscript R/revision_run.R collect
