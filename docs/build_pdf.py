"""
-> Gestionara - build_pdf.py
-> Builds the PDF of a Markdown guide from docs/ with Chrome
-> Copyright (c) Voxeling. All rights reserved.
"""
# python docs/build_pdf.py docs/modules.md
# Font: Source Sans 3, installed locally.

import base64
import html
import re
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

DOCS = Path(__file__).resolve().parent
LOGO = DOCS / "assets" / "logo-voxeling.png"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
FONT_PATHS = (
    Path.home() / "Library/Fonts/SourceSans3-VariableFont_wght.ttf",
    Path("/Library/Fonts/SourceSans3-VariableFont_wght.ttf"),
)

INLINE_CODE = re.compile(r"`([^`]+)`")
BOLD = re.compile(r"\*\*(.+?)\*\*")
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
IMAGE = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)$")


def inline(text):
    # Inline code is set aside so ** and [] don't apply inside it
    codes = []

    def keep_code(match):
        codes.append(f"<code>{html.escape(match.group(1))}</code>")
        return f"\x00{len(codes) - 1}\x00"

    text = INLINE_CODE.sub(keep_code, text)
    text = html.escape(text, quote=False)
    text = BOLD.sub(r"<strong>\1</strong>", text)
    text = LINK.sub(r'<a href="\2">\1</a>', text)
    return re.sub(r"\x00(\d+)\x00", lambda match: codes[int(match.group(1))], text)


def slugify(text, used):
    # Unique ASCII anchor per heading, for the table of contents
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-") or "section"
    candidate, number = slug, 2
    while candidate in used:
        candidate, number = f"{slug}-{number}", number + 1
    used.add(candidate)
    return candidate


def table(rows):
    cells = [[cell.strip() for cell in row.strip().strip("|").split("|")] for row in rows]
    head, body = cells[0], cells[2:]
    classes = {"Terme": ["glossary"], "N°": ["reqs"]}.get(head[0], [])
    if head[-1] == "Version":
        classes.append("versioned")
    css_class = f' class="{" ".join(classes)}"' if classes else ""
    out = [f"<table{css_class}><thead><tr>"]
    out += [f"<th>{inline(cell)}</th>" for cell in head]
    out.append("</tr></thead><tbody>")
    for row in body:
        out.append("<tr>" + "".join(f"<td>{inline(cell)}</td>" for cell in row) + "</tr>")
    out.append("</tbody></table>")
    return "".join(out)


def markdown_to_html(source, base=DOCS):
    # Only the Markdown subset the guides use
    lines = source.splitlines()
    out = []
    title = subtitle = ""
    headings = []
    used_ids = set()
    index = 0
    while index < len(lines):
        line = lines[index]

        if line.startswith("```"):
            language = line[3:].strip() or "text"
            code = []
            index += 1
            while index < len(lines) and not lines[index].startswith("```"):
                code.append(lines[index])
                index += 1
            out.append(f'<pre class="lang-{language}"><code>{html.escape(chr(10).join(code))}</code></pre>')
            index += 1
            continue

        heading = re.match(r"^(#{1,4}) (.+)$", line)
        if heading:
            level = len(heading.group(1))
            if level == 1 and not title:
                title = heading.group(2)
                # The next non-empty line is the cover subtitle
                index += 1
                while index < len(lines) and not lines[index].strip():
                    index += 1
                subtitle = lines[index].strip() if index < len(lines) else ""
                index += 1
                continue
            anchor = slugify(heading.group(2), used_ids)
            headings.append((level, heading.group(2), anchor))
            out.append(f'<h{level} id="{anchor}">{inline(heading.group(2))}</h{level}>')
            index += 1
            continue

        image = IMAGE.match(line.strip())
        if image:
            caption, path = image.groups()
            out.append(
                f'<figure><img src="{data_uri(base / path, "image/png")}" alt="{html.escape(caption)}">'
                f"<figcaption>{inline(caption)}</figcaption></figure>"
            )
            index += 1
            continue

        if line.startswith("|"):
            rows = []
            while index < len(lines) and lines[index].startswith("|"):
                rows.append(lines[index])
                index += 1
            out.append(table(rows))
            continue

        item = re.match(r"^(\s*)([-*]|\d+\.) (.+)$", line)
        if item:
            ordered = item.group(2)[0].isdigit()
            tag = "ol" if ordered else "ul"
            items = []
            while index < len(lines):
                item = re.match(r"^(\s*)([-*]|\d+\.) (.+)$", lines[index])
                if item:
                    items.append(item.group(3))
                elif lines[index].startswith("  ") and lines[index].strip() and items:
                    items[-1] += " " + lines[index].strip()
                else:
                    break
                index += 1
            rendered = []
            for text in items:
                task = re.match(r"^\[( |x)\] (.+)$", text)
                if task:
                    rendered.append(f'<li class="task"><span class="box" aria-hidden="true"></span>{inline(task.group(2))}</li>')
                else:
                    rendered.append(f"<li>{inline(text)}</li>")
            css_class = ' class="tasks"' if any("task" in item for item in rendered) else ""
            out.append(f"<{tag}{css_class}>{''.join(rendered)}</{tag}>")
            continue

        if not line.strip():
            index += 1
            continue

        paragraph = [line.strip()]
        index += 1
        while index < len(lines) and lines[index].strip() and not re.match(r"^(#|```|\||\s*([-*]|\d+\.) )", lines[index]):
            paragraph.append(lines[index].strip())
            index += 1
        out.append(f"<p>{inline(' '.join(paragraph))}</p>")

    return title, subtitle, headings, "\n".join(out)


