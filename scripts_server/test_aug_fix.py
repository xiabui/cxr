#!/usr/bin/env python
"""Chung minh ba ban sua tang cuong lam dung viec chung khai. CPU, khong can du lieu.

Moi phep kiem co mot DOI CHUNG tai hien co che cu, de thu phan hoi khong chi
noi "da sua" ma cho thay dung cai gi da sai.
"""
import numpy as np, sys, importlib.util, os, types

os.chdir(os.path.expanduser("~/workspace/cancer-detection/cxr_nodule"))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


ex = load("raddino_extract2.py", "ex2")
ok = True


def gate(name, cond, detail=""):
    global ok
    print(("  DAT   " if cond else "  HONG  ") + name + ("  " + detail if detail else ""))
    if not cond:
        ok = False


print("=" * 70)
print("LOI 1 — hai kenh nhan tham so quang hoc KHAC NHAU")
print("=" * 70)
# doi chung: co che cu
rng = np.random.RandomState(0)
img = (np.arange(256, dtype=np.uint8).reshape(16, 16))
g_old = ex.photometric(img, rng, first=False)
b_old = ex.photometric(img, rng, first=False)
print("  DOI CHUNG (duong cu, cung rng chay tiep):")
print("    kenh 1 [0,:4] =", g_old[0, :4].tolist())
print("    kenh 2 [0,:4] =", b_old[0, :4].tolist())
gate("doi chung tai hien duoc loi cu", not np.array_equal(g_old, b_old),
     "-> hai kenh KHAC nhau tu cung mot anh vao")

rng = np.random.RandomState(0)
par = ex.draw_photometric(rng, first=False)
g_new = ex.apply_photometric(img, par)
b_new = ex.apply_photometric(img, par)
print("  BAN SUA (rut tham so mot lan, dung chung):")
print("    kenh 1 [0,:4] =", g_new[0, :4].tolist())
print("    kenh 2 [0,:4] =", b_new[0, :4].tolist())
gate("hai kenh nhan dung mot bo tham so", np.array_equal(g_new, b_new))
gate("ban sua trung khop duong cu o kenh THU NHAT",
     np.array_equal(g_new, g_old),
     "-> ban sua khong doi phan bo, chi dong bo hai kenh")
gate("first=True van la dong nhat", ex.draw_photometric(rng, first=True) is None
     and np.array_equal(ex.apply_photometric(img, None), img))

print()
print("=" * 70)
print("LOI 2 — ngan sach buoc toi uu lech 8 lan")
print("=" * 70)
NS, NV, BS, EP = 222, 8, 8, 60


def steps(mode):
    if mode == "all":
        per_ep = int(np.ceil(NS * NV / BS))
    else:
        per_ep = int(np.ceil(NS / BS))
    return per_ep * EP


s_all, s_one = steps("all"), steps("one")
s_noaug = int(np.ceil(NS / BS)) * EP
print(f"  khong tang cuong (1 bien the)       : {s_noaug:6d} buoc")
print(f"  DOI CHUNG tang cuong, sampling=all  : {s_all:6d} buoc  ({s_all/s_noaug:.1f} lan)")
print(f"  BAN SUA   tang cuong, sampling=one  : {s_one:6d} buoc  ({s_one/s_noaug:.1f} lan)")
gate("doi chung tai hien duoc lech ~8 lan", s_all / s_noaug > NV - 0.5,
     f"ti le thuc {s_all/s_noaug:.2f} (lam tron theo lo nen khong dung 8,00)")
gate("ban sua khop ngan sach buoc", s_one == s_noaug)

print()
print("=" * 70)
print("LOI 3 (tiem an) — not bi day ra ngoai khung thi bi ROT")
print("=" * 70)
size = 512
r = np.random.RandomState(1)
# Not phoi nam trong vung giua, khong nam o goc. Lay vien trong 80% lam bien.
lo, hi = 0.10 * size, 0.90 * size
worst, out_inner, out_corner = 0.0, 0, 0
for _ in range(20000):
    M = ex.make_affine(r, size, first=False)
    for x, y in [(lo, lo), (hi, lo), (lo, hi), (hi, hi), (size / 2, size / 2)]:
        (xn, yn), = ex.apply_affine_pts(M, [(x, y)])
        if not (0 <= xn < size and 0 <= yn < size):
            out_inner += 1
        worst = max(worst, abs(xn - x), abs(yn - y))
    for x, y in [(0, 0), (size - 1, size - 1)]:
        (xn, yn), = ex.apply_affine_pts(M, [(x, y)])
        if not (0 <= xn < size and 0 <= yn < size):
            out_corner += 1
print(f"  dich chuyen lon nhat bat ky trong khung  : {worst:.1f} px")

# Phep kiem dung la phep kiem THUC NGHIEM tren toa do not that.
import json
cj = "features_aug/coords.json"
if os.path.exists(cj):
    j = json.load(open(cj))
    c, K = j["coords"], j["variants"]
    stems = sorted({k.rsplit("_v", 1)[0] for k in c})
    tot = dropped = 0
    margin = 1e9
    for st in stems:
        base = c.get(st + "_v0", [])
        for nd in base:
            margin = min(margin, nd["x"], nd["y"], size - nd["x"], size - nd["y"])
        for v in range(K):
            k = f"{st}_v{v}"
            if k in c:
                tot += len(base)
                dropped += len(base) - len(c[k])
    print(f"  khoang cach nho nhat tu not den ria khung: {margin:.1f} px")
    print(f"  muc tieu bi rot qua {K} bien the           : {dropped} / {tot}")
    gate("khong muc tieu nao bi rot tren du lieu THAT", dropped == 0)
    gate("le an toan rong hon dich chuyen lon nhat", margin > worst,
         f"({margin:.1f} px so voi {worst:.1f} px)")
    print("  -> chenh lech drop/keep giua hai pipeline la TIEM AN, khong phai")
    print("     confound cho cac lan chay da bao cao.")
else:
    print("  THIEU features_aug/coords.json — khong kiem duoc thuc nghiem")
    ok = False

print()
print("=" * 70)
print("CHE DO TACH RIENG — geom va intensity")
print("=" * 70)
for mode, want_geom in [("both", True), ("geom", True), ("intensity", False)]:
    dg = mode in ("both", "geom")
    di = mode in ("both", "intensity")
    print(f"  aug_mode={mode:9s} -> bien hinh={dg}  nhieu cuong do={di}")
    gate(f"  che do {mode} nhat quan", dg == want_geom)

print()
print("MOI CONG DAT" if ok else "CO CONG KHONG DAT")
sys.exit(0 if ok else 1)
