"""Registry for the competitor-gap tools (see tools/pro_ops.py).

These are the tools the competitor scan found on iLovePDF, Smallpdf, PDF24,
Sejda, PDF2Go, PDF Candy, 11zon, HiPDF, pdfFiller, 2pdf and friends that the
81-tool catalogue did not have yet: PDF editing (page numbers, watermark,
sign, redact, flatten, resize, compare, extract, n-up, overlay, metadata,
header/footer), image extras, generators and text utilities.

They reuse the same single view (``tools.views.filee_tool_view``) and the same
single template (``tools/filee_tool.html``) as the Filee-derived tools.
"""

from __future__ import annotations

from . import pro_ops as p
from .filee_ops import FileeError
from .filee_tools import FileeTool, Option, _int_opt, _one, _opt


def _text(opts: dict) -> str:
    return str(opts.get("text", "") or "")


def _float_opt(opts: dict, name: str, default: float) -> float:
    raw = _opt(opts, name, "")
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise FileeError(f"“{raw}” is not a valid number.") from exc


def _two(files: list[tuple[str, bytes]]) -> tuple[tuple[str, bytes], tuple[str, bytes]]:
    if len(files) < 2:
        raise FileeError("Choose two files for this tool.")
    return files[0], files[1]


# --------------------------------------------------------------------------- runners
def run_add_page_numbers(files, opts):
    name, data = _one(files)
    out = p.add_page_numbers(
        data,
        position=_opt(opts, "position", "bottom-center"),
        start=_int_opt(opts, "start", 1),
        fmt=_opt(opts, "format", "{n}"),
        fontsize=_float_opt(opts, "fontsize", 11),
        color=_opt(opts, "color", "#16121f"),
    )
    return out, f"{p._safe_name(name).rsplit('.', 1)[0]}-numbered.pdf"


def run_add_watermark(files, opts):
    name, data = _one(files)
    out = p.add_watermark(
        data,
        text=_opt(opts, "text", "CONFIDENTIAL"),
        opacity=_float_opt(opts, "opacity", 0.18),
        angle=_float_opt(opts, "angle", 45),
        fontsize=_float_opt(opts, "fontsize", 64),
        color=_opt(opts, "color", "#e11d48"),
        position=_opt(opts, "position", "center"),
        pages=_opt(opts, "pages", ""),
    )
    return out, f"{p._safe_name(name).rsplit('.', 1)[0]}-watermarked.pdf"


def run_sign_pdf(files, opts):
    if len(files) < 2:
        raise FileeError("Choose the PDF and a signature image (PNG or JPG).")
    pdf_name, pdf_data = files[0]
    _, sig_data = files[1]
    out = p.sign_pdf(
        pdf_data,
        sig_data,
        page_spec=_opt(opts, "page", "last"),
        width_frac=_float_opt(opts, "width", 0.28),
        x_frac=_float_opt(opts, "x", 0.62),
        y_frac=_float_opt(opts, "y", 0.78),
    )
    return out, f"{p._safe_name(pdf_name).rsplit('.', 1)[0]}-signed.pdf"


def run_redact_pdf(files, opts):
    name, data = _one(files)
    out = p.redact_pdf(data, terms=_opt(opts, "terms", ""), color=_opt(opts, "color", "#000000"))
    return out, f"{p._safe_name(name).rsplit('.', 1)[0]}-redacted.pdf"


def run_flatten_pdf(files, opts):
    name, data = _one(files)
    out = p.flatten_pdf(data, dpi=_int_opt(opts, "dpi", 150))
    return out, f"{p._safe_name(name).rsplit('.', 1)[0]}-flattened.pdf"


def run_resize_pdf(files, opts):
    name, data = _one(files)
    out = p.resize_pdf(data, size=_opt(opts, "size", "a4"), orientation=_opt(opts, "orientation", "auto"))
    return out, f"{p._safe_name(name).rsplit('.', 1)[0]}-{_opt(opts, 'size', 'a4')}.pdf"


def run_compare_pdf(files, opts):
    (_, first), (_, second) = _two(files)
    return p.compare_pdf(first, second), "pdf-comparison.html"


