"""Registry for the Filee-inspired tools.

Each entry describes one tool: its URL slug, catalogue metadata, the form
options it shows and the function that performs the conversion. One view
(``tools.views.filee_tool_view``) and one template (``tools/filee_tool.html``)
serve every entry, so there are no per-tool include views or templates.
"""

from __future__ import annotations

import mimetypes
from dataclasses import dataclass, field
from typing import Callable

from . import filee_ops as ops


@dataclass(frozen=True)
class Option:
    name: str
    label: str
    kind: str = "select"  # select | number | text
    choices: tuple[tuple[str, str], ...] = ()
    default: str = ""
    min: int | None = None
    max: int | None = None
    placeholder: str = ""


@dataclass(frozen=True)
class FileeTool:
    slug: str  # Django URL name in the tools namespace
    path: str  # URL path under /tools/
    label: str
    category: str
    description: str
    badge: str
    accepts: str
    run: Callable[[list[tuple[str, bytes]], dict], tuple[bytes, str]]
    options: tuple[Option, ...] = ()
    multiple: bool = False
    popular: bool = False
    keywords: tuple[str, ...] = field(default_factory=tuple)
    text_input: bool = False   # the tool takes typed text instead of a file
    two_files: bool = False    # the tool needs two uploaded files

    @property
    def url_name(self) -> str:
        return f"tools:{self.slug}"


def _one(files: list[tuple[str, bytes]]) -> tuple[str, bytes]:
    if not files:
        raise ops.FileeError("Choose a file to convert.")
    return files[0]


def _opt(opts: dict, name: str, default: str = "") -> str:
    value = opts.get(name)
    if value is None or str(value).strip() == "":
        return default
    return str(value).strip()


def _int_opt(opts: dict, name: str, default: int) -> int:
    raw = _opt(opts, name, "")
    if not raw:
        return default
    try:
        return int(float(raw))
    except ValueError as exc:
        raise ops.FileeError(f"“{raw}” is not a valid number.") from exc


# --------------------------------------------------------------------------- runners
def run_image_convert(files, opts):
    name, data = _one(files)
    target = _opt(opts, "target", "png")
    quality = _int_opt(opts, "quality", 90)
    out, ext = ops.convert_image(data, target, quality)
    return out, f"{ops._safe_name(name).rsplit('.', 1)[0]}.{ext}"


def run_compress_image(files, opts):
    name, data = _one(files)
    quality = _int_opt(opts, "quality", 75)
    max_width = _int_opt(opts, "max_width", 0)
    out, ext = ops.compress_image(data, quality, max_width)
    return out, f"{ops._safe_name(name).rsplit('.', 1)[0]}-compressed.{ext}"


def run_resize_image(files, opts):
    name, data = _one(files)
    width = _int_opt(opts, "width", 0)
    height = _int_opt(opts, "height", 0)
    percent = _int_opt(opts, "percent", 0)
    out, ext = ops.resize_image(data, width, height, percent)
    return out, f"{ops._safe_name(name).rsplit('.', 1)[0]}-resized.{ext}"


def run_image_to_ico(files, opts):
    name, data = _one(files)
    sizes = _opt(opts, "sizes", "16,32,48,64")
    return ops.image_to_ico(data, sizes), f"{ops._safe_name(name).rsplit('.', 1)[0]}.ico"


def run_svg_to_png(files, opts):
    name, data = _one(files)
    scale = float(_int_opt(opts, "scale", 2))
    return ops.svg_to_png(data, scale), f"{ops._safe_name(name).rsplit('.', 1)[0]}.png"


def run_svg_to_pdf(files, opts):
    name, data = _one(files)
    return ops.svg_to_pdf(data), f"{ops._safe_name(name).rsplit('.', 1)[0]}.pdf"


def run_pdf_to_txt(files, opts):
    name, data = _one(files)
    return ops.pdf_to_txt(data), f"{ops._safe_name(name).rsplit('.', 1)[0]}.txt"


def run_pdf_to_svg(files, opts):
    name, data = _one(files)
    out, ext = ops.pdf_to_svg(data)
    return out, f"{ops._safe_name(name).rsplit('.', 1)[0]}.{ext}"


def run_pdf_to_epub(files, opts):
    name, data = _one(files)
    title = _opt(opts, "title", "") or ops._safe_name(name).rsplit(".", 1)[0]
    return ops.pdf_to_epub(data, title), f"{ops._safe_name(name).rsplit('.', 1)[0]}.epub"


