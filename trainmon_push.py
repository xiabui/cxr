"""trainmon_push.py -- gui tien do hang doi CXR toi TrainMon (http://127.0.0.1:8765), 30 giay mot lan.
Chi doc file trong runs/ va co bao; khong cham vao tien trinh huan luyen. Khong gui CPM giua chung:
giao thuc chi cho xem ket qua khi du 16 hat giong."""
import os, re, glob, json, time, subprocess, urllib.request
H = os.path.expanduser('~'); W = H + '/workspace/cancer-detection/cxr_nodule'; LOG = W + '/logs/claude_status.log'
# ma, ten hien thi, mau ten file, so lan, co xong, co loi, script, phut moi cap (uoc luong ban dau)
Q = [('cxr-full', 'CXR - Khử xương mạnh (16 lần)', 'ctl_full_d10_s*', 16, 'FULL_DONE', 'FULL_FAIL', 'fullbsrun.sh', 24),
     ('cxr-diag1', 'CXR - Bước 1: ảnh khử xương chuẩn (64 lần)', 'ctl_o[123]*_d10_s*', 64, 'DIAG1_DONE', 'DIAG1_FAIL', 'diagrun1.sh', 24)]
def alive(s): return subprocess.run(['pgrep', '-f', r'bash \./' + re.escape(s)], capture_output=True).returncode == 0
def post(**k):
    r = urllib.request.Request('http://127.0.0.1:8765/api/runs/ingest', json.dumps(k).encode(), {'Content-Type': 'application/json'})
    urllib.request.urlopen(r, timeout=8).read()
ended = set()
while True:
    for rid, name, pat, tot, df, ff, sh, per in Q:
        try:
            up, fs = alive(sh), sorted(glob.glob(f'{W}/runs/scores_{pat}.json'), key=os.path.getmtime)
            if rid in ended or not (up or fs): continue
            n = len(fs); done = os.path.exists(f'{H}/{df}') and not up; fail = os.path.exists(f'{H}/{ff}')
            if n >= 4: per = (os.path.getmtime(fs[-1]) - os.path.getmtime(fs[1])) / 60 / (n - 2) * 2   # toc do do that
            now = [re.search(r'--tag (\S+)', l)[1] for l in subprocess.run(['pgrep', '-af', '^python raddino_train3'], capture_output=True, text=True).stdout.splitlines() if '--tag' in l]
            b = dict(run_id=rid, name=name, framework='RAD-DINO', cwd=W, log_path=LOG, source='claude', step=n, total_steps=tot, progress_pct=round(100 * n / tot, 1),
                     speed=f'~{per:.0f} phút/cặp', command='đang chạy: ' + (', '.join(now) or 'không có'))
            if done and n == tot and not fail: post(event='finish', exit_code=0, eta='xong', **b); ended.add(rid)
            elif done or not up: post(event='finish', exit_code=1, **b); ended.add(rid)
            else:
                left = (tot - n) / 2 * per * 60; ref = max([os.path.getmtime(fs[-1])] if fs else [0]) or time.time()
                post(event='update', status='running', eta='còn ~%dg%02dp' % (left // 3600, left % 3600 // 60), **b)
        except Exception as e: print(time.strftime('%d/%m %H:%M:%S'), rid, repr(e), flush=True)
    time.sleep(30)
