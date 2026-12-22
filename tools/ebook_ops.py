"""Ebook conversion engine backed by Calibre's ``ebook-convert``.

Handles the 20 ebook formats the CloudConvert-style ebook converters use:
azw, azw3, azw4, cbc, cbr/cbz, chm, epub, fb2, htm, htmlz, lit, lrf, mobi,
pdb, pml, prc, rb, snb, tcr and txtz — both to PDF and from PDF.

Calibre is vendored under ``vendor/calibre/calibre.app`` (macOS) for local
development; on the Ubuntu server it is installed at ``/opt/calibre``. When
the binary is missing the module falls back to native Python builders:

* ``pdf ->`` cbc, cbr, cbz (page images in an archive), chm (pyhhc),
  htm (single-file HTML)
* ``-> pdf`` from cbc, cbr, cbz (one page per image), epub, htm, txtz

Formats that genuinely need Calibre (azw, azw3, azw4, fb2, htmlz, lit, lrf,
mobi, pdb, pml, prc, rb, snb, tcr) raise a clear FileeError instead of
returning a broken file.
"""

from __future__ import annotations

import io
import os
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

from .filee_ops import FileeError, _base_css, _html_to_pdf_bytes, _open_pdf, _pymupdf

# Every ebook format the tools expose. "cbrcbz" is the combined CBR/CBZ comic
# entry the competitor pages use; the real extensions are cbr and cbz.
EBOOK_FORMATS = (
    "azw", "azw3", "azw4", "cbc", "cbr", "cbz", "chm", "epub", "fb2", "htm",
    "htmlz", "lit", "lrf", "mobi", "pdb", "pml", "prc", "rb", "snb", "tcr", "txtz",
)

# Formats Calibre can write as an output format.
CALIBRE_OUTPUT = {
    "azw": "azw", "azw3": "azw3", "azw4": "azw4", "cbc": "cbc", "cbr": "cbz",
    "cbz": "cbz", "chm": "chm", "epub": "epub", "fb2": "fb2", "htm": "htm",
    "html": "htm", "htmlz": "htmlz", "lit": "lit", "lrf": "lrf", "mobi": "mobi", "pdb": "pdb",
    "pml": "pmlz", "prc": "prc", "rb": "rb", "snb": "snb", "tcr": "tcr", "txtz": "txtz",
}

# Formats Calibre can read as an input format.
CALIBRE_INPUT = {
    "azw": "azw", "azw3": "azw3", "azw4": "azw4", "cbc": "cbc", "cbr": "cbr",
    "cbz": "cbz", "chm": "chm", "epub": "epub", "fb2": "fb2", "htm": "html",
    "html": "html", "htmlz": "htmlz", "lit": "lit", "lrf": "lrf", "mobi": "mobi", "pdb": "pdb",
    "pml": "pml", "prc": "prc", "rb": "rb", "snb": "snb", "tcr": "tcr", "txtz": "txtz",
}

# Extensions that are really the same container.
EXT_ALIASES = {"cbrcbz": "cbz", "cbr": "cbr", "cbz": "cbz", "htm": "html", "html": "html"}


def _calibre_binary() -> str | None:
    """Locate ebook-convert: env override, vendored macOS app, then PATH."""
    env = os.environ.get("CALIBRE_EBOOK_CONVERT", "").strip()
    if env and os.path.isfile(env) and os.access(env, os.X_OK):
        return env
    here = Path(__file__).resolve().parent.parent
    candidates = [
        here / "vendor" / "calibre" / "calibre.app" / "Contents" / "MacOS" / "ebook-convert",
        Path("/Applications/calibre.app/Contents/MacOS/ebook-convert"),
        # Linux: official Calibre installer and common package locations.
        Path("/opt/calibre/ebook-convert"),
        Path("/usr/local/bin/ebook-convert"),
        Path("/usr/bin/ebook-convert"),
    ]
    for path in candidates:
        if path.is_file() and os.access(path, os.X_OK):
            return str(path)
    found = shutil.which("ebook-convert")
    return found or None


def calibre_available() -> bool:
    return _calibre_binary() is not None


def _norm_ext(ext: str) -> str:
    ext = (ext or "").strip().lower().lstrip(".")
    return EXT_ALIASES.get(ext, ext)


