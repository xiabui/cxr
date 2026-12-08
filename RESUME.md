# Noi tiep — 08/12/2026, 22:00

## Dang chay tren may chu
`bugmisrun.sh` phong **21:50 ngay 08/12**, 5 lan chay `bugmis_s0..4`,
~90 phut/lan, **du kien xong ~05:20 ngay 09/12**.

Theo doi: `~/.cxr/rs "cat ~/BUGMIS_DONE; grep -h CPM logs/bugmis_s*.log"`

## Day la phep kiem gi
Phep kiem khop giao thuc cho co che lech cap. Cache `features_fx_bugmis` =
`fx_bug` + dung 116/154 anh bi lech (hat 12345, muoi `#mis`), chay
`--variant-sampling all`. So voi `aug3_bug` **39,7 ± 2,0**.

**DU DOAN VIET TRUOC:** neu lech cap la nguyen nhan cua 19 diem thi ra ~25
(sut ~ -14). Neu ra ~37-40 thi phai RUT LAI phan quy 19 diem cho lech cap.

Lan truoc (`mis_s*`, khop ngan sach, cache `fx_gi`) cho **-3,5 [-7,6; +0,8]**,
am 5/5 — du doan cua toi la -10..-18, SAI. Thiet ke do lech HAI truc so voi
cap `pub` vs `aug3_bug`: sampling rule va quang hoc dung chung.

## Trang thai ban thao (an toan du ket qua di huong nao)
main 40 trang, main_vi 41 trang, 28/28 cong dat. Da TACH RO ba bac khang dinh:
- phan du la thuoc tinh cua cache — DA DO
- cache lech cap, duoi muc ngau nhien — DA DO
- lech cap GAY RA 19 diem — SUY LUAN, va co mot phep do chi nguoc

Doan moi `\paragraph{What we can and cannot attribute to the mispairing itself.}`
trong `sec:aug` (va ban Viet tuong ung) neu ca hai cach doc. Khong co cho nao
con khang dinh "mispairing accounts for nineteen points".

## Khi co ket qua
- Ra ~25: thay doan do bang khang dinh truc tiep, bo phan "cach doc con lai",
  cap nhat abstract/conclusion/augaudit + ban Viet + thu phan hoi muc 10.
- Ra ~37-40: giu khung hien tai, them so do, va noi ro gioi han tren cho
  lech cap. Khong duoc im ve ket qua nay.

## Viec con lai khac
- Script quet trang thai du an (nguoi dung yeu cau, bi ngat) — CHUA LAM
- Viec tay cua tac gia: DOI 4 tai lieu, tra r=0,999 trong Shiraishi 2000,
  gioi han do dai cua tap chi, repo GitHub phai PUBLIC truoc khi nop
- `paper/cover_letter_revision.md` con `[DATE]` va `[AUTHORS]`
- KHONG tai `submission/cover_letter.pdf` (thu lan nop dau 16/09) cho ban sua
