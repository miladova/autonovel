#!/usr/bin/env python3
"""Typeset ENEMY HANDS from the chapter markdown into a 6x9 trade-paperback PDF.

Usage:  python build_pdf.py [--out Enemy-Hands.pdf]
Requires: reportlab, pyphen, and a DejaVu Serif family (matplotlib ships one).
"""

import argparse
import glob
import os
import re
import sys

from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, NextPageTemplate, PageBreak,
                                PageTemplate, Paragraph, Spacer, KeepTogether)
from reportlab.platypus.flowables import Flowable, HRFlowable
from reportlab.lib.colors import Color
from reportlab.platypus.tableofcontents import TableOfContents

HERE = os.path.dirname(os.path.abspath(__file__))

TRIM_W, TRIM_H = 6 * inch, 9 * inch
MARGIN_X = 60
MARGIN_TOP = 58
MARGIN_BOT = 66
TEXT_W = TRIM_W - 2 * MARGIN_X
TEXT_H = TRIM_H - MARGIN_TOP - MARGIN_BOT

BODY_SIZE = 10.5
LEADING = 15.4

# ---------------------------------------------------------------- fonts


def find_font(name):
    pats = [
        os.path.join(HERE, "..", ".venv", "lib", "python*", "site-packages",
                     "matplotlib", "mpl-data", "fonts", "ttf", name),
        os.path.expanduser("~/.venv/lib/python*/site-packages/matplotlib/mpl-data/fonts/ttf/" + name),
        "/usr/share/fonts/truetype/dejavu/" + name,
    ]
    for pat in pats:
        hits = glob.glob(pat)
        if hits:
            return hits[0]
    sys.exit("font not found: " + name)


def register_fonts():
    faces = {
        "Serif": "DejaVuSerif.ttf",
        "Serif-Bold": "DejaVuSerif-Bold.ttf",
        "Serif-Italic": "DejaVuSerif-Italic.ttf",
        "Serif-BoldItalic": "DejaVuSerif-BoldItalic.ttf",
    }
    for name, fn in faces.items():
        pdfmetrics.registerFont(TTFont(name, find_font(fn)))
    pdfmetrics.registerFontFamily("Serif", normal="Serif", bold="Serif-Bold",
                                  italic="Serif-Italic", boldItalic="Serif-BoldItalic")


class TrackedLine(Flowable):
    """A single centred line with letter-spacing (canvas-drawn, so tracking is real)."""

    def __init__(self, text, size=8.6, tracking=2.0, space_after=12, grey=0.0):
        Flowable.__init__(self)
        self.text = text
        self.size = size
        self.tracking = tracking
        self.space_after = space_after
        self.grey = grey

    def wrap(self, availWidth, availHeight):
        self.width = availWidth
        self.height = self.size * 1.25 + self.space_after
        return self.width, self.height

    def draw(self):
        c = self.canv
        w = pdfmetrics.stringWidth(self.text, "Serif", self.size) + self.tracking * max(len(self.text) - 1, 0)
        x = (self.width - w) / 2.0
        y = self.space_after
        tx = c.beginText()
        tx.setFont("Serif", self.size)
        tx.setCharSpace(self.tracking)
        tx.setFillGray(self.grey)
        tx.setTextOrigin(x, y)
        tx.textOut(self.text)
        c.drawText(tx)


class Bookmark(Flowable):
    """Invisible flowable that drops a PDF outline entry and an anchor."""

    def __init__(self, key, title, level=0):
        Flowable.__init__(self)
        self.key = key
        self.title = title
        self.level = level

    def wrap(self, availWidth, availHeight):
        return (0, 0)

    def draw(self):
        self.canv.bookmarkPage(self.key)
        self.canv.addOutlineEntry(self.title, self.key, level=self.level, closed=False)


# ---------------------------------------------------------------- styles

