#!/bin/bash
# resnetrun2.sh — chay lai nhanh ResNet SAU KHI sua hai loi trong src/model.py.
#
#   Loi 1: dong RNG lech theo in_channels -> decoder/head hai nhanh khoi tao
#          khac nhau du cung hat giong, tuc "bat cap theo hat giong" da hong.
#   Loi 2: conv1 cua checkpoint NIH bi BO QUA o nhanh 2 kenh, nen nhanh khu
#          xuong khong nhan trong so da tinh chinh tren NIH — chenh lech co he
#          thong BAT LOI cho chinh nhanh dang duoc kiem dinh.
#
# Dung tag "resnet2_" de GIU NGUYEN ket qua cu (resnet_*), phuc vu so sanh
# truoc-sau trong thu phan hoi.
#
# KHONG loc dau ra bang grep trong duong ong chinh: lan truoc traceback bi nuot
# va ca giai doan "chay xong" ma khong sinh ra gi. Ghi log day du, kiem tra san
# pham that su ton tai.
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

# CONG CHAN (them 04/12): src/train.py:152 BO QUA fold da co pickle de resume.
# Neu con pickle sot lai tu mot lan chay truoc, lan nay se chi train phan thieu
# va gop chung voi fold cu. Fold cu co the do MA KHAC sinh ra; va ngay khi ma
# giong nhau thi vi tri dong RNG cua fold duoc train lai cung khac voi mot lan
# chay lien mach -> HAI NHANH KHONG CON BAT CAP, dung khiem khuyet ma lan chay
# nay ton tai de sua. Vi vay: thay vi resume am tham, DUNG va bao.
leftover=0
for s in 0 1 2 3 4; do
  for cfg in base bs; do
    d=runs_resnet_${cfg}/resnet2_${cfg}_s${s}
    n=$(ls -1 $d/*.pkl 2>/dev/null | wc -l)
    [ "$n" -gt 0 ] && { echo "### CON PICKLE: $d ($n fold)"; leftover=$((leftover+1)); }
  done
done
if [ $leftover -gt 0 ]; then
  echo "### DUNG: $leftover thu muc con pickle fold tu lan chay truoc."
  echo "### Xoa chung roi chay lai, de ca 10 fold cua moi nhanh duoc train"
  echo "### lien mach trong MOT tien trinh (bat buoc de hai nhanh bat cap):"
  echo "###   rm -rf runs_resnet_base/resnet2_* runs_resnet_bs/resnet2_*"
  exit 1
fi
echo "### cong chan: khong con pickle sot lai, bat dau sach"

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
