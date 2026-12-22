"""Registry for the ebook converter tools (20 formats × to-PDF / from-PDF).

Each format gets two tools, matching the CloudConvert-style pages:
``<format>-to-pdf`` and ``pdf-to-<format>``. They reuse the shared
``filee_tool_view`` and ``filee_tool.html`` template, so there is no per-tool
view or template.

The conversion itself is done by ``tools/ebook_ops.py`` (Calibre's
``ebook-convert`` vendored under ``vendor/calibre``, with native fallbacks).
"""

from __future__ import annotations

from . import ebook_ops as eo
from .filee_ops import FileeError
from .filee_tools import FileeTool, _one

# (extension, display name, accepts, badge)
FORMATS = (
    ("azw", "AZW", ".azw", "AZW"),
    ("azw3", "AZW3", ".azw3", "AZ3"),
    ("azw4", "AZW4", ".azw4", "AZ4"),
    ("cbc", "CBC", ".cbc", "CBC"),
    ("cbr", "CBR", ".cbr", "CBR"),
    ("cbz", "CBZ", ".cbz", "CBZ"),
    ("chm", "CHM", ".chm", "CHM"),
    ("epub", "EPUB", ".epub", "EPB"),
    ("fb2", "FB2", ".fb2", "FB2"),
    ("htm", "HTM", ".htm,.html", "HTM"),
    ("htmlz", "HTMLZ", ".htmlz", "HTZ"),
    ("lit", "LIT", ".lit", "LIT"),
    ("lrf", "LRF", ".lrf", "LRF"),
    ("mobi", "MOBI", ".mobi", "MOB"),
    ("pdb", "PDB", ".pdb", "PDB"),
    ("pml", "PML", ".pml", "PML"),
    ("prc", "PRC", ".prc", "PRC"),
    ("rb", "RB", ".rb", "RB"),
    ("snb", "SNB", ".snb", "SNB"),
    ("tcr", "TCR", ".tcr", "TCR"),
    ("txtz", "TXTZ", ".txtz", "TXZ"),
)

# Formats that can be converted TO PDF (Calibre reads all of these).
TO_PDF_FORMATS = [f for f in FORMATS if f[0] != "chm"]  # chm input is read by Calibre too
# CHM input is supported by Calibre, so include it.
TO_PDF_FORMATS = list(FORMATS)

# Formats that can be converted FROM PDF. CHM is written with pyhhc.
FROM_PDF_FORMATS = list(FORMATS)


def _make_to_pdf(ext: str, name: str, accepts: str, badge: str) -> FileeTool:
    def run(files, opts, _ext=ext):
        filename, data = _one(files)
        out = eo.ebook_to_pdf(data, _ext)
        stem = filename.rsplit(".", 1)[0] if "." in filename else filename
        return out, f"{stem}.pdf"

    return FileeTool(
        slug=f"{ext}_to_pdf",
        path=f"{ext}-to-pdf",
        label=f"{name} to PDF",
        category="to-pdf",
        description=(
            f"Convert {name} ebook files to PDF in your browser-free workflow — "
            "layout, chapters and images are preserved."
        ),
        badge=badge,
        accepts=accepts,
        run=run,
        keywords=(f"{ext} to pdf", f"{name} to pdf", f"convert {ext}", "ebook to pdf"),
    )


def _make_from_pdf(ext: str, name: str, accepts: str, badge: str) -> FileeTool:
    def run(files, opts, _ext=ext):
        filename, data = _one(files)
        out = eo.pdf_to_ebook(data, _ext)
        stem = filename.rsplit(".", 1)[0] if "." in filename else filename
        return out, f"{stem}.{_ext}"

    return FileeTool(
        slug=f"pdf_to_{ext}",
        path=f"pdf-to-{ext}",
        label=f"PDF to {name}",
        category="from-pdf",
        description=(
            f"Convert a PDF to {name} for e-readers, tablets and ebook libraries."
        ),
        badge=badge,
        accepts=".pdf",
        run=run,
        keywords=(f"pdf to {ext}", f"pdf to {name}", f"convert pdf to {ext}", "pdf to ebook"),
    )


# Slugs that already exist as Filee tools; the ebook registry must not shadow
# them or the catalogue and URL map end up with two entries per slug.
_EXISTING_SLUGS = frozenset({"epub_to_pdf", "pdf_to_epub", "pdf_to_cbz"})

EBOOK_TOOLS: tuple[FileeTool, ...] = tuple(
    t
    for t in [_make_to_pdf(*f) for f in TO_PDF_FORMATS]
    + [_make_from_pdf(*f) for f in FROM_PDF_FORMATS]
    if t.slug not in _EXISTING_SLUGS
)

EBOOK_BY_SLUG = {tool.slug: tool for tool in EBOOK_TOOLS}