def styles():
    s = {}
    s["body"] = ParagraphStyle(
        "body", fontName="Serif", fontSize=BODY_SIZE, leading=LEADING,
        alignment=TA_JUSTIFY, firstLineIndent=13, spaceBefore=0, spaceAfter=0,
        allowWidows=0, allowOrphans=0, hyphenationLang="en_GB",
        hyphenationMinWordLength=6,
    )
    s["body-first"] = ParagraphStyle("body-first", parent=s["body"], firstLineIndent=0)
    s["scene"] = ParagraphStyle("scene", fontName="Serif", fontSize=9, leading=18,
                                alignment=TA_CENTER, spaceBefore=7, spaceAfter=7)
    s["chapter-label"] = ParagraphStyle("chapter-label", fontName="Serif", fontSize=8.6,
                                        leading=12, alignment=TA_CENTER, spaceAfter=12)
    s["chapter-title"] = ParagraphStyle("chapter-title", fontName="Serif", fontSize=19,
                                        leading=24, alignment=TA_CENTER, spaceAfter=4)
    s["rule"] = ParagraphStyle("rule", fontName="Serif", fontSize=10, leading=10,
                               alignment=TA_CENTER, spaceBefore=6, spaceAfter=16)
    s["title"] = ParagraphStyle("title", fontName="Serif", fontSize=34, leading=40,
                                alignment=TA_CENTER, spaceAfter=6)
    s["subtitle"] = ParagraphStyle("subtitle", fontName="Serif-Italic", fontSize=13,
                                   leading=18, alignment=TA_CENTER)
    s["title-small"] = ParagraphStyle("title-small", fontName="Serif", fontSize=11,
                                      leading=16, alignment=TA_CENTER)
    s["epi"] = ParagraphStyle("epi", fontName="Serif", fontSize=11, leading=17,
                              alignment=TA_CENTER)
    s["epi-it"] = ParagraphStyle("epi-it", fontName="Serif-Italic", fontSize=10.5,
                                 leading=16, alignment=TA_CENTER)
    s["epi-src"] = ParagraphStyle("epi-src", fontName="Serif", fontSize=9, leading=14,
                                  alignment=TA_CENTER, spaceBefore=8)
    s["toc-head"] = ParagraphStyle("toc-head", fontName="Serif", fontSize=16, leading=22,
                                   alignment=TA_CENTER, spaceAfter=22)
    s["note-h"] = ParagraphStyle("note-h", fontName="Serif", fontSize=17, leading=22,
                                 alignment=TA_CENTER, spaceAfter=16)
    s["note-h2"] = ParagraphStyle("note-h2", parent=s["body"], fontName="Serif-Bold",
                                  firstLineIndent=0, spaceBefore=13, spaceAfter=4,
                                  alignment=TA_LEFT)
    s["bullet"] = ParagraphStyle("bullet", parent=s["body"], firstLineIndent=0,
                                 leftIndent=14, bulletIndent=2, spaceBefore=2,
                                 alignment=TA_LEFT)
    return s


# ---------------------------------------------------------------- parsing

