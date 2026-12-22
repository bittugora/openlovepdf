"""Competitor-gap tools engine for OpenLovePDF.

Every function here takes bytes and returns bytes (or ``(bytes, ext)``) so the
tools stay in-memory, testable and free of temp files. The set covers the
capabilities the competitor scan found missing from the 81-tool catalogue:
PDF editing (page numbers, watermark, sign, redact, flatten, resize, compare,
extract, n-up, overlay, metadata, header/footer), image extras, generators and
text utilities.

Built on libraries the project already ships: PyMuPDF, Pillow, reportlab,
openpyxl, difflib and the standard library.
"""

from __future__ import annotations

import csv
import difflib
import io
import json
import re
import secrets
import string
import zipfile
from html import escape

from .filee_ops import (
    FileeError,
    _base_css,
    _html_to_pdf_bytes,
    _open_image,
    _open_pdf,
    _pymupdf,
    _safe_name,
)

MAX_PAGES = 300


# --------------------------------------------------------------------------- helpers
def _rgb(color: str, default=(0.88, 0.11, 0.28)):
    color = (color or "").strip().lstrip("#")
    if len(color) == 3:
        color = "".join(c * 2 for c in color)
    if len(color) != 6:
        return default
    try:
        return tuple(int(color[i : i + 2], 16) / 255.0 for i in (0, 2, 4))
    except ValueError:
        return default


def _parse_ranges(spec: str, total: int) -> list[int]:
    """Parse '1-3,5,8-10' into zero-based page indexes, clamped to the document."""
    spec = (spec or "").strip()
    if not spec:
        return list(range(total))
    out: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, _, b = part.partition("-")
            try:
                start, end = int(a), int(b)
            except ValueError as exc:
                raise FileeError(f"“{part}” is not a valid page range.") from exc
            if start > end:
                start, end = end, start
            for n in range(start, end + 1):
                if 1 <= n <= total and (n - 1) not in out:
                    out.append(n - 1)
        else:
            try:
                n = int(part)
            except ValueError as exc:
                raise FileeError(f"“{part}” is not a valid page number.") from exc
            if 1 <= n <= total and (n - 1) not in out:
                out.append(n - 1)
    if not out:
        raise FileeError(f"No valid pages in “{spec}”. This PDF has {total} page(s).")
    return out


def _save(doc) -> bytes:
    buf = io.BytesIO()
    doc.save(buf, garbage=3, deflate=True)
    return buf.getvalue()


def _text_color_name(color: str) -> tuple:
    return _rgb(color, default=(0.88, 0.11, 0.28))


# --------------------------------------------------------------------------- page numbers
POSITIONS = {
    "bottom-center": (0.5, 0.94, 1),
    "bottom-right": (0.94, 0.94, 2),
    "bottom-left": (0.06, 0.94, 0),
    "top-center": (0.5, 0.06, 1),
    "top-right": (0.94, 0.06, 2),
    "top-left": (0.06, 0.06, 0),
}


def add_page_numbers(
    data: bytes,
    position: str = "bottom-center",
    start: int = 1,
    fmt: str = "{n}",
    fontsize: float = 11,
    margin: float = 28,
    color: str = "#16121f",
) -> bytes:
    doc = _open_pdf(data)
    try:
        total = doc.page_count
        pos = POSITIONS.get(position, POSITIONS["bottom-center"])
        fontsize = max(6.0, min(48.0, float(fontsize or 11)))
        rgb = _text_color_name(color)
        for index, page in enumerate(doc):
            number = start + index
            label = (fmt or "{n}").replace("{n}", str(number)).replace("{total}", str(total))
            if not label:
                continue
            width = page.rect.width
            height = page.rect.height
            text_w = _pymupdf().get_text_length(label, fontname="helv", fontsize=fontsize)
            if pos[2] == 1:
                x = (width - text_w) / 2
            elif pos[2] == 2:
                x = width - margin - text_w
            else:
                x = margin
            y = margin + fontsize if pos[1] < 0.5 else height - margin
            page.insert_text((x, y), label, fontsize=fontsize, color=rgb)
        return _save(doc)
    finally:
        doc.close()


# --------------------------------------------------------------------------- watermark
def add_watermark(
    data: bytes,
    text: str = "CONFIDENTIAL",
    opacity: float = 0.18,
    angle: float = 45,
    fontsize: float = 64,
    color: str = "#e11d48",
    position: str = "center",
    pages: str = "",
) -> bytes:
    doc = _open_pdf(data)
    try:
        text = (text or "").strip()
        if not text:
            raise FileeError("Enter the watermark text.")
        opacity = max(0.02, min(1.0, float(opacity or 0.18)))
        angle = float(angle or 45)
        fontsize = max(8.0, min(240.0, float(fontsize or 64)))
        rgb = _text_color_name(color)
        selected = _parse_ranges(pages, doc.page_count) if pages.strip() else list(range(doc.page_count))
        pymupdf = _pymupdf()
        for index in selected:
            page = doc[index]
            width, height = page.rect.width, page.rect.height
            # Scale the watermark so long text still fits across the page.
            text_w = pymupdf.get_text_length(text, fontname="helv", fontsize=fontsize)
            if text_w > width * 0.92:
                fontsize = max(8.0, fontsize * (width * 0.92) / text_w)
                text_w = pymupdf.get_text_length(text, fontname="helv", fontsize=fontsize)
            if position == "tile":
                step_x = max(text_w + 40, width / 3)
                step_y = max(fontsize * 2.4, height / 5)
                y = step_y / 2
                while y < height:
                    x = 0.0
                    while x < width:
                        page.insert_text(
                            (x, y), text, fontsize=fontsize, color=rgb, fill_opacity=opacity,
                            morph=(pymupdf.Point(x + text_w / 2, y), pymupdf.Matrix(angle)),
                        )
                        x += step_x
                    y += step_y
            else:
                cx, cy = width / 2, height / 2
                x = cx - text_w / 2
                y = cy + fontsize / 3
                page.insert_text(
                    (x, y), text, fontsize=fontsize, color=rgb, fill_opacity=opacity,
                    morph=(pymupdf.Point(cx, cy), pymupdf.Matrix(angle)),
                )
        return _save(doc)
    finally:
        doc.close()


