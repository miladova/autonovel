import re
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

src = open("manuscript.md").read().split("\n")
doc = Document()

# page setup
for s in doc.sections:
    s.top_margin = Inches(1.0); s.bottom_margin = Inches(1.0)
    s.left_margin = Inches(1.1); s.right_margin = Inches(1.1)

st = doc.styles["Normal"]
st.font.name = "Garamond"
st.font.size = Pt(11.5)
st.element.rPr.rFonts.set(qn('w:eastAsia'), 'Garamond')
pf = st.paragraph_format
pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
pf.space_after = Pt(0)
pf.first_line_indent = Inches(0.28)
pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

def add_page_numbers(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    for tag, txt in (("begin",None),(None,"PAGE"),("end",None)):
        pass
    fld1 = OxmlElement('w:fldChar'); fld1.set(qn('w:fldCharType'),'begin')
    instr = OxmlElement('w:instrText'); instr.set(qn('xml:space'),'preserve'); instr.text = " PAGE "
    fld2 = OxmlElement('w:fldChar'); fld2.set(qn('w:fldCharType'),'end')
    run._r.append(fld1); run._r.append(instr); run._r.append(fld2)
    run.font.name = "Garamond"; run.font.size = Pt(10)

def para(text="", italic=False, size=None, align=None, indent=None, space_before=0, space_after=0, bold=False, caps=False):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    if align is not None: p.alignment = align
    if indent is not None: p.paragraph_format.first_line_indent = indent
    add_runs(p, text, italic=italic, size=size, bold=bold, caps=caps)
    return p

INLINE = re.compile(r"(\*[^*]+\*)")
def add_runs(p, text, italic=False, size=None, bold=False, caps=False):
    # handle inline *italic*
    for part in INLINE.split(text):
        if not part: continue
        if part.startswith("*") and part.endswith("*") and len(part) > 2:
            r = p.add_run(part[1:-1]); r.italic = True
        else:
            r = p.add_run(part); r.italic = italic
        if size: r.font.size = Pt(size)
        if bold: r.bold = True
        if caps: r.font.all_caps = True

# ---- title page ----
for _ in range(6): para("", indent=Inches(0))
para("NO MOON", size=30, align=WD_ALIGN_PARAGRAPH.CENTER, indent=Inches(0), space_after=2)
para("THAT NIGHT", size=30, align=WD_ALIGN_PARAGRAPH.CENTER, indent=Inches(0), space_after=18)
para("A Novel", size=13, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=Inches(0))
for _ in range(8): para("", indent=Inches(0))
para("They that go down to the sea in ships, and occupy their business in great waters;",
     size=10.5, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=Inches(0))
para("these men see the works of the Lord, and his wonders in the deep.",
     size=10.5, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=Inches(0), space_after=8)
para("Psalm 107", size=10, align=WD_ALIGN_PARAGRAPH.CENTER, indent=Inches(0))
doc.add_page_break()

first_chapter = True
i = 0
while i < len(src):
    line = src[i].strip()
    if not line:
        i += 1; continue
    if line == "---":
        i += 1; continue
    if line.startswith("# "):
        title = line[2:].strip()
        if title == "NO MOON THAT NIGHT":
            i += 2  # skip ### A Novel
            continue
        if title.startswith("Part "):
            # part divider: page break, title, subtitle, then skip "### sub" and "---"
            if not first_chapter:
                doc.add_page_break()
            first_chapter = False
            for _ in range(7): para("", indent=Inches(0))
            para(title.upper(), size=22, align=WD_ALIGN_PARAGRAPH.CENTER, indent=Inches(0), space_after=10)
            j = i + 1
            while j < len(src) and src[j].strip() in ("", "---"):
                j += 1
            if j < len(src) and src[j].strip().startswith("### "):
                para(src[j].strip()[4:], size=12, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=Inches(0))
            i = j + 1
            continue
        if not first_chapter:
            doc.add_page_break()
        first_chapter = False
        if title.startswith("Chapter") or title == "Author's Note" or title == "A Note on the Record":
            para("", indent=Inches(0), space_before=40)
            para(title.upper() if title.startswith("Chapter") else title, size=17, align=WD_ALIGN_PARAGRAPH.CENTER, indent=Inches(0), space_after=10)
        else:
            para(title, size=17, align=WD_ALIGN_PARAGRAPH.CENTER, indent=Inches(0), space_after=10)
        i += 1; continue
    if line.startswith("### "):
        i += 1; continue
    if line.startswith("## "):
        para(line[3:].strip(), size=11, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=Inches(0), space_after=16, caps=True)
        i += 1; continue
    if line.startswith(">"):
        buf = []
        while i < len(src) and src[i].strip().startswith(">"):
            t = src[i].strip()[1:].strip()
            if t: buf.append(t)
            i += 1
        para(" ".join(buf).replace("— ",""), size=10.5, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=Inches(0.6))
        continue
    # paragraph (join until blank)
    buf = [line]
    i += 1
    while i < len(src) and src[i].strip() and not src[i].strip().startswith(("#", ">", "---")):
        buf.append(src[i].strip()); i += 1
    text = " ".join(buf)
    if text.startswith("*") and text.endswith("*") and text.count("*") == 2:
        para(text[1:-1], italic=True, indent=Inches(0), space_before=4, space_after=4, size=11)
    else:
        para(text)

add_page_numbers(doc.sections[0])
doc.save("No-Moon-That-Night.docx")
print("saved")
