#!/bin/bash
# Sau khi khoi dong lai 02/01 ~08:10: MOI LUC CHI MOT VIEC DUNG GPU. Anh VinDr -> dac trung -> cong -> chay thu -> Buoc 1.
set -u
cd ~/workspace/cancer-detection/cxr_nodule
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONUNBUFFERED=1
ulimit -n 65535
noi() { echo "$(date '+%d/%m %H:%M')  $*"; local n=$(grep -n '^TIẾP THEO' logs/claude_status.log | head -n 1 | cut -d: -f1); echo "$(date '+%d/%m %H:%M')  $*" > /tmp/noi.txt; sed -i "$((n-1))r /tmp/noi.txt" logs/claude_status.log; }
noi "Máy đã khởi động lại. Tạo nốt ảnh Qure cho VinDr, xong mới chạy tiếp bước 1."
python vindr_cv.py --stage channel > logs/vcv_channel.log 2>&1 && python vindr_cv.py --stage features > logs/vcv_features.log 2>&1 && python vindr_cv.py --stage gate > logs/vcv_gate.log 2>&1 \
  && python raddino_train3.py --config configs/jsrt_10fold.yaml --epochs 3 --seed 999 --feat-dir features_vcv_plain --max-variants 1 --variant-sampling all --drop 0.1 --dump-geom --tag vcv_thu_s999 > logs/vcv_thu.log 2>&1 \
  && python vindr_cv.py --stage rescore --only thu_s999 >> logs/vcv_thu.log 2>&1
[ $? -eq 0 ] && noi "Ảnh và đặc trưng VinDr: đạt cổng kiểm." || noi "Chuẩn bị VinDr bị lỗi, chờ Claude xem. Bước 1 vẫn chạy."
noi "Chạy tiếp bước 1 từ 24/64."
./diagrun1.sh >> logs/diagrun1.out 2>&1
[ -f ~/DIAG1_FAIL ] && { noi "Bước 1: có lần hỏng, thử lại một lần."; ./diagrun1.sh >> logs/diagrun1.out 2>&1; }
noi "Bước 1: xong $(ls runs | grep -cE '^scores_ctl_(o1|o2|o3|o3c)_d10_s[0-9]+\.json$')/64, chờ Claude phân tích."
