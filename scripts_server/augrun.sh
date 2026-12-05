#!/bin/bash
# Viec 4 — chay lai nhanh tang cuong sau khi sua hai confound.
#
# BA QUY TAC DA HOC, viet ra de khong lap lai:
#  1. KHONG bao gio dua | grep hay | tail vao duong ong chinh cua lenh dai.
#     Ghi log day du ra file, loc khi DOC.
#  2. Sau moi buoc, KIEM TRA san pham dau ra ton tai that, dung tin "lenh da chay".
#  3. KHONG sua file nay trong khi no dang chay (bash doc theo vi tri byte).
set -u
cd ~/workspace/cancer-detection/cxr_nodule
export PATH=$HOME/miniconda3/envs/ai/bin:$PATH
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
mkdir -p logs runs
CFG=configs/jsrt_10fold.yaml
EP=60
rm -f ~/AUGRUN_DONE

say() { echo "$(date +%H:%M:%S) $*"; }
die() { echo "### HONG: $*"; echo "--- 20 dong cuoi $1 ---"; tail -20 "$2" 2>/dev/null; exit 1; }

# ---------------------------------------------------------------- 1. trich xuat
say "### GIAI DOAN 1 — trich xuat dac trung (3 bo, 8 bien the, tham so quang hoc DUNG CHUNG)"
extract() {  # $1=outdir  $2=aug-mode
  local D=$1 M=$2 L=logs/ex_$2.log
  local n=$(ls -1 "$D"/*.npy 2>/dev/null | wc -l)
  if [ -f "$D/coords.json" ] && [ "$n" -ge 1976 ]; then
    say "  $D da co ($n file) -> bo qua"; return 0
  fi
  say "  trich xuat $D (aug-mode=$M) ..."
  python raddino_extract2.py --config $CFG --variants 8 \
         --aug-mode "$M" --shared-photometric --out-dir "$D" > "$L" 2>&1
  local rc=$?
  n=$(ls -1 "$D"/*.npy 2>/dev/null | wc -l)
  [ $rc -ne 0 ] && die "$D" "$L"
  [ "$n" -lt 1976 ] && { echo "### HONG: $D chi co $n/1976 file npy";
                         tail -20 "$L"; exit 1; }
  [ -f "$D/coords.json" ] || { echo "### HONG: $D thieu coords.json"; exit 1; }
  # file dac trung phai TU KHAI che do, neu khong se khong truy duoc ve sau
  python - "$D" "$M" <<'PY' || exit 1
import json, sys
j = json.load(open(sys.argv[1] + "/coords.json"))
assert j.get("aug_mode") == sys.argv[2], (j.get("aug_mode"), sys.argv[2])
assert j.get("shared_photometric") is True, j.get("shared_photometric")
print("    coords.json tu khai dung che do")
PY
  say "  $D xong ($n file)"
}
extract features_augfix_gi  both      || exit 1
extract features_augfix_geo geom      || exit 1
# CONG QUAN TRONG NHAT: bien the v0 phai TRUNG KHIT voi features_aug/v0 cu.
# v0 co first=True nen khong bien hinh va khong nhieu cuong do; neu ban va lam
# no doi mot chut thi nhanh "none" khong con la cau hinh da cong bo, va phat
# hien khu xuong +2,9 (chay qua dung duong v0 nay) se bi keo theo.
say "  cong: v0 moi phai trung khit v0 cu (features_aug)"
python - <<'PY' || exit 1
import numpy as np, os, glob, sys
old, new = "features_aug", "features_augfix_gi"
if not os.path.isdir(old):
    print("    THIEU features_aug -> khong doi chung duoc"); sys.exit(1)
stems = sorted(os.path.basename(f)[:-7] for f in glob.glob(old + "/*_v0.npy"))
n = diff = 0
mx = 0.0
for st in stems:
    a = os.path.join(old, st + "_v0.npy"); b = os.path.join(new, st + "_v0.npy")
    if not os.path.exists(b):
        print("    THIEU", b); sys.exit(1)
    x, y = np.load(a), np.load(b)
    n += 1
    if not np.array_equal(x, y):
        diff += 1
        mx = max(mx, float(np.abs(x.astype(np.float32) - y.astype(np.float32)).max()))
print(f"    {n} anh doi chung, {diff} khac nhau (lech lon nhat {mx:g})")
sys.exit(0 if diff == 0 else 1)
PY
say "  v0 trung khit -> nhanh none dung bang cau hinh da cong bo"

extract features_augfix_int intensity || exit 1

# ---------------------------------------------------------------- 2. huan luyen
# Thu tu CO Y: bon nhanh KHOP NGAN SACH chay truoc. Day la phan khoa hoc thiet
# yeu. Nhanh bothall (8 lan so buoc) de cuoi vi no dat nhat va chi dung de
# TACH RIENG yeu to ngan sach.
say "### GIAI DOAN 2 — huan luyen"
run() {  # $1=tag $2=featdir $3=max-variants $4=sampling
  local T=$1 D=$2 MV=$3 SM=$4 L=logs/$1.log
  if [ -f "runs/scores_${T}.json" ]; then say "  $T da co -> bo qua"; return 0; fi
  say "  $T  (feat=$D  max-variants=$MV  sampling=$SM)"
  local t0=$(date +%s)
  python raddino_train3.py --config $CFG --epochs $EP --seed "${T##*_s}" \
         --feat-dir "$D" --max-variants "$MV" --variant-sampling "$SM" \
         --tag "$T" > "$L" 2>&1
  local rc=$?
  [ $rc -ne 0 ] && die "$T" "$L"
  [ -f "runs/scores_${T}.json" ] || { echo "### HONG: $T khong sinh runs/scores_${T}.json";
                                      tail -20 "$L"; exit 1; }
  say "  $T xong sau $(( ($(date +%s)-t0)/60 )) phut  CPM=$(python - "$T" <<'PY'
import json,sys
try:
    j=json.load(open("runs/results_%s.json"%sys.argv[1])); print("%.1f"%(100*j["cpm"]))
except Exception: print("?")
PY
)"
}

for s in 0 1 2 3 4; do
  run aug2_none_s$s features_augfix_gi  1 all || exit 1
  run aug2_geo_s$s  features_augfix_geo 8 one || exit 1
  run aug2_int_s$s  features_augfix_int 8 one || exit 1
  run aug2_both_s$s features_augfix_gi  8 one || exit 1
done
say "### BON NHANH KHOP NGAN SACH XONG — phan thiet yeu da an toan"
for s in 0 1 2 3 4; do
  run aug2_bothall_s$s features_augfix_gi 8 all || exit 1
done

# ---------------------------------------------------------------- 3. thong ke
say "### GIAI DOAN 3 — gop 5 hat giong"
cmp2() {  # $1=nhanh A  $2=nhanh B  $3=ten file ra
  local O=runs/augsweep_$3.txt
  say "  $1 so voi $2 -> $O"
  python seed_pooled_ci.py --a "runs/scores_$1_s*.json" \
      --b "runs/scores_$2_s*.json" --B 2000 > "$O" 2>&1 \
      || { tail -20 "$O"; echo "### HONG: $3"; }
  grep -q "CPM" "$O" || { echo "### HONG: $O khong co ket qua"; tail -20 "$O"; }
}
cmp2 aug2_none aug2_geo     none_vs_geo
cmp2 aug2_none aug2_int     none_vs_int
cmp2 aug2_none aug2_both    none_vs_both
cmp2 aug2_both aug2_bothall both_vs_bothall

say "### HET"
touch ~/AUGRUN_DONE
