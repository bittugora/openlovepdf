"""Filee-inspired conversion engine for OpenLovePDF.

Every function takes bytes and returns bytes (or a ``(bytes, ext)`` tuple) so
the tools stay in-memory, testable and free of temp files. Capabilities were
mapped from the Filee format matrix (KnifeLemon/Filee, MIT) and implemented
with the libraries this project already ships: Pillow, PyMuPDF, openpyxl,
fontTools, PyYAML, Markdown and the Python standard library.
"""

from __future__ import annotations

import csv
import io
import json
import re
import tarfile
import tomllib
import zipfile
from html import escape
from xml.etree import ElementTree as ET

MAX_BYTES = 160 * 1024 * 1024
MAX_PAGES = 300
MAX_ARCHIVE_MEMBERS = 2000
MAX_ARCHIVE_UNCOMPRESSED = 200 * 1024 * 1024


class FileeError(Exception):
    """A user-facing conversion error."""


# --------------------------------------------------------------------------- helpers
def _pymupdf():
    try:
        import pymupdf  # type: ignore

        return pymupdf
    except Exception:  # pragma: no cover - older installs
        import fitz  # type: ignore

        return fitz


def _open_pdf(data: bytes):
    if not data.startswith(b"%PDF-"):
        raise FileeError("That file is not a PDF.")
    pymupdf = _pymupdf()
    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise FileeError("This PDF could not be opened. It may be damaged.") from exc
    if doc.needs_pass:
        doc.close()
        raise FileeError("This PDF is password-protected. Unlock it first.")
    if doc.page_count > MAX_PAGES:
        doc.close()
        raise FileeError(f"This PDF has more than {MAX_PAGES} pages. Split it first.")
    return doc


def _html_to_pdf_bytes(html: str) -> bytes:
    """Render simple HTML to a paginated PDF with PyMuPDF's Story engine."""
    pymupdf = _pymupdf()
    story = pymupdf.Story(html=html)
    tmp = io.BytesIO()
    # DocumentWriter needs a seekable target; use a temp file via tempfile.
    import os
    import tempfile

    fd, path = tempfile.mkstemp(suffix=".pdf")
    os.close(fd)
    try:
        writer = pymupdf.DocumentWriter(path)
        mediabox = pymupdf.paper_rect("a4")
        where = mediabox + (48, 48, -48, -48)
        more = 1
        pages = 0
        while more and pages < MAX_PAGES:
            dev = writer.begin_page(mediabox)
            more, _ = story.place(where)
            story.draw(dev)
            writer.end_page()
            pages += 1
        writer.close()
        with open(path, "rb") as handle:
            return handle.read()
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass


def _base_css() -> str:
    return (
        "body{font-family:Helvetica,Arial,sans-serif;font-size:11pt;line-height:1.5;color:#1a1033;}"
        "h1{font-size:22pt;margin:0 0 10pt;color:#c026d3;}"
        "h2{font-size:16pt;margin:14pt 0 6pt;color:#e11d48;}"
        "h3{font-size:13pt;margin:12pt 0 4pt;}"
        "p{margin:0 0 8pt;}"
        "code,pre{font-family:Courier,monospace;font-size:9.5pt;}"
        "pre{background:#f6f1fb;padding:8pt;}"
        "table{border-collapse:collapse;margin:8pt 0;}"
        "th,td{border:1px solid #cbb8e6;padding:4pt 6pt;}"
        "blockquote{border-left:3pt solid #ff4d7d;margin:8pt 0;padding-left:8pt;color:#555;}"
    )


def _safe_name(name: str, fallback: str = "file") -> str:
    stem = re.sub(r"[^A-Za-z0-9._ -]+", "_", (name or "").rsplit("/", 1)[-1]).strip(" ._-")
    return stem[:80] or fallback


