#!/bin/bash
# Ba lan chay 10-fold, cung seed 42, chi khac MOT yeu to moi lan (mục 5: ablation
# phai doi tung cai mot). Moi lan ghi runs/scores_*.json cho bootstrap_ci.py.
set -u
source ~/miniconda3/etc/profile.d/conda.sh
conda activate ai_env
cd ~/workspace/cancer-detection/cxr_nodule
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
ulimit -n 65535

echo "### A: RAD-DINO 3 kenh lap (khong khu xuong)  [ky vong ~36,5%]"
time python raddino_train2.py --config configs/jsrt_10fold.yaml --epochs 60

echo "### B: + kenh khu xuong U-Net, KHONG tang cuong  [ky vong ~44,4%]"
time python raddino_train3.py --config configs/jsrt_10fold.yaml --epochs 60 \
     --seed 42 --max-variants 1 --tag unet_kfold

echo "### C: + kenh khu xuong + tang cuong (8 bien the)  [ky vong ~23,9%]"
time python raddino_train3.py --config configs/jsrt_10fold.yaml --epochs 60 \
     --seed 42 --tag unetaug_kfold

echo "### XONG"
