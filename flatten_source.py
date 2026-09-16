r"""
flatten_source.py — dựng gói mã nguồn LaTeX phẳng cho Editorial Manager.

Hệ thống của Springer đòi bốn thứ mà kho làm việc của ta vi phạm:
  1. mọi file phải CÙNG một cấp thư mục — ta đang để hình trong fig/
  2. ký tự đặc biệt phải chuyển sang mã TeX — ta có tiếng Việt trong chú thích
  3. không dùng macro tự định nghĩa — ta khai báo \todo và \pending (không dùng)
  4. TeX phải dựng sạch, lỗi nào cũng in thẳng vào PDF người phản biện đọc

Và một lý do KHÔNG nằm trong hướng dẫn của họ nhưng quan trọng hơn cả: chú thích
trong mã nguồn của ta là ghi chép làm việc bằng tiếng Việt, trong đó có cả những
đoạn tự kiểm điểm về lỗi đã mắc. Nộp mã nguồn là gửi luôn cả những dòng đó cho
nhà xuất bản. Script này bóc sạch chú thích.
"""
import io, os, re, shutil, sys

SRC = "paper"
DST = "submission/latex_source_flat"


def strip_comments(text):
    """Bỏ chú thích LaTeX, giữ nguyên \\% là ký tự phần trăm thật."""
    out = []
    for line in text.split("\n"):
        res, i, n = [], 0, len(line)
        while i < n:
            c = line[i]
            if c == "\\" and i + 1 < n:
                res.append(line[i:i + 2]); i += 2; continue
            if c == "%":
                break
            res.append(c); i += 1
        kept = "".join(res)
        # dòng vốn chỉ có chú thích thì bỏ hẳn, đừng để lại dòng trống
        if kept.strip() == "" and line.lstrip().startswith("%"):
            continue
        out.append(kept.rstrip())
    return "\n".join(out)


def strip_bib_comments(text):
    keep = []
    for line in text.split("\n"):
        if line.lstrip().startswith("%"):
            continue
        keep.append(line)
    return "\n".join(keep)


def main():
    if os.path.isdir(DST):
        shutil.rmtree(DST)
    os.makedirs(DST)

    tex = io.open(os.path.join(SRC, "main.tex"), encoding="utf-8").read()
    tex = strip_comments(tex)

    # hình về cùng cấp thư mục
    tex = re.sub(r"\{fig/([^}]*)\}", r"{\1}", tex)

    # gỡ macro tự định nghĩa không còn dùng tới
    tex = re.sub(r"\\newcommand\{\\todo\}.*\n", "", tex)
    tex = re.sub(r"\\newcommand\{\\pending\}.*\n", "", tex)
    # Editorial Manager nói rõ "do not use own macros". \dcite chỉ tồn tại để
    # declarations.tex dùng được ở cả hai ngữ cảnh; trong gói nộp thì khai triển
    # thẳng thành \cite và bỏ hẳn phần khai báo.
    tex = re.sub(r"\\providecommand\{\\dcite\}.*\n", "", tex)

    # gạch dài Unicode -> mã TeX
    tex = tex.replace("\u2014", "---").replace("\u2013", "--")

    dec = strip_comments(io.open(os.path.join(SRC, "declarations.tex"),
                                 encoding="utf-8").read())
    dec = re.sub(r"\\dcite\{([^}]*)\}\{[^}]*\}", r"\\cite{\1}", dec)
    dec = dec.replace("\u2014", "---").replace("\u2013", "--")

    bib = strip_bib_comments(io.open(os.path.join(SRC, "refs.bib"),
                                     encoding="utf-8").read())
    bib = bib.replace("\u2014", "---").replace("\u2013", "--")

    # Chú thích duy nhất được giữ lại: công tắc ẩn danh. Bỏ nó đi thì người
    # nộp bài không còn cách nào biết bản dựng ra là bản đầy đủ hay bản ẩn danh.
    header = (
        "%% For a double-blind journal, uncomment the next line before"
        " submitting:\n"
        "%% \\def\\blind{}\n"
        "%% It removes author names, affiliation, e-mail, the repository URL"
        " and the\n"
        "%% Declarations section, all of which belong on the separate title"
        " page.\n\n")
    io.open(os.path.join(DST, "main.tex"), "w", encoding="utf-8").write(header + tex)
    io.open(os.path.join(DST, "declarations.tex"), "w", encoding="utf-8").write(dec)
    io.open(os.path.join(DST, "refs.bib"), "w", encoding="utf-8").write(bib)

    for f in os.listdir(os.path.join(SRC, "fig")):
        if f.endswith(".pdf") and not f.endswith("_vi.pdf"):
            shutil.copy(os.path.join(SRC, "fig", f), os.path.join(DST, f))
    # main.bbl phải là bản mới nhất; nếu cũ hơn refs.bib thì thư mục tài liệu
    # in ra sẽ không khớp với phần trích dẫn trong bài.
    for f in ("main.bbl",):
        p = os.path.join(SRC, f)
        if os.path.exists(p):
            shutil.copy(p, os.path.join(DST, f))

    # kiểm: còn ký tự ngoài ASCII nào không
    bad = 0
    for f in ("main.tex", "declarations.tex", "refs.bib"):
        t = io.open(os.path.join(DST, f), encoding="utf-8").read()
        nb = [(i, c) for i, c in enumerate(t) if ord(c) > 127]
        if nb:
            bad += len(nb)
            print("  CON KY TU NGOAI ASCII trong %s: %s" %
                  (f, sorted({c for _, c in nb})))
            for i, c in nb[:5]:
                print("     ...%s..." % t[max(0, i - 50):i + 20].replace("\n", " "))
    if bad == 0:
        print("  moi file thuan ASCII")
    print("  goi phang: %s (%d file)" % (DST, len(os.listdir(DST))))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