# --------------------------------------------------------------------------- images
IMAGE_FORMATS = {
    "jpg": "JPEG",
    "jpeg": "JPEG",
    "png": "PNG",
    "webp": "WEBP",
    "avif": "AVIF",
    "bmp": "BMP",
    "gif": "GIF",
    "tif": "TIFF",
    "tiff": "TIFF",
    "heic": "HEIF",
    "heif": "HEIF",
}


def _register_heif() -> None:
    """Make Pillow able to read HEIC/HEIF (iPhone photos) when pillow-heif is installed."""
    try:
        import pillow_heif  # type: ignore

        pillow_heif.register_heif_opener()
    except Exception:
        pass


def _open_image(data: bytes):
    from PIL import Image, UnidentifiedImageError

    _register_heif()
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
        return img
    except (UnidentifiedImageError, OSError) as exc:
        raise FileeError("That file is not a readable image.") from exc


def convert_image(data: bytes, target: str = "png", quality: int = 90) -> tuple[bytes, str]:
    from PIL import Image

    target = (target or "png").lower().lstrip(".")
    if target == "ico":
        return image_to_ico(data), "ico"
    if target not in IMAGE_FORMATS:
        raise FileeError("Unsupported image target format.")
    img = _open_image(data)
    fmt = IMAGE_FORMATS[target]
    quality = max(1, min(100, int(quality or 90)))

    if fmt == "JPEG" and img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    elif fmt in ("WEBP", "AVIF") and img.mode == "P":
        img = img.convert("RGBA")
    elif fmt == "GIF" and img.mode not in ("P", "L"):
        img = img.convert("P", palette=Image.Palette.ADAPTIVE)

    buf = io.BytesIO()
    kwargs = {}
    if fmt in ("JPEG", "WEBP", "AVIF"):
        kwargs["quality"] = quality
    if fmt == "JPEG":
        kwargs["optimize"] = True
    try:
        img.save(buf, format=fmt, **kwargs)
    except Exception as exc:
        raise FileeError(f"This image could not be saved as {target.upper()}.") from exc
    return buf.getvalue(), ("jpg" if target == "jpeg" else target)


def compress_image(data: bytes, quality: int = 75, max_width: int = 0) -> tuple[bytes, str]:
    from PIL import Image

    img = _open_image(data)
    quality = max(1, min(100, int(quality or 75)))
    max_width = int(max_width or 0)
    if max_width > 0 and img.width > max_width:
        ratio = max_width / float(img.width)
        img = img.resize((max_width, max(1, int(img.height * ratio))), Image.LANCZOS)

    fmt = (img.format or "PNG").upper()
    if fmt not in ("JPEG", "PNG", "WEBP", "AVIF", "GIF", "TIFF", "BMP"):
        fmt = "PNG"
    if fmt == "JPEG" and img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    buf = io.BytesIO()
    kwargs = {}
    if fmt in ("JPEG", "WEBP", "AVIF"):
        kwargs["quality"] = quality
    if fmt in ("JPEG", "PNG"):
        kwargs["optimize"] = True
    try:
        img.save(buf, format=fmt, **kwargs)
    except Exception as exc:
        raise FileeError("This image could not be compressed.") from exc
    ext = {"JPEG": "jpg", "TIFF": "tiff"}.get(fmt, fmt.lower())
    return buf.getvalue(), ext