# --------------------------------------------------------------------------- sign
def sign_pdf(
    pdf_bytes: bytes,
    signature_bytes: bytes,
    page_spec: str = "last",
    width_frac: float = 0.28,
    x_frac: float = 0.62,
    y_frac: float = 0.78,
) -> bytes:
    doc = _open_pdf(pdf_bytes)
    try:
        # Validate the signature image before touching the document.
        img = _open_image(signature_bytes)
        img_w, img_h = img.size
        if img_w <= 0 or img_h <= 0:
            raise FileeError("The signature image is empty.")
        width_frac = max(0.05, min(0.9, float(width_frac or 0.28)))
        x_frac = max(0.0, min(0.95, float(x_frac or 0.62)))
        y_frac = max(0.0, min(0.95, float(y_frac or 0.78)))
        total = doc.page_count
        if page_spec == "all":
            targets = list(range(total))
        elif page_spec == "first":
            targets = [0]
        else:
            targets = [total - 1]
        for index in targets:
            page = doc[index]
            pw, ph = page.rect.width, page.rect.height
            w = pw * width_frac
            h = w * (img_h / float(img_w))
            x = pw * x_frac
            y = ph * y_frac
            if x + w > pw:
                x = max(0.0, pw - w)
            if y + h > ph:
                y = max(0.0, ph - h)
            page.insert_image(
                _pymupdf().Rect(x, y, x + w, y + h),
                stream=signature_bytes,
                overlay=True,
                keep_proportion=True,
            )
        return _save(doc)
    finally:
        doc.close()


# --------------------------------------------------------------------------- redact
def redact_pdf(data: bytes, terms: str = "", color: str = "#000000") -> bytes:
    terms_list = [t.strip() for t in re.split(r"[,\n]", terms or "") if t.strip()]
    if not terms_list:
        raise FileeError("Enter at least one word or phrase to redact.")
    doc = _open_pdf(data)
    try:
        rgb = _text_color_name(color)
        hits = 0
        for page in doc:
            for term in terms_list:
                for rect in page.search_for(term):
                    page.add_redact_annot(rect, fill=rgb)
                    hits += 1
            page.apply_redactions()
        if hits == 0:
            raise FileeError("None of those terms were found in the PDF.")
        return _save(doc)
    finally:
        doc.close()


# --------------------------------------------------------------------------- flatten
def flatten_pdf(data: bytes, dpi: int = 150) -> bytes:
    pymupdf = _pymupdf()
    doc = _open_pdf(data)
    dpi = max(72, min(300, int(dpi or 150)))
    try:
        out = pymupdf.open()
        for page in doc:
            rect = page.rect
            pix = page.get_pixmap(dpi=dpi, alpha=False)
            new_page = out.new_page(width=rect.width, height=rect.height)
            new_page.insert_image(new_page.rect, stream=pix.tobytes("png"))
        return out.tobytes()
    finally:
        doc.close()


# --------------------------------------------------------------------------- resize
PAGE_SIZES = {
    "a4": (595.0, 842.0),
    "a3": (842.0, 1191.0),
    "a5": (420.0, 595.0),
    "letter": (612.0, 792.0),
    "legal": (612.0, 1008.0),
}


def resize_pdf(data: bytes, size: str = "a4", orientation: str = "auto") -> bytes:
    pymupdf = _pymupdf()
    doc = _open_pdf(data)
    try:
        size = (size or "a4").lower()
        if size not in PAGE_SIZES:
            raise FileeError("Choose A4, A3, A5, Letter or Legal.")
        tw, th = PAGE_SIZES[size]
        out = pymupdf.open()
        for page in doc:
            pw, ph = page.rect.width, page.rect.height
            w, h = (th, tw) if (orientation == "landscape" or (orientation == "auto" and pw > ph)) else (tw, th)
            new_page = out.new_page(width=w, height=h)
            scale = min(w / pw, h / ph)
            dw, dh = pw * scale, ph * scale
            x0 = (w - dw) / 2
            y0 = (h - dh) / 2
            new_page.show_pdf_page(pymupdf.Rect(x0, y0, x0 + dw, y0 + dh), doc, page.number)
        return out.tobytes()
    finally:
        doc.close()


