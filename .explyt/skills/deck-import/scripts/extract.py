#!/usr/bin/env python3
"""Extract an existing presentation or document into structured JSON and a Markdown inventory.

Exact slide structure for ODP/FODP (parsed directly from the ODF XML) and PPTX (python-pptx).
PDF, DOCX, ODT, HTML and Markdown are converted with markitdown or Pandoc; their slide
structure is approximate.

Examples (from the repository root):
  python .explyt/skills/deck-import/scripts/extract.py decks/my-deck/source/talk.odp \\
      --out decks/my-deck/notes/import/extract.json \\
      --md decks/my-deck/notes/import/inventory.md \\
      --assets decks/my-deck/notes/import/assets
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "deck-import/1"

NS = {
    "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
    "style": "urn:oasis:names:tc:opendocument:xmlns:style:1.0",
    "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
    "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
    "draw": "urn:oasis:names:tc:opendocument:xmlns:drawing:1.0",
    "presentation": "urn:oasis:names:tc:opendocument:xmlns:presentation:1.0",
    "svg": "urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0",
    "xlink": "http://www.w3.org/1999/xlink",
    "dc": "http://purl.org/dc/elements/1.1/",
    "meta": "urn:oasis:names:tc:opendocument:xmlns:meta:1.0",
    "fo": "urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0",
}


def q(name: str) -> str:
    """'text:p' -> '{urn:...}p' (ElementTree's Clark notation)."""
    prefix, local = name.split(":")
    return f"{{{NS[prefix]}}}{local}"


def attr(el: ET.Element, name: str, default: str | None = None) -> str | None:
    return el.get(q(name), default)


# Placeholders for whitespace that ODF says must survive whitespace collapsing.
_SPACE, _TAB, _BREAK = "\u0001", "\u0002", "\u0003"
_SOFT_HYPHEN = "\u00ad"


def finish_text(raw: str) -> str:
    # ODF 1.2 §6.1.2: runs of ordinary whitespace collapse to one space; leading space is dropped.
    text = re.sub(r"[ \t\r\n]+", " ", raw).strip(" ")
    text = text.replace(_SPACE, " ").replace(_TAB, "\t").replace(_BREAK, "\n")
    text = text.replace(_SOFT_HYPHEN, "")
    return re.sub(r" *\n *", "\n", text).strip(" ")


def wrap_marks(inner: str, marks: tuple[str, ...]) -> str:
    """Wrap text in Markdown emphasis, keeping edge whitespace outside the markers."""
    if not marks or not inner.strip(" \t\r\n" + _SPACE + _TAB + _BREAK):
        return inner
    ws = " \t\r\n" + _SPACE + _TAB + _BREAK
    core = inner.strip(ws)
    lead = inner[: len(inner) - len(inner.lstrip(ws))]
    trail = inner[len(inner.rstrip(ws)):]
    opening = "".join(marks)
    return f"{lead}{opening}{core}{opening[::-1]}{trail}"


def merge_adjacent_marks(rich: str) -> str:
    # "**a****b**" (two adjacent bold spans) -> "**ab**"; same for strike-through.
    return rich.replace("****", "").replace("~~~~", "")


def text_marks(styles_root: ET.Element) -> dict[str, tuple[str, ...]]:
    """Map automatic text style names to Markdown markers (bold, italic, strike-through)."""
    marks: dict[str, tuple[str, ...]] = {}
    for st in styles_root.iter(q("style:style")):
        if attr(st, "style:family") != "text":
            continue
        props = st.find(q("style:text-properties"))
        if props is None:
            continue
        found = []
        if attr(props, "fo:font-weight") in ("bold", "600", "700", "800", "900"):
            found.append("**")
        if attr(props, "fo:font-style") in ("italic", "oblique"):
            found.append("*")
        if attr(props, "style:text-line-through-style") not in (None, "none"):
            found.append("~~")
        if found:
            marks[attr(st, "style:name")] = tuple(found)
    return marks


class TextCollector:
    """Turns an ODF paragraph (text:p / text:h) into plain text and Markdown, collecting hyperlinks."""

    def __init__(self, marks: dict[str, tuple[str, ...]] | None = None) -> None:
        self.links: list[dict] = []
        self.marks = marks or {}

    def paragraph(self, el: ET.Element) -> tuple[str, str]:
        text = finish_text(self._inline(el, rich=False))
        rich = merge_adjacent_marks(finish_text(self._inline(el, rich=True)))
        return text, rich

    def _inline(self, el: ET.Element, rich: bool) -> str:
        esc = (lambda s: s.replace("*", "\\*")) if rich else (lambda s: s)
        parts = [esc(el.text or "")]
        for child in el:
            tag = child.tag
            if tag == q("text:s"):
                parts.append(_SPACE * int(attr(child, "text:c", "1") or "1"))
            elif tag == q("text:tab"):
                parts.append(_TAB)
            elif tag == q("text:line-break"):
                parts.append(_BREAK)
            elif tag == q("text:a"):
                href = attr(child, "xlink:href")
                if rich:
                    label = finish_text(self._inline(child, rich=False))
                    parts.append(f"[{label}]({href})" if href else self._inline(child, rich=True))
                else:
                    inner = self._inline(child, rich=False)
                    if href:
                        self.links.append({"text": finish_text(inner).replace("\n", " "), "href": href})
                    parts.append(inner)
            elif tag in (q("text:note"), q("office:annotation"), q("text:bookmark-ref")):
                pass  # footnotes and comments are not slide text
            else:  # text:span, text:meta, fields, ...
                inner = self._inline(child, rich)
                if rich and tag == q("text:span"):
                    inner = wrap_marks(inner, self.marks.get(attr(child, "text:style-name"), ()))
                parts.append(inner)
            parts.append(esc(child.tail or ""))
        return "".join(parts)


def odf_text_items(container: ET.Element, collector: TextCollector) -> list[dict]:
    """Flatten text:p / text:h / text:list content of a text box into outline items with levels."""
    items: list[dict] = []

    def walk(el: ET.Element, level: int, in_list: bool) -> None:
        for child in el:
            if child.tag in (q("text:p"), q("text:h")):
                text, rich = collector.paragraph(child)
                if text:
                    item = {"level": max(level, 0), "text": text, "list": in_list}
                    if rich != text:
                        item["rich"] = rich
                    items.append(item)
            elif child.tag == q("text:list"):
                walk(child, level + 1, True)
            elif child.tag in (q("text:list-item"), q("text:list-header")):
                walk(child, level, in_list)
            elif child.tag == q("text:section"):
                walk(child, level, in_list)

    # Top-level text:list => level 0 for its items; nested lists => 1, 2, ...
    walk(container, -1, False)
    return items


def decode_style_name(name: str | None) -> str | None:
    if name is None:
        return None
    return re.sub(r"_([0-9a-fA-F]{2})_", lambda m: chr(int(m.group(1), 16)), name)


class ImageStore:
    """Writes slide images to the assets directory, once per unique source."""

    def __init__(self, assets_dir: Path | None) -> None:
        self.assets_dir = assets_dir
        self.written: dict[str, str] = {}
        self.records: list[dict] = []

    def save(self, key: str, data: bytes | None, ext: str, slide_index: int, order: int) -> str | None:
        if self.assets_dir is None or data is None:
            return None
        if key in self.written:
            return self.written[key]
        self.assets_dir.mkdir(parents=True, exist_ok=True)
        ext = (ext or "bin").lower().lstrip(".")
        name = f"slide-{slide_index:02d}-{order:02d}.{ext}"
        path = self.assets_dir / name
        path.write_bytes(data)
        self.written[key] = path.as_posix()
        self.records.append({"file": path.as_posix(), "source": key, "bytes": len(data)})
        return path.as_posix()


def ext_from_name(name: str) -> str:
    suffix = Path(name.split("?")[0]).suffix
    return suffix.lstrip(".") or "bin"


# ---------------------------------------------------------------- ODP / FODP


def read_odf(path: Path) -> tuple[ET.Element, ET.Element | None, zipfile.ZipFile | None]:
    """Return (content root, meta root, zip) for .odp or (document root, same root, None) for .fodp."""
    if zipfile.is_zipfile(path):
        z = zipfile.ZipFile(path)
        content = ET.fromstring(z.read("content.xml"))
        meta = ET.fromstring(z.read("meta.xml")) if "meta.xml" in z.namelist() else None
        return content, meta, z
    root = ET.parse(path).getroot()  # flat XML: office:document holds meta, styles and body
    return root, root, None


def odf_metadata(meta_root: ET.Element | None) -> dict:
    if meta_root is None:
        return {}
    meta_el = meta_root.find(q("office:meta"))
    if meta_el is None:
        return {}
    out: dict = {}
    simple = {
        "dc:title": "title", "dc:subject": "subject", "dc:description": "description",
        "dc:creator": "creator", "meta:initial-creator": "initial_creator",
        "meta:creation-date": "created", "dc:date": "modified", "meta:generator": "generator",
        "dc:language": "language", "meta:editing-cycles": "editing_cycles",
        "meta:editing-duration": "editing_duration",
    }
    for tag, key in simple.items():
        el = meta_el.find(q(tag))
        if el is not None and (el.text or "").strip():
            out[key] = el.text.strip()
    keywords = [el.text.strip() for el in meta_el.findall(q("meta:keyword")) if el.text and el.text.strip()]
    if keywords:
        out["keywords"] = keywords
    stats = meta_el.find(q("meta:document-statistic"))
    if stats is not None:
        out["statistics"] = {k.split("}")[1]: v for k, v in stats.attrib.items()}
    user = {attr(el, "meta:name"): (el.text or "") for el in meta_el.findall(q("meta:user-defined"))}
    if user:
        out["user_defined"] = user
    return out


def hidden_page_styles(content_root: ET.Element) -> set[str]:
    hidden = set()
    for auto in content_root.iter(q("office:automatic-styles")):
        for st in auto.findall(q("style:style")):
            props = st.find(q("style:drawing-page-properties"))
            if props is not None and attr(props, "presentation:visibility") == "hidden":
                hidden.add(attr(st, "style:name"))
    return hidden


def extract_odf(path: Path, images: ImageStore) -> dict:
    content, meta_root, z = read_odf(path)
    hidden_styles = hidden_page_styles(content)
    marks = text_marks(content)
    presentation = content.find(f"{q('office:body')}/{q('office:presentation')}")
    if presentation is None:
        raise SystemExit("error: no office:presentation in this file; is it really a presentation (ODP/FODP)?")
    warnings: list[str] = []
    slides = []
    for index, page in enumerate(presentation.findall(q("draw:page")), start=1):
        collector = TextCollector(marks)
        slide = {
            "index": index,
            "name": attr(page, "draw:name"),
            "hidden": attr(page, "draw:style-name") in hidden_styles,
            "layout": decode_style_name(attr(page, "draw:master-page-name")),
            "title": None,
            "blocks": [],
            "notes": [],
            "links": [],
        }
        titles: list[str] = []
        image_order = 0

        def image_block(frame: ET.Element, img: ET.Element) -> dict:
            nonlocal image_order
            image_order += 1
            href = attr(img, "xlink:href") or ""
            data = None
            binary = img.find(q("office:binary-data"))
            if binary is not None and binary.text:
                data = base64.b64decode(binary.text)
                key = f"inline:{hashlib.sha1(data).hexdigest()}"
                ext = attr(img, "draw:mime-type", "image/png").split("/")[-1]
            else:
                key = href
                ext = ext_from_name(href)
                inner = href[2:] if href.startswith("./") else href
                if z is not None and inner in z.namelist():
                    data = z.read(inner)
                elif re.match(r"^[a-z]+://", href):
                    warnings.append(f"slide {index}: linked (not embedded) image {href}")
                else:
                    warnings.append(f"slide {index}: image {href!r} not found in the package")
            title_el, desc_el = frame.find(q("svg:title")), frame.find(q("svg:desc"))
            return {
                "type": "image",
                "order": image_order,
                "src": href or key,
                "file": images.save(key, data, ext, index, image_order),
                "name": attr(frame, "draw:name"),
                "alt": " ".join(x.text.strip() for x in (title_el, desc_el) if x is not None and x.text) or None,
                "width": attr(frame, "svg:width"),
                "height": attr(frame, "svg:height"),
            }

        def table_block(tbl: ET.Element) -> dict:
            rows = []
            for row in tbl.iter(q("table:table-row")):
                cells = []
                for cell in row:
                    if cell.tag not in (q("table:table-cell"), q("table:covered-table-cell")):
                        continue
                    texts = [it["text"] for it in odf_text_items(cell, collector)]
                    cells.append("\n".join(texts))
                rows.append(cells)
            return {"type": "table", "rows": rows}

        def visit(el: ET.Element) -> None:
            for child in el:
                tag = child.tag
                if tag == q("presentation:notes"):
                    continue
                if tag == q("draw:g"):
                    visit(child)
                    continue
                if tag == q("draw:frame"):
                    cls = attr(child, "presentation:class")
                    textbox = child.find(q("draw:text-box"))
                    img = child.find(q("draw:image"))
                    tbl = child.find(q("table:table"))
                    obj = child.find(q("draw:object"))
                    if obj is None:
                        obj = child.find(q("draw:object-ole"))
                    if cls == "title" and textbox is not None:
                        text = "\n".join(it["text"] for it in odf_text_items(textbox, collector))
                        if text:
                            titles.append(text)
                    elif textbox is not None:
                        items = odf_text_items(textbox, collector)
                        if items:
                            slide["blocks"].append({"type": "text", "role": cls or "text", "items": items})
                        # images anchored inside the text box
                        for inner in textbox.iter(q("draw:frame")):
                            inner_img = inner.find(q("draw:image"))
                            if inner_img is not None:
                                slide["blocks"].append(image_block(inner, inner_img))
                    elif tbl is not None:
                        slide["blocks"].append(table_block(tbl))
                    elif obj is not None:
                        slide["blocks"].append({
                            "type": "object",
                            "src": attr(obj, "xlink:href"),
                            "name": attr(child, "draw:name"),
                            "note": "embedded object (chart, formula or OLE); its replacement image, if any, follows",
                        })
                        if img is not None:
                            slide["blocks"].append(image_block(child, img))
                    elif img is not None:
                        slide["blocks"].append(image_block(child, img))
                    continue
                # Shapes (draw:custom-shape, draw:rect, ...) carry their text directly.
                if tag.startswith(f"{{{NS['draw']}}}"):
                    items = odf_text_items(child, collector)
                    if items:
                        slide["blocks"].append({"type": "text", "role": "shape", "items": items})
                    for fill in child.iter(q("draw:image")):
                        slide["blocks"].append(image_block(child, fill))

        visit(page)
        slide["title"] = "\n".join(titles) or None
        slide["links"] = collector.links

        notes_el = page.find(q("presentation:notes"))
        if notes_el is not None:
            notes_collector = TextCollector(marks)
            for frame in notes_el.iter(q("draw:frame")):
                box = frame.find(q("draw:text-box"))
                if box is not None:
                    slide["notes"].extend(odf_text_items(box, notes_collector))
            slide["links"].extend({**link, "in": "notes"} for link in notes_collector.links)
        slides.append(slide)

    fmt = "odp" if z is not None else "fodp"
    return {"format": fmt, "extractor": "odf-xml", "approximate": False,
            "metadata": odf_metadata(meta_root), "slides": slides, "warnings": warnings}


# ---------------------------------------------------------------- PPTX


def extract_pptx(path: Path, images: ImageStore) -> dict:
    try:
        from pptx import Presentation
        from pptx.enum.shapes import MSO_SHAPE_TYPE, PP_PLACEHOLDER
    except ImportError:
        raise SystemExit(
            "error: python-pptx is not installed. Install it (pip install python-pptx) or convert "
            "approximately with: markitdown <file.pptx> > out.md"
        )

    prs = Presentation(str(path))
    warnings: list[str] = []
    title_types = {PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE, PP_PLACEHOLDER.VERTICAL_TITLE}
    body_types = {PP_PLACEHOLDER.BODY, PP_PLACEHOLDER.OBJECT, PP_PLACEHOLDER.VERTICAL_BODY,
                  PP_PLACEHOLDER.VERTICAL_OBJECT}

    def frame_items(tf, as_list: bool, links: list[dict]) -> list[dict]:
        items = []
        for para in tf.paragraphs:
            text = para.text.replace("\v", "\n").replace("\u00ad", "").strip()
            for run in para.runs:
                if run.hyperlink.address:
                    links.append({"text": run.text.strip(), "href": run.hyperlink.address})
            if text:
                items.append({"level": para.level, "text": text, "list": as_list or para.level > 0})
        return items

    slides = []
    for index, s in enumerate(prs.slides, start=1):
        links: list[dict] = []
        slide = {
            "index": index,
            "name": s._element.cSld.get("name") or None,
            "hidden": s._element.get("show") == "0",
            "layout": s.slide_layout.name,
            "title": None,
            "blocks": [],
            "notes": [],
            "links": links,
        }
        titles: list[str] = []
        order = 0

        def visit(shapes) -> None:
            nonlocal order
            for shape in shapes:
                if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
                    visit(shape.shapes)
                    continue
                ph_type = shape.placeholder_format.type if shape.is_placeholder else None
                if ph_type in title_types and shape.has_text_frame:
                    text = "\n".join(i["text"] for i in frame_items(shape.text_frame, False, links))
                    if text:
                        titles.append(text)
                    continue
                if getattr(shape, "has_table", False) and shape.has_table:
                    rows = [[cell.text.replace("\v", "\n").strip() for cell in row.cells]
                            for row in shape.table.rows]
                    slide["blocks"].append({"type": "table", "rows": rows})
                    continue
                image = None
                try:
                    image = shape.image  # pictures and filled picture placeholders
                except (AttributeError, ValueError):
                    image = None
                if image is not None:
                    order += 1
                    descr = shape._element.xpath("./p:nvPicPr/p:cNvPr/@descr")
                    slide["blocks"].append({
                        "type": "image",
                        "order": order,
                        "src": image.filename or f"image.{image.ext}",
                        "file": images.save(image.sha1, image.blob, image.ext, index, order),
                        "name": shape.name,
                        "alt": descr[0] if descr else None,
                        "width": f"{shape.width / 360000:.3f}cm" if shape.width else None,
                        "height": f"{shape.height / 360000:.3f}cm" if shape.height else None,
                    })
                    continue
                if getattr(shape, "has_chart", False) and shape.has_chart:
                    slide["blocks"].append({"type": "object", "src": "chart", "name": shape.name,
                                            "note": "chart; data not extracted"})
                    continue
                if shape.has_text_frame:
                    role = "outline" if ph_type in body_types else (
                        "subtitle" if ph_type == PP_PLACEHOLDER.SUBTITLE else "text")
                    items = frame_items(shape.text_frame, role == "outline", links)
                    if items:
                        slide["blocks"].append({"type": "text", "role": role, "items": items})

        visit(s.shapes)
        slide["title"] = "\n".join(titles) or None
        if s.has_notes_slide and s.notes_slide.notes_text_frame is not None:
            note_links: list[dict] = []
            slide["notes"] = frame_items(s.notes_slide.notes_text_frame, False, note_links)
            links.extend({**link, "in": "notes"} for link in note_links)
        slides.append(slide)

    cp = prs.core_properties
    metadata = {k: v for k, v in {
        "title": cp.title, "subject": cp.subject, "creator": cp.author, "description": cp.comments,
        "keywords": cp.keywords, "last_modified_by": cp.last_modified_by,
        "created": cp.created.isoformat() if cp.created else None,
        "modified": cp.modified.isoformat() if cp.modified else None,
        "slide_width_cm": round(prs.slide_width / 360000, 3) if prs.slide_width else None,
        "slide_height_cm": round(prs.slide_height / 360000, 3) if prs.slide_height else None,
    }.items() if v}
    return {"format": "pptx", "extractor": "python-pptx", "approximate": False,
            "metadata": metadata, "slides": slides, "warnings": warnings}


# ---------------------------------------------------------------- delegated formats


DELEGATED = {".pdf", ".docx", ".odt", ".html", ".htm", ".md", ".markdown", ".epub", ".rtf", ".txt"}

PANDOC_READERS = {".odt": "odt", ".docx": "docx", ".html": "html", ".htm": "html",
                  ".md": "markdown", ".markdown": "markdown", ".epub": "epub", ".rtf": "rtf"}


def convert_markitdown(path: Path) -> str | None:
    try:
        from markitdown import MarkItDown
    except ImportError:
        exe = shutil.which("markitdown")
        if not exe:
            return None
        res = subprocess.run([exe, str(path)], capture_output=True, encoding="utf-8", errors="replace")
        return res.stdout if res.returncode == 0 and res.stdout.strip() else None
    try:
        return MarkItDown().convert(str(path)).text_content
    except Exception as exc:  # markitdown raises many converter-specific errors
        print(f"note: markitdown failed: {exc}", file=sys.stderr)
        return None


def convert_pandoc(path: Path) -> str | None:
    exe = shutil.which("pandoc")
    reader = PANDOC_READERS.get(path.suffix.lower())
    if not exe or not reader:
        return None
    res = subprocess.run([exe, "-f", reader, "-t", "gfm-raw_html", "--wrap=none", str(path)],
                         capture_output=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        print(f"note: pandoc failed: {res.stderr.strip()}", file=sys.stderr)
        return None
    return res.stdout


_BULLET = re.compile(r"^(\s*)(?:[-*+]|\d+[.)])\s+(.*)$")
_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
PAGE_TITLE_MAX = 120


def markdown_to_slides(markdown: str) -> list[dict]:
    """Approximate slides: PDF pages (form feeds) if present, otherwise sections at H1/H2 headings."""
    if "\f" in markdown:
        chunks = [c for c in markdown.split("\f") if c.strip()]
    else:
        chunks, current = [], []
        for line in markdown.splitlines():
            m = _HEADING.match(line)
            if m and len(m.group(1)) <= 2 and any(x.strip() for x in current):
                chunks.append("\n".join(current))
                current = []
            current.append(line)
        if any(x.strip() for x in current):
            chunks.append("\n".join(current))
    slides = []
    for index, chunk in enumerate(chunks, start=1):
        title, items, paragraph = None, [], []
        indents: list[int] = []  # indentation of each open bullet level
        opens_with_one_line = False

        def flush() -> None:
            nonlocal opens_with_one_line
            if paragraph:
                if not items:
                    opens_with_one_line = len(paragraph) == 1
                items.append({"level": 0, "text": " ".join(paragraph), "list": False})
                paragraph.clear()

        for line in chunk.splitlines():
            if not line.strip():
                flush()
                continue
            h = _HEADING.match(line)
            b = _BULLET.match(line)
            if h and title is None:
                flush()
                title = h.group(2)
            elif h:
                flush()
                items.append({"level": 0, "text": h.group(2), "list": False, "heading": len(h.group(1))})
            elif b:
                flush()
                indent = len(b.group(1).expandtabs(4))
                while indents and indents[-1] > indent:
                    indents.pop()
                if not indents or indents[-1] < indent:
                    indents.append(indent)
                items.append({"level": len(indents) - 1, "text": b.group(2).strip(), "list": True})
            else:
                indents.clear()
                paragraph.append(line.strip())
        flush()
        # A PDF page has no heading markup: its first line is the title only when it is short and stands alone.
        # Anything longer stays in the body untouched.
        if ("\f" in markdown and title is None and items and not items[0]["list"] and opens_with_one_line
                and len(items[0]["text"]) <= PAGE_TITLE_MAX):
            title = items.pop(0)["text"]
        slides.append({"index": index, "name": None, "hidden": False, "layout": None, "title": title,
                       "blocks": [{"type": "text", "role": "text", "items": items}] if items else [],
                       "notes": [], "links": [{"text": t, "href": u} for t, u in
                                              re.findall(r"\[([^\]]*)\]\(([^)\s]+)", chunk)]})
    return slides


def extract_delegated(path: Path, converter: str) -> dict:
    suffix = path.suffix.lower()
    markdown, used = None, None
    order = {"markitdown": ["markitdown"], "pandoc": ["pandoc"]}.get(converter)
    if order is None:
        if suffix in (".md", ".markdown"):
            order = ["raw"]
        elif suffix == ".odt":
            order = ["pandoc", "markitdown"]  # markitdown has no ODT reader
        else:
            order = ["markitdown", "pandoc"]
    for name in order:
        if name == "raw":
            markdown = path.read_text(encoding="utf-8-sig")
        elif name == "markitdown":
            markdown = convert_markitdown(path)
        else:
            markdown = convert_pandoc(path)
        if markdown and markdown.strip():
            used = name
            break
    if not used:
        raise SystemExit(
            f"error: could not convert {path.name}: tried {', '.join(order)}. "
            "Install markitdown (pip install 'markitdown[all]') or Pandoc, or export the file to ODP/PPTX/PDF."
        )
    return {
        "format": suffix.lstrip(".") or "unknown",
        "extractor": {"raw": "markdown", "markitdown": "markitdown", "pandoc": "pandoc"}[used],
        "approximate": True,
        "metadata": {},
        "slides": markdown_to_slides(markdown),
        "warnings": ["Slide structure is approximate: the source has no real slides (or they were "
                     "flattened by the converter). Check the split against the original before restructuring."],
        "raw_markdown": markdown,
    }


# ---------------------------------------------------------------- output


def assign_ids(slides: list[dict]) -> None:
    """Stable inventory ids: S<slide>.<n> for body items, .N<n> notes, .T<n> tables, .I<n> images, .O<n> objects."""
    for s in slides:
        n = s["index"]
        counters = {"": 0, "T": 0, "I": 0, "O": 0}
        for block in s["blocks"]:
            if block["type"] == "text":
                for item in block["items"]:
                    counters[""] += 1
                    item["id"] = f"S{n}.{counters['']}"
            else:
                kind = {"table": "T", "image": "I", "object": "O"}[block["type"]]
                counters[kind] += 1
                block["id"] = f"S{n}.{kind}{counters[kind]}"
        for k, item in enumerate(s["notes"], start=1):
            item["id"] = f"S{n}.N{k}"


def build_document(path: Path, args: argparse.Namespace) -> dict:
    images = ImageStore(Path(args.assets) if args.assets else None)
    suffix = path.suffix.lower()
    if suffix in (".odp", ".fodp", ".otp"):
        result = extract_odf(path, images)
    elif suffix in (".pptx", ".pptm", ".potx"):
        result = extract_pptx(path, images)
    elif suffix in DELEGATED:
        result = extract_delegated(path, args.converter)
    else:
        raise SystemExit(f"error: {suffix or 'this file type'} is not supported. Supported: ODP, FODP, PPTX, "
                         f"{', '.join(sorted(s.lstrip('.').upper() for s in DELEGATED))}. "
                         "Save the file in one of these formats (for .ppt/.key: PPTX or PDF) and run again.")
    assign_ids(result["slides"])
    data = path.read_bytes()
    doc = {
        "schema": SCHEMA,
        "source": {"path": path.as_posix(), "file_name": path.name, "format": result["format"],
                   "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()},
        "extracted_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "extractor": result["extractor"],
        "approximate": result["approximate"],
        "warnings": result["warnings"],
        "metadata": result["metadata"],
        "slide_count": len(result["slides"]),
        "slides": result["slides"],
        "assets": images.records,
    }
    if "raw_markdown" in result:
        doc["raw_markdown"] = result["raw_markdown"]
    return doc


def md_item(item: dict, out: list[str]) -> None:
    lines = item.get("rich", item["text"]).split("\n")
    if item.get("id"):
        lines[0] = f"`{item['id']}` {lines[0]}"
    if item["list"]:
        indent = "  " * item["level"]
        out.append(f"{indent}- {lines[0]}" + ("  " if len(lines) > 1 else ""))
        for i, cont in enumerate(lines[1:], start=1):
            out.append(f"{indent}  {cont}" + ("  " if i < len(lines) - 1 else ""))
    else:
        if out and out[-1] != "":
            out.append("")
        # Sub-headings sit below the "## Slide N" heading of the inventory.
        prefix = "#" * min(6, item["heading"] + 2) + " " if item.get("heading") else ""
        for i, line in enumerate(lines):
            out.append((prefix if i == 0 else "") + line + ("  " if i < len(lines) - 1 else ""))
        out.append("")


def md_table(rows: list[list[str]], out: list[str]) -> None:
    if not rows:
        return
    width = max(len(r) for r in rows)
    cell = lambda s: s.replace("|", "\\|").replace("\n", "<br>")
    norm = [[cell(c) for c in r] + [""] * (width - len(r)) for r in rows]
    out.append("| " + " | ".join(norm[0]) + " |")
    out.append("|" + " --- |" * width)
    for r in norm[1:]:
        out.append("| " + " | ".join(r) + " |")


def to_markdown(doc: dict, md_path: Path | None) -> str:
    def rel(p: str | None) -> str | None:
        if p is None or md_path is None:
            return p
        try:
            return Path(p).resolve().relative_to(md_path.parent.resolve()).as_posix()
        except ValueError:
            return p

    meta = doc["metadata"]
    src = doc["source"]
    out = [f"# Import inventory: {meta.get('title') or src['file_name']}", ""]
    out.append(f"- Source: `{src['file_name']}` ({src['format']}, {src['bytes']} bytes, sha256 {src['sha256'][:12]}…)")
    out.append(f"- Extractor: {doc['extractor']}; slides: {doc['slide_count']}; extracted {doc['extracted_at']}")
    for key in ("creator", "created", "modified", "generator", "language"):
        if meta.get(key):
            out.append(f"- {key.capitalize()}: {meta[key]}")
    for w in doc["warnings"]:
        out.append(f"- Warning: {w}")
    out.append("")

    for s in doc["slides"]:
        title = " ".join((s["title"] or "(no title)").split())
        out.append(f"## Slide {s['index']} — {title}")
        out.append("")
        tags = []
        if s.get("name") and s["name"] != s["title"]:
            tags.append(f"name: {s['name']}")
        if s.get("layout"):
            tags.append(f"layout: {s['layout']}")
        if s["hidden"]:
            tags.append("**HIDDEN**")
        if tags:
            out.append(f"_{'; '.join(tags)}_")
            out.append("")
        if not s["blocks"]:
            out.append("_(no body content)_")
            out.append("")
        for block in s["blocks"]:
            if block["type"] == "text":
                if block["role"] not in ("outline", "text"):
                    out.append(f"_{block['role']}:_")
                for item in block["items"]:
                    md_item(item, out)
                if out[-1] != "":
                    out.append("")
            elif block["type"] == "table":
                out.append(f"`{block['id']}` table:")
                out.append("")
                md_table(block["rows"], out)
                out.append("")
            elif block["type"] == "image":
                where = rel(block["file"]) or block["src"]
                out.append(f"`{block['id']}` _[image {block['order']}: `{where}`"
                           + (f" — {block['alt']}" if block["alt"] else "") + "]_")
                out.append("")
            elif block["type"] == "object":
                out.append(f"`{block['id']}` _[object: {block['src']} — {block['note']}]_")
                out.append("")
        body_links = [l for l in s["links"] if l.get("in") != "notes"]
        if body_links:
            out.append("**Links:** " + "; ".join(f"[{l['text'] or l['href']}]({l['href']})" for l in body_links))
            out.append("")
        if s["notes"]:
            out.append("**Notes:**")
            out.append("")
            quoted: list[str] = []
            for item in s["notes"]:
                md_item(item, quoted)
            while quoted and quoted[-1] == "":
                quoted.pop()
            out.extend(f"> {line}".rstrip(" ") if not line.endswith("  ") else f"> {line}" for line in quoted)
            out.append("")
        else:
            out.append("**Notes:** —")
            out.append("")
    if doc.get("raw_markdown") is not None:
        out.append("---")
        out.append("")
        out.append("_The full converted text is in the JSON field `raw_markdown`._")
    return "\n".join(out).rstrip() + "\n"


def summary(doc: dict) -> str:
    slides = doc["slides"]
    items = sum(len(b["items"]) for s in slides for b in s["blocks"] if b["type"] == "text")
    imgs = sum(1 for s in slides for b in s["blocks"] if b["type"] == "image")
    tables = sum(1 for s in slides for b in s["blocks"] if b["type"] == "table")
    notes = sum(1 for s in slides if s["notes"])
    hidden = [s["index"] for s in slides if s["hidden"]]
    untitled = [s["index"] for s in slides if not s["title"]]
    parts = [f"{doc['slide_count']} slides", f"{items} text items", f"{imgs} images", f"{tables} tables",
             f"{notes} slides with notes", f"{sum(len(s['links']) for s in slides)} links"]
    lines = [f"{doc['source']['file_name']}: " + ", ".join(parts) + f" (extractor: {doc['extractor']})"]
    if hidden:
        lines.append(f"hidden slides: {hidden}")
    if untitled:
        lines.append(f"slides without a title: {untitled}")
    lines += [f"warning: {w}" for w in doc["warnings"]]
    return "\n".join(lines)


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except AttributeError:
            pass
    parser = argparse.ArgumentParser(
        description="Extract a presentation or document into deck-import JSON (and a Markdown inventory). "
                    "Exact for ODP/FODP/PPTX; approximate for PDF, DOCX, ODT, HTML, Markdown.",
        epilog="Without --out and --md the JSON is printed to stdout.")
    parser.add_argument("input", help="ODP, FODP, PPTX, PDF, DOCX, ODT, HTML or Markdown file")
    parser.add_argument("--out", help="write the JSON here")
    parser.add_argument("--md", help="write the Markdown inventory here")
    parser.add_argument("--assets", help="extract embedded images into this directory")
    parser.add_argument("--converter", choices=["auto", "markitdown", "pandoc"], default="auto",
                        help="converter for non-slide formats (default: auto)")
    args = parser.parse_args()

    path = Path(args.input)
    if not path.is_file():
        print(f"error: file not found: {path}", file=sys.stderr)
        return 2
    try:
        doc = build_document(path, args)
    except (zipfile.BadZipFile, ET.ParseError, KeyError) as exc:
        print(f"error: cannot read {path.name}: {exc}", file=sys.stderr)
        return 1

    payload = json.dumps(doc, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(payload + "\n", encoding="utf-8")
    if args.md:
        md_path = Path(args.md)
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(to_markdown(doc, md_path), encoding="utf-8")
    if not args.out and not args.md:
        print(payload)
    else:
        print(summary(doc))
        for label, p in (("json", args.out), ("markdown", args.md), ("assets", args.assets)):
            if p:
                print(f"{label}: {Path(p).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
