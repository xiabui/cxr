#!/usr/bin/env python3
"""Them bai dump hinh hoc (toa do dinh + toa do/duong kinh not) vao hai script
train, de quet dung sai hit co the lam lai TOAN BO tren CPU ve sau.

Nguyen tac: mac dinh TAT (--dump-geom), moi truong truoc do giu nguyen byte,
nen scores_*.json cu van doc duoc boi bootstrap_ci.py khong doi gi.
"""
import io, sys

NTOP = 64   # giu 64 dinh manh nhat moi anh: tai 4 FP/anh nguong nam o ~4 dinh,
            # nen 64 la du xa, con toan bo duong FROC van dung lai duoc.

# ---------------------------------------------------------------- train3
T3_OLD = '''            recs.append({
                "image": s,
                "nodules": [{"score": float(best[gi]), "subtlety": int(gt[gi][2])}
                            for gi in range(len(gt))],
                "fps": [float(v) for v in fps_img],
            })
'''
T3_NEW = '''            rec = {
                "image": s,
                "nodules": [{"score": float(best[gi]), "subtlety": int(gt[gi][2])}
                            for gi in range(len(gt))],
                "fps": [float(v) for v in fps_img],
            }
            if a.dump_geom:
                # Hinh hoc tho, chua khop: cho phep khop lai o BAT KY dung sai
                # nao ve sau ma khong phai huan luyen lai. Toa do o luoi ban do
                # nhiet; nhan voi stride roi voi mm_per_px thi ra mm.
                rec["peaks"] = [[float(px), float(py), float(sc)]
                                for px, py, sc in peaks[:%(NTOP)d]]
                rec["gt"] = [{"x": float(nd["x"]) / stride,
                              "y": float(nd["y"]) / stride,
                              "subtlety": int(nd["subtlety"]),
                              "diameter_mm": float(nd.get("diameter_mm",
                                                          float("nan")))}
                             for nd in coords[key]]
            recs.append(rec)
''' % {"NTOP": NTOP}

T3_DUMP_OLD = '''    json.dump({"tag": tag, "backbone": "rad-dino-frozen+aug+bs",
               "protocol": proto, "seed": seed, "variants": K,
               "config": os.path.basename(a.config),
               "fp_rates": list(rates), "n_images": n, "n_nodules": tot,
               "images": all_recs},
              open(sc_p, "w"))
'''
T3_DUMP_NEW = '''    json.dump({"tag": tag, "backbone": "rad-dino-frozen+aug+bs",
               "protocol": proto, "seed": seed, "variants": K,
               "config": os.path.basename(a.config),
               "fp_rates": list(rates), "n_images": n, "n_nodules": tot,
               "geom": bool(a.dump_geom), "stride": stride,
               "mm_per_px": float(mm_per_px),
               "hit_radius_mm": float(e["hit_radius_mm"]),
               "images": all_recs},
              open(sc_p, "w"))
'''

T3_ARG_OLD = '''    ap.add_argument("--max-variants", type=int, default=99)
'''
T3_ARG_NEW = '''    ap.add_argument("--max-variants", type=int, default=99)
    ap.add_argument("--dump-geom", action="store_true",
                    help="luu toa do dinh + hinh hoc not, de quet dung sai")
'''

# ---------------------------------------------------------------- train2
T2_OLD = '''        recs.append({
            "image": os.path.splitext(os.path.basename(str(meta["filename"])))[0],
            "nodules": [{"score": float(best[gi]), "subtlety": int(gt[gi][2])}
                        for gi in range(len(gt))],
            "fps": [float(v) for v in fps_img],
        })
'''
T2_NEW = '''        rec = {
            "image": os.path.splitext(os.path.basename(str(meta["filename"])))[0],
            "nodules": [{"score": float(best[gi]), "subtlety": int(gt[gi][2])}
                        for gi in range(len(gt))],
            "fps": [float(v) for v in fps_img],
        }
        if DUMP_GEOM:
            # Xem ghi chu o raddino_train3.py. mm_per_px o day la THEO TUNG ANH
            # (meta), khac train3 dung mot gia tri chung; luu dung gia tri da dung.
            rec["peaks"] = [[float(px), float(py), float(sc)]
                            for px, py, sc in peaks[:%(NTOP)d]]
            rec["gt"] = [{"x": float(nd["x"]) / stride,
                          "y": float(nd["y"]) / stride,
                          "subtlety": int(nd["subtlety"]),
                          "diameter_mm": float(nd.get("diameter_mm",
                                                      float("nan")))}
                         for nd in nods]
            rec["stride"] = int(stride)
            rec["mm_per_px"] = float(mm)
        recs.append(rec)
''' % {"NTOP": NTOP}


def patch(path, pairs, need_flag=None):
    s = io.open(path, encoding="utf-8").read()
    for i, (o, nw) in enumerate(pairs, 1):
        c = s.count(o)
        if c != 1:
            print("  HONG: moc %d xuat hien %d lan trong %s" % (i, c, path))
            return False
        s = s.replace(o, nw)
    io.open(path, "w", encoding="utf-8").write(s)
    print("  DAT: %s, %d moc" % (path, len(pairs)))
    return True


ok = True
ok &= patch("raddino_train3.py",
            [(T3_OLD, T3_NEW), (T3_DUMP_OLD, T3_DUMP_NEW), (T3_ARG_OLD, T3_ARG_NEW)])

# train2: bien toan cuc DUMP_GEOM + co argparse rieng
s2 = io.open("raddino_train2.py", encoding="utf-8").read()
if "DUMP_GEOM" in s2:
    print("  BO QUA: raddino_train2.py da va")
else:
    if s2.count(T2_OLD) != 1:
        print("  HONG: moc recs.append trong train2 khong duy nhat")
        ok = False
    else:
        s2 = s2.replace(T2_OLD, T2_NEW)
        # chen bien toan cuc ngay sau FEAT_DIR
        anchor = 'FEAT_DIR = "features_raddino"\n'
        assert s2.count(anchor) == 1, "khong tim thay FEAT_DIR trong train2"
        s2 = s2.replace(anchor, anchor + 'DUMP_GEOM = False   # bat boi --dump-geom\n')
        io.open("raddino_train2.py", "w", encoding="utf-8").write(s2)
        print("  DAT: raddino_train2.py, 2 moc")
print("KET QUA:", "OK" if ok else "CO MOC HONG")
sys.exit(0 if ok else 1)