# --------------------------------------------------------------------------- compare
def compare_pdf(first: bytes, second: bytes) -> bytes:
    doc_a = _open_pdf(first)
    doc_b = _open_pdf(second)
    try:
        pages_a = [p.get_text("text") for p in doc_a]
        pages_b = [p.get_text("text") for p in doc_b]
    finally:
        doc_a.close()
        doc_b.close()
    total = max(len(pages_a), len(pages_b))
    rows = []
    changes = 0
    for i in range(total):
        a = (pages_a[i] if i < len(pages_a) else "").splitlines()
        b = (pages_b[i] if i < len(pages_b) else "").splitlines()
        diff = list(difflib.unified_diff(a, b, lineterm="", n=1))
        if not diff:
            continue
        changes += 1
        body = []
        for line in diff:
            if line.startswith(("---", "+++", "@@")):
                continue
            cls = "add" if line.startswith("+") else "del" if line.startswith("-") else "ctx"
            body.append(f'<div class="{cls}">{escape(line[:400])}</div>')
        rows.append(f"<h2>Page {i + 1}</h2>" + "".join(body))
    if not rows:
        rows.append("<p>No text differences were found between the two PDFs.</p>")
    html = (
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
        "<title>PDF comparison</title><style>"
        + _base_css()
        + "body{font-family:Helvetica,Arial,sans-serif;margin:28px;}"
        "h1{color:#e11d48;}h2{font-size:14pt;margin:18px 0 6px;}"
        ".add{color:#047857;background:#ecfdf5;padding:2px 6px;}"
        ".del{color:#be123c;background:#fff1f2;padding:2px 6px;}"
        ".ctx{color:#6b6478;padding:2px 6px;}"
        "</style></head><body>"
        f"<h1>PDF comparison</h1><p>{changes} page(s) differ.</p>"
        + "".join(rows)
        + "</body></html>"
    )
    return html.encode("utf-8")


# --------------------------------------------------------------------------- extract pages
def extract_pages(data: bytes, ranges: str = "") -> bytes:
    pymupdf = _pymupdf()
    doc = _open_pdf(data)
    try:
        indexes = _parse_ranges(ranges, doc.page_count)
        out = pymupdf.open()
        for index in indexes:
            out.insert_pdf(doc, from_page=index, to_page=index)
        return out.tobytes()
    finally:
        doc.close()


# --------------------------------------------------------------------------- extract images
def extract_images(data: bytes) -> bytes:
    doc = _open_pdf(data)
    try:
        buf = io.BytesIO()
        count = 0
        seen = set()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for page in doc:
                for img in page.get_images(full=True):
                    xref = img[0]
                    if xref in seen:
                        continue
                    seen.add(xref)
                    try:
                        info = doc.extract_image(xref)
                    except Exception:
                        continue
                    if not info or not info.get("image"):
                        continue
                    ext = info.get("ext", "png")
                    if ext not in ("png", "jpg", "jpeg", "webp", "bmp", "gif", "tiff"):
                        ext = "png"
                    count += 1
                    zf.writestr(f"image-{count:03d}.{ext}", info["image"])
        if count == 0:
            raise FileeError("No embedded images were found in this PDF.")
        return buf.getvalue()
    finally:
        doc.close()


# --------------------------------------------------------------------------- reverse
def reverse_pdf(data: bytes) -> bytes:
    pymupdf = _pymupdf()
    doc = _open_pdf(data)
    try:
        out = pymupdf.open()
        for index in range(doc.page_count - 1, -1, -1):
            out.insert_pdf(doc, from_page=index, to_page=index)
        return out.tobytes()
    finally:
        doc.close()


# --------------------------------------------------------------------------- n-up
def n_up_pdf(data: bytes, per_sheet: int = 4) -> bytes:
    pymupdf = _pymupdf()
    doc = _open_pdf(data)
    try:
        per_sheet = int(per_sheet or 4)
        grid = {2: (2, 1), 4: (2, 2), 6: (2, 3), 9: (3, 3)}.get(per_sheet)
        if not grid:
            raise FileeError("Choose 2, 4, 6 or 9 pages per sheet.")
        cols, rows = grid
        out = pymupdf.open()
        pages = list(range(doc.page_count))
        for start in range(0, len(pages), per_sheet):
            chunk = pages[start : start + per_sheet]
            first = doc[chunk[0]]
            pw, ph = first.rect.width, first.rect.height
            sheet = out.new_page(width=pw, height=ph)
            cell_w, cell_h = pw / cols, ph / rows
            for slot, page_index in enumerate(chunk):
                r, c = divmod(slot, cols)
                rect = pymupdf.Rect(c * cell_w, r * cell_h, (c + 1) * cell_w, (r + 1) * cell_h)
                sheet.show_pdf_page(rect, doc, page_index)
        return out.tobytes()
    finally:
        doc.close()


# --------------------------------------------------------------------------- overlay
def overlay_pdf(base: bytes, overlay: bytes, mode: str = "overlay") -> bytes:
    pymupdf = _pymupdf()
    doc_a = _open_pdf(base)
    doc_b = _open_pdf(overlay)
    try:
        out = pymupdf.open()
        out.insert_pdf(doc_a)
        for page in out:
            src_index = min(page.number, doc_b.page_count - 1)
            page.show_pdf_page(page.rect, doc_b, src_index, overlay=(mode != "under"))
        return out.tobytes()
    finally:
        doc_a.close()
        doc_b.close()


# --------------------------------------------------------------------------- metadata
def edit_metadata(
    data: bytes,
    title: str = "",
    author: str = "",
    subject: str = "",
    keywords: str = "",
    creator: str = "",
) -> bytes:
    doc = _open_pdf(data)
    try:
        meta = doc.metadata or {}
        doc.set_metadata(
            {
                "title": title or meta.get("title", ""),
                "author": author or meta.get("author", ""),
                "subject": subject or meta.get("subject", ""),
                "keywords": keywords or meta.get("keywords", ""),
                "creator": creator or meta.get("creator", ""),
                "producer": meta.get("producer", "OpenLovePDF"),
            }
        )
        return _save(doc)
    finally:
        doc.close()