def run_pdf_to_cbz(files, opts):
    name, data = _one(files)
    dpi = _int_opt(opts, "dpi", 150)
    return ops.pdf_to_cbz(data, dpi), f"{ops._safe_name(name).rsplit('.', 1)[0]}.cbz"


def run_pdf_to_grayscale(files, opts):
    name, data = _one(files)
    dpi = _int_opt(opts, "dpi", 150)
    return ops.pdf_to_grayscale(data, dpi), f"{ops._safe_name(name).rsplit('.', 1)[0]}-gray.pdf"


def run_epub_to_pdf(files, opts):
    name, data = _one(files)
    return ops.epub_to_pdf(data), f"{ops._safe_name(name).rsplit('.', 1)[0]}.pdf"


def run_epub_to_txt(files, opts):
    name, data = _one(files)
    return ops.epub_to_txt(data), f"{ops._safe_name(name).rsplit('.', 1)[0]}.txt"


def run_markdown_to_html(files, opts):
    name, data = _one(files)
    return ops.markdown_to_html(data), f"{ops._safe_name(name).rsplit('.', 1)[0]}.html"


def run_markdown_to_pdf(files, opts):
    name, data = _one(files)
    return ops.markdown_to_pdf(data), f"{ops._safe_name(name).rsplit('.', 1)[0]}.pdf"


def run_data_convert(files, opts):
    name, data = _one(files)
    source = _opt(opts, "source", "json")
    target = _opt(opts, "target", "yaml")
    if source == target:
        raise ops.FileeError("Source and target formats are the same. Pick a different target.")
    out = ops.data_convert(data, source, target)
    return out, f"{ops._safe_name(name).rsplit('.', 1)[0]}.{target}"


def run_subtitle_convert(files, opts):
    name, data = _one(files)
    source = _opt(opts, "source", "srt")
    target = _opt(opts, "target", "vtt")
    if source == target:
        raise ops.FileeError("Source and target formats are the same. Pick a different target.")
    out = ops.subtitle_convert(data, source, target)
    return out, f"{ops._safe_name(name).rsplit('.', 1)[0]}.{target}"


def run_csv_to_excel(files, opts):
    name, data = _one(files)
    return ops.csv_to_excel(data), f"{ops._safe_name(name).rsplit('.', 1)[0]}.xlsx"


def run_excel_to_csv(files, opts):
    name, data = _one(files)
    return ops.excel_to_csv(data), f"{ops._safe_name(name).rsplit('.', 1)[0]}.csv"


def run_archive_convert(files, opts):
    name, data = _one(files)
    target = _opt(opts, "target", "zip")
    out = ops.archive_convert(data, target)
    ext = target
    return out, f"{ops._safe_name(name).rsplit('.', 1)[0]}.{ext}"


def run_create_zip(files, opts):
    if not files:
        raise ops.FileeError("Choose at least one file to zip.")
    return ops.create_zip(files), "openlovepdf-files.zip"


def run_font_convert(files, opts):
    name, data = _one(files)
    target = _opt(opts, "target", "woff2")
    return ops.font_convert(data, target), f"{ops._safe_name(name).rsplit('.', 1)[0]}.{target}"


def run_heic_convert(files, opts):
    name, data = _one(files)
    target = _opt(opts, "target", "jpg")
    quality = _int_opt(opts, "quality", 90)
    out, ext = ops.convert_image(data, target, quality)
    return out, f"{ops._safe_name(name).rsplit('.', 1)[0]}.{ext}"


def run_heic_to_pdf(files, opts):
    name, data = _one(files)
    out, _ext = ops.convert_image(data, "jpg", 92)
    import io as _io

    from PIL import Image as _Image

    img = _Image.open(_io.BytesIO(out)).convert("RGB")
    buf = _io.BytesIO()
    img.save(buf, format="PDF", resolution=150.0)
    return buf.getvalue(), f"{ops._safe_name(name).rsplit('.', 1)[0]}.pdf"


def run_image_to_heic(files, opts):
    name, data = _one(files)
    quality = _int_opt(opts, "quality", 80)
    out, _ext = ops.convert_image(data, "heic", quality)
    return out, f"{ops._safe_name(name).rsplit('.', 1)[0]}.heic"


# --------------------------------------------------------------------------- registry
_IMAGE_TARGETS = (
    ("png", "PNG"),
    ("jpg", "JPG"),
    ("webp", "WebP"),
    ("avif", "AVIF"),
    ("gif", "GIF"),
    ("bmp", "BMP"),
    ("tiff", "TIFF"),
)

