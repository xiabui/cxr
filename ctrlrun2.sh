#!/bin/bash
# Them hat giong 5-15 cho doi chung cung mot dau phat hien (dropout 0,1), chay SAU
# ctrlrun.sh. Khong sua ctrlrun.sh khi no dang chay.
set -u
cd ~/workspace/cancer-detection/cxr_nodule
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
ulimit -n 65535
rm -f ~/CTRL2_DONE ~/CTRL2_FAIL
while [ ! -f ~/CTRL_DONE ]; do
  pgrep -f '[.]/ctrlrun.sh' > /dev/null || { echo "ctrlrun.sh khong con chay, van tiep tuc"; break; }
  sleep 60; done
one() {
  local T=$1 L=logs/$1.log
  [ -f runs/scores_$T.json ] && { echo "$T da co"; return 0; }
  python raddino_train3.py --config configs/jsrt_10fold.yaml --epochs 60 --seed $3 --feat-dir $2 \
     --max-variants 1 --variant-sampling all --drop 0.1 --dump-geom --tag $T > $L 2>&1
  local rc=$?
  if [ $rc -ne 0 ] || [ ! -f runs/scores_$T.json ]; then
    echo "### HONG $T ($rc)"; tail -15 $L; touch ~/CTRL2_FAIL; return 1; fi
  echo "$T xong $(date '+%d/%m %H:%M:%S') $(grep -m1 'CPM' $L)"
}
export -f one
for s in 5 6 7 8 9 10 11 12 13 14 15; do
  echo ctl_plain_d10_s$s features_plain_v0 $s; echo ctl_bone_d10_s$s features_fx_gi $s
done | xargs -P 2 -L 1 bash -c 'one "$@"' _
date > ~/CTRL2_DONE
