#!/bin/bash
# Viec 4c — chay lai TOAN BO tren nen RNG ON DINH (--stable-rng).
#
# LY DO: raddino_extract2.py gieo rng bang abs(hash(stem)), ma hash() cua CHUOI
# bi ngau nhien hoa theo tung tien trinh. Hau qua:
#   - features_aug (14/08) la MOT hien thuc tang cuong KHONG THE KHOI PHUC
#   - ba thu muc aug2_* duoc trich o ba tien trinh -> KHONG dung chung tham so
#     bien hinh, nen "both = geom + intensity" la SAI
# Gieo theo TUNG (anh, bien the) sua ca hai: on dinh qua tien trinh, va bien
# hinh khong phu thuoc so bien quang hoc bi rut -> doi shared/unshared chi doi
# DUNG MOT yeu to.
#
# Giu nguyen ket qua aug2_* de doi chieu truoc-sau.
set -u
cd ~/workspace/cancer-detection/cxr_nodule
export PATH=$HOME/miniconda3/envs/ai/bin:$PATH
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
mkdir -p logs runs
CFG=configs/jsrt_10fold.yaml
rm -f ~/AUGRUN3_DONE
say() { echo "$(date +%H:%M:%S) $*"; }

extract() {   # $1=outdir  $2=aug-mode  $3=shared(1/0)
  local D=$1 M=$2 SH=$3 L=logs/ex_$(basename $1).log
  local n=$(ls -1 "$D"/*.npy 2>/dev/null | wc -l)
  if [ -f "$D/coords.json" ] && [ "$n" -ge 1976 ]; then
    say "  $D da co ($n file) -> bo qua"; return 0; fi
  local SF=""; [ "$SH" = "1" ] && SF="--shared-photometric"
  say "  trich xuat $D (aug-mode=$M shared=$SH) ..."
  python raddino_extract2.py --config $CFG --variants 8 --stable-rng \
         --aug-mode "$M" $SF --out-dir "$D" > "$L" 2>&1
  local rc=$?; n=$(ls -1 "$D"/*.npy 2>/dev/null | wc -l)
  if [ $rc -ne 0 ] || [ "$n" -lt 1976 ] || [ ! -f "$D/coords.json" ]; then
    echo "### HONG: $D (ma thoat $rc, $n/1976 file)"; tail -20 "$L"; exit 1; fi
  say "  $D xong ($n file)"
}

say "### GIAI DOAN 1 — trich xuat 4 bo dac trung"
extract features_fx_gi  both      1 || exit 1
extract features_fx_geo geom      1 || exit 1
extract features_fx_int intensity 1 || exit 1
extract features_fx_bug both      0 || exit 1

say "### GIAI DOAN 1b — cong kiem (CPU, doc lap may)"
python - <<'PY' || exit 1
import numpy as np, os, glob, sys, json
D = ["features_fx_gi", "features_fx_geo", "features_fx_int", "features_fx_bug"]
want = {"features_fx_gi": ("both", True), "features_fx_geo": ("geom", True),
        "features_fx_int": ("intensity", True), "features_fx_bug": ("both", False)}
J = {}
ok = True
for d in D:
    j = json.load(open(d + "/coords.json")); J[d] = j
    m, sh = want[d]
    good = (j.get("aug_mode") == m and j.get("shared_photometric") is sh
            and j.get("stable_rng") is True)
    print(f"  {'DAT ' if good else 'HONG'}  {d} tu khai: aug_mode={j.get('aug_mode')} "
          f"shared={j.get('shared_photometric')} stable_rng={j.get('stable_rng')}")
    ok &= good

stems = sorted(os.path.basename(f)[:-7] for f in glob.glob(D[0] + "/*_v0.npy"))

# (1) v0 trung khit o ca 4 bo: v0 la first=True nen khong bien hinh, khong nhieu
bad = 0
for d in D[1:]:
    bad += sum(0 if np.array_equal(np.load(f"{D[0]}/{s}_v0.npy"),
                                   np.load(f"{d}/{s}_v0.npy")) else 1 for s in stems)
print(f"  {'DAT ' if bad==0 else 'HONG'}  (1) v0 trung khit 4 bo: {bad} khac nhau")
ok &= (bad == 0)

# (2) HINH HOC phai y nguyen giua gi / geo / bug (toa do not trong coords.json).
#     Day la phep kiem truc tiep cho "chi doi mot yeu to".
def co(d): return J[d]["coords"]
bad = 0
for d in ["features_fx_geo", "features_fx_bug"]:
    for k, v in co("features_fx_gi").items():
        w = co(d).get(k)
        if w is None or len(w) != len(v): bad += 1; continue
        for p, q in zip(v, w):
            if abs(p["x"] - q["x"]) > 1e-6 or abs(p["y"] - q["y"]) > 1e-6: bad += 1
print(f"  {'DAT ' if bad==0 else 'HONG'}  (2) hinh hoc y nguyen giua gi/geo/bug: {bad} lech")
ok &= (bad == 0)

# (3) fx_int phai la DONG NHAT (khong bien hinh) -> toa do moi bien the = v0
bad = 0
for s in stems:
    base = co("features_fx_int").get(s + "_v0", [])
    for v in range(1, 8):
        w = co("features_fx_int").get(f"{s}_v{v}", [])
        if len(w) != len(base): bad += 1; continue
        for p, q in zip(base, w):
            if abs(p["x"] - q["x"]) > 1e-6 or abs(p["y"] - q["y"]) > 1e-6: bad += 1
print(f"  {'DAT ' if bad==0 else 'HONG'}  (3) fx_int khong bien hinh: {bad} lech")
ok &= (bad == 0)

# (4) BAN SUA PHAI CO HIEU LUC: dac trung v1 cua gi va bug phai KHAC nhau,
#     du hinh hoc y nguyen. Neu giong nhau thi ca thi nghiem vo nghia.
def rel(p, q):
    a = np.load(p).astype(np.float32); b = np.load(q).astype(np.float32)
    return float(np.abs(a - b).mean() / max(np.abs(a).mean(), 1e-9))
r = float(np.mean([rel(f"features_fx_gi/{s}_v1.npy", f"features_fx_bug/{s}_v1.npy")
                   for s in stems[:40]]))
print(f"  {'DAT ' if r>0.005 else 'HONG'}  (4) gi so voi bug o v1: lech tuong doi {r:.2%} "
      f"(chi do tham so quang hoc, hinh hoc y nguyen)")
ok &= (r > 0.005)
print("  MOI CONG DAT" if ok else "  CO CONG KHONG DAT")
sys.exit(0 if ok else 1)
PY

run() {   # $1=tag $2=featdir $3=max-variants $4=sampling
  local T=$1 D=$2 MV=$3 SM=$4 L=logs/$1.log
  if [ -f "runs/scores_${T}.json" ]; then say "  $T da co -> bo qua"; return 0; fi
  say "  $T  (feat=$D mv=$MV sampling=$SM)"
  local t0=$(date +%s)
  python raddino_train3.py --config $CFG --epochs 60 --seed "${T##*_s}" \
         --feat-dir "$D" --max-variants "$MV" --variant-sampling "$SM" \
         --tag "$T" > "$L" 2>&1
  local rc=$?
  if [ $rc -ne 0 ] || [ ! -f "runs/scores_${T}.json" ]; then
    echo "### HONG: $T (ma thoat $rc)"; tail -20 "$L"; exit 1; fi
  say "  $T xong sau $(( ($(date +%s)-t0)/60 )) phut"
}

say "### GIAI DOAN 2 — bon nhanh KHOP NGAN SACH (re, phan thiet yeu)"
for s in 0 1 2 3 4; do
  run aug3_none_s$s features_fx_gi  1 all || exit 1
  run aug3_geo_s$s  features_fx_geo 8 one || exit 1
  run aug3_int_s$s  features_fx_int 8 one || exit 1
  run aug3_both_s$s features_fx_gi  8 one || exit 1
done
say "### BON NHANH KHOP NGAN SACH XONG — phan thiet yeu da an toan"

say "### GIAI DOAN 3 — hai nhanh 8x ngan sach (dat)"
for s in 0 1 2 3 4; do run aug3_bothall_s$s features_fx_gi  8 all || exit 1; done
for s in 0 1 2 3 4; do run aug3_bug_s$s     features_fx_bug 8 all || exit 1; done

say "### GIAI DOAN 4 — gop 5 hat giong"
while read -r A B O; do
  [ -z "$A" ] && continue
  F=runs/augsweep3_$O.txt
  say "  $A so voi $B -> $F"
  python seed_pooled_ci.py --a "runs/scores_${A}_s*.json" \
      --b "runs/scores_${B}_s*.json" --B 2000 > "$F" 2>&1 \
      || { tail -20 "$F"; echo "### HONG: $O"; }
  grep -q "CPM" "$F" || { echo "### HONG: $F khong co ket qua"; tail -20 "$F"; }
done <<'PAIRS'
aug3_none aug3_geo none_vs_geo
aug3_none aug3_int none_vs_int
aug3_none aug3_both none_vs_both
aug3_both aug3_bothall both_vs_bothall
aug3_bothall aug3_bug bothall_vs_bug
aug3_none aug3_bug none_vs_bug
PAIRS
say "### HET"
touch ~/AUGRUN3_DONE