FILEE_TOOLS: tuple[FileeTool, ...] = (
    # ------------------------------------------------------------------ images
    FileeTool(
        "image_convert", "image-convert", "Image Converter", "images",
        "Convert JPG, PNG, WebP, AVIF, GIF, BMP and TIFF images to any other format.",
        "IMG", ".jpg,.png,.webp,.avif,.gif,.bmp,.tiff", run_image_convert,
        options=(
            Option("target", "Convert to", "select", _IMAGE_TARGETS, "png"),
            Option("quality", "Quality (1–100)", "number", default="90", min=1, max=100),
        ),
        popular=True,
        keywords=("image converter", "png to jpg", "jpg to webp", "avif"),
    ),
    FileeTool(
        "compress_image", "compress-image", "Compress Image", "images",
        "Shrink JPG, PNG, WebP and AVIF images with a quality slider and optional max width.",
        "OPT", ".jpg,.png,.webp,.avif", run_compress_image,
        options=(
            Option("quality", "Quality (1–100)", "number", default="75", min=1, max=100),
            Option("max_width", "Max width in px (0 = keep)", "number", default="0", min=0, max=10000),
        ),
        keywords=("compress image", "reduce image size", "optimize photo"),
    ),
    FileeTool(
        "resize_image", "resize-image", "Resize Image", "images",
        "Resize an image by width, height or percentage while keeping the aspect ratio.",
        "SIZ", ".jpg,.png,.webp,.avif,.gif,.bmp,.tiff", run_resize_image,
        options=(
            Option("width", "Width in px", "number", default="0", min=0, max=10000, placeholder="e.g. 1280"),
            Option("height", "Height in px", "number", default="0", min=0, max=10000, placeholder="e.g. 720"),
            Option("percent", "Or scale by %", "number", default="0", min=0, max=400, placeholder="e.g. 50"),
        ),
        keywords=("resize image", "scale image", "change image dimensions"),
    ),
    FileeTool(
        "image_to_ico", "image-to-ico", "Image to ICO", "images",
        "Turn a square PNG or JPG into a multi-size favicon (.ico) for websites and apps.",
        "ICO", ".png,.jpg,.jpeg,.webp", run_image_to_ico,
        options=(Option("sizes", "Icon sizes (px)", "text", default="16,32,48,64", placeholder="16,32,48,64"),),
        keywords=("favicon", "ico", "image to ico"),
    ),
    FileeTool(
        "svg_to_png", "svg-to-png", "SVG to PNG", "images",
        "Rasterise a vector SVG into a crisp PNG at 1×–8× scale.",
        "SVG", ".svg", run_svg_to_png,
        options=(Option("scale", "Scale", "select", (("1", "1×"), ("2", "2×"), ("3", "3×"), ("4", "4×")), "2"),),
        keywords=("svg to png", "convert svg", "vector to raster"),
    ),
    # ------------------------------------------------------------------ to-pdf
    FileeTool(
        "svg_to_pdf", "svg-to-pdf", "SVG to PDF", "to-pdf",
        "Convert vector SVG artwork into a print-ready PDF.",
        "SVG", ".svg", run_svg_to_pdf,
        keywords=("svg to pdf", "vector pdf"),
    ),
    FileeTool(
        "epub_to_pdf", "epub-to-pdf", "EPUB to PDF", "to-pdf",
        "Turn an EPUB e-book into a paginated, readable PDF.",
        "EPB", ".epub", run_epub_to_pdf,
        keywords=("epub to pdf", "ebook to pdf"),
    ),
    # ---------------------------------------------------------------- from-pdf
    FileeTool(
        "pdf_to_txt", "pdf-to-txt", "PDF to TXT", "from-pdf",
        "Extract the plain text of every page into a clean UTF-8 text file.",
        "TXT", ".pdf", run_pdf_to_txt,
        keywords=("pdf to text", "extract pdf text", "pdf to txt"),
    ),
    FileeTool(
        "pdf_to_svg", "pdf-to-svg", "PDF to SVG", "from-pdf",
        "Convert PDF pages into scalable vector SVG files (zipped when multi-page).",
        "SVG", ".pdf", run_pdf_to_svg,
        keywords=("pdf to svg", "vector pdf"),
    ),
    FileeTool(
        "pdf_to_epub", "pdf-to-epub", "PDF to EPUB", "from-pdf",
        "Reflow a PDF into an EPUB e-book with one chapter per page and a table of contents.",
        "EPB", ".pdf", run_pdf_to_epub,
        options=(Option("title", "Book title", "text", default="", placeholder="Optional — defaults to the file name"),),
        keywords=("pdf to epub", "pdf to ebook"),
    ),
    FileeTool(
        "pdf_to_cbz", "pdf-to-cbz", "PDF to CBZ", "from-pdf",
        "Render each PDF page to an image and pack it as a comic-book CBZ archive.",
        "CBZ", ".pdf", run_pdf_to_cbz,
        options=(Option("dpi", "Page DPI", "select", (("96", "96"), ("150", "150"), ("200", "200"), ("300", "300")), "150"),),
        keywords=("pdf to cbz", "comic archive"),
    ),
    # ---------------------------------------------------------------- optimize
    FileeTool(
        "pdf_to_grayscale", "pdf-to-grayscale", "PDF to Grayscale", "optimize",
        "Flatten every PDF page to grayscale — smaller files and cheaper printing.",
        "GRY", ".pdf", run_pdf_to_grayscale,
        options=(Option("dpi", "Render DPI", "select", (("96", "96"), ("150", "150"), ("200", "200")), "150"),),
        keywords=("grayscale pdf", "black and white pdf"),
    ),
    # ---------------------------------------------------------------- markdown
    FileeTool(
        "markdown_to_html", "markdown-to-html", "Markdown to HTML", "markdown",
        "Render Markdown (tables and fenced code included) into a styled HTML page.",
        "MD", ".md,.markdown,.txt", run_markdown_to_html,
        keywords=("markdown to html", "md to html"),
    ),
    FileeTool(
        "markdown_to_pdf", "markdown-to-pdf", "Markdown to PDF", "markdown",
        "Typeset Markdown into a clean, paginated PDF document.",
        "MD", ".md,.markdown,.txt", run_markdown_to_pdf,
        keywords=("markdown to pdf", "md to pdf"),
    ),
    # ------------------------------------------------------------------- office
    FileeTool(
        "csv_to_excel", "csv-to-excel", "CSV to Excel", "office",
        "Turn a CSV file into a real XLSX workbook with every row preserved.",
        "CSV", ".csv", run_csv_to_excel,
        keywords=("csv to excel", "csv to xlsx"),
    ),
    FileeTool(
        "excel_to_csv", "excel-to-csv", "Excel to CSV", "office",
        "Export the active sheet of an XLSX workbook to a UTF-8 CSV file.",
        "XLS", ".xlsx,.xlsm", run_excel_to_csv,
        keywords=("excel to csv", "xlsx to csv"),
    ),
    # --------------------------------------------------------------------- data
    FileeTool(
        "data_convert", "data-convert", "Data Converter", "data",
        "Convert between JSON, YAML, TOML, XML and CSV in one click.",
        "DAT", ".json,.yaml,.yml,.toml,.xml,.csv", run_data_convert,
        options=(
            Option("source", "From", "select", (("json", "JSON"), ("yaml", "YAML"), ("toml", "TOML"), ("xml", "XML"), ("csv", "CSV")), "json"),
            Option("target", "To", "select", (("yaml", "YAML"), ("json", "JSON"), ("toml", "TOML"), ("xml", "XML"), ("csv", "CSV")), "yaml"),
        ),
        popular=True,
        keywords=("json to yaml", "yaml to json", "toml", "xml to json", "csv to json"),
    ),
    FileeTool(
        "subtitle_convert", "subtitle-convert", "Subtitle Converter", "data",
        "Convert subtitles between SRT, WebVTT and ASS/SSA with timing kept intact.",
        "SUB", ".srt,.vtt,.ass", run_subtitle_convert,
        options=(
            Option("source", "From", "select", (("srt", "SRT"), ("vtt", "WebVTT"), ("ass", "ASS/SSA")), "srt"),
            Option("target", "To", "select", (("vtt", "WebVTT"), ("srt", "SRT"), ("ass", "ASS/SSA")), "vtt"),
        ),
        keywords=("srt to vtt", "subtitle converter", "vtt to srt"),
    ),
    FileeTool(
        "archive_convert", "archive-convert", "Archive Converter", "data",
        "Repack ZIP and TAR archives into ZIP, TAR, TAR.GZ, TAR.BZ2 or TAR.XZ.",
        "ZIP", ".zip,.tar,.gz,.tgz,.bz2,.xz", run_archive_convert,
        options=(Option("target", "Convert to", "select", (("zip", "ZIP"), ("tar", "TAR"), ("tar.gz", "TAR.GZ"), ("tar.bz2", "TAR.BZ2"), ("tar.xz", "TAR.XZ")), "zip"),),
        keywords=("zip to tar", "tar to zip", "archive converter"),
    ),
    FileeTool(
        "create_zip", "create-zip", "Files to ZIP", "data",
        "Bundle several files into a single ZIP archive — handy for sharing results.",
        "ZIP", "any", run_create_zip, multiple=True,
        keywords=("create zip", "zip files", "compress files"),
    ),
    FileeTool(
        "font_convert", "font-convert", "Font Converter", "data",
        "Convert fonts between TTF, OTF, WOFF and WOFF2 for the web or desktop.",
        "FNT", ".ttf,.otf,.woff,.woff2", run_font_convert,
        options=(Option("target", "Convert to", "select", (("woff2", "WOFF2"), ("woff", "WOFF"), ("ttf", "TTF"), ("otf", "OTF")), "woff2"),),
        keywords=("ttf to woff2", "woff to ttf", "font converter"),
    ),
    # ------------------------------------------------------------------ HEIC
    FileeTool(
        "heic_convert", "heic-to-image", "HEIC to Image", "images",
        "Convert iPhone HEIC/HEIF photos to JPG, PNG, WebP, AVIF, GIF, BMP or TIFF.",
        "HEI", ".heic,.heif", run_heic_convert,
        options=(
            Option("target", "Convert to", "select", (("jpg", "JPG"), ("png", "PNG"), ("webp", "WebP"), ("avif", "AVIF"), ("gif", "GIF"), ("bmp", "BMP"), ("tiff", "TIFF")), "jpg"),
            Option("quality", "Quality (1–100)", "number", default="90", min=1, max=100),
        ),
        popular=True,
        keywords=("heic to jpg", "heic to png", "heif converter", "iphone photo converter"),
    ),
    FileeTool(
        "heic_to_pdf", "heic-to-pdf", "HEIC to PDF", "to-pdf",
        "Turn an iPhone HEIC/HEIF photo into a one-page PDF.",
        "HEI", ".heic,.heif", run_heic_to_pdf,
        keywords=("heic to pdf", "heif to pdf", "iphone photo to pdf"),
    ),
    FileeTool(
        "image_to_heic", "image-to-heic", "Image to HEIC", "images",
        "Convert JPG, PNG, WebP or AVIF images to HEIC/HEIF for smaller iPhone-friendly files.",
        "HEI", ".jpg,.jpeg,.png,.webp,.avif,.bmp,.tiff", run_image_to_heic,
        options=(Option("quality", "Quality (1–100)", "number", default="80", min=1, max=100),),
        keywords=("jpg to heic", "png to heic", "image to heif"),
    ),
)

