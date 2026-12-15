#!/usr/bin/env bash
# resnetrun4.sh — 11 hat giong bo sung (5..15) cho tuong phan ResNet DA SUA LOI.
# Noi tiep resnetrun3.sh: cung tag resnet2_{base,bs}_s{N}, nen glob s* gom du 16.
#
# Vi sao 11: do lech chuan cua HIEU SO do duoc la 4.2 diem, tuong quan hai nhanh
# +0.09, hieu ung dang tim 2.9 -> n ~= 16. Dung dung cong thuc bai khuyen nghi
# o muc 3 cua Practical recommendations.
#
# KHONG SUA FILE NAY TRONG KHI NO DANG CHAY (bash doc theo vi tri byte —
# da mat 4 gio vi loi nay hom 15/09).
set -u
source ~/miniconda3/etc/profile.d/conda.sh
conda activate ai
cd ~/workspace/cancer-detection/cxr_nodule
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
export PYTHONUNBUFFERED=1
ulimit -n 65535
rm -f ~/RESNET4_DONE
mkdir -p logs

SEEDS="5 6 7 8 9 10 11 12 13 14 15"

echo "### cong chan 1: hai config khac dung mot yeu to khoa hoc"
k=$(diff configs/resnet_base_10fold.yaml configs/resnet_bs_10fold.yaml \
     | grep -E '^[<>]' | sed 's/^[<>][[:space:]]*//' | sed 's/:.*//' \
     | sort -u | tr '\n' ' ')
if [ "$k" != "in_channels resume_dir " ]; then
  echo "### DUNG: config khac o cac khoa: [$k]; chi duoc phep in_channels + resume_dir"
  diff configs/resnet_base_10fold.yaml configs/resnet_bs_10fold.yaml
  exit 1
fi
echo "### DAT: chi khac in_channels (va resume_dir, bat buoc rieng)"

echo "### cong chan 2: images_bs that su khac anh goc"
python - <<'PY' || exit 1
import yaml, os, sys, numpy as np, cv2
c = yaml.safe_load(open("configs/resnet_bs_10fold.yaml"))
pd = c.get("processed_dir", "data/jsrt/processed")
a, b = os.path.join(pd, "images"), os.path.join(pd, "images_bs")
fa, fb = sorted(os.listdir(a)), sorted(os.listdir(b))
if len(fb) != 247 or fa != fb:
    print(f"### DUNG: images_bs co {len(fb)} file, ten khop={fa==fb}"); sys.exit(1)
same = sum(np.array_equal(cv2.imread(os.path.join(a, n), 0),
                          cv2.imread(os.path.join(b, n), 0)) for n in fb)
if same:
    print(f"### DUNG: {same} cap giong het -> src/dataset.py:65 se am tham")
    print("### lap kenh goc, va nhanh 'khu xuong' se do dung SO KHONG.")
    sys.exit(1)
print("### DAT: 247 anh, 0 cap giong het")
PY

# Pickle cua mot lan chay CHUA xong thi NGUY HIEM: src/train.py resume tu no,
# ma set_seed() goi MOT LAN truoc vong fold nen dong ngau nhien chay xuyen cac
# fold. Resume giua duong dat fold 10 vao vi tri RNG cua fold 1 trong mot tien
# trinh moi -> hai nhanh mat bat cap. Xoa va chay lai tu dau, KHONG resume.
echo "### don pickle cua cac lan chay chua xong"
for s in $SEEDS; do
  for cfg in base bs; do
    T=resnet2_${cfg}_s${s}
    [ -f runs/scores_${T}.json ] && continue
    d=runs_resnet_${cfg}/${T}
    n=$(ls -1 $d/*.pkl 2>/dev/null | wc -l)
    if [ "$n" -gt 0 ]; then
      echo "### xoa $n pickle cua $T (chay lai tu dau, KHONG resume)"
      rm -f $d/*.pkl
    fi
  done
done

echo "### bat dau $(date '+%d/%m %H:%M:%S'), 22 lan chay, du kien ~53 gio"
for s in $SEEDS; do
  for cfg in base bs; do
    T=resnet2_${cfg}_s${s}
    [ -f runs/scores_${T}.json ] && { echo "### $T da co, bo qua"; continue; }
    echo "### $T  bat dau $(date '+%d/%m %H:%M:%S')"
    python -m src.train --config configs/resnet_${cfg}_10fold.yaml \
        --seed $s --tag $T > logs/$T.log 2>&1
    rc=$?
    grep -E "^Seed|CPM |Sensitivity @   1" logs/$T.log
    if [ $rc -ne 0 ] || [ ! -f runs/scores_${T}.json ]; then
      echo "### HONG: $T that bai (rc=$rc)"
      tail -20 logs/$T.log
      exit 1
    fi
    echo "### $T xong $(date '+%d/%m %H:%M:%S')"
  done
done

echo
echo "### SO SANH BAT CAP TUNG HAT (ca 16)"
for s in 0 1 2 3 4 $SEEDS; do
  printf "hat %2s  " "$s"
  python bootstrap_ci.py --compare runs/scores_resnet2_base_s${s}.json \
      runs/scores_resnet2_bs_s${s}.json --B 2000 2>&1 | grep -E "^  CPM"
done

echo
echo "### GOP 16 HAT, B=3000 (quy uoc cua bai)"
python seed_pooled_ci.py --a "runs/scores_resnet2_base_s*.json" \
    --b "runs/scores_resnet2_bs_s*.json" --B 3000

echo
echo "### GOP 16 HAT, B=2000 (khop lan chay 5 hat truoc, de so truoc-sau)"
python seed_pooled_ci.py --a "runs/scores_resnet2_base_s*.json" \
    --b "runs/scores_resnet2_bs_s*.json" --B 2000

date > ~/RESNET4_DONE
echo "### HET $(date '+%d/%m %H:%M:%S')"
