#!/bin/bash
# Buoc 1 cua docs/protocol_diagnostic.md: 4 nhanh x 16 hat giong. Lenh giong fullbsrun.sh, chi doi dac trung.
set -u
cd ~/workspace/cancer-detection/cxr_nodule
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
export PYTHONUNBUFFERED=1   # de trang giam sat doc duoc fold dang chay
ulimit -n 65535
rm -f ~/DIAG1_DONE ~/DIAG1_FAIL
one() {
  local T=ctl_$1_d10_s$2 L=logs/ctl_$1_d10_s$2.log
  [ -f runs/scores_$T.json ] && { echo "$T da co"; return 0; }
  python raddino_train3.py --config configs/jsrt_10fold.yaml --epochs 60 --seed $2 --feat-dir features_$1 \
     --max-variants 1 --variant-sampling all --drop 0.1 --dump-geom --tag $T > $L 2>&1
  local rc=$?
  if [ $rc -ne 0 ] || [ ! -f runs/scores_$T.json ]; then
    echo "### HONG $T ($rc)"; tail -n 15 $L; touch ~/DIAG1_FAIL; return 1; fi
  echo "$T xong $(date '+%d/%m %H:%M:%S')"
}
export -f one
for s in $(seq 0 15); do for a in o2 o3 o3c o1; do echo "$a $s"; done; done | xargs -P 2 -L 1 bash -c 'one "$@"' _
date > ~/DIAG1_DONE