FILEE_BY_SLUG = {tool.slug: tool for tool in FILEE_TOOLS}

CONTENT_TYPES = {
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp",
    "avif": "image/avif",
    "gif": "image/gif",
    "bmp": "image/bmp",
    "tiff": "image/tiff",
    "ico": "image/x-icon",
    "svg": "image/svg+xml",
    "pdf": "application/pdf",
    "txt": "text/plain; charset=utf-8",
    "html": "text/html; charset=utf-8",
    "md": "text/markdown; charset=utf-8",
    "json": "application/json",
    "yaml": "application/yaml",
    "yml": "application/yaml",
    "toml": "application/toml",
    "xml": "application/xml",
    "csv": "text/csv; charset=utf-8",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "epub": "application/epub+zip",
    "cbz": "application/vnd.comicbook+zip",
    "zip": "application/zip",
    "tar": "application/x-tar",
    "gz": "application/gzip",
    "bz2": "application/x-bzip2",
    "xz": "application/x-xz",
    "srt": "text/plain; charset=utf-8",
    "vtt": "text/vtt; charset=utf-8",
    "ass": "text/plain; charset=utf-8",
    "ttf": "font/ttf",
    "otf": "font/otf",
    "woff": "font/woff",
    "woff2": "font/woff2",
}


def content_type_for(filename: str) -> str:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext in CONTENT_TYPES:
        return CONTENT_TYPES[ext]
    guessed, _ = mimetypes.guess_type(filename)
    return guessed or "application/octet-stream"