def table_of_contents(headings, pages):
    out = ['<nav class="toc"><h2 class="toc-title">Sommaire</h2><ol>']
    for level, text, anchor in headings:
        if level > 3:
            continue
        out.append(
            f'<li class="toc-{level}"><a href="#{anchor}"><span>{inline(text)}</span>'
            f'<span class="toc-page">{pages.get(anchor, "")}</span></a></li>'
        )
    out.append("</ol></nav>")
    return "".join(out)


def anchor_pages(pdf_path):
    # Chrome records the page of each linked anchor (/Dests); the page tree gives their order
    data = pdf_path.read_bytes()

    def pdf_object(number):
        found = re.search(rb"\n%d 0 obj\s*(.*?)endobj" % number, data, re.S)
        return found.group(1) if found else b""

    def page_order(number):
        node = pdf_object(number)
        if b"/Type /Pages" not in node:
            return [number]
        kids = re.search(rb"/Kids \[([^\]]*)\]", node)
        return [page for kid in re.findall(rb"(\d+) 0 R", kids.group(1) if kids else b"") for page in page_order(int(kid))]

    root = re.search(rb"/Type /Catalog\s*/Pages (\d+) 0 R", data)
    dests = re.search(rb"/Dests (\d+) 0 R", data)
    if not root or not dests:
        return {}
    order = page_order(int(root.group(1)))
    pages = {}
    for name, page in re.findall(rb"/([A-Za-z0-9-]+) \[(\d+) 0 R", pdf_object(int(dests.group(1)))):
        if int(page) in order:
            pages[name.decode()] = order.index(int(page)) + 1
    return pages


def data_uri(path, mime):
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"