def resize_image(data: bytes, width: int = 0, height: int = 0, percent: int = 0) -> tuple[bytes, str]:
    from PIL import Image

    img = _open_image(data)
    width = int(width or 0)
    height = int(height or 0)
    percent = int(percent or 0)
    if percent > 0:
        new_w = max(1, int(img.width * percent / 100.0))
        new_h = max(1, int(img.height * percent / 100.0))
    elif width > 0 and height > 0:
        new_w, new_h = width, height
    elif width > 0:
        new_w = width
        new_h = max(1, int(img.height * width / float(img.width)))
    elif height > 0:
        new_h = height
        new_w = max(1, int(img.width * height / float(img.height)))
    else:
        raise FileeError("Enter a width, a height or a percentage to resize to.")
    if new_w > 10000 or new_h > 10000:
        raise FileeError("The requested size is too large (max 10000 px per side).")

    img = img.resize((new_w, new_h), Image.LANCZOS)
    fmt = (img.format or "PNG").upper()
    if fmt not in ("JPEG", "PNG", "WEBP", "AVIF", "GIF", "TIFF", "BMP"):
        fmt = "PNG"
    if fmt == "JPEG" and img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    buf = io.BytesIO()
    kwargs = {"quality": 90} if fmt in ("JPEG", "WEBP", "AVIF") else {}
    try:
        img.save(buf, format=fmt, **kwargs)
    except Exception as exc:
        raise FileeError("This image could not be resized.") from exc
    ext = {"JPEG": "jpg", "TIFF": "tiff"}.get(fmt, fmt.lower())
    return buf.getvalue(), ext


def image_to_ico(data: bytes, sizes: str = "16,32,48,64") -> bytes:
    from PIL import Image

    img = _open_image(data)
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    parsed = []
    for part in str(sizes or "16,32,48,64").split(","):
        part = part.strip()
        if part.isdigit():
            size = int(part)
            if 8 <= size <= 256:
                parsed.append((size, size))
    if not parsed:
        parsed = [(16, 16), (32, 32), (48, 48), (64, 64)]
    buf = io.BytesIO()
    img.save(buf, format="ICO", sizes=parsed)
    return buf.getvalue()


def svg_to_png(data: bytes, scale: float = 2.0) -> bytes:
    pymupdf = _pymupdf()
    scale = max(0.25, min(8.0, float(scale or 2.0)))
    try:
        doc = pymupdf.open(stream=data, filetype="svg")
    except Exception as exc:
        raise FileeError("That file is not a readable SVG.") from exc
    try:
        page = doc[0]
        pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
        return pix.tobytes("png")
    finally:
        doc.close()


def svg_to_pdf(data: bytes) -> bytes:
    pymupdf = _pymupdf()
    try:
        doc = pymupdf.open(stream=data, filetype="svg")
    except Exception as exc:
        raise FileeError("That file is not a readable SVG.") from exc
    try:
        return doc.convert_to_pdf()
    finally:
        doc.close()


# --------------------------------------------------------------------------- PDF → others
def pdf_to_txt(data: bytes) -> bytes:
    doc = _open_pdf(data)
    try:
        chunks = []
        for page in doc:
            chunks.append(page.get_text("text").rstrip())
        return ("\n\n".join(chunks).strip() + "\n").encode("utf-8")
    finally:
        doc.close()


def pdf_to_svg(data: bytes) -> tuple[bytes, str]:
    doc = _open_pdf(data)
    try:
        if doc.page_count == 1:
            return doc[0].get_svg_image().encode("utf-8"), "svg"
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for index, page in enumerate(doc, start=1):
                zf.writestr(f"page-{index:03d}.svg", page.get_svg_image())
        return buf.getvalue(), "zip"
    finally:
        doc.close()


