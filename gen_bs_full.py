"""gen_bs_full.py -- kenh khu xuong DAY DU cho JSRT (docs/protocol_full_suppression.md).

Khac src/gen_bs_channel.py o ba diem: U-Net nhan anh CHUA CLAHE, da dua ve thang do sang ma no duoc
huan luyen (mot duong cong phan vi chung, trung binh tren 241 anh goc cua bo cap); dau ra dung 100%;
khong dung mat na phoi. CLAHE duoc ap SAU khi khu xuong, cung tham so voi anh goc.
Khong doc nhan not o bat ky buoc nao.
"""
import os, sys, glob, yaml, cv2, torch, numpy as np
sys.path.insert(0, '.')
from src.bone_suppression import load_bs_model, suppress_image, _match_pairs
from src.preprocess import process_one, read_jsrt_img, maybe_invert
import src.preprocess as P
cfg = yaml.safe_load(open('configs/jsrt_10fold.yaml')); d = cfg['data']; pp = cfg['preprocess']; proc = d['processed_dir']
HELD = '--heldout' in sys.argv   # moi anh dung U-Net CHUA huan luyen tren no
OUT = os.path.join(proc, 'images_bs_full_hold' if HELD else 'images_bs_full'); os.makedirs(OUT, exist_ok=True)
idir = os.path.join(d['root'], d['images_dir']); dev = 'cuda'
net, size = load_bs_model('checkpoints/bone_suppression_unet.pt', dev)
if HELD:
    import json
    inA = set(json.load(open('runs/unet_halves.json'))['A']); nA, nB = (load_bs_model('checkpoints/leakage/unet_half_%s.pt' % h, dev)[0] for h in 'AB')
pairs = _match_pairs('data/bone_shadow/JSRT/JSRT', 'data/bone_shadow/BSE_JSRT/BSE_JSRT'); assert len(pairs) == 241
rd = lambda p: cv2.imread(p, cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255
q = np.linspace(0, 1, 513); ramp = np.arange(513) * 1e-7
ref = np.mean([np.quantile(rd(a)[::4, ::4], q) for a, _ in pairs], 0) + ramp
prep = lambda x: cv2.resize(P.apply_clahe(x, pp['clahe_clip'], pp['clahe_grid']), (512, 512))
hp = lambda x: x - cv2.GaussianBlur(x, (0, 0), 25)
yy, xx = np.mgrid[:512, :512]; roi = (yy > 60) & (yy < 440) & (xx > 50) & (xx < 462)
pm = {os.path.splitext(os.path.basename(a))[0].lower(): (a, b) for a, b in pairs}; M = []; n = 0
for f in sorted(os.listdir(idir)):
    if not f.lower().endswith(('.img', '.png', '.jpg', '.jpeg')): continue
    st = os.path.splitext(f)[0]; raw = maybe_invert(read_jsrt_img(os.path.join(idir, f))).astype(np.float32)
    o = rd(os.path.join(proc, 'images', st + '.png')); assert raw.shape[0] == raw.shape[1] and np.abs(prep(raw) - o).mean() < .01, st
    if HELD: net = nB if st.lower() in inA else nA
    a = np.quantile(raw[::4, ::4], q) + ramp
    sm = np.interp(cv2.resize(raw, (size, size)), a, ref).astype(np.float32)
    delta = np.interp(np.clip(suppress_image(net, sm, dev, size), 0, 1), ref, a) - np.interp(sm, ref, a)
    x = prep(np.clip(raw + cv2.resize(delta.astype(np.float32), raw.shape[::-1]), 0, 1).astype(np.float32))
    cv2.imwrite(os.path.join(OUT, st + '.png'), (x * 255).astype(np.uint8)); n += 1
    if st.lower() in pm and n % 2 == 0:
        s, t = map(rd, pm[st.lower()]); t = hp(prep(t) - prep(s))[roi]; r = []
        for y in (x, rd(os.path.join(proc, 'images_bs_chuathay' if HELD else 'images_bs', st + '.png'))):
            z = hp(y - o)[roi]; r += [(z*t).sum()/(t*t).sum(), np.corrcoef(z, t)[0, 1]]
        M.append(r)
M = np.array(M); print('anh', n, 'cap do', len(M)); print('he so, tuong quan | moi', M[:, :2].mean(0).round(3), 'cu', M[:, 2:].mean(0).round(3)); print('p10 moi', np.percentile(M[:, :2], 10, 0).round(3))