def run_extract_pages(files, opts):
    name, data = _one(files)
    out = p.extract_pages(data, ranges=_opt(opts, "pages", ""))
    return out, f"{p._safe_name(name).rsplit('.', 1)[0]}-pages.pdf"


def run_extract_images(files, opts):
    name, data = _one(files)
    return p.extract_images(data), f"{p._safe_name(name).rsplit('.', 1)[0]}-images.zip"


def run_reverse_pdf(files, opts):
    name, data = _one(files)
    return p.reverse_pdf(data), f"{p._safe_name(name).rsplit('.', 1)[0]}-reversed.pdf"


def run_n_up_pdf(files, opts):
    name, data = _one(files)
    out = p.n_up_pdf(data, per_sheet=_int_opt(opts, "per_sheet", 4))
    return out, f"{p._safe_name(name).rsplit('.', 1)[0]}-nup.pdf"


def run_overlay_pdf(files, opts):
    (_, base), (_, overlay) = _two(files)
    out = p.overlay_pdf(base, overlay, mode=_opt(opts, "mode", "overlay"))
    return out, "overlaid.pdf"


def run_edit_metadata(files, opts):
    name, data = _one(files)
    out = p.edit_metadata(
        data,
        title=_opt(opts, "title", ""),
        author=_opt(opts, "author", ""),
        subject=_opt(opts, "subject", ""),
        keywords=_opt(opts, "keywords", ""),
        creator=_opt(opts, "creator", ""),
    )
    return out, f"{p._safe_name(name).rsplit('.', 1)[0]}-metadata.pdf"


def run_header_footer(files, opts):
    name, data = _one(files)
    out = p.header_footer(
        data,
        header=_opt(opts, "header", ""),
        footer=_opt(opts, "footer", ""),
        fontsize=_float_opt(opts, "fontsize", 10),
        color=_opt(opts, "color", "#16121f"),
    )
    return out, f"{p._safe_name(name).rsplit('.', 1)[0]}-header-footer.pdf"


def run_pdf_to_gif(files, opts):
    name, data = _one(files)
    out = p.pdf_to_gif(data, dpi=_int_opt(opts, "dpi", 96), duration=_int_opt(opts, "duration", 800))
    return out, f"{p._safe_name(name).rsplit('.', 1)[0]}.gif"


def run_summarize_pdf(files, opts):
    name, data = _one(files)
    out, ext = p.summarize_pdf(data, sentences=_int_opt(opts, "sentences", 5), fmt=_opt(opts, "format", "pdf"))
    return out, f"{p._safe_name(name).rsplit('.', 1)[0]}-summary.{ext}"


def run_txt_to_pdf(files, opts):
    name, data = _one(files)
    return p.txt_to_pdf(data), f"{p._safe_name(name).rsplit('.', 1)[0]}.pdf"


def run_csv_to_pdf(files, opts):
    name, data = _one(files)
    return p.csv_to_pdf(data), f"{p._safe_name(name).rsplit('.', 1)[0]}.pdf"


def run_excel_to_json(files, opts):
    name, data = _one(files)
    return p.excel_to_json(data), f"{p._safe_name(name).rsplit('.', 1)[0]}.json"


def run_json_to_excel(files, opts):
    name, data = _one(files)
    return p.json_to_excel(data), f"{p._safe_name(name).rsplit('.', 1)[0]}.xlsx"


def run_rotate_image(files, opts):
    name, data = _one(files)
    out, ext = p.rotate_image(data, angle=_int_opt(opts, "angle", 90), flip=_opt(opts, "flip", "none"))
    return out, f"{p._safe_name(name).rsplit('.', 1)[0]}-rotated.{ext}"


def run_crop_image(files, opts):
    name, data = _one(files)
    out, ext = p.crop_image(
        data,
        left=_float_opt(opts, "left", 0),
        top=_float_opt(opts, "top", 0),
        right=_float_opt(opts, "right", 0),
        bottom=_float_opt(opts, "bottom", 0),
        shape=_opt(opts, "shape", "rect"),
    )
    return out, f"{p._safe_name(name).rsplit('.', 1)[0]}-cropped.{ext}"


