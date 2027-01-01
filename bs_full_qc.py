"""bs_full_qc.py -- chon cach sinh kenh khu xuong bang CHAT LUONG ANH, khong nhin ket qua phat hien.

Chuan so sanh: anh BSE-JSRT qua dung buoc CLAHE + resize cua anh goc.
Do tren 241 cap. In sai so va SSIM trong vung phoi (mat na rong, chung cho moi cach),
va ti le "khu duoc": he so hoi quy cua (ra - goc) theo (chuan - goc); 1 = khu du, 0 = khong khu.
"""
import os, sys, glob, json, yaml, cv2, torch, numpy as np
sys.path.insert(0, '.')
from src.bone_suppression import load_bs_model, suppress_image, suppress_image_masked, _match_pairs
from src.preprocess import apply_clahe
cfg = yaml.safe_load(open('configs/jsrt_10fold.yaml')); pp = cfg['preprocess']; proc = cfg['data']['processed_dir']
dirs = {d: p for p in glob.glob('data/**/', recursive=True) for d in [os.path.basename(p.rstrip('/'))] if d in ('JSRT', 'BSE_JSRT') and glob.glob(p + '*.png')}
print(dirs, pp)
pairs = _match_pairs(dirs['JSRT'], dirs['BSE_JSRT']); print('cap', len(pairs))
dev = 'cuda' if torch.cuda.is_available() else 'cpu'
net, size = load_bs_model('checkpoints/bone_suppression_unet.pt', dev)
rd = lambda p: cv2.imread(p, cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255
prep = lambda x: cv2.resize(apply_clahe(x, pp['clahe_clip'], pp['clahe_grid']), (512, 512))
g = lambda x: cv2.GaussianBlur(x, (11, 11), 1.5)
def ssim(a, b):
    ma, mb = g(a), g(b); va, vb, c = g(a*a)-ma*ma, g(b*b)-mb*mb, g(a*b)-ma*mb
    return ((2*ma*mb+1e-4)*(2*c+9e-4))/((ma*ma+mb*mb+1e-4)*(va+vb+9e-4))
from src.preprocess import read_jsrt_img, maybe_invert
R, show = {}, []
idir = os.path.join(cfg['data']['root'], cfg['data']['images_dir']); rawf = {os.path.splitext(f)[0].lower(): f for f in os.listdir(idir)}
yy, xx = np.mgrid[:512, :512]; roi = (yy > 60) & (yy < 440) & (xx > 50) & (xx < 462)
def qmap(x, ref):                       # anh xa phan vi don dieu x -> thang do sang cua ref, va anh xa nguoc
    q = np.linspace(0, 1, 513); a, b = np.quantile(x, q), np.quantile(ref, q); a = a + np.arange(513)*1e-7; b = b + np.arange(513)*1e-7
    return (lambda v: np.interp(v, a, b)), (lambda v: np.interp(v, b, a))
hp = lambda x: x - cv2.GaussianBlur(x, (0, 0), 25)   # bo chenh do sang cham, giu cau truc co xuong suon
for k, (a, b) in enumerate(pairs[::3]):
    st = os.path.splitext(os.path.basename(a))[0]; o = rd(os.path.join(proc, 'images', st + '.png')); src, tgt = rd(a), rd(b)
    raw = maybe_invert(read_jsrt_img(os.path.join(idir, rawf[st.lower()]))).astype(np.float32)
    assert np.abs(prep(raw) - o).mean() < .01, st
    t = hp(prep(tgt) - prep(src))[roi]              # thay doi do khu xuong THAT, trong mien cua cap
    f, finv = qmap(raw, src); sm = cv2.resize(f(raw).astype(np.float32), (512, 512))
    lo = cv2.resize(raw, (512, 512)); delta = finv(np.clip(suppress_image(net, sm, dev, size), 0, 1)) - finv(sm)
    full = np.clip(raw + cv2.resize(delta.astype(np.float32), raw.shape[::-1], interpolation=cv2.INTER_LINEAR), 0, 1)
    out = {'hien tai (bai dang dung)': suppress_image_masked(net, o, dev, size, 0.7),
           'B: U-Net tren anh CLAHE, 100%': np.clip(suppress_image(net, o, dev, size), 0, 1),
           'C0: U-Net tren anh goc, roi CLAHE': prep(np.clip(suppress_image(net, raw, dev, size), 0, 1)),
           'D: khop do sang, U-Net, roi CLAHE': prep(full.astype(np.float32))}
    R.setdefault('tuong quan anh goc ~ anh cap', []).append([np.corrcoef(lo.ravel(), cv2.resize(src, (512, 512)).ravel())[0, 1], np.abs(lo - cv2.resize(src, (512, 512))).mean()])
    for n, x in out.items():
        d = hp(x - o)[roi]; R.setdefault(n, []).append(((d*t).sum()/(t*t).sum(), np.corrcoef(d, t)[0, 1], np.abs(x - o)[roi].mean()))
    d = hp(prep(np.clip(suppress_image(net, src, dev, size), 0, 1)) - prep(src))[roi]
    R.setdefault('tham chieu: U-Net trong mien huan luyen', []).append(((d*t).sum()/(t*t).sum(), np.corrcoef(d, t)[0, 1], np.abs(d).mean()))
    if k in (2, 20, 40, 65): show.append(np.hstack([o, out['hien tai (bai dang dung)'], out['B: U-Net tren anh CLAHE, 100%'], out['D: khop do sang, U-Net, roi CLAHE'], prep(tgt)]))
print('he so khu (1 = du) | tuong quan voi khu that | thay doi TB')
for n, v in R.items():
    v = np.array(v); print(f'{n:42s}', np.round(v.mean(0), 3), 'p10', np.round(np.percentile(v, 10, axis=0), 3))
cv2.imwrite('bs_qc.jpg', (cv2.resize(np.vstack(show), None, fx=.6, fy=.6) * 255).astype(np.uint8))