def pdf_to_epub(data: bytes, title: str = "Document") -> bytes:
    doc = _open_pdf(data)
    title = (title or "Document").strip()[:120] or "Document"
    try:
        chapters = []
        for index, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            paragraphs = "".join(
                f"<p>{escape(line)}</p>" for line in text.splitlines() if line.strip()
            ) or "<p>&nbsp;</p>"
            chapters.append(
                f'<section id="p{index}"><h2>Page {index}</h2>{paragraphs}</section>'
            )
    finally:
        doc.close()

    book_id = "urn:uuid:openlovepdf-" + str(abs(hash(title)) % (10**12))
    chapter_files = []
    for index in range(len(chapters)):
        chapter_files.append(
            (
                f"OEBPS/chapter-{index + 1:03d}.xhtml",
                '<?xml version="1.0" encoding="utf-8"?>'
                '<!DOCTYPE html>'
                '<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="en" lang="en">'
                f"<head><title>{escape(title)} — Page {index + 1}</title>"
                '<link rel="stylesheet" type="text/css" href="style.css"/></head>'
                f"<body>{chapters[index]}</body></html>",
            )
        )

    manifest = "".join(
        f'<item id="ch{i + 1}" href="chapter-{i + 1:03d}.xhtml" media-type="application/xhtml+xml"/>'
        for i in range(len(chapters))
    )
    spine = "".join(f'<itemref idref="ch{i + 1}"/>' for i in range(len(chapters)))
    opf = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid">'
        '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
        f'<dc:identifier id="bookid">{escape(book_id)}</dc:identifier>'
        f"<dc:title>{escape(title)}</dc:title>"
        "<dc:language>en</dc:language>"
        '<meta property="dcterms:modified">2026-01-01T00:00:00Z</meta>'
        "</metadata>"
        f'<manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
        '<item id="css" href="style.css" media-type="text/css"/>'
        f"{manifest}</manifest><spine>{spine}</spine></package>"
    )
    nav = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<!DOCTYPE html>'
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="en">'
        f"<head><title>{escape(title)}</title></head><body>"
        '<nav epub:type="toc" id="toc"><h1>Contents</h1><ol>'
        + "".join(
            f'<li><a href="chapter-{i + 1:03d}.xhtml">Page {i + 1}</a></li>'
            for i in range(len(chapters))
        )
        + "</ol></nav></body></html>"
    )
    container = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
        '<rootfiles><rootfile full-path="OEBPS/content.opf" '
        'media-type="application/oebps-package+xml"/></rootfiles></container>'
    )
    css = "body{font-family:serif;line-height:1.5;margin:1em;}h2{color:#c026d3;}p{margin:0 0 .6em;}"

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        zf.writestr("META-INF/container.xml", container, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/content.opf", opf, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/nav.xhtml", nav, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/style.css", css, compress_type=zipfile.ZIP_DEFLATED)
        for name, body in chapter_files:
            zf.writestr(name, body, compress_type=zipfile.ZIP_DEFLATED)
    return buf.getvalue()


def pdf_to_cbz(data: bytes, dpi: int = 150) -> bytes:
    pymupdf = _pymupdf()
    doc = _open_pdf(data)
    dpi = max(72, min(300, int(dpi or 150)))
    try:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for index, page in enumerate(doc, start=1):
                pix = page.get_pixmap(dpi=dpi, alpha=False)
                zf.writestr(f"page-{index:03d}.jpg", pix.tobytes("jpg", jpg_quality=85))
        return buf.getvalue()
    finally:
        doc.close()


def pdf_to_grayscale(data: bytes, dpi: int = 150) -> bytes:
    pymupdf = _pymupdf()
    doc = _open_pdf(data)
    dpi = max(72, min(300, int(dpi or 150)))
    try:
        out = pymupdf.open()
        for page in doc:
            rect = page.rect
            pix = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY, alpha=False)
            new_page = out.new_page(width=rect.width, height=rect.height)
            new_page.insert_image(new_page.rect, stream=pix.tobytes("png"))
        return out.tobytes()
    finally:
        doc.close()


# --------------------------------------------------------------------------- e-books / markdown
def _epub_text(data: bytes) -> str:
    if not zipfile.is_zipfile(io.BytesIO(data)):
        raise FileeError("That file is not a readable EPUB.")
    from bs4 import BeautifulSoup

    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except Exception as exc:
        raise FileeError("That file is not a readable EPUB.") from exc
    with zf:
        names = [
            n
            for n in zf.namelist()
            if n.lower().endswith((".xhtml", ".html", ".htm", ".xml")) and "META-INF" not in n
        ]
        names.sort()
        parts = []
        for name in names:
            try:
                raw = zf.read(name)
            except Exception:
                continue
            soup = BeautifulSoup(raw, "lxml")
            for tag in soup(["script", "style"]):
                tag.decompose()
            text = soup.get_text("\n")
            text = re.sub(r"\n{3,}", "\n\n", text).strip()
            if text:
                parts.append(text)
    if not parts:
        raise FileeError("No readable text was found in this EPUB.")
    return "\n\n".join(parts)


