#!/bin/bash
cd ~/workspace/cancer-detection/cxr_nodule
export PATH=$HOME/miniconda3/envs/ai/bin:$PATH
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
mkdir -p logs
HONG=0
for s in 0 1 2 3 4; do
  TAG="bugmis_s${s}"
  if [ -f "runs/scores_${TAG}.json" ]; then echo "[skip] $TAG"; continue; fi
  LOG="logs/${TAG}.log"
  echo "=== $TAG bat dau $(date +%H:%M:%S) ==="
  python raddino_train3.py --config configs/jsrt_10fold.yaml --epochs 60 \
      --seed "$s" --feat-dir features_fx_bugmis --max-variants 8 \
      --variant-sampling all --tag "$TAG" > "$LOG" 2>&1
  RC=$?
  if [ $RC -ne 0 ] || [ ! -f "runs/scores_${TAG}.json" ]; then
    echo "### HONG $TAG (rc=$RC, scores ton tai=$([ -f runs/scores_${TAG}.json ] && echo yes || echo no))"
    tail -15 "$LOG"; HONG=1; break
  fi
  echo "    xong $(date +%H:%M:%S)  $(grep -o 'CPM[^,]*' "$LOG" | tail -1)"
done
echo "HONG=$HONG" > ~/BUGMIS_DONE
echo "=== KET THUC $(date) HONG=$HONG ==="