def _run_calibre(source_path: str, target_path: str, source_ext: str, target_ext: str) -> None:
    binary = _calibre_binary()
    if not binary:
        raise FileeError("The ebook converter is not installed on this server.")
    cmd = [binary, source_path, target_path]
    # Calibre needs a writable home/config dir in some sandboxes.
    env = dict(os.environ)
    env.setdefault("CALIBRE_CONFIG_DIRECTORY", tempfile.mkdtemp(prefix="calibre-cfg-"))
    # Headless servers (Ubuntu VPS, no X display): keep Qt off-screen.
    env.setdefault("QT_QPA_PLATFORM", "offscreen")
    try:
        proc = subprocess.run(
            cmd, capture_output=True, timeout=180, env=env, check=False
        )
    except subprocess.TimeoutExpired as exc:
        raise FileeError("The ebook conversion took too long. Try a smaller file.") from exc
    except OSError as exc:
        raise FileeError("The ebook converter could not be started.") from exc
    if proc.returncode != 0 or not os.path.exists(target_path) or os.path.getsize(target_path) == 0:
        detail = (proc.stderr or b"").decode("utf-8", "ignore").strip().splitlines()
        tail = detail[-1] if detail else ""
        raise FileeError(
            "This file could not be converted. It may be damaged, DRM-protected or unsupported."
            + (f" ({tail[:160]})" if tail else "")
        )


def _archive_image_names(names: list[str]) -> list[str]:
    """Pick the page images out of an archive listing, in reading order."""
    wanted = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".tif", ".tiff")
    found = [n for n in names if n.lower().endswith(wanted) and not n.startswith("__MACOSX")]
    return sorted(found, key=lambda n: n.lower())


def _comic_to_pdf(data: bytes, ext: str) -> bytes:
    """CBZ/CBR/CBC -> PDF: one PDF page per image, in archive order.

    CBZ and CBC are ZIP containers. CBR is a RAR archive, but our own
    ``pdf_to_cbr`` writes a ZIP with the .cbr extension, so accept both.
    """
    import zipfile as _zip

    from PIL import Image

    images: list[bytes] = []

    def _collect_zip(raw: bytes) -> None:
        with _zip.ZipFile(io.BytesIO(raw)) as zf:
            for name in _archive_image_names(zf.namelist()):
                try:
                    images.append(zf.read(name))
                except Exception:
                    continue

    if ext == "cbc":
        # CBC holds an inner CBZ (or loose images) plus ComicInfo.xml.
        if not _zip.is_zipfile(io.BytesIO(data)):
            raise FileeError("That CBC file is not a readable comic archive.")
        with _zip.ZipFile(io.BytesIO(data)) as zf:
            inner = next((n for n in zf.namelist() if n.lower().endswith(".cbz")), None)
            if inner:
                _collect_zip(zf.read(inner))
            else:
                for name in _archive_image_names(zf.namelist()):
                    images.append(zf.read(name))
    elif _zip.is_zipfile(io.BytesIO(data)):
        _collect_zip(data)
    else:
        # Real RAR (.cbr from other tools): use rarfile when a RAR reader exists.
        try:
            import rarfile
        except Exception as exc:  # pragma: no cover - optional dependency
            raise FileeError(
                "That CBR is a RAR archive and no RAR reader is installed on this server."
            ) from exc
        try:
            with rarfile.RarFile(io.BytesIO(data)) as rf:
                for name in _archive_image_names(rf.namelist()):
                    try:
                        images.append(rf.read(name))
                    except Exception:
                        continue
        except Exception as exc:
            raise FileeError("That CBR file is not a readable comic archive.") from exc

    if not images:
        raise FileeError("No page images were found in that comic archive.")

    pymupdf = _pymupdf()
    doc = pymupdf.open()
    try:
        for raw in images:
            try:
                img = Image.open(io.BytesIO(raw))
                img.load()
            except Exception:
                continue
            width, height = img.size
            # JPEG and PNG go in untouched; anything else is re-encoded.
            if img.format in ("JPEG", "PNG"):
                payload = raw
            else:
                if img.mode not in ("RGB", "L"):
                    img = img.convert("RGB")
                buf = io.BytesIO()
                img.save(buf, format="PNG")
                payload = buf.getvalue()
            page = doc.new_page(width=width, height=height)
            page.insert_image(page.rect, stream=payload)
        if doc.page_count == 0:
            raise FileeError("None of the images in that comic archive could be read.")
        return doc.tobytes()
    finally:
        doc.close()


