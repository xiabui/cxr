# Noi tiep — 14/12/2026

## Trang thai: MOI THI NGHIEM DA XONG VA DA VAO BAI

Khong con gi dang chay. Khong con thi nghiem nao LA DIEU KIEN de nop.

- `main.tex` **41 trang**, `main_vi.tex` **41 trang**, **28/28 cong dat**
- Da commit het (`4c0770d`), cay lam viec sach
- Goi nop dung lai duoc bang `./make_submission.sh`

## Viec cuoi cung da lam (09/12, xac nhan co che lech cap)

Cache `fx_bugmis` = `fx_bug` + dung 116 anh lech + `all`-sampling → **23,3 ± 1,3**.
- so voi bo sinh doi ghep dung: **−16,5 [−20,9; −11,9]**, p<0,001, am 5/5
- bo DA CONG BO so voi cung bo sinh doi: −14,6 [−19,2; −10,0]
- **da cong bo so voi lech cap co chu y: −1,8 [−5,4; +1,9], p=0,37** → khong
  phan biet duoc voi nhau, moi khoang phan tang chua 0
- cong kiem: phep kiem nhat quan nhan 50,1% so voi 50,7% (da cong bo) va 97,4%

→ **Muoi chin diem QUY DUOC cho loi lech cap.** Da viet vao ca hai ban thao va
thu phan hoi muc 10.

## Con lai: CHI VIEC LAM TAY cua tac gia

1. **Tra bai Shiraishi 2000**: r = 0,999 tinh tren CAI GI (nam trung binh nhom
   hay tung not). Dang de la "chung toi doc no la...". Day la khang dinh ve cong
   trinh nguoi khac nen khong duoc doan.
2. **Bon tai lieu thieu volume/pages/DOI**: Oakden-Rayner CHIL 2020, Bouthillier
   MLSys 2021, Chakraborty JAFROC, RAD-DINO.
3. **Gioi han so tu cua abstract** — tra tren trang tap chi.
4. **Kho GitHub phai PUBLIC** truoc khi bam nop.
5. **Thu gui ban bien tap**: `paper/cover_letter_revision.md` con `[DATE]` va
   `[AUTHORS]`. `submission/cover_letter.pdf` la thu cua lan nop DAU (16/09) —
   KHONG tai len cho ban sua. Dung o nhap thu rieng trong luong nop bai, **KHONG**
   tai len duoi dang Supplementary Material (nguoi phan bien xem duoc, ma cuoi
   thu co ten/dia chi/dien thoai tac gia).

Han nop lai: **09/01/2027**. Ban sua phai nop bang .tex, dung
`submission/latex_source_flat/`.

## May chu

**TAT HAN tu truoc 14/12** — khong con TCP o cong 2222 tren ca `.74` lan `.66`
(`Operation timed out` → `Host is down`). Khac voi lan WSL2 chet (nhan TCP nhung
reset truoc banner). Khong sua duoc tu xa.

Neu bat lai va muon bo sung (TUY CHON, khong can de nop): hai khoang tin cay con
thieu cho hai dong moi cua `tab:aug`, so voi moc khong tang cuong —
```
python seed_pooled_ci.py --a 'runs/scores_aug3_none_s*.json' --b 'runs/scores_bugmis_s*.json' --B 3000
python seed_pooled_ci.py --a 'runs/scores_aug3_none_s*.json' --b 'runs/scores_pub_s[0-4].json' --B 3000
```
Ghi chu dau thap trong bang da noi ro vi sao khong ghi hai khoang ay, nen bai
dung vung ma khong can chung.

Truoc moi job dai: tam dung Windows Update (da giet hai lan chay) va tat che do
ngu. Day la HAI nguon chet khac nhau.
