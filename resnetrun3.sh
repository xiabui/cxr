#!/bin/bash
# resnetrun3.sh — TIEP TUC lan chay resnetrun2.sh bi Windows Update ngat luc
# ~05:00 ngay 05/12. Sau 15g20, 6/10 lan chay da xong va ghi scores JSON:
#   resnet2_{base,bs}_s{0,1,2}
# Lan chay resnet2_base_s3 dang o fold 9/10 thi chet.
#
# KHAC resnetrun2.sh o DUNG MOT diem — ngu nghia cua cong chan pickle.
# Ban cu kiem pickle o MOI thu muc; nay 6 thu muc da xong deu co 10 pickle nen
# ban cu se tu choi. Nhung pickle cua mot lan chay DA XONG thi vo hai: vong lap
# bo qua lan do theo scores JSON, khong he vao lai thu muc ay. Pickle chi nguy
# hiem o lan chay SAP THUC HIEN, vi src/train.py:152 se resume tu no va fold
# train lai se nam o vi tri dong RNG khac voi mot lan chay lien mach -> hai
# nhanh mat bat cap, dung khiem khuyet ma ca lan chay nay ton tai de sua.
# Vi vay cong chan nay chi kiem thu muc cua lan chay CHUA co scores JSON.
#
# 9 fold cua base_s3 bi XOA co y, khong resume: tiet kiem ~2 gio nhung doi lay
# mot fold khong bat cap tren 25 anh, roi phai khai trong thu phan hoi.
#
# KHONG SUA FILE NAY TRONG KHI NO DANG CHAY (bash doc theo vi tri byte).
set -u
source ~/miniconda3/etc/profile.d/conda.sh
conda activate ai
cd ~/workspace/cancer-detection/cxr_nodule
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
export PYTHONUNBUFFERED=1
ulimit -n 65535
rm -f ~/RESNET2_DONE
mkdir -p logs

echo "### cong chan: pickle cua lan chay CHUA xong"
leftover=0
for s in 0 1 2 3 4; do
  for cfg in base bs; do
    T=resnet2_${cfg}_s${s}
    [ -f runs/scores_${T}.json ] && continue   # da xong -> pickle vo hai
    d=runs_resnet_${cfg}/${T}
    n=$(ls -1 $d/*.pkl 2>/dev/null | wc -l)
    if [ "$n" -gt 0 ]; then
      echo "### CON PICKLE o lan chay chua xong: $d ($n fold)"
      leftover=$((leftover+1))
    fi
  done
done
if [ $leftover -gt 0 ]; then
  echo "### DUNG: $leftover thu muc con pickle fold cua lan chay chua xong."
  echo "### Xoa chung roi chay lai."
  exit 1
fi
echo "### cong chan DAT"

for s in 0 1 2 3 4; do
  for cfg in base bs; do
    T=resnet2_${cfg}_s${s}
    [ -f runs/scores_${T}.json ] && { echo "### $T da co, bo qua"; continue; }
    echo "### $T  $(date +%H:%M:%S)"
    python -m src.train --config configs/resnet_${cfg}_10fold.yaml \
        --seed $s --tag $T > logs/$T.log 2>&1
    rc=$?
    grep -E "^Seed|CPM |Sensitivity @   1" logs/$T.log
    if [ $rc -ne 0 ] || [ ! -f runs/scores_${T}.json ]; then
      echo "### HONG: $T that bai (rc=$rc)"
      tail -20 logs/$T.log
      exit 1
    fi
    echo "### $T xong $(date +%H:%M:%S)"
  done
done

echo "### SO SANH BAT CAP TUNG SEED (sau khi sua loi)"
for s in 0 1 2 3 4; do
  echo "--- seed $s ---"
  python bootstrap_ci.py --compare runs/scores_resnet2_base_s${s}.json \
      runs/scores_resnet2_bs_s${s}.json --B 2000 2>&1 | grep -E "^  CPM"
done

echo "### GOP NAM SEED (sau khi sua loi)"
python seed_pooled_ci.py --a "runs/scores_resnet2_base_s*.json" \
    --b "runs/scores_resnet2_bs_s*.json" --B 2000

date > ~/RESNET2_DONE
echo "### HET"
