#!/usr/bin/env python3
"""Cong kiem so muc/bang GO CUNG trong phu luc, doi chieu main.aux.

Vi sao can: claim_checklist.tex va esm2.tex la file .tex RIENG, bien dich doc
lap, nen khong dung duoc \\ref vao nhan cua than bai. So phai go cung -- va
LaTeX khong the bao "undefined" khi danh so cua than bai dich di. Thang
19/12/2026 chinh cach nay lam ESM_1 tro nham mot muc sau khi chuyen 4.12-4.13
sang phu luc.

Cong nay hoi dung cau hoi: neu no hong thi dieu gi SAI ve mat khoa hoc?
Dap: phu luc se tro nguoi doc toi nham mot muc cua bai.
"""
import io, json, re, sys, os

here = os.path.dirname(os.path.abspath(__file__))
aux = io.open(os.path.join(here, "main.aux"), encoding="utf-8", errors="replace").read()
num = {m.group(1): m.group(2)
       for m in re.finditer(r"\\newlabel\{([^}]+)\}\{\{([^}]+)\}", aux)}

man = json.load(io.open(os.path.join(here, "xref_manifest.json"), encoding="utf-8"))
bad = 0
for e in man["entries"]:
    src = io.open(os.path.join(here, e["file"]), encoding="utf-8").read()
    want = num.get(e["label"])
    got  = e["text"].split("~")[-1]
    present = e["text"] in src
    ok = (want == got) and present
    if not ok:
        bad += 1
    flag = "OK  " if ok else "HONG"
    note = "" if present else "  (chuoi khong co trong file!)"
    print(f"  {flag} {e['file']:<22} {e['text']:<14} -> {e['label']:<14} "
          f"main.aux={want}{note}   [{e['why']}]")

print(f"\nKET QUA: {'DAT' if bad == 0 else str(bad) + ' LECH'}")
sys.exit(1 if bad else 0)
