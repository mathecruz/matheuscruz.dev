"""Render cv/resume-*.md into A4 PDFs in public/assets/ using headless Chrome.

Usage: python3 cv/build.py
"""
import html
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SOURCES = {"en": "resume-en.md", "pt": "resume-pt.md"}
SIDE_BY_SIDE = {"Skills", "Languages", "Habilidades", "Idiomas"}  # short lists, printed in two columns

MARKER = re.compile(r"^\*\*(Subtitle|Start|End|Location|Description|Link):\*\*\s*(.*)$")


def inline(text):
    text = re.sub(r"\{[^{}]*=[^{}]*\}\s*$", "", text)  # trailing {zone=...} attributes
    text = text.replace("\\-", "-")
    out, last = [], 0
    for m in re.finditer(r"\[([^\]]+)\]\(([^)]+)\)", text):
        out.append(html.escape(text[last:m.start()]))
        out.append(f'<a href="{html.escape(m[2])}">{html.escape(m[1])}</a>')
        last = m.end()
    out.append(html.escape(text[last:]))
    return "".join(out)


def parse(md):
    body = md.split("---", 2)[2].strip().splitlines()
    doc = {"header": [], "sections": []}
    section = entry = None
    for raw in body:
        line = raw.rstrip()
        if not line:
            continue
        if line.startswith("# "):
            doc["name"] = inline(line[2:])
        elif line.startswith("## "):
            section = {"title": inline(line[3:]), "items": []}
            doc["sections"].append(section)
            entry = None
        elif line.startswith("### "):
            entry = {"title": inline(line[4:]), "bullets": [], "links": []}
            section["items"].append(entry)
        elif (m := MARKER.match(line)) and entry is not None:
            key, value = m[1].lower(), m[2].strip()
            if key == "link":
                entry["links"].append(inline(value))
            elif value:
                entry[key] = inline(value)
        elif line.startswith("- "):
            target = entry["bullets"] if entry else section["items"]
            target.append(inline(line[2:]))
        elif section is None:
            doc["header"].append(inline(line))
        else:
            section["items"].append({"p": inline(line)})
    return doc


def render(doc, lang):
    present = {"en": "Present", "pt": "Atual"}[lang]
    parts = [f"<header><h1>{doc['name']}</h1>"]
    parts += [f"<p>{h}</p>" for h in doc["header"]]
    parts.append("</header>")
    side = [s for s in doc["sections"] if s["title"] in SIDE_BY_SIDE]
    for sec in doc["sections"]:
        if sec is (side[0] if side else None):
            parts.append("<div class='pair'>")
        parts.append(f"<section><h2>{sec['title']}</h2>")
        loose = []
        for item in sec["items"]:
            if isinstance(item, str):
                loose.append(f"<li>{item}</li>")
            elif "p" in item:
                parts.append(f"<p class='summary'>{item['p']}</p>")
            else:
                when = " – ".join(x for x in (item.get("start"), item.get("end")) if x)
                when = when.replace("Present", present)
                meta = " · ".join(x for x in (item.get("subtitle"), item.get("location")) if x)
                links = " ".join(item["links"])
                parts.append("<article>")
                if not item["bullets"] and not links:  # education-style entry: keep it on one line
                    title = f"{item['title']}<span class='meta inline'> · {meta}</span>" if meta else item["title"]
                    parts.append(f"<div class='row'><h3>{title}</h3><span class='when'>{when}</span></div></article>")
                    continue
                parts.append(f"<div class='row'><h3>{item['title']}</h3><span class='when'>{when}</span></div>")
                if meta or links:
                    parts.append(f"<p class='meta'>{meta}{' · ' if meta and links else ''}{links}</p>")
                if item["bullets"]:
                    parts.append("<ul>" + "".join(f"<li>{b}</li>" for b in item["bullets"]) + "</ul>")
                parts.append("</article>")
        if loose:
            parts.append("<ul class='plain'>" + "".join(loose) + "</ul>")
        parts.append("</section>")
        if side and sec is side[-1]:
            parts.append("</div>")
    return TEMPLATE.replace("{lang}", "pt-BR" if lang == "pt" else "en").replace("{body}", "\n".join(parts))


TEMPLATE = """<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<title>Matheus Cruz</title>
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@400;600;700&family=IBM+Plex+Mono:wght@400&display=swap" rel="stylesheet">
<style>
  @page { size: A4; margin: 10mm 12mm; }
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { font: 8.7pt/1.33 "Archivo", sans-serif; color: #0e1116; }
  a { color: #1f56d6; text-decoration: none; }
  header { margin-bottom: 6pt; }
  h1 { font-size: 20pt; letter-spacing: -.02em; line-height: 1.1; }
  header p { color: #3b424d; margin-top: 2pt; }
  h2 { font-size: 10.5pt; letter-spacing: .01em; padding-bottom: 2pt; border-bottom: 1px solid #0e1116; margin: 8pt 0 4pt; }
  article { margin-bottom: 5pt; break-inside: avoid; }
  .row { display: flex; justify-content: space-between; gap: 12pt; align-items: baseline; }
  h3 { font-size: 10pt; }
  .when { font: 8.4pt "IBM Plex Mono", monospace; color: #6a727d; white-space: nowrap; }
  .meta { color: #3b424d; }
  .meta.inline { font-weight: 400; }
  ul { margin: 2pt 0 0 12pt; }
  li { margin-top: .5pt; }
  ul.plain { margin-left: 12pt; }
  .summary { color: #22272e; }
  .pair { display: grid; grid-template-columns: 1.6fr 1fr; gap: 16pt; break-inside: avoid; }
</style>
</head>
<body>
{body}
</body>
</html>
"""


def main():
    out_dir = ROOT / "public" / "assets"
    out_dir.mkdir(parents=True, exist_ok=True)
    for lang, name in SOURCES.items():
        doc = parse((ROOT / "cv" / name).read_text(encoding="utf-8"))
        with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
            f.write(render(doc, lang))
        pdf = out_dir / f"matheus-cruz-cv-{lang}.pdf"
        subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                        "--virtual-time-budget=5000", f"--print-to-pdf={pdf}", f"file://{f.name}"],
                       check=True, capture_output=True)
        Path(f.name).unlink()
        print(f"wrote {pdf.relative_to(ROOT)}")


if __name__ == "__main__":
    sys.exit(main())