def epub_to_txt(data: bytes) -> bytes:
    return (_epub_text(data) + "\n").encode("utf-8")


def epub_to_pdf(data: bytes) -> bytes:
    text = _epub_text(data)
    html = (
        f"<html><head><style>{_base_css()}</style></head><body>"
        + "".join(f"<p>{escape(line)}</p>" for line in text.splitlines() if line.strip())
        + "</body></html>"
    )
    return _html_to_pdf_bytes(html)


def markdown_to_html(data: bytes) -> bytes:
    import markdown as md_lib

    try:
        text = data.decode("utf-8", errors="replace")
    except Exception as exc:
        raise FileeError("That file is not readable text.") from exc
    body = md_lib.markdown(text, extensions=["tables", "fenced_code", "sane_lists", "nl2br"])
    html = (
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
        f"<title>Markdown</title><style>{_base_css()}</style></head>"
        f"<body>{body}</body></html>"
    )
    return html.encode("utf-8")


def markdown_to_pdf(data: bytes) -> bytes:
    import markdown as md_lib

    text = data.decode("utf-8", errors="replace")
    body = md_lib.markdown(text, extensions=["tables", "fenced_code", "sane_lists"])
    html = f"<html><head><style>{_base_css()}</style></head><body>{body}</body></html>"
    return _html_to_pdf_bytes(html)


# --------------------------------------------------------------------------- data formats
def _xml_to_obj(element):
    children = list(element)
    if not children:
        return (element.text or "").strip()
    result: dict = {}
    for child in children:
        value = _xml_to_obj(child)
        if child.tag in result:
            if not isinstance(result[child.tag], list):
                result[child.tag] = [result[child.tag]]
            result[child.tag].append(value)
        else:
            result[child.tag] = value
    if element.attrib:
        result["@attributes"] = dict(element.attrib)
    return result


def _obj_to_xml(obj, root_name: str = "root") -> str:
    def build(parent, key, value):
        if isinstance(value, dict):
            node = ET.SubElement(parent, key)
            for k, v in value.items():
                if k == "@attributes" and isinstance(v, dict):
                    node.attrib.update({str(a): str(b) for a, b in v.items()})
                else:
                    build(node, str(k), v)
        elif isinstance(value, list):
            for item in value:
                build(parent, key, item)
        else:
            node = ET.SubElement(parent, key)
            node.text = "" if value is None else str(value)

    root = ET.Element(root_name)
    if isinstance(obj, dict):
        for k, v in obj.items():
            build(root, str(k), v)
    elif isinstance(obj, list):
        for item in obj:
            build(root, "item", item)
    else:
        root.text = str(obj)
    return '<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(root, encoding="unicode")


def _toml_dump(obj, prefix: str = "") -> str:
    """Small TOML serializer for dict/list/scalar trees."""
    lines: list[str] = []
    scalars = {}
    tables = {}
    arrays_of_tables = {}
    for key, value in obj.items():
        if isinstance(value, dict):
            tables[key] = value
        elif isinstance(value, list) and value and all(isinstance(v, dict) for v in value):
            arrays_of_tables[key] = value
        else:
            scalars[key] = value

    def fmt(value):
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, (int, float)):
            return str(value)
        if isinstance(value, str):
            return json.dumps(value)
        if isinstance(value, list):
            return "[" + ", ".join(fmt(v) for v in value) + "]"
        if value is None:
            return '""'
        return json.dumps(str(value))

    for key, value in scalars.items():
        lines.append(f"{key} = {fmt(value)}")
    for key, table in tables.items():
        path = f"{prefix}{key}"
        lines.append("")
        lines.append(f"[{path}]")
        lines.append(_toml_dump(table, prefix=f"{path}.").strip("\n"))
    for key, items in arrays_of_tables.items():
        path = f"{prefix}{key}"
        for item in items:
            lines.append("")
            lines.append(f"[[{path}]]")
            lines.append(_toml_dump(item, prefix=f"{path}.").strip("\n"))
    return "\n".join(line for line in lines if line is not None)


