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

# Phan hai: MOI so muc go cung trong ESM_1, ESM_2 va thu. Anh "so -> tieu de" duoi
# day la ban da doi chieu bang mat; muc nao dich so thi tieu de khong con khop va
# cong hong. ESM_1 tung lech 4.12-4.14 vi phan mot chi canh cac chuoi khai trong manifest.
aux = io.open(os.path.join(here, "main.aux"), encoding="utf-8", errors="replace").read()
now = {}
for m in re.finditer(r"contentsline \{(?:sub)?section\}\{\\numberline \{([0-9.]+)\}(.*?)\}\{[0-9]+\}", aux):
    now[m.group(1)] = m.group(2).strip()
seen = man["sections_verified"]
for f in man["section_files"]:
    src = io.open(os.path.join(here, f), encoding="utf-8").read()
    used = set()
    for m in re.finditer(r"(?:Sec\.|Sections?)[~ ]([0-9]+(?:\.[0-9]+)?)((?:(?:--|, | and |, and )[0-9]+\.[0-9]+)*)", src):
        if re.match(r"\s+of\s+(?:Online|ESM)", src[m.end():]): continue
        used |= {m.group(1), *re.findall(r"[0-9]+\.[0-9]+", m.group(2))}
    lech = [n for n in sorted(used - set(man.get('section_allow', {}).get(f, [])))
            if n not in now or now[n] != seen.get(n)]
    bad += len(lech)
    print(f"  {'OK  ' if not lech else 'HONG'} {f:<28} {len(used)} so muc khac nhau"
          + (f"  LECH: {lech}" if lech else ""))

print(f"\nKET QUA: {'DAT' if bad == 0 else str(bad) + ' LECH'}")
sys.exit(1 if bad else 0)

