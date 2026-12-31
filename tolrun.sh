#!/bin/bash
# tolrun.sh — chay du 5 hat giong CA HAI nhanh RAD-DINO voi --dump-geom, roi
# quet dung sai hit (muc 9 Reviewer #3) va tinh khoang tin cay cho tung dung sai.
#
# TAI SAO PHAI CHAY LAI CA HAI NHANH thay vi dung scores_plain/unet_s*.json cu:
# may chu da duoc dung lai tu backup (torch/cudnn khac), nen tung lan chay
# KHONG tai lap bit-chinh-xac lan chay goc — do 05/12: unet_s0 goc 0.4210,
# chay lai 0.4448; trung binh 5 hat thi khop toi 0,1 diem nhung tung hat lech
# toi +-1,8. Vi vay hang 15 mm phai la hang MOI, cung mot lan chay, de phep so
# giua cac dung sai la so TRONG CUNG lan chay.
#
# Tag tol* — KHONG ghi de bat cu file nao cua bai.
set -u
source ~/miniconda3/etc/profile.d/conda.sh
conda activate ai
cd ~/workspace/cancer-detection/cxr_nodule
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
export PYTHONUNBUFFERED=1
ulimit -n 65535
rm -f ~/TOLRUN_DONE
mkdir -p logs

run() {
  local T=$1; shift
  if [ -f runs/scores_${T}.json ]; then echo "### $T da co, bo qua"; return 0; fi
  echo "### $T  $(date +%H:%M:%S)"
  "$@" > logs/$T.log 2>&1
  local rc=$?
  if [ $rc -ne 0 ] || [ ! -f runs/scores_${T}.json ]; then
    echo "### HONG: $T (rc=$rc)"; tail -20 logs/$T.log; exit 1
  fi
  grep -E "CPM " logs/$T.log | tail -1
  echo "### $T xong $(date +%H:%M:%S)"
}

for s in 0 1 2 3 4; do
  run tolA_s$s python raddino_train2.py --config configs/jsrt_10fold.yaml \
          --epochs 60 --seed $s --tag tolA_s$s --dump-geom
  run tolB_s$s python raddino_train3.py --config configs/jsrt_10fold.yaml \
          --epochs 60 --seed $s --max-variants 1 --tag tolB_s$s --dump-geom
done

echo "### CONG CHAN TUONG DUONG MA (phai DAT o ca 10 file)"
fail=0
for s in 0 1 2 3 4; do for arm in A B; do
  out=$(python jsrt_tolerance.py runs/scores_tol${arm}_s${s}.json \
        --rule fixed:15 --check-reproduces --out /tmp/chk.json 2>&1)
  echo "  tol${arm}_s${s}: $(echo "$out" | head -1 | sed 's/.*-> //')"
  echo "$out" | grep -q "DAT" || fail=1
done; done
if [ $fail -ne 0 ]; then echo "### DUNG: cong tuong duong ma khong dat"; exit 1; fi

echo "### QUET DUNG SAI"
for rule in fixed:15 fixed:7.5 radius+0 radius+5 radius+10; do
  slug=$(echo $rule | tr -d ':' | tr '+' 'p')
  echo "--- $rule"
  for s in 0 1 2 3 4; do for arm in A B; do
    python jsrt_tolerance.py runs/scores_tol${arm}_s${s}.json --rule $rule \
        --out runs/scores_tol${arm}_s${s}_${slug}.json
  done; done
done

echo "### GOP 5 HAT GIONG CHO TUNG DUNG SAI"
for rule in fixed:15 fixed:7.5 radius+0 radius+5 radius+10; do
  slug=$(echo $rule | tr -d ':' | tr '+' 'p')
  echo "=========== dung sai $rule ==========="
  python seed_pooled_ci.py --a "runs/scores_tolA_s*_${slug}.json" \
      --b "runs/scores_tolB_s*_${slug}.json" --B 2000 \
      > runs/tolsweep_${slug}.txt 2>&1
  tail -30 runs/tolsweep_${slug}.txt
done

date > ~/TOLRUN_DONE
echo "### HET"
