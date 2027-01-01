"""vindr1024_check.py -- lay dung 1.426 anh dang dung tu bo 1024 px, doi chieu voi ban 512 px. CPU."""
import os, zipfile, cv2, numpy as np
from concurrent.futures import ThreadPoolExecutor
cv2.setNumThreads(1); O = 'data/vindr/images_1024'; os.makedirs(O, exist_ok=True)
z = zipfile.ZipFile(os.path.expanduser('~/ext/vindr1024/vinbigdata-chest-xray-resized-png-1024x1024.zip')); N = {os.path.basename(n): n for n in z.namelist() if n.endswith('.png')}
F = sorted(os.listdir('data/vindr/images')); thieu = [f for f in F if f not in N]; print('bo 1024:', len(N), 'anh | can', len(F), '| thieu', len(thieu))
def one(f):                                    # moi luong mo zip rieng: ZipFile khong an toan khi doc chung
    b = zipfile.ZipFile(z.filename).read(N[f]) if not os.path.exists(f'{O}/{f}') else open(f'{O}/{f}', 'rb').read()
    x = cv2.imdecode(np.frombuffer(b, np.uint8), -1); open(f"{O}/{f}", "wb").write(b); y = cv2.imread('data/vindr/images/' + f, -1)
    if x.ndim == 3: x = x[..., 0]
    if y.ndim == 3: y = y[..., 0]
    s = cv2.resize(x, (512, 512), interpolation=cv2.INTER_AREA).astype(np.float32); y = y.astype(np.float32)
    u = cv2.resize(y, (1024, 1024), interpolation=cv2.INTER_CUBIC); net = lambda a: cv2.Laplacian(a.astype(np.float32), cv2.CV_32F).var()
    c = np.corrcoef(s.ravel(), y.ravel())[0, 1]; s = s if c > 0 else 255 - s   # hai bo nguoc sang toi thi dua ve cung chieu roi moi so
    return x.shape == (1024, 1024), np.abs(s - y).mean(), c, net(x) / max(net(u), 1e-6)
with ThreadPoolExecutor(4) as ex: R = list(ex.map(one, [f for f in F if f in N]))
R = np.array(R, float); G = [f for f in F if f in N]
print('dung 1024x1024:', int(R[:, 0].sum()), '/', len(R)); print('lech TB voi ban 512 (muc xam): trung vi %.2f, lon nhat %.2f' % (np.median(R[:, 1]), R[:, 1].max()))
print('nguoc sang toi:', int((R[:, 2] < 0).sum()), '| cung chieu:', [G[i] for i in np.where(R[:, 2] > 0)[0]])
print('|tuong quan|: trung vi %.5f, nho nhat %.5f' % (np.median(abs(R[:, 2])), abs(R[:, 2]).min()), '| duoi 0,99:', [G[i] for i in np.where(abs(R[:, 2]) < .99)[0]][:10])
print('do net so voi ban 512 phong len: trung vi %.2f lan' % np.median(R[:, 3])); print('XONG')
