#!/bin/bash
# Nhanh tham do Qure (docs/protocol_diagnostic.md, Sua doi 3): 16 hat giong. Lenh giong het fullbsrun.sh, chi doi thu muc dac trung.
set -u
cd ~/workspace/cancer-detection/cxr_nodule
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONUNBUFFERED=1
ulimit -n 65535
rm -f ~/QURE_DONE ~/QURE_FAIL
one() {
  local T=ctl_qure_d10_s$1 L=logs/ctl_qure_d10_s$1.log
  [ -f runs/scores_$T.json ] && { echo "$T da co"; return 0; }
  python raddino_train3.py --config configs/jsrt_10fold.yaml --epochs 60 --seed $1 --feat-dir features_qure_v0 \
     --max-variants 1 --variant-sampling all --drop 0.1 --dump-geom --tag $T > $L 2>&1
  local rc=$?
  if [ $rc -ne 0 ] || [ ! -f runs/scores_$T.json ]; then
    echo "### HONG $T ($rc)"; tail -n 15 $L; touch ~/QURE_FAIL; return 1; fi
  echo "$T xong $(date '+%d/%m %H:%M:%S')"
}
export -f one
seq 0 15 | xargs -P 2 -L 1 bash -c 'one "$@"' _
date > ~/QURE_DONE
