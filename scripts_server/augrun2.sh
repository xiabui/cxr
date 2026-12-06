#!/bin/bash
# Viec 4b — phep do QUYET DINH con thieu: nhanh dung DUNG cau hinh da cong bo
# (8 bien the, sampling=all, nhieu cuong do KHONG dung chung) tren CHINH may nay.
#
# Phan ra tren may nay hien co: none -> both +2,6 -> bothall -3,8 = -1,2 tong.
# Bai cong bo -22,1. bothall khac cau hinh da cong bo o DUNG MOT diem: nhieu
# cuong do dung chung hay khong. Nhanh nay do dung diem do.
#
# Du doan kiem duoc: none -> bug phai ra khoang -22. Neu ra -1 thi cu sup do
# 22 diem KHONG phai do loi kenh, va do la phat hien con lon hon.
set -u
cd ~/workspace/cancer-detection/cxr_nodule
export PATH=$HOME/miniconda3/envs/ai/bin:$PATH
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
mkdir -p logs runs
CFG=configs/jsrt_10fold.yaml
rm -f ~/AUGRUN2_DONE
say() { echo "$(date +%H:%M:%S) $*"; }

D=features_augold
n=$(ls -1 $D/*.npy 2>/dev/null | wc -l)
if [ -f "$D/coords.json" ] && [ "$n" -ge 1976 ]; then
  say "### $D da co ($n file) -> bo qua trich xuat"
else
  say "### GIAI DOAN 1 — trich xuat $D (hanh vi CU: KHONG --shared-photometric)"
  python raddino_extract2.py --config $CFG --variants 8 \
         --aug-mode both --out-dir $D > logs/ex_augold.log 2>&1
  rc=$?; n=$(ls -1 $D/*.npy 2>/dev/null | wc -l)
  if [ $rc -ne 0 ] || [ "$n" -lt 1976 ]; then
    echo "### HONG: trich xuat $D (ma thoat $rc, $n/1976 file)"
    tail -20 logs/ex_augold.log; exit 1
  fi
  say "### $D xong ($n file)"
fi

say "### CONG — chung minh thu muc nay THAT SU la hanh vi cu"
python - <<'PY' || exit 1
import numpy as np, os, glob, sys, json
j = json.load(open("features_augold/coords.json"))
assert j.get("shared_photometric") is False, j.get("shared_photometric")
assert j.get("aug_mode") == "both", j.get("aug_mode")
print("    coords.json tu khai: aug_mode=both, shared_photometric=False")

stems = sorted(os.path.basename(f)[:-7] for f in glob.glob("features_augold/*_v0.npy"))
ok = True

# (a) v0 phai TRUNG KHIT voi augfix_gi: v0 co first=True nen khong bien hinh
#     va khong nhieu cuong do -> hai duong phai gap nhau o day. Cung may nen
#     doi bit la hop ly.
bad = sum(0 if np.array_equal(np.load(f"features_augold/{s}_v0.npy"),
                              np.load(f"features_augfix_gi/{s}_v0.npy")) else 1
          for s in stems)
print(f"    (a) v0 so voi augfix_gi: {bad}/{len(stems)} khac nhau")
ok &= (bad == 0)

def reldiff(p, q):
    a = np.load(p).astype(np.float32); b = np.load(q).astype(np.float32)
    return float(np.abs(a - b).mean() / max(np.abs(a).mean(), 1e-9))

# (b) v1 so voi features_aug (may CU, cung hanh vi cu): chi duoc lech bang
#     do troi thu vien (~0,2%), KHONG duoc lech kieu cau truc.
if os.path.isdir("features_aug"):
    dr = [reldiff(f"features_aug/{s}_v1.npy", f"features_augold/{s}_v1.npy")
          for s in stems[:40]]
    print(f"    (b) v1 so voi features_aug (may cu): lech tuong doi TB {np.mean(dr):.3%}")
    ok &= (np.mean(dr) < 0.02)
else:
    print("    (b) khong co features_aug -> bo qua")

# (c) v1 so voi augfix_gi: PHAI lech NHIEU hon han (b), neu khong thi ban sua
#     khong co hieu luc va ca thi nghiem vo nghia.
dc = [reldiff(f"features_augfix_gi/{s}_v1.npy", f"features_augold/{s}_v1.npy")
      for s in stems[:40]]
print(f"    (c) v1 so voi augfix_gi (ban sua): lech tuong doi TB {np.mean(dc):.3%}")
if os.path.isdir("features_aug"):
    print(f"    ty le (c)/(b) = {np.mean(dc)/max(np.mean(dr),1e-9):.1f} lan")
    ok &= (np.mean(dc) > 5 * np.mean(dr))
else:
    ok &= (np.mean(dc) > 0.01)
print("    MOI CONG DAT" if ok else "    CO CONG KHONG DAT")
sys.exit(0 if ok else 1)
PY

say "### GIAI DOAN 2 — 5 hat giong, cau hinh DA CONG BO"
for s in 0 1 2 3 4; do
  T=aug2_bug_s$s
  if [ -f "runs/scores_${T}.json" ]; then say "  $T da co -> bo qua"; continue; fi
  say "  $T"
  t0=$(date +%s)
  python raddino_train3.py --config $CFG --epochs 60 --seed $s \
         --feat-dir $D --max-variants 8 --variant-sampling all \
         --tag $T > logs/$T.log 2>&1
  rc=$?
  if [ $rc -ne 0 ] || [ ! -f "runs/scores_${T}.json" ]; then
    echo "### HONG: $T (ma thoat $rc)"; tail -20 logs/$T.log; exit 1
  fi
  say "  $T xong sau $(( ($(date +%s)-t0)/60 )) phut"
done

say "### GIAI DOAN 3 — gop 5 hat giong"
for pair in "aug2_none aug2_bug none_vs_bug" "aug2_bothall aug2_bug bothall_vs_bug" "aug2_both aug2_bug both_vs_bug"; do
  set -- $pair
  O=runs/augsweep_$3.txt
  say "  $1 so voi $2 -> $O"
  python seed_pooled_ci.py --a "runs/scores_$1_s*.json" \
      --b "runs/scores_$2_s*.json" --B 2000 > "$O" 2>&1 \
      || { tail -20 "$O"; echo "### HONG: $3"; }
  grep -q "CPM" "$O" || { echo "### HONG: $O khong co ket qua"; tail -20 "$O"; }
done
say "### HET"
touch ~/AUGRUN2_DONE
