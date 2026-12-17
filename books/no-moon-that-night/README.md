# No Moon That Night

A novel. Twenty chapters, ~84,000 words. Adult historical fiction, 1912–1944.

## Contents

- `manuscript.md` — the whole book in one file: title page, epigraph, twenty chapters, author's note, note on the record.
- `No-Moon-That-Night.docx` — the same, typeset (Garamond 11.5/1.5, justified, indented paragraphs, page breaks at chapters).
- `chapters/ch01.md` … `ch20.md` — the chapter files, in order. Each opens with a place-and-date heading; `---` marks a scene break.
- `outline.md` — the book bible: premise, cast, chronology, the "record (do not contradict)" list.
- `notes/structure.md` — chapter headings and word counts.
- `parts.json` — the three part dividers and which chapter each falls before.
- `tools/build_manuscript.py` — assembles `manuscript.md` from the chapter files, the part dividers, and the front and back matter.
- `tools/make_docx.py` — typesets `manuscript.md` into the .docx (needs `python-docx`).

## Rebuilding

```
python3 tools/build_manuscript.py   # chapters + parts -> manuscript.md
python3 tools/make_docx.py          # manuscript.md -> No-Moon-That-Night.docx
```

Edit a chapter file, run both, and the whole book updates. The front matter (title page, epigraph) and the back matter (author's note, note on the record) are carried over from the existing `manuscript.md`, so edit them there.
