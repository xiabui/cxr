#!/usr/bin/env python3
"""Label-consistency probe for precomputed augmented feature caches (Table 13).

A detection head trained on the UNTRANSFORMED variant only is applied to every
stored variant of each positive image. For a correctly paired cache its peak
should land on the coordinate the cache records for that variant.

Two modes:
  extract   reads a feature cache and writes one JSON of peaks and recorded
            coordinates per image and variant (needs the cache, torch, the head)
  report    recomputes every figure in the table from that JSON alone
            (standard library + numpy; no cache, no GPU)

    python label_probe.py extract --cache features_aug --head checkpoints/raddino_head.pt
    python label_probe.py report runs/label_probe_features_aug.json
"""
import argparse
import json
import os

TOL = 21.4      # px at 512 x 512, i.e. the 15 mm matching radius
SIZE = 512.0


def extract(cache, head_path, out):
    import numpy as np
    import torch
    from raddino_train3 import HeatmapHead

    ck = torch.load(head_path, map_location="cpu")
    head = HeatmapHead(ck["in_ch"], ck["out_size"])
    head.load_state_dict(ck["state"])
    head.eval()
    os_ = ck["out_size"]
    coords = json.load(open(os.path.join(cache, "coords.json")))["coords"]
    stems = [s for s in sorted({k.rsplit("_v", 1)[0] for k in coords})
             if coords.get(s + "_v0")]
    rows = []
    with torch.no_grad():
        for s in stems:
            row = {"image": s, "variants": []}
            for v in range(8):
                c = coords.get(f"{s}_v{v}")
                p = os.path.join(cache, f"{s}_v{v}.npy")
                if not c or not os.path.exists(p):
                    continue
                hm = head(torch.from_numpy(np.load(p).astype(np.float32))[None])[0, 0].numpy()
                iy, ix = np.unravel_index(np.argmax(hm), hm.shape)
                row["variants"].append({
                    "v": v,
                    "peak": [round(float((ix + .5) * SIZE / os_), 3),
                             round(float((iy + .5) * SIZE / os_), 3)],
                    "label": [round(float(c[0]["x"]), 3), round(float(c[0]["y"]), 3)]})
            rows.append(row)
    json.dump({"cache": cache, "tolerance_px": TOL, "images": rows}, open(out, "w"))
    print("wrote", out)


def report(path):
    import numpy as np
    d = json.load(open(path))
    tol = d["tolerance_px"]

    def hit(p, c):
        return np.hypot(p[0] - c[0], p[1] - c[1]) <= tol

    im = [{x["v"]: x for x in r["variants"]} for r in d["images"]]
    v0 = [hit(r[0]["peak"], r[0]["label"]) for r in im]
    per = [[hit(r[v]["peak"], r[v]["label"]) for v in r if v] for r in im]
    chance = [hit(r[v]["peak"], r[0]["label"]) for r in im for v in r if v]
    disp = [np.hypot(r[v]["label"][0] - r[0]["label"][0],
                     r[v]["label"][1] - r[0]["label"][1]) for r in im for v in r if v]
    print(f"== {d['cache']}  ({len(im)} positive images)")
    print(f"   untransformed variant     {100 * np.mean(v0):5.1f}%")
    print(f"   augmented variants 1-7    {100 * np.mean(np.concatenate(per)):5.1f}%")
    print(f"   chance (label from v0)    {100 * np.mean(chance):5.1f}%"
          f"   median displacement {np.median(disp):.1f} px")
    q = len(im) // 4
    for i in range(4):
        a, b = i * q, (i + 1) * q if i < 3 else len(im)
        print(f"   images {a + 1:3d}-{b:3d}            {100 * np.mean(np.concatenate(per[a:b])):5.1f}%")
    h = np.bincount([sum(x) for x in per if len(x) == 7], minlength=8)
    print("   images by hits out of 7   " + "  ".join(f"{k}:{n}" for k, n in enumerate(h)))
    M = np.array([[np.mean([hit(r[j]["peak"], r[k]["label"]) for r in im if j in r and k in r])
                   for k in range(1, 8)] for j in range(1, 8)]) * 100
    off = M[~np.eye(7, dtype=bool)]
    print(f"   index cross-check         diagonal {M.diagonal().min():.0f}-{M.diagonal().max():.0f}%,"
          f" off-diagonal {off.min():.0f}-{off.max():.0f}%")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    e = sub.add_parser("extract")
    e.add_argument("--cache", required=True)
    e.add_argument("--head", default="checkpoints/raddino_head.pt")
    e.add_argument("--out")
    r = sub.add_parser("report")
    r.add_argument("json", nargs="+")
    a = ap.parse_args()
    if a.mode == "extract":
        name = os.path.basename(a.cache.rstrip("/"))
        extract(a.cache, a.head, a.out or f"runs/label_probe_{name}.json")
    else:
        for p in a.json:
            report(p)