def run_image_merge(files, opts):
    if len(files) < 2:
        raise FileeError("Choose at least two images to merge.")
    out = p.image_merge(files, direction=_opt(opts, "direction", "horizontal"), gap=_int_opt(opts, "gap", 12))
    return out, "merged-image.png"


def run_image_to_grayscale(files, opts):
    name, data = _one(files)
    out, ext = p.image_to_grayscale(data)
    return out, f"{p._safe_name(name).rsplit('.', 1)[0]}-grayscale.{ext}"


def run_gif_to_images(files, opts):
    name, data = _one(files)
    return p.gif_to_images(data), f"{p._safe_name(name).rsplit('.', 1)[0]}-frames.zip"


def run_images_to_gif(files, opts):
    if len(files) < 2:
        raise FileeError("Choose at least two images to build a GIF.")
    out = p.images_to_gif(files, duration=_int_opt(opts, "duration", 500), max_width=_int_opt(opts, "max_width", 480))
    return out, "animation.gif"


def run_color_extractor(files, opts):
    name, data = _one(files)
    return p.color_extractor(data, count=_int_opt(opts, "count", 8)), f"{p._safe_name(name).rsplit('.', 1)[0]}-colors.json"


def run_watermark_image(files, opts):
    name, data = _one(files)
    out, ext = p.watermark_image(
        data,
        text=_opt(opts, "text", "OpenLovePDF"),
        opacity=_float_opt(opts, "opacity", 0.35),
        position=_opt(opts, "position", "bottom-right"),
    )
    return out, f"{p._safe_name(name).rsplit('.', 1)[0]}-watermarked.{ext}"


def run_passport_photo(files, opts):
    name, data = _one(files)
    out, ext = p.passport_photo(data, size=_opt(opts, "size", "2x2in"))
    return out, f"{p._safe_name(name).rsplit('.', 1)[0]}-photo.{ext}"


def run_signature_generator(files, opts):
    text = _opt(opts, "text", "") or _text(opts)
    out = p.signature_generator(text=text, color=_opt(opts, "color", "#16121f"), style=_opt(opts, "style", "script"))
    return out, "signature.png"


def run_qr_code(files, opts):
    value = _opt(opts, "value", "") or _text(opts)
    out, ext = p.qr_code(value=value, size=_int_opt(opts, "size", 512), fmt=_opt(opts, "format", "png"))
    return out, f"qr-code.{ext}"


def run_barcode_generator(files, opts):
    value = _opt(opts, "value", "") or _text(opts)
    out, ext = p.barcode_generator(value=value, fmt=_opt(opts, "format", "png"))
    return out, f"barcode.{ext}"


def run_invoice_generator(files, opts):
    out = p.invoice_generator(
        from_name=_opt(opts, "from_name", ""),
        to_name=_opt(opts, "to_name", ""),
        invoice_number=_opt(opts, "invoice_number", "INV-001"),
        date=_opt(opts, "date", ""),
        items=_opt(opts, "items", ""),
        tax=_float_opt(opts, "tax", 0),
        notes=_opt(opts, "notes", ""),
    )
    return out, "invoice.pdf"


def run_receipt_generator(files, opts):
    out = p.receipt_generator(
        store=_opt(opts, "store", ""),
        items=_opt(opts, "items", ""),
        tax=_float_opt(opts, "tax", 0),
        payment=_opt(opts, "payment", "Cash"),
        date=_opt(opts, "date", ""),
    )
    return out, "receipt.pdf"


def run_password_generator(files, opts):
    out = p.password_generator(
        length=_int_opt(opts, "length", 20),
        symbols=_opt(opts, "symbols", "yes") == "yes",
        numbers=_opt(opts, "numbers", "yes") == "yes",
        count=_int_opt(opts, "count", 5),
    )
    return out, "passwords.txt"


def run_case_converter(files, opts):
    return p.case_converter(_text(opts), mode=_opt(opts, "mode", "upper")), "converted-text.txt"


def run_remove_line_breaks(files, opts):
    return p.remove_line_breaks(_text(opts)), "clean-text.txt"


def run_text_diff(files, opts):
    (_, first), (_, second) = _two(files)
    return p.text_diff(first, second), "text-comparison.html"