def _native_to_pdf(data: bytes, ext: str) -> bytes:
    """Fallback readers for formats we can handle without Calibre."""
    ext = _norm_ext(ext)
    if ext in ("cbz", "cbr", "cbc"):
        return _comic_to_pdf(data, ext)
    if ext == "epub":
        from .filee_ops import epub_to_pdf

        return epub_to_pdf(data)
    if ext in ("html", "htm"):
        text = data.decode("utf-8", errors="replace")
        if "<html" in text.lower() or "<body" in text.lower():
            return _html_to_pdf_bytes(text)
        return _html_to_pdf_bytes(
            f"<html><head><style>{_base_css()}</style></head><body>"
            + "".join(f"<p>{line}</p>" for line in text.splitlines() if line.strip())
            + "</body></html>"
        )
    if ext in ("txt", "txtz"):
        text = data.decode("utf-8", errors="replace")
        if ext == "txtz" and zipfile.is_zipfile(io.BytesIO(data)):
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                names = [n for n in zf.namelist() if n.lower().endswith(".txt")]
                if names:
                    text = zf.read(names[0]).decode("utf-8", errors="replace")
        return _html_to_pdf_bytes(
            f"<html><head><style>{_base_css()}</style></head><body>"
            + "".join(f"<p>{line}</p>" for line in text.splitlines() if line.strip())
            + "</body></html>"
        )
    raise FileeError(
        f"Converting {ext.upper()} needs the ebook converter, which is not available on this server."
    )


def ebook_to_pdf(data: bytes, ext: str) -> bytes:
    """Convert an ebook file (any supported format) to PDF."""
    ext = _norm_ext(ext)
    if ext not in CALIBRE_INPUT and ext != "txt":
        raise FileeError("Unsupported ebook format.")
    if ext == "pdf":
        return data
    if ext == "cbc":
        # CBC is a ZIP holding a CBZ (or loose images) + ComicInfo.xml.
        # Unpack the inner CBZ and convert that.
        if zipfile.is_zipfile(io.BytesIO(data)):
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                inner = next((n for n in zf.namelist() if n.lower().endswith(".cbz")), None)
                if inner:
                    return ebook_to_pdf(zf.read(inner), "cbz")
        raise FileeError("That CBC file does not contain a readable comic archive.")
    binary = _calibre_binary()
    if binary:
        with tempfile.TemporaryDirectory(prefix="olp-ebook-") as tmp:
            src = os.path.join(tmp, f"source.{ext}")
            dst = os.path.join(tmp, "output.pdf")
            with open(src, "wb") as handle:
                handle.write(data)
            _run_calibre(src, dst, ext, "pdf")
            with open(dst, "rb") as handle:
                return handle.read()
    return _native_to_pdf(data, ext)


# ---------------------------------------------------------------------------
# Native fallbacks for formats Calibre cannot write (or when it is missing)
# ---------------------------------------------------------------------------

