"""Per-tool SVG icons for the Astra design system.

Usage in a template::

    {% load tool_icons %}
    {% tool_icon tool.slug %}

Returns a 24×24 stroke SVG (``mark_safe``) chosen for that tool, falling back
to a category icon and finally to a generic document icon. Keeping the set in
one module means every surface (home, all tools, tool pages, mega menu) shows
the same icon for the same tool.
"""

from __future__ import annotations

from django import template
from django.utils.safestring import mark_safe

register = template.Library()

# Each entry is the inner markup of a 24x24 stroke icon.
_ICONS: dict[str, str] = {
    # ---------------------------------------------------------------- organize
    "merge_pdf": '<path d="M8 3h8a2 2 0 0 1 2 2v9"/><path d="M4 8h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2v-9a2 2 0 0 1 2-2z"/><path d="M10 13h-4"/><path d="m8 11-2 2 2 2"/>',
    "split_pdf": '<path d="M12 3v18"/><path d="M5 7h3l2 3"/><path d="M19 7h-3l-2 3"/><rect x="3" y="4" width="4" height="6" rx="1"/><rect x="17" y="4" width="4" height="6" rx="1"/><path d="M7 17h10"/>',
    "organize_pdf": '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><path d="M17.5 14v7"/><path d="m14.5 17 3-3 3 3"/>',
    "remove_pdf": '<path d="M4 7h16"/><path d="M9 7V4h6v3"/><path d="M6 7l1 13h10l1-13"/><path d="M10 11v6M14 11v6"/>',
    "rotate_pdf": '<path d="M21 12a9 9 0 1 1-3-6.7"/><path d="M21 3v6h-6"/>',
    "crop_pdf": '<path d="M6 2v16h16"/><path d="M2 6h16v16"/>',
    "scan_pdf": '<path d="M4 8V5a1 1 0 0 1 1-1h3"/><path d="M16 4h3a1 1 0 0 1 1 1v3"/><path d="M20 16v3a1 1 0 0 1-1 1h-3"/><path d="M8 20H5a1 1 0 0 1-1-1v-3"/><path d="M7 12h10"/>',
    "forms_pdf": '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 8h8M8 12h8M8 16h4"/>',
    # ---------------------------------------------------------------- optimize
    "compress_pdf": '<path d="M4 9V5a1 1 0 0 1 1-1h4"/><path d="M20 15v4a1 1 0 0 1-1 1h-4"/><path d="m9 9-5-5"/><path d="m15 15 5 5"/><path d="M15 4h5v5"/><path d="M9 20H4v-5"/>',
    "repair_pdf": '<path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.5 2.5-2.4-.6-.6-2.4z"/>',
    "linearize_pdf": '<path d="M3 12h18"/><path d="m7 8-4 4 4 4"/><path d="m17 8 4 4-4 4"/>',
    "pdf_to_grayscale": '<circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor" stroke="none"/>',
    # ------------------------------------------------------------------ to-pdf
    "word_to_pdf": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="m8 12 1.5 6L12 13l2.5 5L16 12"/>',
    "excel_to_pdf": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="m8 12 8 6M16 12l-8 6"/>',
    "powerpoint_to_pdf": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M9 18v-6h2.5a2 2 0 0 1 0 4H9"/>',
    "image_to_pdf": '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8.5" cy="9.5" r="1.5"/><path d="m21 15-5-5L5 20"/>',
    "html_to_pdf": '<path d="m8 8-4 4 4 4"/><path d="m16 8 4 4-4 4"/><path d="m13 6-2 12"/>',
    "json_to_pdf": '<path d="M8 4c-2 0-3 1-3 3v2c0 1-1 2-2 3 1 1 2 2 2 3v2c0 2 1 3 3 3"/><path d="M16 4c2 0 3 1 3 3v2c0 1 1 2 2 3-1 1-2 2-2 3v2c0 2-1 3-3 3"/>',
    "xml_to_pdf": '<path d="m7 8-4 4 4 4"/><path d="m17 8 4 4-4 4"/><path d="M10 6 8 18M16 6l-2 12"/>',
    "base64_to_pdf": '<path d="M4 7V5a1 1 0 0 1 1-1h2"/><path d="M17 4h2a1 1 0 0 1 1 1v2"/><path d="M20 17v2a1 1 0 0 1-1 1h-2"/><path d="M7 20H5a1 1 0 0 1-1-1v-2"/><path d="M9 9h2v6H9M15 9h-2v6h2"/>',
    "epub_to_pdf": '<path d="M4 5a2 2 0 0 1 2-2h5v18H6a2 2 0 0 1-2-2z"/><path d="M20 5a2 2 0 0 0-2-2h-5v18h5a2 2 0 0 0 2-2z"/><path d="M7 8h2M15 8h2"/>',
    "svg_to_pdf": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18 14 14 0 0 1 0-18z"/>',
    # --------------------------------------------------------------- from-pdf
    "pdf_to_word": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="m8 12 1.5 6L12 13l2.5 5L16 12"/>',
    "pdf_to_excel": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="m8 12 8 6M16 12l-8 6"/>',
    "pdf_to_csv": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 12h8M8 16h8M12 12v6"/>',
    "pdf_to_pptx": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><rect x="8" y="12" width="8" height="6" rx="1"/>',
    "pdf_to_image": '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8.5" cy="9.5" r="1.5"/><path d="m21 15-5-5L5 20"/>',
    "pdf_to_tiff": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18M8 4v16"/>',
    "pdf_to_html": '<path d="m8 8-4 4 4 4"/><path d="m16 8 4 4-4 4"/><path d="m13 6-2 12"/>',
    "pdf_to_json": '<path d="M8 4c-2 0-3 1-3 3v2c0 1-1 2-2 3 1 1 2 2 2 3v2c0 2 1 3 3 3"/><path d="M16 4c2 0 3 1 3 3v2c0 1 1 2 2 3-1 1-2 2-2 3v2c0 2-1 3-3 3"/>',
    "pdf_to_xml": '<path d="m7 8-4 4 4 4"/><path d="m17 8 4 4-4 4"/><path d="M10 6 8 18M16 6l-2 12"/>',
    "pdf_to_base64": '<path d="M4 7V5a1 1 0 0 1 1-1h2"/><path d="M17 4h2a1 1 0 0 1 1 1v2"/><path d="M20 17v2a1 1 0 0 1-1 1h-2"/><path d="M7 20H5a1 1 0 0 1-1-1v-2"/><path d="M9 9h2v6H9M15 9h-2v6h2"/>',
    "pdf_to_txt": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 12h8M8 16h6"/>',
    "pdf_to_svg": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18 14 14 0 0 1 0-18z"/>',
    "pdf_to_epub": '<path d="M4 5a2 2 0 0 1 2-2h5v18H6a2 2 0 0 1-2-2z"/><path d="M20 5a2 2 0 0 0-2-2h-5v18h5a2 2 0 0 0 2-2z"/><path d="M7 8h2M15 8h2"/>',
    "pdf_to_cbz": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M8 4v16M16 4v16"/><circle cx="12" cy="12" r="2"/>',
    # ------------------------------------------------------------------ office
    "odt_to_docx": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 13h8M8 17h5"/>',
    "docx_to_odt": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 13h8M8 17h5"/>',
    "ods_to_xlsx": '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M4 9h16M4 15h16M10 3v18"/>',
    "xlsx_to_ods": '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M4 9h16M4 15h16M10 3v18"/>',
    "odp_to_pptx": '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M12 16v4M8 20h8"/>',
    "pptx_to_odp": '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M12 16v4M8 20h8"/>',
    "rtf_to_docx": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 12h8M8 16h8"/>',
    "docx_to_rtf": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 12h8M8 16h8"/>',
    "csv_to_excel": '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M4 9h16M4 15h16M10 3v18"/>',
    "excel_to_csv": '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M4 9h16M4 15h16M10 3v18"/>',
    # -------------------------------------------------------------------- edit
    "edit_pdf": '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
    # ---------------------------------------------------------------- security
    "protect_pdf": '<rect x="4" y="10" width="16" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/>',
    "unlock_pdf": '<rect x="4" y="10" width="16" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 7.5-2"/>',
    "sanitize_pdf": '<path d="M12 3 4 6v6c0 5 3.5 8.5 8 10 4.5-1.5 8-5 8-10V6z"/><path d="m9 12 2 2 4-4"/>',
    # ---------------------------------------------------------------- markdown
    "pdf_to_markdown": '<path d="M3 6v12l4-4 4 4V6"/><path d="M14 18V6l4 5 4-5v12"/>',
    "word_to_markdown": '<path d="M3 6v12l4-4 4 4V6"/><path d="M14 18V6l4 5 4-5v12"/>',
    "powerpoint_to_markdown": '<path d="M3 6v12l4-4 4 4V6"/><path d="M14 18V6l4 5 4-5v12"/>',
    "excel_to_markdown": '<path d="M3 6v12l4-4 4 4V6"/><path d="M14 18V6l4 5 4-5v12"/>',
    "image_to_markdown": '<path d="M3 6v12l4-4 4 4V6"/><path d="M14 18V6l4 5 4-5v12"/>',
    "audio_to_markdown": '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
    "html_to_markdown": '<path d="M3 6v12l4-4 4 4V6"/><path d="M14 18V6l4 5 4-5v12"/>',
    "text_to_markdown": '<path d="M3 6v12l4-4 4 4V6"/><path d="M14 18V6l4 5 4-5v12"/>',
    "zip_to_markdown": '<path d="M3 6v12l4-4 4 4V6"/><path d="M14 18V6l4 5 4-5v12"/>',
    "epub_to_markdown": '<path d="M4 5a2 2 0 0 1 2-2h5v18H6a2 2 0 0 1-2-2z"/><path d="M20 5a2 2 0 0 0-2-2h-5v18h5a2 2 0 0 0 2-2z"/>',
    "youtube_to_markdown": '<rect x="2" y="5" width="20" height="14" rx="4"/><path d="m10 9 5 3-5 3z"/>',
    "markdown_to_html": '<path d="M3 6v12l4-4 4 4V6"/><path d="M14 18V6l4 5 4-5v12"/>',
    "markdown_to_pdf": '<path d="M3 6v12l4-4 4 4V6"/><path d="M14 18V6l4 5 4-5v12"/>',
    # ------------------------------------------------------------------ images
    "image_convert": '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8.5" cy="9.5" r="1.5"/><path d="m21 15-5-5L5 20"/>',
    "compress_image": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 9l6 6M15 9l-6 6"/>',
    "resize_image": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M8 16V8h8"/><path d="m8 8 8 8"/>',
    "image_to_ico": '<path d="M12 21.35S3.2 16.1 1.6 10.9C.5 7.1 3 3.6 6.7 3.6c2.1 0 4 1.1 5.3 3 1.3-1.9 3.2-3 5.3-3 3.7 0 6.2 3.5 5.1 7.3C20.8 16.1 12 21.35 12 21.35z"/>',
    "svg_to_png": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18 14 14 0 0 1 0-18z"/>',
    # -------------------------------------------------------------------- data
    "data_convert": '<path d="M4 7c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3z"/><path d="M4 7v5c0 1.7 3.6 3 8 3s8-1.3 8-3V7"/><path d="M4 12v5c0 1.7 3.6 3 8 3s8-1.3 8-3v-5"/>',
    "subtitle_convert": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M7 12h4M13 12h4M7 15h6"/>',
    "archive_convert": '<path d="M4 7h16v13a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1z"/><path d="M3 3h18v4H3z"/><path d="M10 11h4"/>',
    "create_zip": '<path d="M4 7h16v13a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1z"/><path d="M3 3h18v4H3z"/><path d="M10 11h4"/>',
    "font_convert": '<path d="M4 20 12 4l8 16"/><path d="M7 15h10"/>',
    # --------------------------------------------------------------- utilities
    "word_counter_text": '<path d="M4 7h16M4 12h16M4 17h10"/>',
    "lorem_ipsum_generator": '<path d="M4 7h16M4 12h12M4 17h8"/>',
    "string_to_base64": '<path d="M4 7V5a1 1 0 0 1 1-1h2"/><path d="M17 4h2a1 1 0 0 1 1 1v2"/><path d="M20 17v2a1 1 0 0 1-1 1h-2"/><path d="M7 20H5a1 1 0 0 1-1-1v-2"/><path d="M9 9h2v6H9M15 9h-2v6h2"/>',

    # ------------------------------------------------------- competitor-gap tools
    "add_page_numbers": '<path d="M5 4h14v16H5z"/><path d="M9 9h6M9 13h6M9 17h3"/>',
    "add_watermark": '<path d="M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z"/>',
    "sign_pdf": '<path d="M3 17c4-8 6 4 10-2s5 2 8 0"/><path d="M4 21h16"/>',
    "redact_pdf": '<rect x="3" y="6" width="18" height="12" rx="2"/><rect x="7" y="10" width="10" height="4" fill="currentColor" stroke="none"/>',
    "flatten_pdf": '<path d="M4 6h16M4 12h16M4 18h16"/><path d="M4 6l16 12"/>',
    "resize_pdf": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M8 16V8h8"/><path d="m8 8 8 8"/>',
    "compare_pdf": '<path d="M8 4H5a1 1 0 0 0-1 1v14a1 1 0 0 0 1 1h3"/><path d="M16 4h3a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1h-3"/><path d="M12 4v16"/>',
    "extract_pages": '<path d="M4 5h9v14H4z"/><path d="M13 9h7v10h-7z"/><path d="m16 12 2 2-2 2"/>',
    "reverse_pdf": '<path d="M4 8h14l-3-3"/><path d="M20 16H6l3 3"/>',
    "n_up_pdf": '<rect x="3" y="3" width="8" height="8" rx="1"/><rect x="13" y="3" width="8" height="8" rx="1"/><rect x="3" y="13" width="8" height="8" rx="1"/><rect x="13" y="13" width="8" height="8" rx="1"/>',
    "overlay_pdf": '<rect x="3" y="3" width="12" height="12" rx="2"/><rect x="9" y="9" width="12" height="12" rx="2"/>',
    "edit_metadata": '<path d="M4 7h16M4 12h10M4 17h7"/><path d="m15 16 4-4 2 2-4 4-2 .5z"/>',
    "header_footer": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 8h18M3 16h18"/>',
    "pdf_to_gif": '<rect x="2" y="5" width="20" height="14" rx="3"/><path d="m10 9 5 3-5 3z"/>',
    "summarize_pdf": '<path d="M4 6h16M4 11h12M4 16h8"/><path d="m17 15 3 3-3 3"/>',
    "txt_to_pdf": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 12h8M8 16h6"/>',
    "csv_to_pdf": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 12h8M8 16h8M12 12v6"/>',
    "odt_to_pdf": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 13h8M8 17h5"/>',
    "ods_to_pdf": '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M4 9h16M4 15h16M10 3v18"/>',
    "odp_to_pdf": '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M12 16v4M8 20h8"/>',
    "rtf_to_pdf": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 12h8M8 16h8"/>',
    "tiff_to_pdf": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18M8 4v16"/>',
    "heic_convert": '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8.5" cy="9.5" r="1.5"/><path d="m21 15-5-5L5 20"/>',
    "compress_image_20kb": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 9l6 6M15 9l-6 6"/>',
    "compress_image_50kb": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 9l6 6M15 9l-6 6"/>',
    "compress_image_100kb": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 9l6 6M15 9l-6 6"/>',
    "compress_image_150kb": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 9l6 6M15 9l-6 6"/>',
    "compress_image_200kb": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 9l6 6M15 9l-6 6"/>',
    "compress_image_250kb": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 9l6 6M15 9l-6 6"/>',
    "compress_image_300kb": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 9l6 6M15 9l-6 6"/>',
    "compress_image_350kb": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 9l6 6M15 9l-6 6"/>',
    "compress_pdf_20kb": '<path d="M4 9V5a1 1 0 0 1 1-1h4"/><path d="M20 15v4a1 1 0 0 1-1 1h-4"/><path d="m9 9-5-5"/><path d="m15 15 5 5"/>',
    "compress_pdf_50kb": '<path d="M4 9V5a1 1 0 0 1 1-1h4"/><path d="M20 15v4a1 1 0 0 1-1 1h-4"/><path d="m9 9-5-5"/><path d="m15 15 5 5"/>',
    "compress_pdf_100kb": '<path d="M4 9V5a1 1 0 0 1 1-1h4"/><path d="M20 15v4a1 1 0 0 1-1 1h-4"/><path d="m9 9-5-5"/><path d="m15 15 5 5"/>',
    "compress_pdf_150kb": '<path d="M4 9V5a1 1 0 0 1 1-1h4"/><path d="M20 15v4a1 1 0 0 1-1 1h-4"/><path d="m9 9-5-5"/><path d="m15 15 5 5"/>',
    "compress_pdf_200kb": '<path d="M4 9V5a1 1 0 0 1 1-1h4"/><path d="M20 15v4a1 1 0 0 1-1 1h-4"/><path d="m9 9-5-5"/><path d="m15 15 5 5"/>',
    "compress_pdf_250kb": '<path d="M4 9V5a1 1 0 0 1 1-1h4"/><path d="M20 15v4a1 1 0 0 1-1 1h-4"/><path d="m9 9-5-5"/><path d="m15 15 5 5"/>',
    "compress_pdf_300kb": '<path d="M4 9V5a1 1 0 0 1 1-1h4"/><path d="M20 15v4a1 1 0 0 1-1 1h-4"/><path d="m9 9-5-5"/><path d="m15 15 5 5"/>',
    "compress_pdf_350kb": '<path d="M4 9V5a1 1 0 0 1 1-1h4"/><path d="M20 15v4a1 1 0 0 1-1 1h-4"/><path d="m9 9-5-5"/><path d="m15 15 5 5"/>',
    "pdf_to_images": '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8.5" cy="9.5" r="1.5"/><path d="m21 15-5-5L5 20"/>',
    "images_to_pdf": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 13h8M8 17h5"/>',
    "pdf_to_text": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 12h8M8 16h6"/>',
    "pdf_inspector": '<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/><path d="M8 11h6M11 8v6"/>',
    "pdf_to_markdown_browser": '<path d="M3 6v12l4-4 4 4V6"/><path d="M14 18V6l4 5 4-5v12"/>',
    "extract_zip": '<path d="M4 7h16v13a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1z"/><path d="M3 3h18v4H3z"/><path d="M10 11h4"/>',
    "word_count": '<path d="M4 7h16M4 12h16M4 17h10"/>',
    "azw_to_pdf": '<path d="M4 5a2 2 0 0 1 2-2h5v18H6a2 2 0 0 1-2-2z"/><path d="M20 5a2 2 0 0 0-2-2h-5v18h5a2 2 0 0 0 2-2z"/><path d="M7 8h2M15 8h2"/>',
    "azw3_to_pdf": '<path d="M4 5a2 2 0 0 1 2-2h5v18H6a2 2 0 0 1-2-2z"/><path d="M20 5a2 2 0 0 0-2-2h-5v18h5a2 2 0 0 0 2-2z"/><path d="M7 8h2M15 8h2"/>',
    "azw4_to_pdf": '<path d="M4 5a2 2 0 0 1 2-2h5v18H6a2 2 0 0 1-2-2z"/><path d="M20 5a2 2 0 0 0-2-2h-5v18h5a2 2 0 0 0 2-2z"/><path d="M7 8h2M15 8h2"/>',
    "cbc_to_pdf": '<path d="M4 5a2 2 0 0 1 2-2h5v18H6a2 2 0 0 1-2-2z"/><path d="M20 5a2 2 0 0 0-2-2h-5v18h5a2 2 0 0 0 2-2z"/><path d="M7 8h2M15 8h2"/>',
    "cbr_to_pdf": '<path d="M4 5a2 2 0 0 1 2-2h5v18H6a2 2 0 0 1-2-2z"/><path d="M20 5a2 2 0 0 0-2-2h-5v18h5a2 2 0 0 0 2-2z"/><path d="M7 8h2M15 8h2"/>',
    "cbz_to_pdf": '<path d="M4 5a2 2 0 0 1 2-2h5v18H6a2 2 0 0 1-2-2z"/><path d="M20 5a2 2 0 0 0-2-2h-5v18h5a2 2 0 0 0 2-2z"/><path d="M7 8h2M15 8h2"/>',
    "chm_to_pdf": '<path d="M4 5a2 2 0 0 1 2-2h5v18H6a2 2 0 0 1-2-2z"/><path d="M20 5a2 2 0 0 0-2-2h-5v18h5a2 2 0 0 0 2-2z"/><path d="M7 8h2M15 8h2"/>',
    "fb2_to_pdf": '<path d="M4 5a2 2 0 0 1 2-2h5v18H6a2 2 0 0 1-2-2z"/><path d="M20 5a2 2 0 0 0-2-2h-5v18h5a2 2 0 0 0 2-2z"/><path d="M7 8h2M15 8h2"/>',
    "htm_to_pdf": '<path d="M4 5a2 2 0 0 1 2-2h5v18H6a2 2 0 0 1-2-2z"/><path d="M20 5a2 2 0 0 0-2-2h-5v18h5a2 2 0 0 0 2-2z"/><path d="M7 8h2M15 8h2"/>',
    "htmlz_to_pdf": '<path d="M4 5a2 2 0 0 1 2-2h5v18H6a2 2 0 0 1-2-2z"/><path d="M20 5a2 2 0 0 0-2-2h-5v18h5a2 2 0 0 0 2-2z"/><path d="M7 8h2M15 8h2"/>',
    "lit_to_pdf": '<path d="M4 5a2 2 0 0 1 2-2h5v18H6a2 2 0 0 1-2-2z"/><path d="M20 5a2 2 0 0 0-2-2h-5v18h5a2 2 0 0 0 2-2z"/><path d="M7 8h2M15 8h2"/>',
    "lrf_to_pdf": '<path d="M4 5a2 2 0 0 1 2-2h5v18H6a2 2 0 0 1-2-2z"/><path d="M20 5a2 2 0 0 0-2-2h-5v18h5a2 2 0 0 0 2-2z"/><path d="M7 8h2M15 8h2"/>',
    "mobi_to_pdf": '<path d="M4 5a2 2 0 0 1 2-2h5v18H6a2 2 0 0 1-2-2z"/><path d="M20 5a2 2 0 0 0-2-2h-5v18h5a2 2 0 0 0 2-2z"/><path d="M7 8h2M15 8h2"/>',
    "pdb_to_pdf": '<path d="M4 5a2 2 0 0 1 2-2h5v18H6a2 2 0 0 1-2-2z"/><path d="M20 5a2 2 0 0 0-2-2h-5v18h5a2 2 0 0 0 2-2z"/><path d="M7 8h2M15 8h2"/>',
    "pml_to_pdf": '<path d="M4 5a2 2 0 0 1 2-2h5v18H6a2 2 0 0 1-2-2z"/><path d="M20 5a2 2 0 0 0-2-2h-5v18h5a2 2 0 0 0 2-2z"/><path d="M7 8h2M15 8h2"/>',
    "prc_to_pdf": '<path d="M4 5a2 2 0 0 1 2-2h5v18H6a2 2 0 0 1-2-2z"/><path d="M20 5a2 2 0 0 0-2-2h-5v18h5a2 2 0 0 0 2-2z"/><path d="M7 8h2M15 8h2"/>',
    "rb_to_pdf": '<path d="M4 5a2 2 0 0 1 2-2h5v18H6a2 2 0 0 1-2-2z"/><path d="M20 5a2 2 0 0 0-2-2h-5v18h5a2 2 0 0 0 2-2z"/><path d="M7 8h2M15 8h2"/>',
    "snb_to_pdf": '<path d="M4 5a2 2 0 0 1 2-2h5v18H6a2 2 0 0 1-2-2z"/><path d="M20 5a2 2 0 0 0-2-2h-5v18h5a2 2 0 0 0 2-2z"/><path d="M7 8h2M15 8h2"/>',
    "tcr_to_pdf": '<path d="M4 5a2 2 0 0 1 2-2h5v18H6a2 2 0 0 1-2-2z"/><path d="M20 5a2 2 0 0 0-2-2h-5v18h5a2 2 0 0 0 2-2z"/><path d="M7 8h2M15 8h2"/>',
    "txtz_to_pdf": '<path d="M4 5a2 2 0 0 1 2-2h5v18H6a2 2 0 0 1-2-2z"/><path d="M20 5a2 2 0 0 0-2-2h-5v18h5a2 2 0 0 0 2-2z"/><path d="M7 8h2M15 8h2"/>',
    "pdf_to_azw": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 13h8M8 17h5"/>',
    "pdf_to_azw3": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 13h8M8 17h5"/>',
    "pdf_to_azw4": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 13h8M8 17h5"/>',
    "pdf_to_cbc": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 13h8M8 17h5"/>',
    "pdf_to_cbr": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 13h8M8 17h5"/>',
    "pdf_to_chm": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 13h8M8 17h5"/>',
    "pdf_to_fb2": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 13h8M8 17h5"/>',
    "pdf_to_htm": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 13h8M8 17h5"/>',
    "pdf_to_htmlz": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 13h8M8 17h5"/>',
    "pdf_to_lit": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 13h8M8 17h5"/>',
    "pdf_to_lrf": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 13h8M8 17h5"/>',
    "pdf_to_mobi": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 13h8M8 17h5"/>',
    "pdf_to_pdb": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 13h8M8 17h5"/>',
    "pdf_to_pml": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 13h8M8 17h5"/>',
    "pdf_to_prc": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 13h8M8 17h5"/>',
    "pdf_to_rb": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 13h8M8 17h5"/>',
    "pdf_to_snb": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 13h8M8 17h5"/>',
    "pdf_to_tcr": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 13h8M8 17h5"/>',
    "pdf_to_txtz": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 13h8M8 17h5"/>',
    "heic_to_pdf": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><circle cx="12" cy="14" r="2.5"/><path d="m9 19 3-3 3 3"/>',
    "image_to_heic": '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8.5" cy="9.5" r="1.5"/><path d="m21 15-5-5L5 20"/>',
    "excel_to_json": '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M4 9h16M4 15h16M10 3v18"/>',
    "json_to_excel": '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M4 9h16M4 15h16M10 3v18"/>',
    "rotate_image": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M12 8v8M9 11l3-3 3 3"/>',
    "crop_image": '<path d="M6 2v16h16"/><path d="M2 6h16v16"/>',
    "image_merge": '<rect x="2" y="6" width="9" height="12" rx="2"/><rect x="13" y="6" width="9" height="12" rx="2"/>',
    "image_to_grayscale": '<circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor" stroke="none"/>',
    "gif_to_images": '<rect x="2" y="5" width="20" height="14" rx="3"/><path d="M7 10h3v4H7zM13 10h4M13 14h4"/>',
    "images_to_gif": '<rect x="2" y="5" width="20" height="14" rx="3"/><path d="m9 9 6 3-6 3z"/>',
    "color_extractor": '<circle cx="12" cy="12" r="9"/><circle cx="8.5" cy="10" r="1.4" fill="currentColor" stroke="none"/><circle cx="12" cy="7.5" r="1.4" fill="currentColor" stroke="none"/><circle cx="15.5" cy="10" r="1.4" fill="currentColor" stroke="none"/>',
    "watermark_image": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 15 12 7l5 8"/>',
    "passport_photo": '<rect x="5" y="2" width="14" height="20" rx="2"/><circle cx="12" cy="9" r="2.5"/><path d="M8 17c1-2.5 7-2.5 8 0"/>',
    "signature_generator": '<path d="M3 17c4-8 6 4 10-2s5 2 8 0"/><path d="M4 21h16"/>',
    "qr_code": '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><path d="M14 14h3v3h-3zM20 14v3M14 20h6"/>',
    "barcode_generator": '<path d="M4 5v14M8 5v14M11 5v14M15 5v14M18 5v14M20 5v14"/>',
    "invoice_generator": '<path d="M6 2h12v20l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6M9 16h3"/>',
    "receipt_generator": '<path d="M6 2h12v20l-2-1.5-2 1.5-2-1.5-2 1.5-2-1.5L6 22z"/><path d="M9 8h6M9 12h6"/>',
    "password_generator": '<rect x="4" y="10" width="16" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/><circle cx="12" cy="15.5" r="1.5"/>',
    "case_converter": '<path d="M4 18 8 6l4 12"/><path d="M5.5 14h5"/><path d="M15 10v8M15 13a3 3 0 1 1 0 0z"/>',
    "remove_line_breaks": '<path d="M4 6h16M4 12h10"/><path d="M14 12l4-4M14 12l4 4"/>',
    "text_diff": '<path d="M8 4H5a1 1 0 0 0-1 1v14a1 1 0 0 0 1 1h3"/><path d="M16 4h3a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1h-3"/><path d="M12 4v16"/>',
}


