# Tiếp tục sau khi khởi động lại máy Mac

Cập nhật macOS 07/12/2026. Watcher trên Mac đã tắt. **Máy chủ không ảnh hưởng.**

## Trạng thái máy chủ

`pubrun.sh` chạy trên WSL2 (192.168.1.74:2222), **PPID = 1 — đã tách khỏi SSH**,
nên nó chạy tiếp bất kể Mac này. Phóng 20:12 ngày 07/12, 6 lần chạy × ~88 phút,
dự kiến xong **~05:00 ngày 08/12**.

Mục đích: chạy lại ĐÚNG cấu hình đã công bố trên CHÍNH cache cũ `features_aug`
(`--feat-dir features_aug --max-variants 8 --variant-sampling all --epochs 60`),
seed 42 rồi 0–4. Tag `pub_*`, không ghi đè gì của bài.

Đã xong 2/6: **pub_s42 = 23,8 · pub_s0 = 25,2** (so với 21,2 đã công bố).
Kết luận đang hình thành: khoảng cách 16 điểm so với `aug3_bug` (39,7 ± 2,0) là
thuộc tính của cache cũ, KHÔNG phải một lần chạy may rủi.

## Lệnh kiểm trạng thái

Helper SSH nay ở `~/.cxr/rs` (bền, chmod 600 — `/tmp/cxr/rs` sẽ mất khi reboot).

```
~/.cxr/rs 'ls -1 runs/scores_pub_s*.json | wc -l; pgrep -cf pubrun.sh; ls ~/PUB_DONE 2>/dev/null; grep -E "CPM=|### HONG" pubrun_main.log | tail -8'
```

SSH giới hạn số lần thử rất gắt — helper tự thử lại 6 lần cách nhau 15s.
Nếu cổng 2222 nhận TCP nhưng reset trước banner thì WSL2 chưa bật sshd:
`wsl -d Ubuntu -u root service ssh start` trên máy Windows đó.

## Việc còn lại sau khi có đủ 5–6 hạt

1. Gộp bootstrap: `seed_pooled_ci.py --a "runs/scores_aug3_bug_s?.json" --b "runs/scores_pub_s[0-4].json"` — kết quả ghi vào `runs/pubsweep_bug_vs_pub.txt` (script tự chạy ở cuối).
2. Viết lại đoạn "phần dư" của `sec:aug` trong `paper/main.tex`. Câu hiện tại
   **ĐÃ SAI**: "we have no account of why a configuration that scores 39.7 ± 2.0
   when rebuilt scored 21.2 once" — chữ "once" không còn đúng, nó tái lập được.
   Khung mới: khoảng cách gắn với CACHE, đã loại trừ tám thuộc tính, chưa biết
   nguyên nhân.
3. Đồng bộ đoạn đó sang `paper/main_vi.tex` (`sec:tangcuong-vi`), quy ước khoảng
   `$[+0{,\,}7;\,+5{,\,}1]$`, cần **xelatex**.
4. Thư phản hồi mục 10 và 13.
5. Chạy `./make_submission.sh` ở gốc repo (KHÔNG tự kiểm bằng mắt).

## Lưu ý vận hành đã học hôm nay

- Watcher phải chừa biên ≥30% thời gian dự kiến.
- Windows Update là nguồn chết khác với chế độ ngủ — phải hoãn cả hai cho job dài.
