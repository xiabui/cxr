#!/bin/bash
# Chuoi viec tu chay tren may chu khi may Mac ngu: cho 16 lan xong -> anh Qure -> dac trung buoc 1 -> 64 lan buoc 1.
# Kem phep thu gioi han CPU: cap hat 12-13 chay o 90%, so thoi gian voi cap 10-11 o 99%, giu muc nhanh hon.
set -u
cd ~/workspace/cancer-detection/cxr_nodule
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTHONUNBUFFERED=1
ulimit -n 65535
noi() { echo "$(date '+%d/%m %H:%M')  $*"; local n=$(grep -n '^TIẾP THEO' logs/claude_status.log | head -n 1 | cut -d: -f1); echo "$(date '+%d/%m %H:%M')  $*" > /tmp/noi.txt; sed -i "$((n-1))r /tmp/noi.txt" logs/claude_status.log; }
cpu() { (cd /mnt/c; timeout 40 /mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoProfile -Command "powercfg /setacvalueindex SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMAX $1; powercfg /setactive SCHEME_CURRENT; powercfg /q SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMAX | Select-String 'Current AC'" < /dev/null | tr -d '\r'); }
doi() { while ! { [ -f runs/scores_ctl_full_d10_s$1.json ] && [ -f runs/scores_ctl_full_d10_s$2.json ]; }; do [ -f ~/FULL_DONE ] && return 1; sleep 5; done; M=$(stat -c %Y runs/scores_ctl_full_d10_s$1.json runs/scores_ctl_full_d10_s$2.json | sort -n | tail -n 1); }
thu_cpu() {
  doi 8 9 || return; local a=$M; doi 10 11 || return; local b=$M; cpu 90; noi "Thử giới hạn CPU ở 90% trong một cặp hạt giống."
  doi 12 13 || { cpu 99; return; }; local c=$M
  if [ $((c-b)) -lt $((b-a)) ]; then noi "CPU 90%: một cặp hết $(((c-b)/60)) phút $(((c-b)%60)) giây, nhanh hơn 99% ($(((b-a)/60)) phút $(((b-a)%60)) giây). Giữ 90%."
  else cpu 99; noi "CPU 90%: một cặp hết $(((c-b)/60)) phút $(((c-b)%60)) giây, không nhanh hơn 99% ($(((b-a)/60)) phút $(((b-a)%60)) giây). Trả về 99%."; fi
}
thu_cpu &
while [ ! -f ~/FULL_DONE ]; do pgrep -f 'bash ./fullbsrun.sh|bash fullbsrun.sh|xargs -P 2' > /dev/null || { sleep 20; [ -f ~/FULL_DONE ] || { noi "Hàng đợi khử xương mạnh dừng giữa chừng, chạy lại phần thiếu."; ./fullbsrun.sh >> logs/fullbsrun.out 2>&1; }; }; sleep 20; done
[ -f ~/FULL_FAIL ] && { noi "Có lần chạy hỏng, thử lại một lần."; ./fullbsrun.sh >> logs/fullbsrun.out 2>&1; }
n=$(ls runs | grep -c '^scores_ctl_full_d10_s'); [ "$n" = 16 ] || { noi "Mới có $n/16 lần khử xương mạnh, dừng lại chờ Claude."; exit 1; }
noi "Xong 16/16 lần khử xương mạnh. Chạy thử Qure."
python qure_qc.py --stage infer > logs/qure_infer.log 2>&1 && { noi "Qure đã tạo ảnh xong, đang chấm chất lượng."; (python qure_qc.py --stage qc > logs/qure_qc.log 2>&1; noi "Chấm Qure xong (mã $?), chờ Claude xem ảnh.") & } || noi "Qure báo lỗi, bỏ qua và làm tiếp, chờ Claude xem."
python diag_step1.py --stage features > logs/diag_features.log 2>&1 || { noi "Bước 1: trích đặc trưng lỗi, dừng chờ Claude."; exit 1; }
for a in o1 o2 o3 o3c; do [ "$(ls features_$a/*_v0.npy 2>/dev/null | wc -l)" = 247 ] || { noi "Bước 1: thiếu đặc trưng $a, dừng chờ Claude."; exit 1; }; done
noi "Bắt đầu bước 1: 64 lần chạy."
./diagrun1.sh >> logs/diagrun1.out 2>&1
[ -f ~/DIAG1_FAIL ] && noi "Bước 1 kết thúc nhưng có lần hỏng, chờ Claude." || noi "Bước 1 xong 64/64, chờ Claude phân tích."
wait