# --------------------------------------------------------------------------- header/footer
def header_footer(
    data: bytes,
    header: str = "",
    footer: str = "",
    fontsize: float = 10,
    margin: float = 24,
    color: str = "#16121f",
) -> bytes:
    doc = _open_pdf(data)
    try:
        if not (header or footer):
            raise FileeError("Enter a header or a footer text.")
        fontsize = max(6.0, min(36.0, float(fontsize or 10)))
        rgb = _text_color_name(color)
        total = doc.page_count
        for index, page in enumerate(doc):
            number = index + 1
            width, height = page.rect.width, page.rect.height
            for text, is_header in ((header, True), (footer, False)):
                if not text:
                    continue
                label = text.replace("{page}", str(number)).replace("{total}", str(total))
                tw = _pymupdf().get_text_length(label, fontname="helv", fontsize=fontsize)
                x = max(4.0, (width - tw) / 2)
                y = margin + fontsize if is_header else height - margin
                page.insert_text((x, y), label, fontsize=fontsize, color=rgb)
        return _save(doc)
    finally:
        doc.close()


# --------------------------------------------------------------------------- pdf to gif
def pdf_to_gif(data: bytes, dpi: int = 96, duration: int = 800) -> bytes:
    from PIL import Image

    doc = _open_pdf(data)
    dpi = max(48, min(200, int(dpi or 96)))
    duration = max(100, min(5000, int(duration or 800)))
    try:
        frames = []
        for page in doc:
            pix = page.get_pixmap(dpi=dpi, alpha=False)
            frames.append(Image.open(io.BytesIO(pix.tobytes("png"))).convert("P", palette=Image.Palette.ADAPTIVE))
        if not frames:
            raise FileeError("This PDF has no pages.")
        buf = io.BytesIO()
        frames[0].save(buf, format="GIF", save_all=True, append_images=frames[1:], duration=duration, loop=0)
        return buf.getvalue()
    finally:
        doc.close()


# --------------------------------------------------------------------------- summarize (extractive)
_WORD_RE = re.compile(r"[A-Za-z0-9']+")


def summarize_pdf(data: bytes, sentences: int = 5, fmt: str = "pdf") -> tuple[bytes, str]:
    doc = _open_pdf(data)
    try:
        text = "\n".join(page.get_text("text") for page in doc)
    finally:
        doc.close()
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        raise FileeError("No readable text was found in this PDF.")
    parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.strip()) > 20]
    if not parts:
        parts = [text[:400]]
    freq: dict[str, int] = {}
    for word in _WORD_RE.findall(text.lower()):
        if len(word) > 3:
            freq[word] = freq.get(word, 0) + 1
    scored = []
    for i, sentence in enumerate(parts):
        words = _WORD_RE.findall(sentence.lower())
        score = sum(freq.get(w, 0) for w in words) / (len(words) + 1)
        scored.append((score, i, sentence))
    count = max(1, min(30, int(sentences or 5)))
    top = sorted(scored, key=lambda x: -x[0])[:count]
    top.sort(key=lambda x: x[1])
    summary = " ".join(s for _, _, s in top)
    if (fmt or "pdf").lower() == "txt":
        return (summary + "\n").encode("utf-8"), "txt"
    html = (
        f"<html><head><style>{_base_css()}</style></head><body>"
        "<h1>Extractive summary</h1>"
        f"<p>{escape(summary)}</p>"
        "<p><em>Generated by selecting the highest-scoring sentences from the document text.</em></p>"
        "</body></html>"
    )
    return _html_to_pdf_bytes(html), "pdf"


# --------------------------------------------------------------------------- text to pdf
def txt_to_pdf(data: bytes) -> bytes:
    text = data.decode("utf-8-sig", errors="replace")
    if not text.strip():
        raise FileeError("That text file is empty.")
    paragraphs = "".join(
        f"<p>{escape(line)}</p>" for line in text.splitlines() if line.strip()
    )
    html = f"<html><head><style>{_base_css()}</style></head><body>{paragraphs}</body></html>"
    return _html_to_pdf_bytes(html)


# --------------------------------------------------------------------------- csv to pdf
def csv_to_pdf(data: bytes) -> bytes:
    text = data.decode("utf-8-sig", errors="replace")
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        raise FileeError("That CSV file is empty.")
    head = rows[0]
    body = rows[1:]
    table = "<table><thead><tr>" + "".join(f"<th>{escape(c)}</th>" for c in head) + "</tr></thead><tbody>"
    for row in body[:2000]:
        table += "<tr>" + "".join(f"<td>{escape(c)}</td>" for c in row) + "</tr>"
    table += "</tbody></table>"
    html = f"<html><head><style>{_base_css()}</style></head><body>{table}</body></html>"
    return _html_to_pdf_bytes(html)


# --------------------------------------------------------------------------- excel <-> json
def excel_to_json(data: bytes) -> bytes:
    from openpyxl import load_workbook

    try:
        wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    except Exception as exc:
        raise FileeError("That file is not a readable Excel workbook.") from exc
    try:
        ws = wb.active
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            raise FileeError("That workbook is empty.")
        header = [str(c) if c is not None else f"col{i + 1}" for i, c in enumerate(rows[0])]
        out = []
        for row in rows[1:]:
            if row is None or all(c is None for c in row):
                continue
            out.append({header[i] if i < len(header) else f"col{i + 1}": (row[i] if i < len(row) else None) for i in range(len(header))})
        return json.dumps(out, indent=2, ensure_ascii=False, default=str).encode("utf-8")
    finally:
        wb.close()


