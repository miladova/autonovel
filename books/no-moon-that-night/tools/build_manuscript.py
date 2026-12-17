"""Assemble manuscript.md from front matter + chapters/*.md + back matter.

Part dividers come from parts.json: {"<chapter number>": ["Part One", "Subtitle"]}.
Run from the book directory: python3 tools/build_manuscript.py
"""
import glob, json, os, re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
old = open(os.path.join(HERE, "manuscript.md")).read()
head = old.split("# Chapter One", 1)[0]
back = "# Author's Note" + old.split("# Author's Note", 1)[1]
parts = json.load(open(os.path.join(HERE, "parts.json")))

out = [head.rstrip()]
for f in sorted(glob.glob(os.path.join(HERE, "chapters/ch*.md"))):
    n = str(int(re.search(r"ch(\d+)\.md$", f).group(1)))
    if n in parts:
        title, sub = parts[n]
        out.append(f"# {title}\n\n### {sub}\n\n---")
    out.append(open(f).read().strip())

text = "\n\n".join(out) + "\n\n---\n\n" + back
open(os.path.join(HERE, "manuscript.md"), "w").write(text)
print("chapters:", len(glob.glob(os.path.join(HERE, "chapters/ch*.md"))), "words:", len(text.split()))
