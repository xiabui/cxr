#!/bin/bash
# Nam seed x hai nhanh. Do dao dong do KHOI TAO NGAU NHIEN.
#
# KHONG dung pgrep de cho trong script nay. Lan truoc mau pgrep khop chinh
# dong lenh cha cua no nen vong doi khong bao gio thoat.
set -u
source ~/miniconda3/etc/profile.d/conda.sh
conda activate ai_env
cd ~/workspace/cancer-detection/cxr_nodule
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
ulimit -n 65535
rm -f runs/SEEDS_DONE

for s in 0 1 2 3 4; do
  echo "### seed $s nhanh A $(date +%H:%M:%S)"
  python raddino_train2.py --config configs/jsrt_10fold.yaml --epochs 60 \
      --seed $s --tag plain_s$s 2>&1 | grep -E "CPM|Seed:"
  echo "### seed $s nhanh B $(date +%H:%M:%S)"
  python raddino_train3.py --config configs/jsrt_10fold.yaml --epochs 60 \
      --seed $s --max-variants 1 --tag unet_s$s 2>&1 | grep -E "CPM|Seed:"
  echo "### xong seed $s $(date +%H:%M:%S)"
done

echo "### SO SANH BAT CAP TUNG SEED"
for s in 0 1 2 3 4; do
  echo "--- seed $s ---"
  python bootstrap_ci.py --compare runs/scores_plain_s$s.json \
      runs/scores_unet_s$s.json --B 2000 2>&1 | grep -E "^  CPM"
done
date +%H:%M:%S > runs/SEEDS_DONE
echo "### HET"
