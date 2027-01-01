#!/bin/bash
# Thay demrun.sh tu 23:55 ngay 01/01: Qure 16 lan truoc, roi buoc 1 (64 lan).
set -u
cd ~/workspace/cancer-detection/cxr_nodule
noi() { echo "$(date '+%d/%m %H:%M')  $*"; local n=$(grep -n '^TIẾP THEO' logs/claude_status.log | head -n 1 | cut -d: -f1); echo "$(date '+%d/%m %H:%M')  $*" > /tmp/noi.txt; sed -i "$((n-1))r /tmp/noi.txt" logs/claude_status.log; }
chay() {   # ten, script, co loi, so tep can co, mau ten tep
  noi "Bắt đầu $1."; ./$2 >> logs/${2%.sh}.out 2>&1
  [ -f ~/$3 ] && { noi "$1: có lần hỏng, thử lại một lần."; ./$2 >> logs/${2%.sh}.out 2>&1; }
  local n=$(ls runs | grep -cE "$5"); noi "$1: xong $n/$4, chờ Claude phân tích."; }
chay "Qure, 16 lần" qurerun.sh QURE_FAIL 16 '^scores_ctl_qure_d10_s[0-9]+\.json$'
chay "bước 1, 64 lần" diagrun1.sh DIAG1_FAIL 64 '^scores_ctl_(o1|o2|o3|o3c)_d10_s[0-9]+\.json$'