def _parse_data(data: bytes, source: str):
    source = source.lower().lstrip(".")
    text = data.decode("utf-8-sig", errors="replace")
    if source == "json":
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise FileeError(f"Invalid JSON: {exc.msg} (line {exc.lineno}).") from exc
    if source in ("yaml", "yml"):
        import yaml

        try:
            return yaml.safe_load(text)
        except Exception as exc:
            raise FileeError("Invalid YAML.") from exc
    if source == "toml":
        try:
            return tomllib.loads(text)
        except Exception as exc:
            raise FileeError("Invalid TOML.") from exc
    if source == "csv":
        rows = list(csv.reader(io.StringIO(text)))
        if not rows:
            return []
        header = rows[0]
        return [dict(zip(header, row)) for row in rows[1:] if any(cell.strip() for cell in row)]
    if source == "xml":
        try:
            root = ET.fromstring(text)
        except ET.ParseError as exc:
            raise FileeError("Invalid XML.") from exc
        return {root.tag: _xml_to_obj(root)}
    raise FileeError("Unsupported source data format.")


def _serialize_data(obj, target: str) -> bytes:
    target = target.lower().lstrip(".")
    if target == "json":
        return json.dumps(obj, indent=2, ensure_ascii=False, default=str).encode("utf-8")
    if target in ("yaml", "yml"):
        import yaml

        return yaml.safe_dump(obj, sort_keys=False, allow_unicode=True, default_flow_style=False).encode("utf-8")
    if target == "toml":
        if not isinstance(obj, dict):
            raise FileeError("TOML needs a top-level table (a JSON object or mapping).")
        return _toml_dump(obj).encode("utf-8")
    if target == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        if isinstance(obj, list) and obj and isinstance(obj[0], dict):
            header = list(obj[0].keys())
            for row in obj[1:]:
                for key in row.keys():
                    if key not in header:
                        header.append(key)
            writer.writerow(header)
            for row in obj:
                writer.writerow([row.get(k, "") for k in header])
        elif isinstance(obj, dict):
            writer.writerow(["key", "value"])
            for key, value in obj.items():
                writer.writerow([key, json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else value])
        elif isinstance(obj, list):
            for row in obj:
                writer.writerow(row if isinstance(row, list) else [row])
        else:
            writer.writerow([obj])
        return buf.getvalue().encode("utf-8")
    if target == "xml":
        return _obj_to_xml(obj).encode("utf-8")
    raise FileeError("Unsupported target data format.")


def data_convert(data: bytes, source: str = "json", target: str = "yaml") -> bytes:
    obj = _parse_data(data, source)
    return _serialize_data(obj, target)


# --------------------------------------------------------------------------- subtitles
_TIME_RE = re.compile(
    r"(?P<h>\d{1,2}):(?P<m>\d{2}):(?P<s>\d{2})[.,](?P<ms>\d{1,3})"
)


def _to_ms(value: str) -> int:
    match = _TIME_RE.search(value)
    if not match:
        raise FileeError("Could not read a timestamp in the subtitle file.")
    ms = int(match.group("ms").ljust(3, "0"))
    return (
        int(match.group("h")) * 3600000
        + int(match.group("m")) * 60000
        + int(match.group("s")) * 1000
        + ms
    )


