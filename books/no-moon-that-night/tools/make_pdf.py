"""Typeset manuscript.md as a 6x9 trade-paperback PDF.

Run from the book directory: python3 tools/make_pdf.py
Requires reportlab.
"""
import os, re, unicodedata
from reportlab.lib.pagesizes import inch
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph,
                                Spacer, PageBreak, KeepTogether)
from reportlab.pdfbase.pdfmetrics import stringWidth

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(HERE, "manuscript.md")
OUT = os.path.join(HERE, "No-Moon-That-Night.pdf")

PAGE = (6 * inch, 9 * inch)
ML, MR = 0.72 * inch, 0.62 * inch
MT, MB = 0.72 * inch, 0.72 * inch

def smart(s):
    out, dq = [], True
    for i, ch in enumerate(s):
        if ch == '"':
            out.append("\u201c" if dq else "\u201d"); dq = not dq
        elif ch == "'":
            prev = s[i - 1] if i else " "
            nxt = s[i + 1] if i + 1 < len(s) else " "
            out.append("\u2018" if (prev in " ([-\u2014" and nxt.isalnum()) else "\u2019")
        else:
            out.append(ch)
    return "".join(out)

def clean(s):
    # keep only cp1252-representable characters
    out = []
    for ch in s:
        try:
            ch.encode("cp1252")
            out.append(ch)
        except UnicodeEncodeError:
            out.append("-" if ch in "\u2013\u2014" else "")
    return "".join(out)

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def markup(raw):
    t = esc(clean(smart(raw)))
    return re.sub(r"\*([^*]+)\*", r"<i>\1</i>", t)

BODY = ParagraphStyle("body", fontName="Times-Roman", fontSize=11, leading=16.2,
                      alignment=TA_JUSTIFY, firstLineIndent=13, spaceAfter=0,
                      allowWidows=0, allowOrphans=0, hyphenationLang="en_GB")
FIRST = ParagraphStyle("first", parent=BODY, firstLineIndent=0)
letter = ParagraphStyle("letter", parent=BODY, fontName="Times-Italic",
                        leftIndent=16, rightIndent=16, firstLineIndent=0,
                        spaceBefore=6, spaceAfter=6)
CHAP = ParagraphStyle("chap", fontName="Times-Roman", fontSize=12, leading=15,
                      alignment=TA_CENTER, spaceAfter=4)
SUBT = ParagraphStyle("subt", fontName="Times-Italic", fontSize=10.5, leading=14,
                      alignment=TA_CENTER, spaceAfter=26)
BREAK = ParagraphStyle("brk", fontName="Times-Roman", fontSize=11, leading=26,
                       alignment=TA_CENTER, spaceBefore=4, spaceAfter=4)
PART = ParagraphStyle("part", fontName="Times-Roman", fontSize=20, leading=24,
                      alignment=TA_CENTER)
PARTSUB = ParagraphStyle("partsub", fontName="Times-Italic", fontSize=12.5, leading=18,
                         alignment=TA_CENTER, spaceBefore=10)

def track(s, gap="\u00a0", wordgap="\u00a0\u00a0\u00a0"):
    return wordgap.join(gap.join(w) for w in s.split())

def footer(canvas, doc):
    canvas.saveState()
    n = canvas.getPageNumber()
    if n > 1:
        canvas.setFont("Times-Roman", 9)
        canvas.drawCentredString(PAGE[0] / 2.0, 0.45 * inch, str(n))
    canvas.restoreState()

doc = BaseDocTemplate(OUT, pagesize=PAGE, leftMargin=ML, rightMargin=MR,
                      topMargin=MT, bottomMargin=MB,
                      title="No Moon That Night", author="", subject="A Novel")