def json_to_excel(data: bytes) -> bytes:
    from openpyxl import Workbook

    try:
        obj = json.loads(data.decode("utf-8-sig", errors="replace"))
    except json.JSONDecodeError as exc:
        raise FileeError(f"Invalid JSON: {exc.msg} (line {exc.lineno}).") from exc
    wb = Workbook()
    ws = wb.active
    ws.title = "Sheet1"
    if isinstance(obj, list) and obj and isinstance(obj[0], dict):
        keys: list[str] = []
        for row in obj:
            for k in row.keys():
                if k not in keys:
                    keys.append(k)
        ws.append(keys)
        for row in obj:
            ws.append([row.get(k, "") if not isinstance(row.get(k), (dict, list)) else json.dumps(row.get(k)) for k in keys])
    elif isinstance(obj, dict):
        ws.append(["key", "value"])
        for k, v in obj.items():
            ws.append([k, v if not isinstance(v, (dict, list)) else json.dumps(v)])
    elif isinstance(obj, list):
        for row in obj:
            ws.append(row if isinstance(row, list) else [row])
    else:
        ws.append([obj])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# --------------------------------------------------------------------------- image extras
def rotate_image(data: bytes, angle: int = 90, flip: str = "none") -> tuple[bytes, str]:
    from PIL import Image

    img = _open_image(data)
    angle = int(angle or 0) % 360
    if angle:
        img = img.rotate(-angle, expand=True)
    if flip == "horizontal":
        img = img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    elif flip == "vertical":
        img = img.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    fmt = (img.format or "PNG").upper()
    if fmt not in ("JPEG", "PNG", "WEBP", "AVIF", "GIF", "TIFF", "BMP"):
        fmt = "PNG"
    if fmt == "JPEG" and img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format=fmt, **({"quality": 92} if fmt in ("JPEG", "WEBP", "AVIF") else {}))
    ext = {"JPEG": "jpg", "TIFF": "tiff"}.get(fmt, fmt.lower())
    return buf.getvalue(), ext


