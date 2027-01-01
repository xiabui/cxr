"""vindr_fix9.py -- sua 9 anh VinDr sai chieu sang toi (docs/protocol_diagnostic.md). Chay tren may chu, CPU.

Sao luu ban cu vao data/vindr/images_sai_chieu, ghi de bang 255 - anh, roi cho external_vindr.py chay lai DUNG 9 anh:
luot doi chung (anh cu) phai ra lai diem da luu, luot sua (anh moi) dung de thay 9 ban ghi trong cac file diem."""
import os, re, json, subprocess, sys, cv2, numpy as np
I, B = 'data/vindr/images', 'data/vindr/images_sai_chieu'; os.makedirs(B, exist_ok=True)
F = re.findall(r'[0-9a-f]{32}', open('logs/vindr1024.log').read().split('cung chieu:')[1].split('\n')[0])[:9] if not os.listdir(B) else [f[:-4] for f in sorted(os.listdir(B))]
assert len(F) == 9; g = json.load(open('data/vindr/vindr_gt.json'))
for f in F:
    if not os.path.exists(f'{B}/{f}.png'): open(f'{B}/{f}.png', 'wb').write(open(f'{I}/{f}.png', 'rb').read())
    x = 255 - cv2.imread(f'{B}/{f}.png', 0); cv2.imwrite(f'{I}/{f}.png', x)
    big = cv2.resize(cv2.imread(f'data/vindr/images_1024/{f}.png', 0), (512, 512), interpolation=cv2.INTER_AREA); c = np.corrcoef(big.ravel(), cv2.imread(f'{I}/{f}.png', 0).ravel())[0, 1]; assert c < -.99, (f, c)
P = []
for ten, src in (('cu', B), ('moi', I)):
    d = f'data/vindr_fix9_{ten}'; os.makedirs(d + '/images', exist_ok=True); json.dump({**g, 'gt': {f: g['gt'][f] for f in F}}, open(d + '/vindr_gt.json', 'w'))
    for f in F: open(f'{d}/images/{f}.png', 'wb').write(open(f'{src}/{f}.png', 'rb').read())
    for arm, h, bs in (('vindr', 'raddino_head', 'checkpoints/bone_suppression_unet.pt'), ('plain', 'raddino_head_plain', '')):
        P.append(subprocess.Popen([sys.executable, 'external_vindr.py', '--vindr-dir', d, '--head', f'checkpoints/{h}.pt', '--bs-ckpt', bs, '--margin', '21', '--dump-peaks', '--tag', f'fix9_{ten}_{arm}'],
                 env={**os.environ, 'CUDA_VISIBLE_DEVICES': '', 'OMP_NUM_THREADS': '2', 'HF_HUB_OFFLINE': '1'}, stdout=open(f'logs/fix9_{ten}_{arm}.log', 'w'), stderr=subprocess.STDOUT))
print('ma thoat', [p.wait() for p in P]); print('XONG')
