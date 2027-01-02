#!/bin/bash
# Thi nghiem xac nhan VinDr (docs/protocol_diagnostic.md, Sua doi 4): 16 hat giong x 2 nhanh. Cho demrun2.sh (Buoc 1) xong roi moi chay.
set -u
cd ~/workspace/cancer-detection/cxr_nodule
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONUNBUFFERED=1
ulimit -n 65535
noi() { echo "$(date '+%d/%m %H:%M')  $*"; local n=$(grep -n '^TIẾP THEO' logs/claude_status.log | head -n 1 | cut -d: -f1); echo "$(date '+%d/%m %H:%M')  $*" > /tmp/noi2.txt; sed -i "$((n-1))r /tmp/noi2.txt" logs/claude_status.log; }
while pgrep -f '/bin/bash ./demrun2.sh' > /dev/null; do sleep 20; done
[ -f runs/vcv_gate.json ] || { noi "VinDr: thiếu cổng kiểm đặc trưng, không chạy."; touch ~/VCV_FAIL; exit 1; }
rm -f ~/VCV_DONE ~/VCV_FAIL
one() {
  local T=vcv_$1_s$2 L=logs/vcv_$1_s$2.log
  [ -f runs/results_vcvm14_$1_s$2.json ] && { echo "$T da co"; return 0; }
  python raddino_train3.py --config configs/jsrt_10fold.yaml --epochs 60 --seed $2 --feat-dir features_vcv_$1 \
     --max-variants 1 --variant-sampling all --drop 0.1 --dump-geom --tag $T > $L 2>&1
  local rc=$?
  [ $rc -eq 0 ] && { python vindr_cv.py --stage rescore --only $1_s$2 >> $L 2>&1; rc=$?; }
  if [ $rc -ne 0 ] || [ ! -f runs/results_vcvm14_$1_s$2.json ]; then
    echo "### HONG $T ($rc)"; tail -n 15 $L; touch ~/VCV_FAIL; return 1; fi
  echo "$T xong $(date '+%d/%m %H:%M:%S')"
}
export -f one
vong() { for s in $(seq 0 15); do echo "plain $s"; echo "qure $s"; done | xargs -P 2 -L 1 bash -c 'one "$@"' _; }
noi "Bắt đầu thí nghiệm xác nhận trên VinDr, 32 lần."
vong
[ -f ~/VCV_FAIL ] && { noi "VinDr: có lần hỏng, thử lại một lần."; rm -f ~/VCV_FAIL; vong; }
noi "VinDr: xong $(ls runs | grep -cE '^results_vcvm14_(plain|qure)_s[0-9]+\.json$')/32, chờ Claude phân tích."
date > ~/VCV_DONE