def _fmt_ms(ms: int, sep: str = ",") -> str:
    ms = max(0, int(ms))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, milli = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{milli:03d}"


def _parse_subtitles(text: str, source: str) -> list[tuple[int, int, str]]:
    source = source.lower().lstrip(".")
    cues: list[tuple[int, int, str]] = []
    if source in ("srt", "vtt", "webvtt"):
        blocks = re.split(r"\n\s*\n", text.replace("\r\n", "\n").replace("\r", "\n"))
        for block in blocks:
            lines = [line for line in block.split("\n") if line.strip() != ""]
            if not lines:
                continue
            if lines[0].strip().upper().startswith("WEBVTT"):
                lines = lines[1:]
            if not lines:
                continue
            time_idx = None
            for i, line in enumerate(lines):
                if "-->" in line:
                    time_idx = i
                    break
            if time_idx is None:
                continue
            left, _, right = lines[time_idx].partition("-->")
            start = _to_ms(left)
            end = _to_ms(right)
            body = "\n".join(lines[time_idx + 1 :]).strip()
            if body:
                cues.append((start, end, body))
        return cues
    if source == "ass":
        for line in text.replace("\r\n", "\n").split("\n"):
            if not line.startswith("Dialogue:"):
                continue
            parts = line.split(",", 9)
            if len(parts) < 10:
                continue
            start = _to_ms(parts[1])
            end = _to_ms(parts[2])
            body = re.sub(r"\{[^}]*\}", "", parts[9]).replace("\\N", "\n").strip()
            if body:
                cues.append((start, end, body))
        return cues
    raise FileeError("Unsupported subtitle format.")


def subtitle_convert(data: bytes, source: str = "srt", target: str = "vtt") -> bytes:
    text = data.decode("utf-8-sig", errors="replace")
    cues = _parse_subtitles(text, source)
    if not cues:
        raise FileeError("No subtitle cues were found in that file.")
    target = target.lower().lstrip(".")
    if target == "srt":
        out = []
        for i, (start, end, body) in enumerate(cues, start=1):
            out.append(f"{i}\n{_fmt_ms(start)} --> {_fmt_ms(end)}\n{body}\n")
        return "\n".join(out).encode("utf-8")
    if target == "vtt":
        out = ["WEBVTT", ""]
        for start, end, body in cues:
            out.append(f"{_fmt_ms(start, '.')} --> {_fmt_ms(end, '.')}")
            out.append(body)
            out.append("")
        return "\n".join(out).encode("utf-8")
    if target == "ass":
        header = (
            "[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\n\n"
            "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
            "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, "
            "Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            "Style: Default,Arial,48,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,2,0,2,10,10,10,1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
        )
        lines = []
        for start, end, body in cues:
            body_ass = body.replace("\n", "\\N")
            lines.append(
                f"Dialogue: 0,{_fmt_ms(start, '.')[:-4]},{_fmt_ms(end, '.')[:-4]},Default,,0,0,0,,{body_ass}"
            )
        return (header + "\n".join(lines) + "\n").encode("utf-8")
    raise FileeError("Unsupported subtitle target format.")


# --------------------------------------------------------------------------- spreadsheets
def csv_to_excel(data: bytes) -> bytes:
    from openpyxl import Workbook

    text = data.decode("utf-8-sig", errors="replace")
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        raise FileeError("That CSV file is empty.")
    wb = Workbook()
    ws = wb.active
    ws.title = "Sheet1"
    for row in rows[:100000]:
        ws.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def excel_to_csv(data: bytes) -> bytes:
    from openpyxl import load_workbook

    try:
        wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    except Exception as exc:
        raise FileeError("That file is not a readable Excel workbook.") from exc
    try:
        ws = wb.active
        buf = io.StringIO()
        writer = csv.writer(buf)
        for row in ws.iter_rows(values_only=True):
            writer.writerow(["" if cell is None else cell for cell in row])
        return buf.getvalue().encode("utf-8")
    finally:
        wb.close()


