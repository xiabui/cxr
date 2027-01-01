"""diag_step1.py -- du lieu cho Buoc 1 cua docs/protocol_diagnostic.md.

  --stage channel : images_bs_ref, kenh b* lay tu BSE-JSRT, cung duong ong voi gen_bs_full.py
                    (chi thay dau ra U-Net bang anh BSE). Anh khong co cap: b* = anh goc. CPU.
  --stage features: features_o1 [g,b*,g]; features_o2 [b*,b*,b*]; features_o3 = noi F(g), F(b*);
                    features_o3c = noi F(g), F(g). F(g) lay nguyen tu features_plain_v0. GPU.
"""
import os, sys, json, argparse, cv2, yaml, numpy as np
sys.path.insert(0, '.')
ap = argparse.ArgumentParser(); ap.add_argument('--stage', required=True, choices=['channel', 'features']); A = ap.parse_args()
cfg = yaml.safe_load(open('configs/jsrt_10fold.yaml')); d = cfg['data']; pp = cfg['preprocess']; proc = d['processed_dir']
REF = os.path.join(proc, 'images_bs_ref'); stems = sorted(os.path.splitext(f)[0] for f in os.listdir(os.path.join(proc, 'images')) if f.endswith('.png'))
assert len(stems) == 247
rd = lambda p: cv2.imread(p, cv2.IMREAD_GRAYSCALE)

if A.stage == 'channel':
    from src.bone_suppression import _match_pairs
    from src.preprocess import read_jsrt_img, maybe_invert
    import src.preprocess as P
    os.makedirs(REF, exist_ok=True); idir = os.path.join(d['root'], d['images_dir'])
    rawf = {os.path.splitext(f)[0].lower(): f for f in os.listdir(idir)}
    pm = {os.path.splitext(os.path.basename(a))[0].lower(): (a, b) for a, b in _match_pairs('data/bone_shadow/JSRT/JSRT', 'data/bone_shadow/BSE_JSRT/BSE_JSRT')}
    fl = lambda p: rd(p).astype(np.float32) / 255; r5 = lambda x: cv2.resize(x, (512, 512))
    prep = lambda x: cv2.resize(P.apply_clahe(x, pp['clahe_clip'], pp['clahe_grid']), (512, 512))
    hp = lambda x: x - cv2.GaussianBlur(x, (0, 0), 25); yy, xx = np.mgrid[:512, :512]; roi = (yy > 60) & (yy < 440) & (xx > 50) & (xx < 462)
    q = np.linspace(0, 1, 513); ramp = np.arange(513) * 1e-7; M = []; non = []
    for st in stems:
        o = rd(os.path.join(proc, 'images', st + '.png')); out = os.path.join(REF, st + '.png')
        if st.lower() not in pm: cv2.imwrite(out, o); non.append(st); continue
        raw = maybe_invert(read_jsrt_img(os.path.join(idir, rawf[st.lower()]))).astype(np.float32); s, t = map(fl, pm[st.lower()])
        assert np.abs(prep(raw) - o / 255.).mean() < .01, st
        a = np.quantile(raw[::4, ::4], q) + ramp; r = np.quantile(s[::4, ::4], q) + ramp
        dl = (np.interp(r5(t), r, a) - np.interp(r5(s), r, a)).astype(np.float32)
        x = prep(np.clip(raw + cv2.resize(dl, raw.shape[::-1]), 0, 1).astype(np.float32)); cv2.imwrite(out, (x * 255).astype(np.uint8))
        z = hp(x - o / 255.)[roi]; u = hp(prep(t) - prep(s))[roi]; M.append([(z*u).sum()/(u*u).sum(), np.corrcoef(z, u)[0, 1]])
    M = np.array(M); json.dump({'no_pair': non}, open('runs/diag_step1_nopair.json', 'w'))
    print('kenh', len(os.listdir(REF)), 'khong cap', non, 'he so/tuong quan', M.mean(0).round(3), 'p10', np.percentile(M, 10, 0).round(3)); print('XONG'); sys.exit()

import raddino_extract2 as X
net, pr = X.load_model('cuda'); J = json.load(open('features_plain_v0/coords.json')); assert J['variants'] == 1
D = {k: f'features_{k}' for k in ('o1', 'o2', 'o3', 'o3c')}
for p in D.values(): assert not os.path.exists(p), p + ' da co'; os.makedirs(p)
enc = lambda c: X.encode_rgb(net, pr, np.stack(c, -1), 'cuda').astype(np.float16); chk = []
for i, st in enumerate(stems):
    g, b = rd(os.path.join(proc, 'images', st + '.png')), rd(os.path.join(REF, st + '.png')); Fg = np.load(f'features_plain_v0/{st}_v0.npy')
    if i % 50 == 0: chk.append(float(np.abs(enc([g, g, g]).astype(np.float32) - Fg).max()))
    Fb = enc([b, b, b]); S = {'o1': enc([g, b, g]), 'o2': Fb, 'o3': np.concatenate([Fg, Fb]), 'o3c': np.concatenate([Fg, Fg])}
    for k, v in S.items(): assert np.isfinite(v).all(); np.save(f'{D[k]}/{st}_v0.npy', v)
for p in D.values(): json.dump(J, open(p + '/coords.json', 'w'))
print('F(g) tinh lai lech toi da', chk); print({k: (len(os.listdir(p)), np.load(f'{p}/{stems[0]}_v0.npy').shape) for k, p in D.items()}); print('XONG')