def escape(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def inline(t):
    t = escape(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"\*(.+?)\*", r"<i>\1</i>", t)
    t = t.replace("`", "")
    return t


def tidy(t):
    # normalise any straight quotes that survive into typographic ones
    out = []
    open_q = True
    for ch in t:
        if ch == '"':
            out.append("\u201c" if open_q else "\u201d")
            open_q = not open_q
        else:
            out.append(ch)
    t = "".join(out)
    t = re.sub(r"(?<=\w)'(?=\w)", "\u2019", t)
    t = t.replace("'", "\u2019")
    return t


def read_chapter(path):
    raw = open(path, encoding="utf-8").read().strip()
    lines = raw.split("\n")
    head = lines[0].lstrip("# ").strip()
    label, _, title = head.partition(" \u2014 ")
    body = "\n".join(lines[1:])
    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    return label.strip(), title.strip(), paras


def build_story(st, chapters, note_path):
    story = []

    # ---- half title
    story.append(Spacer(1, 1.9 * inch))
    story.append(Paragraph("ENEMY HANDS", st["title"]))
    story.append(Spacer(1, 14))
    story.append(Paragraph("A Novel of Warsaw, 1943", st["subtitle"]))
    story.append(PageBreak())

    # ---- epigraph
    story.append(Spacer(1, 2.3 * inch))
    story.append(Paragraph("\u1f10\u03c0\u03ac\u03bc\u03b5\u03c1\u03bf\u03b9\u00b7 "
                           "\u03c4\u03af \u03b4\u03ad \u03c4\u03b9\u03c2; "
                           "\u03c4\u03af \u03b4\u2019 \u03bf\u1f54 \u03c4\u03b9\u03c2; "
                           "\u03c3\u03ba\u03b9\u1fb6\u03c2 \u1f44\u03bd\u03b1\u03c1 "
                           "\u1f04\u03bd\u03b8\u03c1\u03c9\u03c0\u03bf\u03c2.", st["epi"]))
    story.append(Spacer(1, 18))
    story.append(Paragraph("Creatures of a day. What is a man? What is he not?<br/>"
                           "A dream of a shadow is man.", st["epi-it"]))
    story.append(Paragraph("\u2014 Pindar, <i>Pythian 8</i>", st["epi-src"]))
    story.append(PageBreak())

    # ---- contents
    story.append(Paragraph("Contents", st["toc-head"]))
    toc = TableOfContents()
    toc.levelStyles = [ParagraphStyle(
        "toc1", fontName="Serif", fontSize=9.8, leading=14.8, leftIndent=0,
        rightIndent=8, firstLineIndent=0, alignment=TA_LEFT)]
    toc.dotsMinLevel = 0
    story.append(toc)
    story.append(PageBreak())

    # ---- chapters
    for i, (label, title, paras) in enumerate(chapters):
        story.append(NextPageTemplate("body"))
        story.append(Spacer(1, 0.62 * inch))
        story.append(Bookmark(f"ch{i+1}", f"{i+1}. {title}"))
        story.append(TrackedLine(label.upper(), size=8.8, tracking=2.6, space_after=12))
        story.append(Paragraph(inline(title), st["chapter-title"]))
        story.append(Spacer(1, 6))
        story.append(HRFlowable(width="14%", thickness=0.7, color="#555555",
                                spaceBefore=2, spaceAfter=18, hAlign="CENTER"))
        first = True
        after_scene = False
        for p in paras:
            if p.strip() == "***":
                story.append(Paragraph("\u00b7 \u00b7 \u00b7", st["scene"]))
                after_scene = True
                continue
            style = st["body-first"] if (first or after_scene) else st["body"]
            story.append(Paragraph(inline(tidy(p)), style))
            first = False
            after_scene = False
        story.append(PageBreak())

    # ---- historical note
    story.append(Bookmark("note", "Historical Note"))
    story.append(Paragraph("Historical Note", st["note-h"]))
    first = True
    for p in re.split(r"\n\s*\n", open(note_path, encoding="utf-8").read().split("\n", 1)[1]):
        p = p.strip()
        if not p:
            continue
        if p.startswith("## "):
            story.append(Paragraph(inline(p[3:]), st["note-h2"]))
            first = True
            continue
        if p.startswith("- "):
            for line in p.split("\n"):
                line = line.strip()
                if line.startswith("- "):
                    story.append(Paragraph(inline(tidy(line[2:])), st["bullet"],
                                           bulletText="\u2022"))
            continue
        style = st["body-first"] if first else st["body"]
        story.append(Paragraph(inline(tidy(p)), style))
        first = False

    return story


# ---------------------------------------------------------------- doc

class Book(BaseDocTemplate):
    def __init__(self, filename, **kw):
        BaseDocTemplate.__init__(self, filename, pagesize=(TRIM_W, TRIM_H),
                                 leftMargin=MARGIN_X, rightMargin=MARGIN_X,
                                 topMargin=MARGIN_TOP, bottomMargin=MARGIN_BOT,
                                 title="Enemy Hands", author="",
                                 subject="A Novel of Warsaw, 1943", **kw)
        frame = Frame(MARGIN_X, MARGIN_BOT, TEXT_W, TEXT_H, id="main",
                      leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        self.addPageTemplates([
            PageTemplate(id="front", frames=[frame], onPage=self.front_page),
            PageTemplate(id="body", frames=[frame], onPage=self.body_page),
        ])
        self.current_chapter = ""
        self.first_body_page = None

    def front_page(self, canvas, doc):
        pass

    def body_page(self, canvas, doc):
        if self.first_body_page is None:
            self.first_body_page = doc.page
            try:
                canvas.showOutline()
            except Exception:
                pass
        n = doc.page - self.first_body_page + 1
        canvas.saveState()
        head = "ENEMY HANDS" if doc.page % 2 == 0 else self.current_chapter.upper()
        size = 7.4
        while pdfmetrics.stringWidth(head, "Serif", size) + 1.3 * len(head) > TEXT_W - 24 and size > 5.4:
            size -= 0.2
        canvas.setFont("Serif", size)
        canvas.setFillGray(0.38)
        tx = canvas.beginText()
        tx.setFont("Serif", size)
        tx.setCharSpace(1.3)
        w = pdfmetrics.stringWidth(head, "Serif", size) + 1.3 * len(head)
        tx.setTextOrigin((TRIM_W - w) / 2, TRIM_H - MARGIN_TOP + 24)
        tx.textOut(head)
        canvas.drawText(tx)
        canvas.setFont("Serif", 8.6)
        canvas.setFillGray(0.15)
        canvas.drawCentredString(TRIM_W / 2, MARGIN_BOT - 26, str(n))
        canvas.restoreState()

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph):
            txt = flowable.getPlainText()
            style = flowable.style.name
            if style == "chapter-label" and txt.startswith("CHAPTER"):
                self.current_chapter = txt.title()
            if style == "chapter-title":
                num = WORD_NUM.get(self.current_chapter.replace("Chapter ", "").strip().upper(), "")
                label = f"{num}.  {txt}" if num else txt
                self.notify("TOCEntry", (0, label, self.page))
                self.current_chapter = txt
            if style == "note-h":
                self.notify("TOCEntry", (0, txt, self.page))

    def handle_pageBegin(self):
        BaseDocTemplate.handle_pageBegin(self)


WORD_NUM = {"ONE":1,"TWO":2,"THREE":3,"FOUR":4,"FIVE":5,"SIX":6,"SEVEN":7,"EIGHT":8,
            "NINE":9,"TEN":10,"ELEVEN":11,"TWELVE":12,"THIRTEEN":13,"FOURTEEN":14,
            "FIFTEEN":15,"SIXTEEN":16,"SEVENTEEN":17,"EIGHTEEN":18,"NINETEEN":19,"TWENTY":20}


def spaced(s, tracking):
    """Cheap letterspacing for the running heads."""
    return " ".join(list(s)) if tracking else s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "Enemy-Hands.pdf"))
    args = ap.parse_args()

    register_fonts()
    st = styles()
    files = sorted(glob.glob(os.path.join(HERE, "chapter-*.md")))
    chapters = [read_chapter(f) for f in files]
    story = build_story(st, chapters, os.path.join(HERE, "historical-note.md"))

    doc = Book(args.out)
    doc.multiBuild(story)
    print("wrote", args.out)


if __name__ == "__main__":
    main()