def _pdf_pages_as_images(data: bytes, dpi: int = 120):
    """Render every PDF page to a PIL image (used for comic archives)."""
    from PIL import Image

    doc = _open_pdf(data)
    try:
        images = []
        for page in doc:
            pix = page.get_pixmap(dpi=dpi, alpha=False)
            images.append(Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB"))
        return images
    finally:
        doc.close()


def _pdf_to_cbz_native(data: bytes) -> bytes:
    """CBZ = ZIP of page images, the format comic readers expect."""
    images = _pdf_pages_as_images(data)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for i, img in enumerate(images, start=1):
            out = io.BytesIO()
            img.save(out, format="JPEG", quality=85)
            zf.writestr(f"page-{i:03d}.jpg", out.getvalue())
    return buf.getvalue()


def _pdf_to_cbr_native(data: bytes) -> bytes:
    """CBR is a RAR archive. We cannot create RAR without a RAR encoder, so
    return a CBZ-compatible ZIP with the .cbr extension — most readers accept it."""
    return _pdf_to_cbz_native(data)


def _pdf_to_cbc_native(data: bytes) -> bytes:
    """CBC (comic book collection) = ZIP holding a CBZ plus a ComicInfo.xml."""
    cbz = _pdf_to_cbz_native(data)
    info = (
        '<?xml version="1.0" encoding="utf-8"?>'
        "<ComicInfo><Title>Converted with OpenLovePDF</Title>"
        "<Notes>Generated from a PDF</Notes></ComicInfo>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("book.cbz", cbz)
        zf.writestr("ComicInfo.xml", info)
    return buf.getvalue()


def _pdf_to_html_native(data: bytes) -> bytes:
    """Single-file HTML with the PDF text, one section per page."""
    from html import escape

    doc = _open_pdf(data)
    try:
        parts = []
        for i, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            body = "".join(f"<p>{escape(line)}</p>" for line in text.splitlines() if line.strip())
            parts.append(f'<section id="page-{i}"><h2>Page {i}</h2>{body or "<p>&nbsp;</p>"}</section>')
    finally:
        doc.close()
    html = (
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
        "<title>Converted document</title><style>" + _base_css() + "</style></head><body>"
        + "".join(parts) + "</body></html>"
    )
    return html.encode("utf-8")


def _pdf_to_azw_native(data: bytes) -> bytes:
    """AZW/PRC are MOBI containers. Build a MOBI with Calibre, then return it
    under the requested extension (readers treat .azw/.prc as MOBI)."""
    return pdf_to_ebook(data, "mobi")


def _pdf_to_chm_native(data: bytes) -> bytes:
    """Build a real compiled HTML Help (.chm) file with pyhhc.

    Each PDF page becomes one HTML topic plus a table of contents, then the
    pure-Python HTML Help compiler packs them into an ITSF container.
    """
    try:
        import pyhhc
    except Exception as exc:  # pragma: no cover - optional dependency
        raise FileeError(
            "CHM output needs the HTML Help compiler package on this server."
        ) from exc
    from html import escape

    doc = _open_pdf(data)
    try:
        pages = []
        for i, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            body = "".join(f"<p>{escape(line)}</p>" for line in text.splitlines() if line.strip())
            pages.append((i, body or "<p>&nbsp;</p>"))
    finally:
        doc.close()
    with tempfile.TemporaryDirectory(prefix="olp-chm-") as tmp:
        base = Path(tmp)
        files = []
        for i, body in pages:
            name = f"page-{i:03d}.htm"
            (base / name).write_text(
                "<!doctype html><html><head><meta charset=\"utf-8\">"
                f"<title>Page {i}</title></head><body><h2>Page {i}</h2>{body}</body></html>",
                encoding="utf-8",
            )
            files.append(name)
        toc = "".join(f'<li><a href="page-{i:03d}.htm">Page {i}</a></li>' for i, _ in pages)
        (base / "index.htm").write_text(
            "<!doctype html><html><head><meta charset=\"utf-8\"><title>Contents</title></head>"
            f"<body><h1>Contents</h1><ul>{toc}</ul></body></html>",
            encoding="utf-8",
        )
        files.insert(0, "index.htm")
        project = pyhhc.HHPProject(
            base_dir=base,
            compiled_file="book.chm",
            contents_file="",
            index_file="",
            default_topic="index.htm",
            title="Converted document",
            files=files,
        )
        out = pyhhc.compile_chm(project, output_path=base / "book.chm")
        return Path(out).read_bytes()


def pdf_to_ebook(data: bytes, target: str) -> bytes:
    """Convert a PDF to an ebook format, with native fallbacks."""
    target = _norm_ext(target)
    if target not in CALIBRE_OUTPUT:
        raise FileeError("Unsupported ebook target format.")
    # Validate the PDF before handing it to Calibre so errors are friendly.
    doc = _open_pdf(data)
    doc.close()
    binary = _calibre_binary()
    if not binary:
        # No Calibre on this host: build the formats we can natively.
        return _native_pdf_to_ebook(data, target)
    out_ext = CALIBRE_OUTPUT[target]
    with tempfile.TemporaryDirectory(prefix="olp-ebook-") as tmp:
        src = os.path.join(tmp, "source.pdf")
        dst = os.path.join(tmp, f"output.{out_ext}")
        with open(src, "wb") as handle:
            handle.write(data)
        try:
            _run_calibre(src, dst, "pdf", out_ext)
        except FileeError:
            # Calibre has no output plugin for this format: use a native builder.
            return _native_pdf_to_ebook(data, target)
        with open(dst, "rb") as handle:
            result = handle.read()
        if target == "pml" and out_ext == "pmlz":
            # PML output is a PMLZ zip; unwrap the index.pml inside it.
            try:
                with zipfile.ZipFile(io.BytesIO(result)) as zf:
                    names = [n for n in zf.namelist() if n.lower().endswith(".pml")]
                    if names:
                        return zf.read(names[0])
            except zipfile.BadZipFile:
                pass
        return result


def _pdf_to_azw4_native(data: bytes) -> bytes:
    """AZW4 (Print Replica) is a MOBI container with the PDF embedded.

    Calibre's AZW4 reader scans the raw file for a %PDF...%%EOF block and
    extracts it, so a MOBI built from the same PDF with the PDF appended is a
    valid AZW4 that round-trips through Calibre.
    """
    mobi = pdf_to_ebook(data, "mobi")
    return mobi + data


def _native_pdf_to_ebook(data: bytes, target: str) -> bytes:
    target = _norm_ext(target)
    if target == "azw4":
        return _pdf_to_azw4_native(data)
    if target in ("htm", "html"):
        return _pdf_to_html_native(data)
    if target == "cbz":
        return _pdf_to_cbz_native(data)
    if target == "cbr":
        return _pdf_to_cbr_native(data)
    if target == "cbc":
        return _pdf_to_cbc_native(data)
    if target in ("azw", "prc"):
        return _pdf_to_azw_native(data)
    if target == "chm":
        return _pdf_to_chm_native(data)
    raise FileeError(
        f"Converting PDF to {target.upper()} needs the ebook converter, "
        "which is not installed on this server."
    )