# --------------------------------------------------------------------------- registry
PRO_TOOLS: tuple[FileeTool, ...] = (
    # ------------------------------------------------------------ PDF editing
    FileeTool(
        "add_page_numbers", "add-page-numbers", "Add Page Numbers", "edit",
        "Stamp page numbers on every page: position, start number, format and colour.",
        "NUM", ".pdf", run_add_page_numbers,
        options=(
            Option("position", "Position", "select", (
                ("bottom-center", "Bottom centre"), ("bottom-right", "Bottom right"),
                ("bottom-left", "Bottom left"), ("top-center", "Top centre"),
                ("top-right", "Top right"), ("top-left", "Top left"),
            ), "bottom-center"),
            Option("start", "Start at", "number", default="1", min=0, max=9999),
            Option("format", "Format ({n} = page, {total} = total)", "text", default="{n}", placeholder="{n} of {total}"),
            Option("fontsize", "Font size", "number", default="11", min=6, max=48),
            Option("color", "Colour", "text", default="#16121f"),
        ),
        popular=True,
        keywords=("page numbers", "add page numbers", "number pages", "pagination"),
    ),
    FileeTool(
        "add_watermark", "add-watermark", "Add Watermark", "edit",
        "Put a text watermark on a PDF: opacity, angle, size, colour, page range or tiled.",
        "WMK", ".pdf", run_add_watermark,
        options=(
            Option("text", "Watermark text", "text", default="CONFIDENTIAL"),
            Option("position", "Layout", "select", (("center", "Centre"), ("tile", "Tiled across the page")), "center"),
            Option("opacity", "Opacity (0.02–1)", "number", default="0.18", min=0.02, max=1),
            Option("angle", "Angle (degrees)", "number", default="45", min=-90, max=90),
            Option("fontsize", "Font size", "number", default="64", min=8, max=240),
            Option("color", "Colour", "text", default="#e11d48"),
            Option("pages", "Pages (blank = all)", "text", default="", placeholder="1-3,5"),
        ),
        popular=True,
        keywords=("watermark", "add watermark", "stamp pdf", "draft"),
    ),
    FileeTool(
        "sign_pdf", "sign-pdf", "Sign PDF", "edit",
        "Place a signature image on a PDF — last page, first page or every page.",
        "SGN", ".pdf", run_sign_pdf, two_files=True,
        options=(
            Option("page", "Apply to", "select", (("last", "Last page"), ("first", "First page"), ("all", "Every page")), "last"),
            Option("width", "Signature width (0.05–0.9 of page)", "number", default="0.28", min=0.05, max=0.9),
            Option("x", "Horizontal position (0–0.95)", "number", default="0.62", min=0, max=0.95),
            Option("y", "Vertical position (0–0.95)", "number", default="0.78", min=0, max=0.95),
        ),
        popular=True,
        keywords=("sign pdf", "esign", "signature", "sign document"),
    ),
    FileeTool(
        "redact_pdf", "redact-pdf", "Redact PDF", "security",
        "Permanently black out words or phrases: the text is removed, not just covered.",
        "RDT", ".pdf", run_redact_pdf,
        options=(
            Option("terms", "Words or phrases to redact (comma or newline separated)", "text", default="", placeholder="confidential, account number"),
            Option("color", "Box colour", "text", default="#000000"),
        ),
        keywords=("redact", "black out", "redaction", "hide text"),
    ),
    FileeTool(
        "flatten_pdf", "flatten-pdf", "Flatten PDF", "optimize",
        "Merge every layer, form field and annotation into one flat image-based PDF.",
        "FLT", ".pdf", run_flatten_pdf,
        options=(Option("dpi", "Render DPI", "select", (("96", "96"), ("150", "150"), ("200", "200"), ("300", "300")), "150"),),
        keywords=("flatten pdf", "flatten", "merge layers"),
    ),
    FileeTool(
        "resize_pdf", "resize-pdf", "Resize PDF Pages", "organize",
        "Fit every page to A4, A3, A5, Letter or Legal, portrait or landscape.",
        "RSZ", ".pdf", run_resize_pdf,
        options=(
            Option("size", "Page size", "select", (("a4", "A4"), ("a3", "A3"), ("a5", "A5"), ("letter", "Letter"), ("legal", "Legal")), "a4"),
            Option("orientation", "Orientation", "select", (("auto", "Keep original"), ("portrait", "Portrait"), ("landscape", "Landscape")), "auto"),
        ),
        keywords=("resize pdf", "change page size", "a4", "letter"),
    ),
    FileeTool(
        "compare_pdf", "compare-pdf", "Compare PDF", "organize",
        "Compare two PDFs page by page and highlight the text differences.",
        "CMP", ".pdf", run_compare_pdf, two_files=True,
        keywords=("compare pdf", "diff pdf", "pdf comparison"),
    ),
    FileeTool(
        "extract_pages", "extract-pages", "Extract Pages", "organize",
        "Pull selected pages into a new PDF — ranges like 1-3,7,10-12.",
        "EXT", ".pdf", run_extract_pages,
        options=(Option("pages", "Pages to keep", "text", default="", placeholder="1-3,7,10-12"),),
        popular=True,
        keywords=("extract pages", "select pages", "page range"),
    ),
    FileeTool(
        "reverse_pdf", "reverse-pdf", "Reverse PDF", "organize",
        "Flip the page order of a PDF end to start.",
        "REV", ".pdf", run_reverse_pdf,
        keywords=("reverse pdf", "reverse pages", "backwards"),
    ),
    FileeTool(
        "n_up_pdf", "n-up-pdf", "N-up PDF", "organize",
        "Place 2, 4, 6 or 9 pages on each sheet to save paper and ink.",
        "NUP", ".pdf", run_n_up_pdf,
        options=(Option("per_sheet", "Pages per sheet", "select", (("2", "2"), ("4", "4"), ("6", "6"), ("9", "9")), "4"),),
        keywords=("n-up", "pages per sheet", "multiple pages", "booklet"),
    ),
    FileeTool(
        "overlay_pdf", "overlay-pdf", "Overlay PDF", "organize",
        "Overlay one PDF on top of another — letterhead, stamp or watermark layer.",
        "OVL", ".pdf", run_overlay_pdf, two_files=True,
        options=(Option("mode", "Place the second PDF", "select", (("overlay", "On top"), ("under", "Underneath")), "overlay"),),
        keywords=("overlay pdf", "stamp pdf", "combine layers"),
    ),
    FileeTool(
        "edit_metadata", "edit-metadata", "Edit PDF Metadata", "edit",
        "Change title, author, subject, keywords and creator stored in a PDF.",
        "MTA", ".pdf", run_edit_metadata,
        options=(
            Option("title", "Title", "text", default=""),
            Option("author", "Author", "text", default=""),
            Option("subject", "Subject", "text", default=""),
            Option("keywords", "Keywords", "text", default=""),
            Option("creator", "Creator", "text", default=""),
        ),
        keywords=("pdf metadata", "edit metadata", "pdf properties"),
    ),
    FileeTool(
        "header_footer", "header-footer", "Header & Footer", "edit",
        "Add a running header and footer to every page. Use {page} and {total}.",
        "HDR", ".pdf", run_header_footer,
        options=(
            Option("header", "Header text", "text", default="", placeholder="Report title"),
            Option("footer", "Footer text", "text", default="", placeholder="Page {page} of {total}"),
            Option("fontsize", "Font size", "number", default="10", min=6, max=36),
            Option("color", "Colour", "text", default="#16121f"),
        ),
        keywords=("header footer", "add header", "page footer"),
    ),
    FileeTool(
        "pdf_to_gif", "pdf-to-gif", "PDF to GIF", "from-pdf",
        "Turn PDF pages into an animated GIF — handy for previews and sharing.",
        "GIF", ".pdf", run_pdf_to_gif,
        options=(
            Option("dpi", "Render DPI", "select", (("72", "72"), ("96", "96"), ("120", "120"), ("150", "150")), "96"),
            Option("duration", "Frame duration (ms)", "number", default="800", min=100, max=5000),
        ),
        keywords=("pdf to gif", "animated gif", "pdf preview"),
    ),
    FileeTool(
        "summarize_pdf", "summarize-pdf", "Summarize PDF", "markdown",
        "Extract the most important sentences from a PDF into a short summary.",
        "SUM", ".pdf", run_summarize_pdf,
        options=(
            Option("sentences", "Sentences in summary", "number", default="5", min=1, max=30),
            Option("format", "Output", "select", (("pdf", "PDF"), ("txt", "Text")), "pdf"),
        ),
        keywords=("summarize pdf", "pdf summary", "key points"),
    ),
    FileeTool(
        "txt_to_pdf", "txt-to-pdf", "TXT to PDF", "to-pdf",
        "Turn a plain text file into a clean, paginated PDF.",
        "TXT", ".txt,.log,.md,.csv", run_txt_to_pdf,
        keywords=("txt to pdf", "text to pdf", "plain text"),
    ),
    FileeTool(
        "csv_to_pdf", "csv-to-pdf", "CSV to PDF", "to-pdf",
        "Render a CSV table as a readable PDF with a styled header row.",
        "CSV", ".csv", run_csv_to_pdf,
        keywords=("csv to pdf", "table to pdf", "spreadsheet to pdf"),
    ),
    # ---------------------------------------------------------------- data
    FileeTool(
        "excel_to_json", "excel-to-json", "Excel to JSON", "data",
        "Convert the active sheet of an XLSX workbook into a JSON array of objects.",
        "XLS", ".xlsx,.xlsm", run_excel_to_json,
        keywords=("excel to json", "xlsx to json", "spreadsheet json"),
    ),
    FileeTool(
        "json_to_excel", "json-to-excel", "JSON to Excel", "data",
        "Turn JSON (an array of objects or a key/value map) into an XLSX workbook.",
        "JSN", ".json", run_json_to_excel,
        keywords=("json to excel", "json to xlsx", "json table"),
    ),
    # ---------------------------------------------------------------- images
    FileeTool(
        "rotate_image", "rotate-image", "Rotate & Flip Image", "images",
        "Rotate an image by 90°, 180° or 270° and flip it horizontally or vertically.",
        "ROT", ".jpg,.jpeg,.png,.webp,.avif,.gif,.bmp,.tiff", run_rotate_image,
        options=(
            Option("angle", "Rotate", "select", (("90", "90° clockwise"), ("180", "180°"), ("270", "270° clockwise"), ("0", "No rotation")), "90"),
            Option("flip", "Flip", "select", (("none", "None"), ("horizontal", "Horizontal"), ("vertical", "Vertical")), "none"),
        ),
        keywords=("rotate image", "flip image", "mirror photo"),
    ),
    FileeTool(
        "crop_image", "crop-image", "Crop Image", "images",
        "Trim an image by percentage from each edge, or cut it into a circle.",
        "CRP", ".jpg,.jpeg,.png,.webp,.avif,.bmp,.tiff", run_crop_image,
        options=(
            Option("left", "Trim left (%)", "number", default="0", min=0, max=45),
            Option("right", "Trim right (%)", "number", default="0", min=0, max=45),
            Option("top", "Trim top (%)", "number", default="0", min=0, max=45),
            Option("bottom", "Trim bottom (%)", "number", default="0", min=0, max=45),
            Option("shape", "Shape", "select", (("rect", "Rectangle"), ("circle", "Circle")), "rect"),
        ),
        keywords=("crop image", "crop photo", "circle crop"),
    ),
    FileeTool(
        "image_merge", "image-merge", "Merge Images", "images",
        "Join several images side by side or stacked vertically into one picture.",
        "MRG", ".jpg,.jpeg,.png,.webp,.avif,.gif,.bmp,.tiff", run_image_merge, multiple=True,
        options=(
            Option("direction", "Direction", "select", (("horizontal", "Side by side"), ("vertical", "Stacked")), "horizontal"),
            Option("gap", "Gap in px", "number", default="12", min=0, max=200),
        ),
        keywords=("merge images", "combine images", "join photos", "collage"),
    ),
    FileeTool(
        "image_to_grayscale", "image-to-grayscale", "Image to Grayscale", "images",
        "Convert a colour photo into a clean black-and-white PNG.",
        "GRY", ".jpg,.jpeg,.png,.webp,.avif,.bmp,.tiff", run_image_to_grayscale,
        keywords=("grayscale image", "black and white photo", "desaturate"),
    ),
    FileeTool(
        "gif_to_images", "gif-to-images", "GIF to Images", "images",
        "Split an animated GIF into its frames as a ZIP of PNG files.",
        "GIF", ".gif", run_gif_to_images,
        keywords=("gif to png", "gif frames", "extract gif"),
    ),
    FileeTool(
        "images_to_gif", "images-to-gif", "Images to GIF", "images",
        "Build an animated GIF from a set of images, with frame timing and width control.",
        "GIF", ".jpg,.jpeg,.png,.webp,.avif,.bmp", run_images_to_gif, multiple=True,
        options=(
            Option("duration", "Frame duration (ms)", "number", default="500", min=50, max=5000),
            Option("max_width", "Max width in px", "number", default="480", min=64, max=2000),
        ),
        keywords=("images to gif", "make gif", "animated gif"),
    ),
    FileeTool(
        "color_extractor", "color-extractor", "Color Extractor", "images",
        "Pull the dominant colour palette out of a photo as hex and RGB values.",
        "CLR", ".jpg,.jpeg,.png,.webp,.avif,.bmp", run_color_extractor,
        options=(Option("count", "Number of colours", "number", default="8", min=2, max=24),),
        keywords=("color palette", "color extractor", "dominant colors", "hex"),
    ),
    FileeTool(
        "watermark_image", "watermark-image", "Watermark Image", "images",
        "Add a text watermark to a photo in any corner or the centre.",
        "WMK", ".jpg,.jpeg,.png,.webp,.avif,.bmp", run_watermark_image,
        options=(
            Option("text", "Watermark text", "text", default="OpenLovePDF"),
            Option("opacity", "Opacity (0.05–1)", "number", default="0.35", min=0.05, max=1),
            Option("position", "Position", "select", (("bottom-right", "Bottom right"), ("bottom-left", "Bottom left"), ("top-right", "Top right"), ("top-left", "Top left"), ("center", "Centre")), "bottom-right"),
        ),
        keywords=("watermark image", "photo watermark", "copyright photo"),
    ),
    FileeTool(
        "passport_photo", "passport-photo", "Passport Photo", "images",
        "Crop and resize a photo to passport sizes: 2×2 in, 35×45 mm, 33×48 mm or 1×1 in.",
        "PHT", ".jpg,.jpeg,.png,.webp,.bmp", run_passport_photo,
        options=(Option("size", "Photo size", "select", (("2x2in", "2×2 in (US)"), ("35x45mm", "35×45 mm (EU)"), ("33x48mm", "33×48 mm (China)"), ("1x1in", "1×1 in")), "2x2in"),),
        keywords=("passport photo", "id photo", "photo size"),
    ),
    # ------------------------------------------------------------ generators
    FileeTool(
        "signature_generator", "signature-generator", "Signature Generator", "edit",
        "Type a name and get a signature image (PNG, transparent) in script or serif style.",
        "SIG", "text", run_signature_generator, text_input=True,
        options=(
            Option("text", "Name to sign", "text", default="", placeholder="Ada Lovelace"),
            Option("style", "Style", "select", (("script", "Script"), ("serif", "Serif italic")), "script"),
            Option("color", "Ink colour", "text", default="#16121f"),
        ),
        keywords=("signature generator", "make signature", "digital signature"),
    ),
    FileeTool(
        "qr_code", "qr-code-generator", "QR Code Generator", "data",
        "Turn any text or URL into a QR code as PNG or SVG.",
        "QR", "text", run_qr_code, text_input=True,
        options=(
            Option("text", "Text or URL", "text", default="", placeholder="https://openlovepdf.com"),
            Option("size", "PNG size in px", "number", default="512", min=64, max=2048),
            Option("format", "Format", "select", (("png", "PNG"), ("svg", "SVG")), "png"),
        ),
        popular=True,
        keywords=("qr code", "qr generator", "qrcode"),
    ),
    FileeTool(
        "barcode_generator", "barcode-generator", "Barcode Generator", "data",
        "Create a Code 128 barcode as PNG or SVG from any text or number.",
        "BAR", "text", run_barcode_generator, text_input=True,
        options=(
            Option("text", "Barcode value", "text", default="", placeholder="1234567890"),
            Option("format", "Format", "select", (("png", "PNG"), ("svg", "SVG")), "png"),
        ),
        keywords=("barcode", "barcode generator", "code 128"),
    ),
    FileeTool(
        "invoice_generator", "invoice-generator", "Invoice Generator", "data",
        "Build a clean invoice PDF: from, bill to, line items, tax and total.",
        "INV", "text", run_invoice_generator, text_input=True,
        options=(
            Option("from_name", "From (your business)", "text", default="", placeholder="Your business\nStreet, City"),
            Option("to_name", "Bill to", "text", default="", placeholder="Client name\nAddress"),
            Option("invoice_number", "Invoice number", "text", default="INV-001"),
            Option("date", "Date", "text", default="", placeholder="21 Dec 2026"),
            Option("items", "Items — one per line: description | qty | price", "text", default="", placeholder="Design work | 1 | 250"),
            Option("tax", "Tax %", "number", default="0", min=0, max=100),
            Option("notes", "Notes", "text", default=""),
        ),
        keywords=("invoice generator", "invoice pdf", "billing"),
    ),
    FileeTool(
        "receipt_generator", "receipt-generator", "Receipt Generator", "data",
        "Create a compact receipt PDF with items, tax, total and payment method.",
        "RCP", "text", run_receipt_generator, text_input=True,
        options=(
            Option("store", "Store name", "text", default="", placeholder="Your store"),
            Option("items", "Items — one per line: name | price", "text", default="", placeholder="Coffee | 3.50"),
            Option("tax", "Tax %", "number", default="0", min=0, max=100),
            Option("payment", "Payment method", "select", (("Cash", "Cash"), ("Card", "Card"), ("UPI", "UPI"), ("Bank transfer", "Bank transfer")), "Cash"),
            Option("date", "Date", "text", default=""),
        ),
        keywords=("receipt generator", "receipt pdf", "till receipt"),
    ),
    FileeTool(
        "password_generator", "password-generator", "Password Generator", "utilities",
        "Generate strong random passwords with letters, numbers and symbols.",
        "KEY", "text", run_password_generator, text_input=True,
        options=(
            Option("length", "Length", "number", default="20", min=6, max=128),
            Option("count", "How many", "number", default="5", min=1, max=50),
            Option("numbers", "Include numbers", "select", (("yes", "Yes"), ("no", "No")), "yes"),
            Option("symbols", "Include symbols", "select", (("yes", "Yes"), ("no", "No")), "yes"),
        ),
        keywords=("password generator", "strong password", "random password"),
    ),
    # ---------------------------------------------------------------- text
    FileeTool(
        "case_converter", "case-converter", "Case Converter", "utilities",
        "Switch text between UPPER, lower, Title, Sentence, snake_case, kebab-case, camelCase and PascalCase.",
        "CSE", "text", run_case_converter, text_input=True,
        options=(
            Option("text", "Text to convert", "text", default="", placeholder="Type or paste your text here..."),
            Option("mode", "Convert to", "select", (
                ("upper", "UPPERCASE"), ("lower", "lowercase"), ("title", "Title Case"),
                ("sentence", "Sentence case"), ("snake", "snake_case"), ("kebab", "kebab-case"),
                ("camel", "camelCase"), ("pascal", "PascalCase"),
            ), "upper"),
        ),
        keywords=("case converter", "uppercase", "lowercase", "snake case", "camel case"),
    ),
    FileeTool(
        "remove_line_breaks", "remove-line-breaks", "Remove Line Breaks", "utilities",
        "Join lines into one paragraph: line breaks become single spaces.",
        "BRK", "text", run_remove_line_breaks, text_input=True,
        keywords=("remove line breaks", "join lines", "unwrap text"),
    ),
    FileeTool(
        "text_diff", "text-diff", "Compare Text", "utilities",
        "Compare two text files and highlight the added and removed lines.",
        "DIF", ".txt,.md,.csv,.json,.html,.xml", run_text_diff, two_files=True,
        keywords=("text compare", "diff text", "compare two files"),
    ),
)

PRO_BY_SLUG = {tool.slug: tool for tool in PRO_TOOLS}
