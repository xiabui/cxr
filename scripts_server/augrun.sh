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
# CONG QUAN TRONG NHAT — nhung phai do dung thu.
#
# Ban dau tôi doi dac trung v0 moi phai trung khit TUNG BIT voi features_aug
# (14/08, may CU). No HONG o ca 247 anh. Khong phai loi va: features_aug sinh
# TRUOC khi may duoc dung lai, nen forward pass cua ViT dong bang chay tren
# cuDNN khac phien ban. Lech TB 0,00093 tren do lon dac trung 0,471 = 0,20%.
# Day la lan THU BA tôi dat cong doi bit-chinh-xac qua lan dung lai may.
#
# Cong dung phai doc lap voi may. Hai phan:
#   (1) DAU VAO uint8 cua v0 do ban va sinh ra phai trung khit tung byte voi
#       dau vao do ban GOC (*.preaug) sinh ra. Day moi la thu kiem BAN VA.
#   (2) v0 phai trung khit GIUA ba thu muc moi (cung may, cung phien).
say "  cong 1/2: dau vao uint8 cua v0 — ban va so voi ban goc (CPU, doc lap may)"
python - <<'PY' || exit 1
import importlib.util, sys, os, glob, yaml
import numpy as np, cv2

def load(path, name):
    # spec_from_file_location tra None khi duoi file khong phai .py
    # (ban goc ten *.preaug), nen chi dinh loader thang.
    import importlib.machinery as im
    sp = importlib.util.spec_from_loader(name, im.SourceFileLoader(name, path))
    m = importlib.util.module_from_spec(sp); sys.modules[name] = m
    sp.loader.exec_module(m); return m

new = load("raddino_extract2.py", "ex_new")
old = load("raddino_extract2.py.preaug", "ex_old")
cfg = yaml.safe_load(open("configs/jsrt_10fold.yaml"))
d = cfg["data"]; pd = d["processed_dir"]; size = int(d.get("img_size", 512))
img_dir = os.path.join(pd, "images"); bs_dir = os.path.join(pd, "images_bs")

def build(mod, stem, M, rng, first, shared, do_geom, do_int):
    g = cv2.imread(os.path.join(img_dir, stem + ".png"), cv2.IMREAD_GRAYSCALE)
    if g.shape[0] != size: g = cv2.resize(g, (size, size))
    if do_geom:
        g = cv2.warpAffine(g, M, (size, size), flags=cv2.INTER_LINEAR,
                           borderMode=cv2.BORDER_REPLICATE)
    if shared:
        par = mod.draw_photometric(rng, first or not do_int)
        g = mod.apply_photometric(g, par)
    elif do_int:
        par = None; g = mod.photometric(g, rng, first)
    else:
        par = None
    b = cv2.imread(os.path.join(bs_dir, stem + ".png"), cv2.IMREAD_GRAYSCALE)
    if b is not None:
        if b.shape[0] != size: b = cv2.resize(b, (size, size))
        if do_geom:
            b = cv2.warpAffine(b, M, (size, size), flags=cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_REPLICATE)
        if shared: b = mod.apply_photometric(b, par)
        elif do_int: b = mod.photometric(b, rng, first)
    else:
        b = g
    return np.stack([g, b, g], axis=-1)

stems = sorted(os.path.splitext(os.path.basename(f))[0]
               for f in glob.glob(os.path.join(img_dir, "*.png")))
bad = 0
for st in stems:
    r_old = np.random.RandomState(abs(hash(st)) % (2**31))
    r_new = np.random.RandomState(abs(hash(st)) % (2**31))
    M_old = old.make_affine(r_old, size, first=True)
    M_new = new.make_affine(r_new, size, first=True)
    a = build(old, st, M_old, r_old, True, False, True, True)
    c = build(new, st, M_new, r_new, True, True, True, True)
    if not np.array_equal(a, c): bad += 1
print(f"    {len(stems)} anh, {bad} dau vao v0 khac nhau")
sys.exit(0 if bad == 0 else 1)
PY
say "  cong 2/2: v0 trung khit giua cac thu muc moi"
python - <<'PY' || exit 1
import numpy as np, os, glob, sys
dirs = [d for d in ["features_augfix_gi", "features_augfix_geo",
                    "features_augfix_int"] if os.path.isdir(d)]
base = dirs[0]
stems = sorted(os.path.basename(f)[:-7] for f in glob.glob(base + "/*_v0.npy"))
bad = 0
for d in dirs[1:]:
    for st in stems:
        q = f"{d}/{st}_v0.npy"
        if not os.path.exists(q): continue
        if not np.array_equal(np.load(f"{base}/{st}_v0.npy"), np.load(q)): bad += 1
print(f"    doi chung {len(dirs)} thu muc x {len(stems)} anh, {bad} khac nhau")
sys.exit(0 if bad == 0 else 1)
PY
say "  v0 dung bang cau hinh da cong bo (o muc DAU VAO, doc lap may)"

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
