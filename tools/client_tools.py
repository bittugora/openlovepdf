"""Client-side tools: everything runs in the browser, nothing is uploaded.

These tools cover the gap analysis of mb2kb.com (exact-size image and PDF
compression), cloudconvert.com (file-type conversions) and the open-source
projects reviewed for this release (Stirling-PDF, MinerU, docling,
paperless-ngx, marker, PDFMathTranslate, OCRmyPDF, univer, koreader,
opendataloader-pdf, koodo-reader, readest, pdfcraft, surya, pdf-inspector).

Each entry names a function in ``static/js/olp-client.js`` (``client``) that
reads the File objects with the File API, processes them with canvas /
pdf-lib / PDF.js / JSZip / js-yaml and returns a Blob. The view only renders
the page: no upload endpoint, no server temp file, no storage.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .filee_tools import Option


@dataclass(frozen=True)
class ClientTool:
    slug: str
    path: str
    label: str
    category: str
    description: str
    badge: str
    accepts: str
    client: str  # key in OLPClient.TOOLS
    options: tuple[Option, ...] = ()
    multiple: bool = False
    text_input: bool = False
    popular: bool = False
    keywords: tuple[str, ...] = field(default_factory=tuple)

    @property
    def url_name(self) -> str:
        return f"tools:{self.slug}"


def _size_tool(kind: str, kb: int) -> ClientTool:
    """One exact-size compressor, mirroring mb2kb.com's per-size pages."""
    is_image = kind == "image"
    noun = "Image" if is_image else "PDF"
    article = "an" if is_image else "a"
    slug = f"compress_{kind}_{kb}kb"
    path = f"compress-{kind}-to-{kb}kb"
    accepts = ".jpg,.jpeg,.png,.webp" if is_image else ".pdf"
    client = "compress_image_target" if is_image else "compress_pdf_target"
    return ClientTool(
        slug=slug,
        path=path,
        label=f"Compress {noun} to {kb} kB",
        category="images" if is_image else "optimize",
        description=(
            f"Shrink {article} {noun} to about {kb} kB in your browser. "
            "Nothing is uploaded — the file stays on your device."
        ),
        badge=f"{kb}K",
        accepts=accepts,
        client=client,
        options=(
            Option("target", "Target size", "number", default=str(kb), min=1, max=102400),
            Option("unit", "Unit", "select", (("kb", "kB"), ("mb", "MB")), "kb"),
        ),
        keywords=(f"compress {kind} to {kb}kb", f"reduce {kind} size", f"{kb}kb {kind}"),
    )


CLIENT_TOOLS: tuple[ClientTool, ...] = (
    # ------------------------------------------------- mb2kb: exact-size images
    *(_size_tool("image", kb) for kb in (20, 50, 100, 150, 200, 250, 300, 350)),
    # --------------------------------------------------- mb2kb: exact-size PDFs
    *(_size_tool("pdf", kb) for kb in (20, 50, 100, 150, 200, 250, 300, 350)),
    # ------------------------------------------- cloudconvert-style conversions
    ClientTool(
        "pdf_to_images", "pdf-to-images", "PDF to Images", "from-pdf",
        "Render every PDF page to JPG or PNG in your browser. Multi-page PDFs arrive as a ZIP.",
        "IMG", ".pdf", "pdf_to_images",
        options=(
            Option("format", "Image format", "select", (("jpg", "JPG"), ("png", "PNG")), "jpg"),
            Option("scale", "Resolution", "select", (("1", "1× (screen)"), ("1.5", "1.5× (default)"), ("2", "2× (print)"), ("3", "3× (high)")), "1.5"),
        ),
        popular=True,
        keywords=("pdf to images", "pdf to jpg", "pdf to png", "render pdf"),
    ),
    ClientTool(
        "images_to_pdf", "images-to-pdf", "Images to PDF", "to-pdf",
        "Combine JPG and PNG images into one PDF in your browser — no upload.",
        "PDF", ".jpg,.jpeg,.png", "images_to_pdf", multiple=True,
        popular=True,
        keywords=("images to pdf", "jpg to pdf", "png to pdf", "combine images"),
    ),
    ClientTool(
        "pdf_to_text", "pdf-to-text", "PDF to Text", "from-pdf",
        "Extract the text of every page in your browser and download it as a .txt file.",
        "TXT", ".pdf", "pdf_to_text",
        keywords=("pdf to text", "pdf to txt", "extract text"),
    ),
    # ------------------------------------------------ repo-inspired (browser)
    ClientTool(
        "pdf_inspector", "pdf-inspector", "PDF Inspector", "markdown",
        "Classify a PDF as text-based, scanned or mixed, and report pages, words and text coverage — in your browser.",
        "INS", ".pdf", "pdf_inspect",
        keywords=("pdf inspector", "pdf type", "scanned pdf", "pdf analysis"),
    ),
    ClientTool(
        "pdf_to_markdown_browser", "pdf-to-markdown-browser", "PDF to Markdown (browser)", "markdown",
        "Convert a PDF to Markdown in your browser with heading and paragraph detection — nothing leaves your device.",
        "MD", ".pdf", "pdf_to_markdown",
        keywords=("pdf to markdown", "pdf to md", "markdown converter"),
    ),
    ClientTool(
        "extract_zip", "extract-zip", "Extract ZIP", "data",
        "Unzip an archive in your browser and download the contents as a new ZIP — no upload.",
        "ZIP", ".zip", "extract_zip",
        keywords=("extract zip", "unzip", "open zip"),
    ),
    ClientTool(
        "word_count", "word-count", "Word Count", "utilities",
        "Count words, characters and lines in your browser as you type.",
        "CNT", "text", "word_count", text_input=True,
        keywords=("word count", "character count", "text counter"),
    ),
)

CLIENT_BY_SLUG = {tool.slug: tool for tool in CLIENT_TOOLS}