def crop_image(
    data: bytes,
    left: float = 0,
    top: float = 0,
    right: float = 0,
    bottom: float = 0,
    shape: str = "rect",
) -> tuple[bytes, str]:
    from PIL import Image, ImageDraw

    img = _open_image(data)
    w, h = img.size
    left = max(0.0, min(45.0, float(left or 0))) / 100.0
    top = max(0.0, min(45.0, float(top or 0))) / 100.0
    right = max(0.0, min(45.0, float(right or 0))) / 100.0
    bottom = max(0.0, min(45.0, float(bottom or 0))) / 100.0
    box = (int(w * left), int(h * top), int(w * (1 - right)), int(h * (1 - bottom)))
    if box[2] - box[0] < 2 or box[3] - box[1] < 2:
        raise FileeError("The crop is too small. Reduce the crop percentages.")
    img = img.crop(box)
    if shape == "circle":
        img = img.convert("RGBA")
        size = min(img.size)
        img = img.crop(((img.width - size) // 2, (img.height - size) // 2, (img.width + size) // 2, (img.height + size) // 2))
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
        img.putalpha(mask)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue(), "png"
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue(), "png"


def image_merge(files: list[tuple[str, bytes]], direction: str = "horizontal", gap: int = 12) -> bytes:
    from PIL import Image

    if len(files) < 2:
        raise FileeError("Choose at least two images to merge.")
    images = [_open_image(data).convert("RGBA") for _, data in files[:30]]
    gap = max(0, min(200, int(gap or 0)))
    if direction == "vertical":
        width = max(i.width for i in images)
        height = sum(i.height for i in images) + gap * (len(images) - 1)
        canvas = Image.new("RGBA", (width, height), (255, 255, 255, 0))
        y = 0
        for img in images:
            canvas.paste(img, ((width - img.width) // 2, y), img)
            y += img.height + gap
    else:
        width = sum(i.width for i in images) + gap * (len(images) - 1)
        height = max(i.height for i in images)
        canvas = Image.new("RGBA", (width, height), (255, 255, 255, 0))
        x = 0
        for img in images:
            canvas.paste(img, (x, (height - img.height) // 2), img)
            x += img.width + gap
    buf = io.BytesIO()
    canvas.save(buf, format="PNG")
    return buf.getvalue()


def image_to_grayscale(data: bytes) -> tuple[bytes, str]:
    img = _open_image(data).convert("L")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue(), "png"


def gif_to_images(data: bytes) -> bytes:
    from PIL import Image

    try:
        img = Image.open(io.BytesIO(data))
    except Exception as exc:
        raise FileeError("That file is not a readable GIF.") from exc
    if not getattr(img, "is_animated", False):
        raise FileeError("That GIF has only one frame.")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for i in range(min(img.n_frames, 300)):
            img.seek(i)
            frame = img.convert("RGBA")
            out = io.BytesIO()
            frame.save(out, format="PNG")
            zf.writestr(f"frame-{i + 1:03d}.png", out.getvalue())
    return buf.getvalue()


def images_to_gif(files: list[tuple[str, bytes]], duration: int = 500, max_width: int = 480) -> bytes:
    from PIL import Image

    if len(files) < 2:
        raise FileeError("Choose at least two images to build a GIF.")
    duration = max(50, min(5000, int(duration or 500)))
    max_width = max(64, min(2000, int(max_width or 480)))
    frames = []
    for _, data in files[:120]:
        img = _open_image(data).convert("RGB")
        if img.width > max_width:
            ratio = max_width / float(img.width)
            img = img.resize((max_width, max(1, int(img.height * ratio))), Image.LANCZOS)
        frames.append(img.convert("P", palette=Image.Palette.ADAPTIVE))
    buf = io.BytesIO()
    frames[0].save(buf, format="GIF", save_all=True, append_images=frames[1:], duration=duration, loop=0)
    return buf.getvalue()


def color_extractor(data: bytes, count: int = 8) -> bytes:
    img = _open_image(data).convert("RGB")
    count = max(2, min(24, int(count or 8)))
    small = img.resize((160, 160))
    quant = small.quantize(colors=count, method=2)
    palette = quant.getpalette()[: count * 3]
    colors = []
    for i in range(0, len(palette), 3):
        r, g, b = palette[i : i + 3]
        colors.append({"hex": f"#{r:02x}{g:02x}{b:02x}", "rgb": [r, g, b]})
    return json.dumps({"colors": colors}, indent=2).encode("utf-8")


def watermark_image(data: bytes, text: str = "OpenLovePDF", opacity: float = 0.35, position: str = "bottom-right") -> tuple[bytes, str]:
    from PIL import Image, ImageDraw, ImageFont

    img = _open_image(data).convert("RGBA")
    text = (text or "").strip()
    if not text:
        raise FileeError("Enter the watermark text.")
    opacity = max(0.05, min(1.0, float(opacity or 0.35)))
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font_size = max(14, int(img.width * 0.045))
    font = None
    for path in (
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ):
        try:
            font = ImageFont.truetype(path, font_size)
            break
        except Exception:
            continue
    if font is None:
        font = ImageFont.load_default()
    box = draw.textbbox((0, 0), text, font=font)
    tw, th = box[2] - box[0], box[3] - box[1]
    pad = int(img.width * 0.03)
    if position == "center":
        x, y = (img.width - tw) // 2, (img.height - th) // 2
    elif position == "bottom-left":
        x, y = pad, img.height - th - pad
    elif position == "top-right":
        x, y = img.width - tw - pad, pad
    elif position == "top-left":
        x, y = pad, pad
    else:
        x, y = img.width - tw - pad, img.height - th - pad
    draw.text((x, y), text, font=font, fill=(255, 255, 255, int(255 * opacity)), stroke_width=2, stroke_fill=(0, 0, 0, int(255 * opacity)))
    out = Image.alpha_composite(img, overlay).convert("RGB")
    buf = io.BytesIO()
    out.save(buf, format="PNG")
    return buf.getvalue(), "png"


def passport_photo(data: bytes, size: str = "2x2in") -> tuple[bytes, str]:
    from PIL import Image

    img = _open_image(data).convert("RGB")
    dims = {"2x2in": (600, 600), "35x45mm": (413, 531), "1x1in": (300, 300), "33x48mm": (390, 567)}
    target = dims.get(size, dims["2x2in"])
    tw, th = target
    # centre-crop to the target aspect ratio, then resize
    src_ratio = img.width / float(img.height)
    tgt_ratio = tw / float(th)
    if src_ratio > tgt_ratio:
        new_w = int(img.height * tgt_ratio)
        left = (img.width - new_w) // 2
        img = img.crop((left, 0, left + new_w, img.height))
    else:
        new_h = int(img.width / tgt_ratio)
        top = (img.height - new_h) // 2
        img = img.crop((0, top, img.width, top + new_h))
    img = img.resize((tw, th), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="PNG", dpi=(300, 300))
    return buf.getvalue(), "png"


def signature_generator(text: str = "Your Name", color: str = "#16121f", style: str = "script") -> bytes:
    from PIL import Image, ImageDraw, ImageFont

    text = (text or "").strip() or "Your Name"
    rgb = tuple(int(c * 255) for c in _text_color_name(color))
    width, height = 1200, 400
    img = Image.new("RGBA", (width, height), (255, 255, 255, 0))
    draw = ImageDraw.Draw(img)
    fonts = (
        ["/System/Library/Fonts/Supplemental/Snell Roundhand.ttc", "/System/Library/Fonts/Supplemental/Brush Script.ttf", "/System/Library/Fonts/Supplemental/Apple Chancery.ttf"]
        if style == "script"
        else ["/System/Library/Fonts/Supplemental/Georgia Italic.ttf", "/System/Library/Fonts/Supplemental/Times New Roman Italic.ttf"]
    )
    font = None
    for path in fonts + ["/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf", "C:/Windows/Fonts/georgiai.ttf"]:
        try:
            font = ImageFont.truetype(path, 150)
            break
        except Exception:
            continue
    if font is None:
        font = ImageFont.load_default()
    box = draw.textbbox((0, 0), text, font=font)
    tw, th = box[2] - box[0], box[3] - box[1]
    draw.text(((width - tw) / 2, (height - th) / 2 - box[1]), text, font=font, fill=rgb + (255,))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


# --------------------------------------------------------------------------- generators
def _barcode_svg(value: str, kind: str = "qr") -> str:
    from reportlab.graphics import renderSVG
    from reportlab.graphics.barcode import code128, qr
    from reportlab.graphics.shapes import Drawing

    value = (value or "").strip()
    if not value:
        raise FileeError("Enter the text or URL to encode.")
    if kind == "barcode":
        # Code128 is a flowable, so render it through a small PDF page and
        # convert that page to SVG with PyMuPDF.
        from reportlab.pdfgen import canvas

        bc = code128.Code128(value, barHeight=60, barWidth=1.4)
        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=(bc.width + 24, bc.height + 24))
        bc.drawOn(c, 12, 12)
        c.showPage()
        c.save()
        pymupdf = _pymupdf()
        doc = pymupdf.open(stream=buf.getvalue(), filetype="pdf")
        try:
            return doc[0].get_svg_image()
        finally:
            doc.close()
    widget = qr.QrCodeWidget(value)
    b = widget.getBounds()
    pad = 12
    d = Drawing(b[2] - b[0] + pad * 2, b[3] - b[1] + pad * 2, transform=[1, 0, 0, 1, pad - b[0], pad - b[1]])
    d.add(widget)
    return renderSVG.drawToString(d)


def qr_code(value: str = "", size: int = 512, fmt: str = "png") -> tuple[bytes, str]:
    svg = _barcode_svg(value, "qr")
    if (fmt or "png").lower() == "svg":
        return svg.encode("utf-8"), "svg"
    pymupdf = _pymupdf()
    doc = pymupdf.open(stream=svg.encode("utf-8"), filetype="svg")
    try:
        page = doc[0]
        scale = max(0.5, min(8.0, int(size or 512) / max(page.rect.width, 1.0)))
        pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
        return pix.tobytes("png"), "png"
    finally:
        doc.close()


def barcode_generator(value: str = "", fmt: str = "png") -> tuple[bytes, str]:
    svg = _barcode_svg(value, "barcode")
    if (fmt or "png").lower() == "svg":
        return svg.encode("utf-8"), "svg"
    pymupdf = _pymupdf()
    doc = pymupdf.open(stream=svg.encode("utf-8"), filetype="svg")
    try:
        page = doc[0]
        pix = page.get_pixmap(matrix=pymupdf.Matrix(2, 2), alpha=False)
        return pix.tobytes("png"), "png"
    finally:
        doc.close()


def _money(value: float) -> str:
    return f"{value:,.2f}"


def invoice_generator(
    from_name: str = "",
    to_name: str = "",
    invoice_number: str = "INV-001",
    date: str = "",
    items: str = "",
    tax: float = 0.0,
    notes: str = "",
) -> bytes:
    """Build a clean one-page invoice PDF from simple form fields."""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    rows = []
    for line in (items or "").splitlines():
        line = line.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split("|")]
        desc = parts[0] if parts else ""
        try:
            qty = float(parts[1]) if len(parts) > 1 and parts[1] else 1.0
        except ValueError:
            qty = 1.0
        try:
            price = float(parts[2].replace(",", "")) if len(parts) > 2 and parts[2] else 0.0
        except ValueError:
            price = 0.0
        rows.append((desc, qty, price))
    if not rows:
        raise FileeError("Add at least one item line: description | quantity | price.")
    tax = max(0.0, min(100.0, float(tax or 0)))
    subtotal = sum(q * p for _, q, p in rows)
    tax_amount = subtotal * tax / 100.0
    total = subtotal + tax_amount

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    c.setFillColorRGB(0.88, 0.11, 0.28)
    c.rect(0, h - 90, w, 90, fill=1, stroke=0)
    c.setFillColorRGB(1, 1, 1)
    c.setFont("Helvetica-Bold", 26)
    c.drawString(48, h - 58, "INVOICE")
    c.setFont("Helvetica", 11)
    c.drawRightString(w - 48, h - 50, f"No. {invoice_number or 'INV-001'}")
    if date:
        c.drawRightString(w - 48, h - 68, date)
    c.setFillColorRGB(0.09, 0.07, 0.12)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(48, h - 130, "FROM")
    c.drawString(w / 2 + 10, h - 130, "BILL TO")
    c.setFont("Helvetica", 10)
    for i, line in enumerate((from_name or "Your business").splitlines()[:4]):
        c.drawString(48, h - 148 - i * 14, line[:60])
    for i, line in enumerate((to_name or "Client name").splitlines()[:4]):
        c.drawString(w / 2 + 10, h - 148 - i * 14, line[:60])

    y = h - 220
    c.setFillColorRGB(0.96, 0.94, 0.93)
    c.rect(48, y - 6, w - 96, 24, fill=1, stroke=0)
    c.setFillColorRGB(0.09, 0.07, 0.12)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(58, y + 2, "Description")
    c.drawRightString(w - 170, y + 2, "Qty")
    c.drawRightString(w - 110, y + 2, "Price")
    c.drawRightString(w - 58, y + 2, "Amount")
    y -= 26
    c.setFont("Helvetica", 10)
    for desc, qty, price in rows[:40]:
        if y < 150:
            c.showPage()
            y = h - 80
            c.setFont("Helvetica", 10)
        c.drawString(58, y, desc[:52])
        c.drawRightString(w - 170, y, f"{qty:g}")
        c.drawRightString(w - 110, y, _money(price))
        c.drawRightString(w - 58, y, _money(qty * price))
        y -= 18
    y -= 10
    c.setFont("Helvetica", 10)
    c.drawRightString(w - 110, y, "Subtotal")
    c.drawRightString(w - 58, y, _money(subtotal))
    y -= 16
    c.drawRightString(w - 110, y, f"Tax ({tax:g}%)")
    c.drawRightString(w - 58, y, _money(tax_amount))
    y -= 22
    c.setFont("Helvetica-Bold", 13)
    c.setFillColorRGB(0.88, 0.11, 0.28)
    c.drawRightString(w - 110, y, "TOTAL")
    c.drawRightString(w - 58, y, _money(total))
    c.setFillColorRGB(0.42, 0.39, 0.47)
    c.setFont("Helvetica", 9)
    if notes:
        c.drawString(48, 90, notes[:110])
    c.drawString(48, 60, "Generated with OpenLovePDF")
    c.showPage()
    c.save()
    return buf.getvalue()


def receipt_generator(
    store: str = "",
    items: str = "",
    tax: float = 0.0,
    payment: str = "Cash",
    date: str = "",
) -> bytes:
    from reportlab.lib.pagesizes import A6
    from reportlab.pdfgen import canvas

    rows = []
    for line in (items or "").splitlines():
        line = line.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split("|")]
        desc = parts[0] if parts else ""
        try:
            price = float(parts[1].replace(",", "")) if len(parts) > 1 and parts[1] else 0.0
        except ValueError:
            price = 0.0
        rows.append((desc, price))
    if not rows:
        raise FileeError("Add at least one item line: name | price.")
    tax = max(0.0, min(100.0, float(tax or 0)))
    subtotal = sum(p for _, p in rows)
    tax_amount = subtotal * tax / 100.0
    total = subtotal + tax_amount
    buf = io.BytesIO()
    w, h = A6
    c = canvas.Canvas(buf, pagesize=A6)
    c.setFont("Helvetica-Bold", 15)
    c.drawCentredString(w / 2, h - 34, (store or "OpenLovePDF Store")[:32])
    c.setFont("Helvetica", 8)
    c.drawCentredString(w / 2, h - 48, date or "")
    c.line(24, h - 58, w - 24, h - 58)
    y = h - 76
    c.setFont("Helvetica", 9)
    for desc, price in rows[:30]:
        c.drawString(24, y, desc[:30])
        c.drawRightString(w - 24, y, _money(price))
        y -= 14
    c.line(24, y - 2, w - 24, y - 2)
    y -= 18
    c.drawString(24, y, "Subtotal")
    c.drawRightString(w - 24, y, _money(subtotal))
    y -= 14
    c.drawString(24, y, f"Tax ({tax:g}%)")
    c.drawRightString(w - 24, y, _money(tax_amount))
    y -= 18
    c.setFont("Helvetica-Bold", 11)
    c.drawString(24, y, "TOTAL")
    c.drawRightString(w - 24, y, _money(total))
    y -= 18
    c.setFont("Helvetica", 9)
    c.drawString(24, y, f"Paid by: {payment or 'Cash'}")
    c.setFont("Helvetica", 7)
    c.drawCentredString(w / 2, 22, "Thank you · Generated with OpenLovePDF")
    c.showPage()
    c.save()
    return buf.getvalue()


def password_generator(length: int = 20, symbols: bool = True, numbers: bool = True, count: int = 5) -> bytes:
    length = max(6, min(128, int(length or 20)))
    count = max(1, min(50, int(count or 5)))
    alphabet = string.ascii_letters
    if numbers:
        alphabet += string.digits
    if symbols:
        alphabet += "!@#$%^&*()-_=+[]{};:,.?"
    out = []
    for _ in range(count):
        out.append("".join(secrets.choice(alphabet) for _ in range(length)))
    return ("\n".join(out) + "\n").encode("utf-8")


def case_converter(text: str = "", mode: str = "upper") -> bytes:
    text = text or ""
    if mode == "lower":
        out = text.lower()
    elif mode == "title":
        out = text.title()
    elif mode == "sentence":
        out = ". ".join(s.strip().capitalize() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip())
    elif mode == "snake":
        out = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    elif mode == "kebab":
        out = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    elif mode == "camel":
        parts = re.split(r"[^A-Za-z0-9]+", text)
        out = parts[0].lower() + "".join(p.capitalize() for p in parts[1:] if p)
    elif mode == "pascal":
        out = "".join(p.capitalize() for p in re.split(r"[^A-Za-z0-9]+", text) if p)
    else:
        out = text.upper()
    return (out + "\n").encode("utf-8")


def remove_line_breaks(text: str = "") -> bytes:
    text = text or ""
    out = re.sub(r"\s*\n\s*", " ", text).strip()
    return (out + "\n").encode("utf-8")


def text_diff(first: bytes, second: bytes) -> bytes:
    a = first.decode("utf-8-sig", errors="replace").splitlines()
    b = second.decode("utf-8-sig", errors="replace").splitlines()
    diff = list(difflib.unified_diff(a, b, fromfile="first", tofile="second", lineterm=""))
    if not diff:
        body = "<p>No differences were found.</p>"
    else:
        rows = []
        for line in diff:
            if line.startswith(("---", "+++")):
                continue
            cls = "add" if line.startswith("+") else "del" if line.startswith("-") else "ctx"
            rows.append(f'<div class="{cls}">{escape(line[:400])}</div>')
        body = "".join(rows)
    html = (
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>Text comparison</title><style>"
        + _base_css()
        + "body{font-family:Helvetica,Arial,sans-serif;margin:28px;}"
        ".add{color:#047857;background:#ecfdf5;padding:2px 6px;}"
        ".del{color:#be123c;background:#fff1f2;padding:2px 6px;}"
        ".ctx{color:#6b6478;padding:2px 6px;}"
        "</style></head><body><h1>Text comparison</h1>" + body + "</body></html>"
    )
    return html.encode("utf-8")
