#!/bin/bash
# leakrun.sh — giai doan 3 cua thi nghiem ro ri U-Net.
#
# Nhanh "plain" (raddino_train2) KHONG dung kenh khu xuong, nen tai dung duoc
# runs/scores_plain_s*.json da co. Chi phai chay lai nhanh B hai lan, mot lan
# voi kenh "thay" (co ro ri) va mot lan voi kenh "chuathay" (khong ro ri).
#
# Tai lap dung cau hinh goc, lay tu seedrun.sh:
#   raddino_train3.py --epochs 60 --max-variants 1
#
# KHONG SUA FILE NAY TRONG KHI NO DANG CHAY (bash doc theo vi tri byte).
set -u
source ~/miniconda3/etc/profile.d/conda.sh
conda activate ai
cd ~/workspace/cancer-detection/cxr_nodule
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
export PYTHONUNBUFFERED=1
ulimit -n 65535
rm -f ~/LEAK_DONE
P=data/jsrt/processed

for SET in thay chuathay; do
  if [ ! -f features_$SET/coords.json ]; then
    echo "### trich xuat dac trung: $SET  $(date +%H:%M:%S)"
    python raddino_extract2.py --config configs/jsrt_10fold.yaml --variants 1 \
        --bs-dir $P/images_bs_$SET --out-dir features_$SET 2>&1 | tail -3
  else
    echo "### dac trung $SET da co, bo qua"
  fi
done

for s in 0 1 2 3 4; do
  for SET in thay chuathay; do
    T=unet_${SET}_s${s}
    [ -f runs/scores_$T.json ] && { echo "### $T da co, bo qua"; continue; }
    echo "### $T  $(date +%H:%M:%S)"
    python raddino_train3.py --config configs/jsrt_10fold.yaml --epochs 60 \
        --seed $s --max-variants 1 --feat-dir features_$SET --tag $T \
        > train_$T.log 2>&1
    rc=$?
    grep -E "CPM|Seed:" train_$T.log
    if [ $rc -ne 0 ] || [ ! -f runs/scores_$T.json ]; then
        echo "### HONG: $T that bai (rc=$rc)"
        tail -15 train_$T.log
        exit 1
    fi
  done
done

echo "### SO SANH: khu xuong CO ro ri va KHONG ro ri"
for SET in thay chuathay; do
  echo "--- $SET ---"
  python seed_pooled_ci.py --a "runs/scores_plain_s*.json" \
      --b "runs/scores_unet_${SET}_s*.json" --B 2000 2>&1 | grep -E "CPM|Hieu so|Duong o"
done

date > ~/LEAK_DONE
echo "### HET"