frame = Frame(ML, MB, PAGE[0] - ML - MR, PAGE[1] - MT - MB, id="normal",
              leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
doc.addPageTemplates([PageTemplate(id="main", frames=[frame], onPage=footer)])

src = open(SRC).read().split("\n")

# ---- title page ----
story = [Spacer(1, 1.5 * inch)]
for line in ("NO MOON", "THAT NIGHT"):
    story.append(Paragraph(track(line), ParagraphStyle(
        "t", fontName="Times-Roman", fontSize=29, leading=36, alignment=TA_CENTER)))
story += [Spacer(1, 0.35 * inch),
          Paragraph("<i>A Novel</i>", ParagraphStyle("s", fontName="Times-Italic",
                    fontSize=12, alignment=TA_CENTER)),
          Spacer(1, 2.2 * inch),
          Paragraph("<i>They that go down to the sea in ships, and occupy their business "
                    "in great waters; these men see the works of the Lord, and his wonders "
                    "in the deep.</i>", ParagraphStyle("e", fontName="Times-Italic",
                    fontSize=9.5, leading=14, alignment=TA_CENTER,
                    leftIndent=30, rightIndent=30)),
          Spacer(1, 8),
          Paragraph("Psalm 107", ParagraphStyle("e2", fontName="Times-Roman",
                    fontSize=9, alignment=TA_CENTER))]

i = 0
first_body = True
fresh_page = False
while i < len(src):
    line = src[i].rstrip()
    s = line.strip()
    if not s:
        i += 1; continue
    if s == "---":
        story.append(Paragraph("&#183;&#160;&#160;&#160;&#183;&#160;&#160;&#160;&#183;", BREAK))
        i += 1; continue
    if s.startswith("# "):
        title = s[2:].strip()
        if title == "NO MOON THAT NIGHT":
            i += 1
            while i < len(src) and not src[i].startswith("# "):
                i += 1
            continue
        if title.startswith("Part "):
            story.append(PageBreak())
            story += [Spacer(1, 2.4 * inch),
                      Paragraph(track(title.upper()), PART)]
            j = i + 1
            while j < len(src) and src[j].strip() in ("", "---"):
                j += 1
            if j < len(src) and src[j].strip().startswith("### "):
                story.append(Paragraph(src[j].strip()[4:], PARTSUB))
                j += 1
            while j < len(src) and src[j].strip() in ("", "---"):
                j += 1
            story.append(PageBreak())
            i = j
            first_body = True
            fresh_page = True
            continue
        if not fresh_page:
            story.append(PageBreak())
            story.append(Spacer(1, 0.35 * inch))
        fresh_page = False
        if title.startswith("Chapter"):
            story.append(Paragraph(track(title.upper()), CHAP))
        else:
            story.append(Paragraph(title, ParagraphStyle("bt", parent=CHAP, fontSize=15, spaceAfter=20)))
        i += 1
        # subtitle
        while i < len(src) and src[i].strip() in ("", "---"):
            i += 1
        if i < len(src) and src[i].strip().startswith("## "):
            story.append(Paragraph(markup(src[i].strip()[3:]), SUBT))
            i += 1
        first_body = True
        continue
    if s.startswith("### ") or s.startswith("## "):
        i += 1; continue
    if s.startswith(">"):
        buf = []
        while i < len(src) and src[i].strip().startswith(">"):
            t = src[i].strip()[1:].strip()
            if t: buf.append(t)
            i += 1
        story.append(Paragraph(markup(" ".join(buf)), ParagraphStyle(
            "q", fontName="Times-Italic", fontSize=10, leading=14,
            alignment=TA_CENTER, leftIndent=24, rightIndent=24)))
        continue
    buf = [s]; i += 1
    while i < len(src) and src[i].strip() and not src[i].strip().startswith(("#", ">", "---")):
        buf.append(src[i].strip()); i += 1
    text = " ".join(buf)
    italic_para = text.startswith("*") and text.endswith("*") and text.count("*") == 2
    if italic_para:
        body = text[1:-1]
        story.append(Paragraph("<i>" + esc(clean(smart(body))) + "</i>", letter))
    else:
        style = FIRST if first_body else BODY
        story.append(Paragraph(markup(text), style))
        first_body = False

doc.build(story)
print("wrote", OUT)
