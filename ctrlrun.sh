#!/bin/bash
# Doi chung: nhanh 3 kenh cong bo chay bang raddino_train2.py (dau phat hien KHONG
# dropout), nhanh khu xuong bang raddino_train3.py (dropout 0,1). Hai nhanh khac HAI
# yeu to. O day MOT script, MOT may, thiet ke 2x2: kenh {plain,bone} x dropout {0,1; 0}.
set -u
cd ~/workspace/cancer-detection/cxr_nodule
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
ulimit -n 65535
mkdir -p logs; rm -f ~/CTRL_DONE ~/CTRL_FAIL
one() {  # tag feat drop seed config
  local T=$1 L=logs/$1.log
  [ -f runs/scores_$T.json ] && { echo "$T da co"; return 0; }
  python raddino_train3.py --config configs/$5 --epochs 60 --seed $4 --feat-dir $2 \
     --max-variants 1 --variant-sampling all --drop $3 --dump-geom --tag $T > $L 2>&1
  local rc=$?
  if [ $rc -ne 0 ] || [ ! -f runs/scores_$T.json ]; then
    echo "### HONG $T ($rc)"; tail -15 $L; touch ~/CTRL_FAIL; return 1; fi
  echo "$T xong $(date +%H:%M:%S) $(grep -m1 'CPM' $L)"
}
export -f one
K=jsrt_10fold.yaml; B=features_fx_gi; P=features_plain_v0
{ echo ctl_bone_d10_s0 $B 0.1 0 $K
  for s in 0 1 2 3 4; do echo ctl_plain_d10_s$s $P 0.1 $s $K; done
  for s in 1 2 3 4; do echo ctl_bone_d10_s$s $B 0.1 $s $K; done
  for s in 0 1 2 3 4; do echo ctl_plain_d0_s$s $P 0 $s $K; echo ctl_bone_d0_s$s $B 0 $s $K; done
  echo ctl_loocv_plain $P 0.1 42 jsrt_loocv_ctl.yaml
  echo ctl_loocv_bone  $B 0.1 42 jsrt_loocv_ctl.yaml
} | xargs -P 2 -L 1 bash -c 'one "$@"' _
date > ~/CTRL_DONE
