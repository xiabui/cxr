import sys
p = "raddino_export_head.py"
s = open(p, encoding="utf8").read()
n = 0
def rep(old, new, lab):
    global s, n
    if s.count(old) != 1:
        print("!! [%s] tim thay %d" % (lab, s.count(old))); sys.exit(1)
    s = s.replace(old, new); n += 1; print("ok  " + lab)

rep('FEAT_DIR = "features_aug"',
    'FEAT_DIR = "features_aug"   # mac dinh; ghi de bang --feat-dir', "hang so")
rep('    meta = json.load(open(os.path.join(FEAT_DIR, "coords.json")))',
    '    FEAT = a.feat_dir or FEAT_DIR\n'
    '    meta = json.load(open(os.path.join(FEAT, "coords.json")))', "meta")
s = s.replace('FEAT_DIR, f"{s}_v0.npy"', 'FEAT, f"{s}_v0.npy"')
s = s.replace('FEAT_DIR, f"{stems[0]}_v0.npy"', 'FEAT, f"{stems[0]}_v0.npy"')
s = s.replace('os.path.join(FEAT_DIR, k + ".npy")', 'os.path.join(FEAT, k + ".npy")')
rep('    out = "checkpoints/raddino_head.pt"',
    '    out = a.out or "checkpoints/raddino_head.pt"', "out")
rep('    p.add_argument("--lr", type=float, default=1e-3)',
    '    p.add_argument("--lr", type=float, default=1e-3)\n'
    '    p.add_argument("--feat-dir", default=None,\n'
    '                   help="thu muc dac trung; mac dinh features_aug")\n'
    '    p.add_argument("--out", default=None,\n'
    '                   help="duong dan checkpoint head")', "args")
open(p, "w", encoding="utf8").write(s)
print("%d thay the" % n)
