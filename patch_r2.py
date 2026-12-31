import sys
p = "resnetrun2.sh"
s = open(p, encoding="utf8").read()
old = "rm -f ~/RESNET2_DONE\nmkdir -p logs\n"
new = """rm -f ~/RESNET2_DONE
mkdir -p logs

# CONG CHAN (them 04/12): src/train.py:152 BO QUA fold da co pickle de resume.
# Neu con pickle sot lai tu mot lan chay truoc, lan nay se chi train phan thieu
# va gop chung voi fold cu. Fold cu co the do MA KHAC sinh ra; va ngay khi ma
# giong nhau thi vi tri dong RNG cua fold duoc train lai cung khac voi mot lan
# chay lien mach -> HAI NHANH KHONG CON BAT CAP, dung khiem khuyet ma lan chay
# nay ton tai de sua. Vi vay: thay vi resume am tham, DUNG va bao.
leftover=0
for s in 0 1 2 3 4; do
  for cfg in base bs; do
    d=runs_resnet_${cfg}/resnet2_${cfg}_s${s}
    n=$(ls -1 $d/*.pkl 2>/dev/null | wc -l)
    [ "$n" -gt 0 ] && { echo "### CON PICKLE: $d ($n fold)"; leftover=$((leftover+1)); }
  done
done
if [ $leftover -gt 0 ]; then
  echo "### DUNG: $leftover thu muc con pickle fold tu lan chay truoc."
  echo "### Xoa chung roi chay lai, de ca 10 fold cua moi nhanh duoc train"
  echo "### lien mach trong MOT tien trinh (bat buoc de hai nhanh bat cap):"
  echo "###   rm -rf runs_resnet_base/resnet2_* runs_resnet_bs/resnet2_*"
  exit 1
fi
echo "### cong chan: khong con pickle sot lai, bat dau sach"
"""
assert s.count(old) == 1, s.count(old)
open(p, "w", encoding="utf8").write(s.replace(old, new))
print("ok: them cong chan vao resnetrun2.sh")
