#!/usr/bin/env python3
"""Noi co --dump-geom vao argparse cua raddino_train2.py."""
import io, sys

A_OLD = ('    ap.add_argument("--tag", default=None)\n'
         '    a = ap.parse_args()\n'
         '    main(a.config, a.epochs, a.lr, a.seed, a.tag)')
A_NEW = ('    ap.add_argument("--tag", default=None)\n'
         '    ap.add_argument("--dump-geom", action="store_true",\n'
         '                    help="luu toa do dinh + hinh hoc not")\n'
         '    a = ap.parse_args()\n'
         '    DUMP_GEOM = a.dump_geom\n'
         '    main(a.config, a.epochs, a.lr, a.seed, a.tag)')

D_OLD = ('               "fp_rates": list(fp_rates), "n_images": n, "n_nodules": tot,\n'
         '               "images": all_recs}, open(f"runs/scores_{tg}.json", "w"))')
D_NEW = ('               "fp_rates": list(fp_rates), "n_images": n, "n_nodules": tot,\n'
         '               "geom": bool(DUMP_GEOM),\n'
         '               "hit_radius_mm": float(cfg["eval"]["hit_radius_mm"]),\n'
         '               "images": all_recs}, open(f"runs/scores_{tg}.json", "w"))')

p = "raddino_train2.py"
s = io.open(p, encoding="utf-8").read()
if "a.dump_geom" in s:
    print("  BO QUA: --dump-geom da co trong train2")
    sys.exit(0)
ok = True
for i, (o, nw) in enumerate([(A_OLD, A_NEW), (D_OLD, D_NEW)], 1):
    c = s.count(o)
    if c != 1:
        print("  HONG: moc %d xuat hien %d lan" % (i, c)); ok = False; break
    s = s.replace(o, nw)
if ok:
    io.open(p, "w", encoding="utf-8").write(s)
    print("  DAT: raddino_train2.py co --dump-geom")
sys.exit(0 if ok else 1)
