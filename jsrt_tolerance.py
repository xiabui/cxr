#!/usr/bin/env python3
"""jsrt_tolerance.py — khop lai phat hien JSRT o mot DUNG SAI KHAC, tren CPU.

Tra loi muc 9 cua Reviewer #3: ban kinh 15 mm co dai, va vi not kho thay thi
nho hon, mot ban kinh co dinh rong co the lam phong do nhay cua chinh nhom kho
— dung chieu lam PHANG gradient phan tang ma bai bao cao.

Script nay KHONG tinh lai thong ke. No chi doc hinh hoc tho (toa do dinh + toa
do/duong kinh not) do --dump-geom luu, khop lai o dung sai moi, roi ghi ra MOT
FILE SCORE CHUAN y het dinh dang cu. Moi khoang tin cay sau do van do
bootstrap_ci.py / seed_pooled_ci.py tinh — tuc dung ba quy tac cu (lay mau theo
ANH, tinh lai nguong trong tung lan, bat cap cung chi so anh) ma khong phai
cai dat lai cong thuc nguong lan thu hai.

Quy tac khop PHAI y het ma danh gia goc (raddino_train2/3.py):
  - duyet cac dinh; voi moi dinh, chon not GAN NHAT trong so cac not ma dinh
    nam trong dung sai cua no;
  - not lay DIEM CAO NHAT trong cac dinh khop vao no (khong doc quyen: nhieu
    dinh co the khop cung mot not);
  - dinh khong khop not nao la duong tinh gia.
Voi dung sai theo tung not, "gan nhat trong so cac not chua dinh" la cach tong
quat hoa truc tiep cua quy tac tren.

Dung sai:
  fixed:MM      — MM mm cho moi not (fixed:15 la tieu chi cua bai)
  radius+MM     — duong_kinh/2 + MM mm, tuc theo kich thuoc tung not
"""
import argparse, json, math, os, sys


def parse_rule(s):
    if s.startswith("fixed:"):
        mm = float(s.split(":", 1)[1])
        return ("fixed", mm, lambda nd: mm)
    if s.startswith("radius+"):
        m = float(s.split("+", 1)[1])
        def f(nd):
            d = nd.get("diameter_mm")
            if d is None or not math.isfinite(d):
                return float("nan")
            return d / 2.0 + m
        return ("radius", m, f)
    raise SystemExit("Quy tac khong hieu: %s (can fixed:MM hoac radius+MM)" % s)


def rematch(d, tol_of):
    """Tra ve (images_moi, so_not_thieu_duong_kinh, tong_so_not)."""
    stride_top = d.get("stride")
    mm_top = d.get("mm_per_px")
    out, n_bad, n_nod = [], 0, 0
    for r in d["images"]:
        if "peaks" not in r or "gt" not in r:
            raise SystemExit("File thieu hinh hoc: chay lai voi --dump-geom")
        stride = r.get("stride", stride_top)
        mm = r.get("mm_per_px", mm_top)
        if stride is None or mm is None:
            raise SystemExit("Thieu stride/mm_per_px trong %s" % r["image"])
        gt = r["gt"]
        n_nod += len(gt)
        tol = []
        for nd in gt:
            t = tol_of(nd)
            if not math.isfinite(t):
                n_bad += 1
                t = -1.0          # not thieu duong kinh: khong the trung
            tol.append(t)
        best = [0.0] * len(gt)
        fps = []
        for px, py, sc in r["peaks"]:
            hi, hd = -1, None
            for gi, nd in enumerate(gt):
                dmm = math.hypot(px - nd["x"], py - nd["y"]) * stride * mm
                if dmm <= tol[gi] and (hd is None or dmm < hd):
                    hi, hd = gi, dmm
            if hi >= 0:
                if sc > best[hi]:
                    best[hi] = sc
            else:
                fps.append(sc)
        out.append({
            "image": r["image"],
            "nodules": [{"score": float(best[gi]),
                         "subtlety": int(gt[gi]["subtlety"])}
                        for gi in range(len(gt))],
            "fps": [float(v) for v in fps],
        })
    return out, n_bad, n_nod