_CATEGORY_FALLBACK: dict[str, str] = {
    "organize": '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 8h8M8 12h8M8 16h5"/>',
    "optimize": '<path d="M12 3v18M7 8l5-5 5 5M7 16l5 5 5-5"/>',
    "to-pdf": '<path d="M12 3v12"/><path d="m7 10 5 5 5-5"/><path d="M4 19h16"/>',
    "from-pdf": '<path d="M12 21V9"/><path d="m7 14 5-5 5 5"/><path d="M4 5h16"/>',
    "office": '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/>',
    "edit": '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
    "security": '<path d="M12 3 4 6v6c0 5 3.5 8.5 8 10 4.5-1.5 8-5 8-10V6z"/>',
    "markdown": '<path d="M3 6v12l4-4 4 4V6"/><path d="M14 18V6l4 5 4-5v12"/>',
    "images": '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8.5" cy="9.5" r="1.5"/><path d="m21 15-5-5L5 20"/>',
    "data": '<path d="M4 7c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3z"/><path d="M4 7v10c0 1.7 3.6 3 8 3s8-1.3 8-3V7"/>',
    "utilities": '<path d="M4 7h16M4 12h16M4 17h10"/>',
}

_FALLBACK = '<path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/><path d="M15 2v5h5"/><path d="M8 12h8M8 16h6"/>'


