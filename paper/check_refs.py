#!/usr/bin/env python3
"""Kiem toan refs.bib doc lap, doi chieu voi Crossref.

Chay truoc moi lan nop:  python3 paper/check_refs.py

Kiem ba thu:
  1. Moi muc co du truong bat buoc theo @type chua.
  2. Tung truong (tieu de, volume, pages, nam, SO TAC GIA, noi dang) co khop
     ban ghi Crossref cua chinh DOI do khong.
  3. Khoa trich dan trong main.tex / main_vi.tex va refs.bib co khop nhau khong.

Vi sao can (2): doc bang mat bo lot HAI loi thieu han mot tac gia
(horry2023fullres thieu Mir, gusarev2017bonesup thieu Khattak) qua hai vong ra
soat. So sanh so tac gia voi Crossref bat duoc ngay.

LUU Y: danh sach tac gia phai lay tu NOI XUAT BAN, khong lay tu arXiv —
Bouthillier tren arXiv co 17 nguoi, ban MLSys chinh thuc co 16.
"""
import re, io, json, sys, time, urllib.request, urllib.parse, os

HERE = os.path.dirname(os.path.abspath(__file__))
REQUIRED = {'article': {'volume', 'pages', 'doi'},
            'inproceedings': {'pages', 'year'},
            'book': {'publisher', 'year'}}
# Muc duoc mien, kem ly do. Them vao day phai co ly do that.
EXEMPT = {
    'muthyala2026frozen': 'preprint arXiv, chua co volume/pages/doi',
    'bouthillier2021variance': 'MLSys khong cap DOI, dung truong url',
}
# Crossref ghi noi dang theo series cua nha xuat ban; bib ghi ten hoi nghi.
# Ca hai deu dung, khong bao dong.
VENUE_OK = {'woo2018cbam', 'juhasz2010bse'}

def fld(b, name):
    m = re.search(r'^\s*' + name + r'\s*=\s*\{(.*?)\}\s*,?\s*$', b, re.M | re.S)
    return ' '.join(m.group(1).split()) if m else None

def norm(x):
    return re.sub(r'[^a-z0-9]', '', (x or '').lower())

def crossref(doi):
    req = urllib.request.Request(
        "https://api.crossref.org/works/" + urllib.parse.quote(doi),
        headers={"User-Agent": "cxr-bib-audit/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["message"]

def main():
    bibtext = io.open(os.path.join(HERE, "refs.bib"), encoding="utf-8").read()
    ents = re.findall(r'@(\w+)\{([^,]+),(.*?)\n\}', bibtext, re.S)
    bad = 0

    print("== 1. truong bat buoc")
    for t, k, b in ents:
        have = set(re.findall(r'^\s*(\w+)\s*=', b, re.M))
        miss = sorted(REQUIRED.get(t, set()) - have)
        if miss and k not in EXEMPT:
            print("   THIEU  %-28s %s" % (k, ','.join(miss))); bad += 1
    print("   xong")

    print("== 2. doi chieu Crossref")
    for t, k, b in ents:
        doi = fld(b, "doi")
        if not doi:
            print("   BO QUA %-28s %s" % (k, EXEMPT.get(k, "KHONG CO DOI")))
            if k not in EXEMPT: bad += 1
            continue
        try:
            m = crossref(doi)
        except Exception as e:
            print("   LOI    %-28s khong resolve: %s" % (k, e)); bad += 1; continue
        iss = []
        ct = (m.get("title") or [""])[0]
        bt = re.sub(r'[{}]', '', fld(b, "title") or '')
        if norm(bt)[:45] != norm(ct)[:45]:
            iss.append("tieu de: %r vs %r" % (bt[:50], ct[:50]))
        for f, cf in (("volume", "volume"), ("pages", "page")):
            bv, cv = (fld(b, f) or '').replace("--", "-"), (m.get(cf) or '')
            if bv and cv and bv != cv:
                iss.append("%s: %s vs %s" % (f, bv, cv))
        by = fld(b, "year")
        cy = str(((m.get("issued") or {}).get("date-parts") or [[None]])[0][0])
        if by and cy and by != cy:
            iss.append("nam: %s vs %s" % (by, cy))
        au = fld(b, "author") or ''
        nc = len(m.get("author") or [])
        if "others" not in au and nc:
            nb = len(re.split(r'\s+and\s+', au))
            if nb != nc:
                iss.append("SO TAC GIA: bib %d vs crossref %d" % (nb, nc))
        if k not in VENUE_OK:
            cj = (m.get("container-title") or [""])[0]
            bj = re.sub(r'[{}]', '', fld(b, "journal") or fld(b, "booktitle") or '')
            if bj and cj and norm(bj)[:14] not in norm(cj) and norm(cj)[:14] not in norm(bj):
                iss.append("noi dang: %r vs %r" % (bj[:40], cj[:40]))
        if iss:
            print("   KHAC   %-28s" % k)
            for x in iss: print("          - %s" % x)
            bad += 1
        time.sleep(0.4)
    print("   xong")

    print("== 3. khoa trich dan")
    keys = set(k for _, k, _ in ents)
    cited = {}
    for f in ("main.tex", "main_vi.tex"):
        s = io.open(os.path.join(HERE, f), encoding="utf-8").read()
        cited[f] = {x.strip() for m in re.finditer(r'\\cite[a-z]*\{([^}]*)\}', s)
                    for x in m.group(1).split(',') if x.strip() and '#' not in x}
    allc = set().union(*cited.values())
    for label, v in (("trich ma thieu trong bib", allc - keys),
                     ("trong bib ma khong ai trich", keys - allc),
                     ("chi co o main.tex", cited["main.tex"] - cited["main_vi.tex"]),
                     ("chi co o main_vi.tex", cited["main_vi.tex"] - cited["main.tex"])):
        if v:
            print("   %-28s %s" % (label + ":", sorted(v))); bad += 1
    print("   xong")

    print()
    print("KET QUA: %s" % ("DAT" if bad == 0 else "CO %d VAN DE" % bad))
    return 1 if bad else 0

sys.exit(main())