def compare_to_original(new_imgs, d):
    """Cong chan TUONG DUONG MA: khop lai o dung sai goc phai cho ra dung
    nhung CHI SO ma lan chay da ghi trong chinh file nay.

    So o cap CHI SO, khong so do dai danh sach: file luu MOI dinh khong khop
    lam duong tinh gia (gan 29.000 moi lan chay) con day chi giu 64 dinh manh
    nhat moi anh, nen so FP tat nhien khac. Thu quan trong la nguong theo muc
    FP va do nhay suy ra tu no; neu ca sau nguong trung khit thi phan bi cat
    nam duoi moi nguong va khong anh huong gi.
    """
    import numpy as np
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from bootstrap_ci import evaluate, thresholds

    def pack(imgs):
        return [(np.array([x["score"] for x in r["nodules"]], float),
                 np.array([x.get("subtlety", 0) or 0 for x in r["nodules"]],
                          np.int64),
                 np.array(r["fps"], float)) for r in imgs]

    rates = d.get("fp_rates", [0.125, 0.25, 0.5, 1.0, 2.0, 4.0])
    subs = sorted({x.get("subtlety", 0) for r in d["images"]
                   for x in r["nodules"]} - {0})
    idx = list(range(len(d["images"])))
    po, pm = pack(d["images"]), pack(new_imgs)
    o, m = evaluate(po, idx, rates, subs), evaluate(pm, idx, rates, subs)
    fo = np.concatenate([x[2] for x in po]) if po else np.zeros(0)
    fm = np.concatenate([x[2] for x in pm]) if pm else np.zeros(0)
    to, tm = thresholds(fo, len(idx), rates), thresholds(fm, len(idx), rates)
    dthr = max(abs(to[r] - tm[r]) for r in rates)
    worst, nbad = 0.0, 0
    for k in o:
        a, b = o[k], m[k]
        if a == a and b == b:
            if abs(a - b) > worst:
                worst = abs(a - b)
            if abs(a - b) > 1e-9:
                nbad += 1
    return worst, nbad, dthr, o["cpm"], m["cpm"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("infile")
    ap.add_argument("--rule", required=True,
                    help="fixed:MM hoac radius+MM")
    ap.add_argument("--out", default=None)
    ap.add_argument("--check-reproduces", action="store_true",
                    help="doi chieu voi phan da khop san trong chinh file (chi"
                         " co nghia khi --rule trung tieu chi goc)")
    a = ap.parse_args()

    d = json.load(open(a.infile))
    kind, param, tol_of = parse_rule(a.rule)
    imgs, n_bad, n_nod = rematch(d, tol_of)

    if a.check_reproduces:
        r = compare_to_original(imgs, d)
        if r is None:
            print("  HONG: thu tu anh khong khop"); sys.exit(1)
        worst, nbad, dthr, cpo, cpm = r
        ok = worst < 1e-9 and nbad == 0 and dthr < 1e-12
        print("  tuong duong ma: CPM file=%.6f khop lai=%.6f | lech nguong toi"
              " da %.3g | lech chi so toi da %.3g (%d chi so) -> %s"
              % (cpo, cpm, dthr, worst, nbad, "DAT" if ok else "LECH"))
        if not ok:
            print("  (neu lech: tang NTOP trong ban va cua hai script train)")
            sys.exit(1)

    o = dict(d)
    o.pop("packed", None)
    o["images"] = imgs
    o["tolerance_rule"] = a.rule
    o["tolerance_kind"] = kind
    o["tolerance_param_mm"] = param
    o["n_nodules_missing_diameter"] = n_bad
    o["source_file"] = os.path.basename(a.infile)
    for k in ("peaks", "gt"):
        o.pop(k, None)
    out = a.out or a.infile.replace(".json", "_%s.json" % a.rule.replace(":", "").replace("+", "p"))
    json.dump(o, open(out, "w"))
    tot = sum(len(i["nodules"]) for i in imgs)
    hit = sum(1 for i in imgs for nd in i["nodules"] if nd["score"] > 0)
    nfp = sum(len(i["fps"]) for i in imgs)
    print("  %-14s -> %s | %d not, %d co dinh trong dung sai (%.1f%%), %d FP%s"
          % (a.rule, os.path.basename(out), tot, hit, 100.0 * hit / max(tot, 1),
             nfp, "" if n_bad == 0 else ", %d not thieu duong kinh" % n_bad))


if __name__ == "__main__":
    main()