@register.simple_tag
def tool_icon(slug: str = "", category: str = "") -> str:
    """Return an inline 24×24 stroke SVG for a tool slug (or its category)."""
    inner = _ICONS.get(slug) or _CATEGORY_FALLBACK.get(category) or _FALLBACK
    return mark_safe(
        '<svg class="ax-tool-icon" width="24" height="24" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" '
        f'aria-hidden="true">{inner}</svg>'
    )


@register.simple_tag
def tool_hero(slug: str = "", label: str = "", description: str = "") -> str:
    """Render the shared Astra tool hero (heart icon, eyebrow, serif title).

    Usage::

        {% load tool_icons %}
        {% tool_hero "merge_pdf" %}

    The label, description, badge and category come from the tool catalogue so
    every tool page shows the same copy and the same heart icon as its card.
    """
    from tools.catalog import TOOLS_BY_SLUG

    tool = TOOLS_BY_SLUG.get(slug)
    if tool is None:
        return mark_safe("")
    title = label or tool.label
    desc = description or tool.description
    badge = tool.badge or "PDF"
    icon = tool_icon(tool.slug, tool.category)
    return mark_safe(
        '<header class="ax-tool__head">'
        f'<div class="ax-tool__icon" aria-hidden="true">{icon}</div>'
        f'<p class="ax-section__eyebrow" style="justify-content:center">{badge} · free online tool</p>'
        f"<h1>{title}</h1>"
        f"<p>{desc}</p>"
        "</header>"
    )


@register.filter
def ax_slug(value: str) -> str:
    """Turn a hyphenated tool slug ('word-to-markdown') into a catalogue slug."""
    return str(value or "").replace("-", "_")
