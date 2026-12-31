#!/bin/bash
# Chay lai DUNG cau hinh da cong bo, nhung tren CACHE CU (features_aug).
# Muc dich: 21,2 co tai lap duoc tren chinh cache do khong?
# Tag pub_* — KHONG ghi de bat ky file nao cua bai.
set -u
source ~/miniconda3/etc/profile.d/conda.sh
conda activate ai
cd ~/workspace/cancer-detection/cxr_nodule
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
ulimit -n 65535
mkdir -p logs
ts(){ date +%H:%M:%S; }

# cong kiem: cache cu phai con nguyen va du file
n=$(ls -1 features_aug/*.npy 2>/dev/null | wc -l)
if [ "$n" -ne 1976 ]; then echo "$(ts) ### HONG: features_aug co $n file, can 1976"; exit 1; fi
echo "$(ts) cong: features_aug du 1976 file"

for s in 42 0 1 2 3 4; do
  tag="pub_s${s}"
  if [ -f "runs/scores_${tag}.json" ]; then echo "$(ts)   $tag da co -> bo qua"; continue; fi
  echo "$(ts)   $tag (feat=features_aug mv=8 sampling=all epochs=60)"
  t0=$(date +%s)
  python raddino_train3.py --config configs/jsrt_10fold.yaml --epochs 60 \
      --seed "$s" --feat-dir features_aug --max-variants 8 \
      --variant-sampling all --tag "$tag" > "logs/${tag}.log" 2>&1
  rc=$?
  dt=$(( ($(date +%s)-t0)/60 ))
  if [ $rc -ne 0 ] || [ ! -f "runs/scores_${tag}.json" ]; then
    echo "$(ts) ### HONG: $tag ma thoat=$rc, thieu scores"; tail -15 "logs/${tag}.log"; exit 1
  fi
  cpm=$(python -c "import json;print('%.1f'%(json.load(open('runs/results_${tag}.json'))['cpm']*100))")
  echo "$(ts)   $tag xong sau $dt phut — CPM=$cpm"
done

echo "$(ts) ### GOP"
python seed_pooled_ci.py --a "runs/scores_aug3_bug_s?.json" \
    --b "runs/scores_pub_s[0-4].json" --B 2000 --seed 42 \
    > runs/pubsweep_bug_vs_pub.txt 2>&1
echo "$(ts) ### HET"
touch ~/PUB_DONE
