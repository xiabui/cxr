"""bsldm_jsrt_qc.py -- cham BS-LDM tren JSRT bang dung thuoc do cua gen_bs_full.py (chi chat luong anh).
Khong doc nhan not, khong doc ket qua phat hien. So voi kenh U-Net chua thay anh (images_bs_full_hold)."""
import os, sys, yaml, cv2, torch, numpy as np
sys.path.insert(0, '.'); sys.path.append(os.path.expanduser('~/ext/bsldm_tools'))
from bsldm import BSLDM
from src.bone_suppression import _match_pairs
from src.preprocess import read_jsrt_img, maybe_invert
import src.preprocess as P
cfg = yaml.safe_load(open('configs/jsrt_10fold.yaml')); d = cfg['data']; pp = cfg['preprocess']; proc = d['processed_dir']
idir = os.path.join(d['root'], d['images_dir']); rawf = {os.path.splitext(f)[0].lower(): f for f in os.listdir(idir)}
rd = lambda p: cv2.imread(p, cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255
prep = lambda x: cv2.resize(P.apply_clahe(x, pp['clahe_clip'], pp['clahe_grid']), (512, 512))
hp = lambda x: x - cv2.GaussianBlur(x, (0, 0), 25)
yy, xx = np.mgrid[:512, :512]; roi = (yy > 60) & (yy < 440) & (xx > 50) & (xx < 462)
q = np.linspace(0, 1, 513); ramp = np.arange(513) * 1e-7
ref = np.mean([np.quantile(rd(os.path.expanduser(f'~/ext/bsldm_tools/ex/cxr{i}.png'))[::2, ::2], q) for i in range(3)], 0) + ramp
m = BSLDM(); R, show = {}, []
pairs = _match_pairs('data/bone_shadow/JSRT/JSRT', 'data/bone_shadow/BSE_JSRT/BSE_JSRT')[::12]
for k, (pa, pb) in enumerate(pairs):
    st = os.path.splitext(os.path.basename(pa))[0]
    raw = maybe_invert(read_jsrt_img(os.path.join(idir, rawf[st.lower()]))).astype(np.float32); inv = 1 - raw   # phoi toi, xuong trang
    o = rd(os.path.join(proc, 'images', st + '.png')); t = hp(prep(rd(pb)) - prep(rd(pa)))[roi]
    a = np.quantile(inv[::4, ::4], q) + ramp; sm = np.interp(cv2.resize(inv, (1024, 1024), interpolation=cv2.INTER_AREA), a, ref).astype(np.float32)
    x = torch.tensor(sm)[None, None]; outs = [m(x, 20, s)[0, 0].numpy() for s in range(4)]
    with torch.no_grad(): rec = (m.vq.decode(m.vq.encode(x.cuda() * 2 - 1)) * .5 + .5).clamp(0, 1).cpu().numpy()[0, 0]
    back = lambda v: np.interp(v, ref, a)
    def chan(out, base):
        dl = (back(out) - back(base)).astype(np.float32)
        return prep(np.clip(1 - (inv + cv2.resize(dl, inv.shape[::-1])), 0, 1).astype(np.float32))
    av = np.mean(outs, 0)
    C = {'LDM 1 lan, tru anh vao': chan(outs[0], sm), 'LDM 1 lan, tru anh tai tao': chan(outs[0], rec),
         'LDM TB 4 lan, tru anh tai tao': chan(av, rec),
         'U-Net chua thay anh (moc)': rd(os.path.join(proc, 'images_bs_full_hold', st + '.png')),
         'U-Net day du': rd(os.path.join(proc, 'images_bs_full', st + '.png'))}
    for n, v in C.items():
        z = hp(v - o)[roi]; R.setdefault(n, []).append([(z*t).sum()/(t*t).sum(), np.corrcoef(z, t)[0, 1], np.sqrt(np.mean((z-t)**2)/np.mean(t**2))])
    if k in (1, 7, 13): show.append(np.hstack([o] + [C[n] for n in list(C)[1:4]] + [prep(rd(pb))]))
    print(k, st, flush=True)
print('he so (1=du) | tuong quan | sai so tuong doi (1 = khong khu gi)   n =', len(pairs))
for n, v in R.items(): v = np.array(v); print(f'{n:32s}', v.mean(0).round(3), 'p10 he so', np.percentile(v[:, 0], 10).round(3))
cv2.imwrite('bsldm_qc.jpg', (cv2.resize(np.vstack(show), None, fx=.6, fy=.6) * 255).astype(np.uint8)); print('XONG')