STYLE = """
@font-face { font-family: 'Source Sans 3'; src: url('%(font)s') format('truetype'); font-weight: 200 900; }
@page { size: A4; margin: 22mm 20mm 20mm 20mm; }
@page { @bottom-left { content: '%(title)s'; font: 8.5pt 'Source Sans 3', sans-serif; color: #8e8e93; } @bottom-right { content: counter(page); font: 8.5pt 'Source Sans 3', sans-serif; color: #8e8e93; } }
@page :first { margin: 0; @bottom-left { content: none; } @bottom-right { content: none; } }
* { box-sizing: border-box; }
body { font-family: 'Source Sans 3', 'Source Sans Pro', sans-serif; font-size: 10.5pt; line-height: 1.5; color: #1d1d1f; margin: 0; }
.cover { height: 297mm; background: #000; color: #fff; padding: 40mm 22mm; display: flex; flex-direction: column; break-after: page; }
.cover img { width: 60mm; height: 60mm; margin-left: -6mm; }
.cover h1 { font-size: 34pt; font-weight: 700; line-height: 1.1; margin: 22mm 0 6mm; }
.cover p { font-size: 13pt; font-weight: 400; color: #c8c8cc; margin: 0; }
.cover .foot { margin-top: auto; font-size: 10pt; color: #8e8e93; border-top: 1px solid #333; padding-top: 5mm; }
h2 { font-size: 17pt; font-weight: 700; margin: 9mm 0 3mm; padding-bottom: 1.5mm; border-bottom: 1.5px solid #000; break-after: avoid; }
h3 { font-size: 12.5pt; font-weight: 700; margin: 6mm 0 2mm; break-after: avoid; }
p { margin: 0 0 2.5mm; }
ul, ol { margin: 0 0 3mm; padding-left: 6mm; }
li { margin-bottom: 1mm; }
ul.tasks { list-style: none; padding-left: 0; }
li.task { position: relative; padding-left: 6mm; }
li.task .box { position: absolute; left: 0; top: 1.1mm; width: 3.2mm; height: 3.2mm; border: 1.2px solid #1d1d1f; border-radius: 0.8mm; }
code { font-family: Menlo, monospace; font-variant-ligatures: none; font-size: 8.6pt; background: #f2f2f4; border-radius: 1mm; padding: 0.2mm 0.8mm; }
pre { background: #f5f5f7; border-left: 2.5px solid #000; border-radius: 1.5mm; padding: 3mm 4mm; margin: 0 0 3.5mm; font-size: 8.4pt; line-height: 1.45; white-space: pre-wrap; break-inside: avoid; }
pre code { background: none; padding: 0; font-size: inherit; }
table { width: 100%%; border-collapse: collapse; margin: 0 0 4mm; font-size: 9.5pt; break-inside: auto; }
tr { break-inside: avoid; }
th { text-align: left; font-weight: 700; border-bottom: 1.5px solid #000; padding: 1.5mm 2.5mm 1.5mm 0; }
td { border-bottom: 1px solid #e0e0e4; padding: 1.5mm 2.5mm 1.5mm 0; vertical-align: top; }
td:first-child { width: 38%%; }
a { color: inherit; }
.toc { break-after: page; }
.toc-title { margin-top: 0; }
.toc ol { list-style: none; padding: 0; margin: 0; }
.toc li { margin: 0; }
.toc a { display: flex; align-items: baseline; gap: 2mm; text-decoration: none; padding: 1.1mm 0; }
.toc a::after { content: ''; order: 1; flex: 1; border-bottom: 1px dotted #b0b0b5; transform: translateY(-1mm); }
.toc .toc-page { order: 2; font-variant-numeric: tabular-nums; min-width: 6mm; text-align: right; }
.toc-2 a { font-weight: 700; font-size: 11pt; margin-top: 1.5mm; }
.toc-3 a { padding-left: 6mm; font-size: 10pt; color: #48484a; }
h2#glossaire { break-before: page; margin-top: 0; }
table.glossary td:first-child { width: 24%%; font-weight: 700; }
strong { font-weight: 700; }
table.reqs td:first-child { width: 14%%; white-space: nowrap; font-weight: 700; }
table.versioned td:last-child { width: 11%%; white-space: nowrap; }
figure { margin: 2mm 0 5mm; break-inside: avoid; }
figure img { display: block; width: 100%%; border: 1px solid #d8d8dc; border-radius: 1.5mm; }
figcaption { font-size: 8.8pt; color: #6e6e73; margin-top: 1.5mm; }
"""


def build(markdown_path):
    font = next((path for path in FONT_PATHS if path.exists()), None)
    if font is None:
        sys.exit("Police Source Sans 3 introuvable : installez SourceSans3-VariableFont_wght.ttf.")

    title, subtitle, headings, body = markdown_to_html(markdown_path.read_text(encoding="utf-8"), markdown_path.parent)
    pdf_path = markdown_path.with_suffix(".pdf")
    # First pass finds each heading's page, second pass writes it into the table of contents
    placeholder = {anchor: "00" for _, _, anchor in headings}
    render(pdf_path, page_html(title, subtitle, table_of_contents(headings, placeholder), body, font))
    pages = anchor_pages(pdf_path)
    render(pdf_path, page_html(title, subtitle, table_of_contents(headings, pages), body, font))
    if anchor_pages(pdf_path) != pages:
        sys.exit("Le sommaire a décalé les pages : relancez la génération.")
    print(f"PDF généré : {pdf_path} ({len(pages)} titres au sommaire)")


def page_html(title, subtitle, toc, body, font):
    css_title = title.replace("\\", "").replace("'", "\\'")
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>{html.escape(title)}</title>
<style>{STYLE % {"font": data_uri(font, "font/ttf"), "title": css_title}}</style></head>
<body>
<section class="cover">
    <img src="{data_uri(LOGO, 'image/png')}" alt="Voxeling">
    <h1>{inline(title)}</h1>
    <p>{inline(subtitle)}</p>
    <div class="foot">Voxeling · entreprise-voxeling.com</div>
</section>
{toc}
{body}
</body></html>"""


def render(pdf_path, document):
    with tempfile.TemporaryDirectory() as folder:
        page = Path(folder) / "guide.html"
        page.write_text(document, encoding="utf-8")
        subprocess.run(
            [
                CHROME,
                "--headless",
                "--disable-gpu",
                "--no-pdf-header-footer",
                f"--print-to-pdf={pdf_path}",
                page.as_uri(),
            ],
            check=True,
            capture_output=True,
        )


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else DOCS / "modules.md").resolve())
