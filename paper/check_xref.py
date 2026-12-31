#!/usr/bin/env python3
"""Cong kiem so muc/bang GO CUNG giua cac tai lieu bien dich rieng.

Vi sao can: claim_checklist.tex va esm2.tex bien dich doc lap, nen khong dung
duoc \ref vao nhan cua than bai, va nguoc lai. So phai go cung -- va LaTeX
KHONG the bao "undefined" khi danh so ben kia dich di. Thang 19/12/2026 dung
cach nay lam ESM_1 tro nham mot muc sau khi chuyen 4.12-4.13 sang phu luc.

Hong thi dieu gi SAI ve mat khoa hoc? Mot tai liệu se tro nguoi doc toi nham
mot muc cua tai lieu kia.
"""
import io, json, os, re, sys

here = os.path.dirname(os.path.abspath(__file__))
_cache = {}

def labels(auxname):
    if auxname not in _cache:
        p = os.path.join(here, auxname)
        s = io.open(p, encoding="utf-8", errors="replace").read()
        _cache[auxname] = {m.group(1): m.group(2) for m in
                           re.finditer(r"\\newlabel\{([^}]+)\}\{\{([^}]+)\}", s)}
    return _cache[auxname]

man = json.load(io.open(os.path.join(here, "xref_manifest.json"), encoding="utf-8"))
bad = 0
for e in man["entries"]:
    auxname = e.get("aux", "main.aux")
    want = labels(auxname).get(e["label"])
    # So CAN KIEM la so DAU TIEN trong chuoi: "Section~1 of Online Resource~2"
    # thi so can kiem la 1, khong phai so 2 cua ten phu luc.
    mnum = re.search(r"[0-9]+(?:[.][0-9]+)?", e["text"])
    got = mnum.group(0) if mnum else None
    src = io.open(os.path.join(here, e["file"]), encoding="utf-8").read()
    present = e["text"] in src
    ok = (want == got) and present
    bad += not ok
    note = "" if present else "  (chuoi khong con trong file!)"
    print(f"  {'OK  ' if ok else 'HONG'} {e['file']:<20} {e['text'][:34]:<34} "
          f"-> {e['label']:<14} {auxname}={want}{note}")

print(f"\nKET QUA: {'DAT' if bad == 0 else str(bad) + ' LECH'}")
sys.exit(1 if bad else 0)