# --------------------------------------------------------------------------- archives
ARCHIVE_TARGETS = ("zip", "tar", "tar.gz", "tar.bz2", "tar.xz")


def _read_archive(data: bytes) -> list[tuple[str, bytes]]:
    members: list[tuple[str, bytes]] = []
    total = 0
    if zipfile.is_zipfile(io.BytesIO(data)):
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            infos = zf.infolist()
            if len(infos) > MAX_ARCHIVE_MEMBERS:
                raise FileeError("This archive has too many files.")
            for info in infos:
                if info.is_dir():
                    continue
                total += info.file_size
                if total > MAX_ARCHIVE_UNCOMPRESSED:
                    raise FileeError("This archive is too large to extract.")
                members.append((info.filename, zf.read(info)))
        return members
    try:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:*") as tf:
            for member in tf.getmembers():
                if not member.isfile():
                    continue
                if len(members) >= MAX_ARCHIVE_MEMBERS:
                    raise FileeError("This archive has too many files.")
                total += member.size
                if total > MAX_ARCHIVE_UNCOMPRESSED:
                    raise FileeError("This archive is too large to extract.")
                handle = tf.extractfile(member)
                if handle is None:
                    continue
                members.append((member.name, handle.read()))
        return members
    except FileeError:
        raise
    except Exception as exc:
        raise FileeError("That file is not a readable ZIP or TAR archive.") from exc


def archive_convert(data: bytes, target: str = "zip") -> bytes:
    target = (target or "zip").lower().lstrip(".")
    if target not in ARCHIVE_TARGETS:
        raise FileeError("Unsupported archive target.")
    members = _read_archive(data)
    if not members:
        raise FileeError("That archive is empty.")
    buf = io.BytesIO()
    if target == "zip":
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for name, body in members:
                zf.writestr(_safe_name(name, "file"), body)
        return buf.getvalue()
    mode = {"tar": "w", "tar.gz": "w:gz", "tar.bz2": "w:bz2", "tar.xz": "w:xz"}[target]
    with tarfile.open(fileobj=buf, mode=mode) as tf:
        for name, body in members:
            info = tarfile.TarInfo(name=_safe_name(name, "file"))
            info.size = len(body)
            tf.addfile(info, io.BytesIO(body))
    return buf.getvalue()


def create_zip(files: list[tuple[str, bytes]]) -> bytes:
    if not files:
        raise FileeError("Add at least one file to build a ZIP.")
    buf = io.BytesIO()
    used: dict[str, int] = {}
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, body in files:
            clean = _safe_name(name, "file")
            if clean in used:
                used[clean] += 1
                stem, _, ext = clean.rpartition(".")
                clean = f"{stem}-{used[clean]}.{ext}" if stem else f"{clean}-{used[clean]}"
            else:
                used[clean] = 0
            zf.writestr(clean, body)
    return buf.getvalue()


# --------------------------------------------------------------------------- fonts
FONT_TARGETS = ("ttf", "otf", "woff", "woff2")


def font_convert(data: bytes, target: str = "woff2") -> bytes:
    from fontTools.ttLib import TTFont

    target = (target or "woff2").lower().lstrip(".")
    if target not in FONT_TARGETS:
        raise FileeError("Unsupported font target format.")
    try:
        font = TTFont(io.BytesIO(data))
    except Exception as exc:
        raise FileeError("That file is not a readable TTF, OTF, WOFF or WOFF2 font.") from exc
    try:
        if target == "woff2":
            font.flavor = "woff2"
        elif target == "woff":
            font.flavor = "woff"
        else:
            font.flavor = None
        buf = io.BytesIO()
        font.save(buf)
        return buf.getvalue()
    except Exception as exc:
        raise FileeError(f"This font could not be converted to {target.upper()}.") from exc
    finally:
        try:
            font.close()
        except Exception:
            pass
