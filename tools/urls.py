from django.urls import path
from . import views

app_name = 'tools'

urlpatterns = [

    path('merge-pdf/', views.merge_pdf_view, name='merge_pdf'),
    # path('merge-pdf-files/', views.merge_pdf_include, name='merge_pdf_include'),
    # path('merge-download/', views.merge_download, name='merge_download'),
    
    path('split-pdf/', views.split_pdf_view, name='split_pdf'),
    # path('split-pdf-file/', views.split_pdf_include, name='split_pdf_include'),

    path('repair-pdf/', views.repair_pdf_view, name='repair_pdf'),
    # path('repair-pdf-file/', views.repair_pdf_include, name='repair_pdf_include'),

    path('sanitize-pdf/', views.sanitize_pdf_view, name='sanitize_pdf'),
    # path('sanitize-pdf-file/', views.sanitize_pdf_include, name='sanitize_pdf_include'),

    path('linearize-pdf/', views.linearize_pdf_view, name='linearize_pdf'),
    # path('linearize-pdf-file/', views.linearize_pdf_include, name='linearize_pdf_include'),

    path('compress-pdf/', views.compress_pdf_view, name='compress_pdf'),
    # path('compress-pdf-file/', views.compress_pdf_include, name='compress_pdf_include'),

    path('rotate-pdf/', views.rotate_pdf_view, name='rotate_pdf'),
    # path('rotate-pdf-file/', views.rotate_pdf_include, name='rotate_pdf_include'),

    # To PDF ...Conversion 
    path('jpg-to-pdf/', views.image_to_pdf_view, name='image_to_pdf'),
    # path('jpg-to-pdf-file/', views.image_to_pdf_include, name='image_to_pdf_include'),
    # path('image-to-pdf-file/', views.image_to_pdf_include, name='image_to_pdf_include'),

    path('word-to-pdf/', views.word_to_pdf_view, name='word_to_pdf'),
    # path('word-to-pdf-file/', views.word_to_pdf_include, name='word_to_pdf_include'),

    path('powerpoint-to-pdf/', views.powerpoint_to_pdf_view, name='powerpoint_to_pdf'),
    # path('powerpoint-to-pdf-file/', views.powerpoint_to_pdf_include, name='powerpoint_to_pdf_include'),

    path('excel-to-pdf/', views.excel_to_pdf_view, name='excel_to_pdf'),
    # path('excel-to-pdf-file/', views.excel_to_pdf_include, name='excel_to_pdf_include'),

    path('html-to-pdf/', views.html_to_pdf_view, name='html_to_pdf'),
    # path('html-to-pdf-file/', views.html_to_pdf_include, name='html_to_pdf_include'),
    
    path('json-to-pdf/', views.json_to_pdf_view, name='json_to_pdf'),
    # path('json-to-pdf-file/', views.json_to_pdf_include, name='json_to_pdf_include'),

    path('xml-to-pdf/', views.xml_to_pdf_view, name='xml_to_pdf'),
    # path('xml-to-pdf-file/', views.xml_to_pdf_include, name='xml_to_pdf_include'),

    path('base64-to-pdf/', views.base64_to_pdf_view, name='base64_to_pdf'),
    # path('base64-to-pdf-file/', views.base64_to_pdf_include, name='base64_to_pdf_include'),

    path('tiff-to-pdf/', views.tiff_to_pdf_view, name='tiff_to_pdf'),
    # path('tiff-to-pdf-file/', views.tiff_to_pdf_include, name='tiff_to_pdf_include'),


    # PDF to ...Conversion 
    path('pdf-to-jpg/', views.pdf_to_image_view, name='pdf_to_image'),
    path('temp-image/<str:token>/<str:name>/', views.temp_image_download, name='temp_image_download'),
    # path('pdf-to-jpg-file/', views.pdf_to_image_include, name='pdf_to_image_include'),

    path('pdf-to-word/', views.pdf_to_word_view, name='pdf_to_word'),
    # path('pdf-to-word-file/', views.pdf_to_word_include, name='pdf_to_word_include'),

    path('pdf-to-pptx/', views.pdf_to_pptx_view, name='pdf_to_pptx'),
    # path('pdf-to-pptx-file/', views.pdf_to_pptx_include, name='pdf_to_pptx_include'),


    path('pdf-to-excel/', views.pdf_to_excel_view, name='pdf_to_excel'),
    # path('pdf-to-excel-file/', views.pdf_to_excel_include, name='pdf_to_excel_include'),

    path('pdf-to-csv/', views.pdf_to_excel_view, name='pdf_to_csv'),
    # path('pdf-to-csv-file/', views.pdf_to_excel_include, name='pdf_to_csv_include'),

    # path('pdf-to-csv/', views.pdf_to_csv_view, name='pdf_to_csv'),
    # path('pdf-to-csv-file/', views.pdf_to_csv_include, name='pdf_to_csv_include'),

    path('pdf-to-html/', views.pdf_to_html_view, name='pdf_to_html'),
    # path('pdf-to-html-file/', views.pdf_to_html_include, name='pdf_to_html_include'),

    path('pdf-to-json/', views.pdf_to_json_view, name='pdf_to_json'),
    # path('pdf-to-json-file/', views.pdf_to_json_include, name='pdf_to_json_include'),

    path('pdf-to-xml/', views.pdf_to_xml_view, name='pdf_to_xml'),
    # path('pdf-to-xml-file/', views.pdf_to_xml_include, name='pdf_to_xml_include'),

    path('string-to-base64/', views.string_to_base64_view, name='string_to_base64'),
    # path('string-to-base64-string/', views.string_to_base64_include, name='string_to_base64_include'),

    path('pdf-to-base64/', views.pdf_to_base64_view, name='pdf_to_base64'),
    # path('pdf-to-base64-string/', views.pdf_to_base64_include, name='pdf_to_base64_include'),
    
    path('pdf-to-tiff/', views.pdf_to_tiff_view, name='pdf_to_tiff'),
    # path('pdf-to-tiff-file/', views.pdf_to_tiff_include, name='pdf_to_tiff_include'),

    # Extra tools PDF and Others
    path('lorem-ipsum-generator/', views.lorem_ipsum_generator_view, name='lorem_ipsum_generator'),
    # path('lorem-ipsum-generator-online/', views.lorem_ipsum_generator_include, name='lorem_ipsum_generator_include'),

    path('word-counter/', views.word_counter_text_view, name='word_counter_text'),
    # path('word-counter-tool/', views.word_counter_text_include, name='word_counter_text_include'),

    # Work pending
    # path('pdf-to-psd/', views.pdf_to_psd, name='pdf_to_psd'),

    # path('pdf-to-raw/', views.pdf_to_raw_view, name='pdf_to_raw'),
    # path('raw-to-pdf/', views.raw_to_pdf_view, name='raw_to_pdf'),

    path('odt-to-pdf/', views.odt_to_pdf_view, name='odt_to_pdf'),
    # path('odt-to-pdf-file/', views.odt_to_pdf_include, name='odt_to_pdf_include'),

    path('ods-to-pdf/', views.ods_to_pdf_view, name='ods_to_pdf'),
    # path('ods-to-pdf-file/', views.ods_to_pdf_include, name='ods_to_pdf_include'),

    path('odp-to-pdf/', views.odp_to_pdf_view, name='odp_to_pdf'),
    # path('odp-to-pdf-file/', views.odp_to_pdf_include, name='odp_to_pdf_include'),

    path('rtf-to-pdf/', views.rtf_to_pdf_view, name='rtf_to_pdf'),
    # path('rtf-to-pdf-file/', views.rtf_to_pdf_include, name='rtf_to_pdf_include'),

    path('odt-to-docx/', views.odt_to_docx_view, name='odt_to_docx'),
    # path('odt-to-docx-file/', views.odt_to_docx_include, name='odt_to_docx_include'),

    path('ods-to-xlsx/', views.ods_to_xlsx_view, name='ods_to_xlsx'),
    # path('ods-to-xlsx-file/', views.ods_to_xlsx_include, name='ods_to_xlsx_include'),

    path('odp-to-pptx/', views.odp_to_pptx_view, name='odp_to_pptx'),
    # path('odp-to-pptx-file/', views.odp_to_pptx_include, name='odp_to_pptx_include'),

    path('rtf-to-docx/', views.rtf_to_docx_view, name='rtf_to_docx'),
    # path('rtf-to-docx-file/', views.rtf_to_docx_include, name='rtf_to_docx_include'),

    path('docx-to-rtf/', views.docx_to_rtf_view, name='docx_to_rtf'),
    # path('docx-to-rtf-file/', views.docx_to_rtf_include, name='docx_to_rtf_include'),

    path('docx-to-odt/', views.docx_to_odt_view, name='docx_to_odt'),
    # path('docx-to-odt-file/', views.docx_to_odt_include, name='docx_to_odt_include'),

    path('xlsx-to-ods/', views.xlsx_to_ods_view, name='xlsx_to_ods'),
    # path('xlsx-to-ods-file/', views.xlsx_to_ods_include, name='xlsx_to_ods_include'),

    path('pptx-to-odp/', views.pptx_to_odp_view, name='pptx_to_odp'),
    # path('pptx-to-odp-file/', views.pptx_to_odp_include, name='pptx_to_odp_include'),

    # Some Extra Tools for PDF Manipulation

    path('crop-pdf/', views.crop_pdf_view, name='crop_pdf'),
    # path('crop-pdf-file/', views.crop_pdf_include, name='crop_pdf_include'),

    path('edit-pdf/', views.edit_pdf_view, name='edit_pdf'),
    # path('edit-pdf-file/', views.edit_pdf_include, name='edit_pdf_include'),

    path('pdf-forms/', views.forms_pdf_view, name='forms_pdf'),
    # path('pdf-forms/file/', views.forms_pdf_include, name='forms_pdf_include'),

    path('remove-pdf/', views.remove_pdf_view, name='remove_pdf'),
    # path('remove-pdf-file/', views.remove_pdf_include, name='remove_pdf_include'),

    path('organize-pdf/', views.organize_pdf_view, name='organize_pdf'),
    # path('organize-pdf-file/', views.organize_pdf_include, name='organize_pdf_include'),

    path('unlock-pdf/', views.unlock_pdf_view, name='unlock_pdf'),
    # path('unlock-pdf-file/', views.unlock_pdf_include, name='unlock_pdf_include'),

    path('protect-pdf/', views.protect_pdf_view, name='protect_pdf'),
    # path('protect-pdf-file/', views.protect_pdf_include, name='protect_pdf_include'),

    # 1. PDF to MarkDown
    path('pdf-to-markdown/', views.pdf_to_markdown_view, name='pdf_to_markdown'),
    # path('pdf-to-markdown-file/', views.pdf_to_markdown_include, name='pdf_to_markdown_include'),

    # 2. PowerPoint to MarkDown
    path('powerpoint-to-markdown/', views.powerpoint_to_markdown_view, name='powerpoint_to_markdown'),
    # path('powerpoint-to-markdown-file/', views.powerpoint_to_markdown_include, name='powerpoint_to_markdown_include'),

    # 3. Word to MarkDown
    path('word-to-markdown/', views.word_to_markdown_view, name='word_to_markdown'),
    # path('word-to-markdown-file/', views.word_to_markdown_include, name='word_to_markdown_include'),

    # 4. Excel to MarkDown
    path('excel-to-markdown/', views.excel_to_markdown_view, name='excel_to_markdown'),
    # path('excel-to-markdown-file/', views.excel_to_markdown_include, name='excel_to_markdown_include'),

    # 5. Images (EXIF & OCR) to MarkDown
    path('image-to-markdown/', views.image_to_markdown_view, name='image_to_markdown'),
    # path('image-to-markdown-file/', views.image_to_markdown_include, name='image_to_markdown_include'),

    # 6. Audio (EXIF & Transcription) to MarkDown
    path('audio-to-markdown/', views.audio_to_markdown_view, name='audio_to_markdown'),
    # path('audio-to-markdown-file/', views.audio_to_markdown_include, name='audio_to_markdown_include'),

    # 7. HTML to MarkDown
    path('html-to-markdown/', views.html_to_markdown_view, name='html_to_markdown'),
    # path('html-to-markdown-file/', views.html_to_markdown_include, name='html_to_markdown_include'),

    # 8. Text-based formats (CSV, JSON, XML) to MarkDown
    path('text-to-markdown/', views.text_to_markdown_view, name='text_to_markdown'),
    # path('text-to-markdown-file/', views.text_to_markdown_include, name='text_to_markdown_include'),

    # 9. ZIP files (iterates over contents) to MarkDown
    path('zip-to-markdown/', views.zip_to_markdown_view, name='zip_to_markdown'),
    # path('zip-to-markdown-file/', views.zip_to_markdown_include, name='zip_to_markdown_include'),

    # 10. YouTube URLs to MarkDown
    path('youtube-to-markdown/', views.youtube_to_markdown_view, name='youtube_to_markdown'),
    # path('youtube-to-markdown-file/', views.youtube_to_markdown_include, name='youtube_to_markdown_include'),

    # 11. EPubs to MarkDown
    path('epub-to-markdown/', views.epub_to_markdown_view, name='epub_to_markdown'),
    # path('epub-to-markdown-file/', views.epub_to_markdown_include, name='epub_to_markdown_include'),

    # Filee-inspired tools — one shared view + template (tools/filee_tools.py)
    path('image-convert/', views.filee_tool_view, {'slug': 'image_convert'}, name='image_convert'),
    path('compress-image/', views.filee_tool_view, {'slug': 'compress_image'}, name='compress_image'),
    path('resize-image/', views.filee_tool_view, {'slug': 'resize_image'}, name='resize_image'),
    path('image-to-ico/', views.filee_tool_view, {'slug': 'image_to_ico'}, name='image_to_ico'),
    path('svg-to-png/', views.filee_tool_view, {'slug': 'svg_to_png'}, name='svg_to_png'),
    path('svg-to-pdf/', views.filee_tool_view, {'slug': 'svg_to_pdf'}, name='svg_to_pdf'),
    path('epub-to-pdf/', views.filee_tool_view, {'slug': 'epub_to_pdf'}, name='epub_to_pdf'),
    path('pdf-to-txt/', views.filee_tool_view, {'slug': 'pdf_to_txt'}, name='pdf_to_txt'),
    path('pdf-to-svg/', views.filee_tool_view, {'slug': 'pdf_to_svg'}, name='pdf_to_svg'),
    path('pdf-to-epub/', views.filee_tool_view, {'slug': 'pdf_to_epub'}, name='pdf_to_epub'),
    path('pdf-to-cbz/', views.filee_tool_view, {'slug': 'pdf_to_cbz'}, name='pdf_to_cbz'),
    path('pdf-to-grayscale/', views.filee_tool_view, {'slug': 'pdf_to_grayscale'}, name='pdf_to_grayscale'),
    path('markdown-to-html/', views.filee_tool_view, {'slug': 'markdown_to_html'}, name='markdown_to_html'),
    path('markdown-to-pdf/', views.filee_tool_view, {'slug': 'markdown_to_pdf'}, name='markdown_to_pdf'),
    path('csv-to-excel/', views.filee_tool_view, {'slug': 'csv_to_excel'}, name='csv_to_excel'),
    path('excel-to-csv/', views.filee_tool_view, {'slug': 'excel_to_csv'}, name='excel_to_csv'),
    path('data-convert/', views.filee_tool_view, {'slug': 'data_convert'}, name='data_convert'),
    path('subtitle-convert/', views.filee_tool_view, {'slug': 'subtitle_convert'}, name='subtitle_convert'),
    path('archive-convert/', views.filee_tool_view, {'slug': 'archive_convert'}, name='archive_convert'),
    path('create-zip/', views.filee_tool_view, {'slug': 'create_zip'}, name='create_zip'),
    path('font-convert/', views.filee_tool_view, {'slug': 'font_convert'}, name='font_convert'),
    path('heic-to-image/', views.filee_tool_view, {'slug': 'heic_convert'}, name='heic_convert'),
    path('heic-to-pdf/', views.filee_tool_view, {'slug': 'heic_to_pdf'}, name='heic_to_pdf'),
    path('image-to-heic/', views.filee_tool_view, {'slug': 'image_to_heic'}, name='image_to_heic'),

    # Competitor-gap tools (tools/pro_tools.py) — same single view + template
    path('add-page-numbers/', views.filee_tool_view, {'slug': 'add_page_numbers'}, name='add_page_numbers'),
    path('add-watermark/', views.filee_tool_view, {'slug': 'add_watermark'}, name='add_watermark'),
    path('sign-pdf/', views.filee_tool_view, {'slug': 'sign_pdf'}, name='sign_pdf'),
    path('redact-pdf/', views.filee_tool_view, {'slug': 'redact_pdf'}, name='redact_pdf'),
    path('flatten-pdf/', views.filee_tool_view, {'slug': 'flatten_pdf'}, name='flatten_pdf'),
    path('resize-pdf/', views.filee_tool_view, {'slug': 'resize_pdf'}, name='resize_pdf'),
    path('compare-pdf/', views.filee_tool_view, {'slug': 'compare_pdf'}, name='compare_pdf'),
    path('extract-pages/', views.filee_tool_view, {'slug': 'extract_pages'}, name='extract_pages'),
    path('reverse-pdf/', views.filee_tool_view, {'slug': 'reverse_pdf'}, name='reverse_pdf'),
    path('n-up-pdf/', views.filee_tool_view, {'slug': 'n_up_pdf'}, name='n_up_pdf'),
    path('overlay-pdf/', views.filee_tool_view, {'slug': 'overlay_pdf'}, name='overlay_pdf'),
    path('edit-metadata/', views.filee_tool_view, {'slug': 'edit_metadata'}, name='edit_metadata'),
    path('header-footer/', views.filee_tool_view, {'slug': 'header_footer'}, name='header_footer'),
    path('pdf-to-gif/', views.filee_tool_view, {'slug': 'pdf_to_gif'}, name='pdf_to_gif'),
    path('summarize-pdf/', views.filee_tool_view, {'slug': 'summarize_pdf'}, name='summarize_pdf'),
    path('txt-to-pdf/', views.filee_tool_view, {'slug': 'txt_to_pdf'}, name='txt_to_pdf'),
    path('csv-to-pdf/', views.filee_tool_view, {'slug': 'csv_to_pdf'}, name='csv_to_pdf'),
    path('excel-to-json/', views.filee_tool_view, {'slug': 'excel_to_json'}, name='excel_to_json'),
    path('json-to-excel/', views.filee_tool_view, {'slug': 'json_to_excel'}, name='json_to_excel'),
    path('rotate-image/', views.filee_tool_view, {'slug': 'rotate_image'}, name='rotate_image'),
    path('crop-image/', views.filee_tool_view, {'slug': 'crop_image'}, name='crop_image'),
    path('image-merge/', views.filee_tool_view, {'slug': 'image_merge'}, name='image_merge'),
    path('image-to-grayscale/', views.filee_tool_view, {'slug': 'image_to_grayscale'}, name='image_to_grayscale'),
    path('gif-to-images/', views.filee_tool_view, {'slug': 'gif_to_images'}, name='gif_to_images'),
    path('images-to-gif/', views.filee_tool_view, {'slug': 'images_to_gif'}, name='images_to_gif'),
    path('color-extractor/', views.filee_tool_view, {'slug': 'color_extractor'}, name='color_extractor'),
    path('watermark-image/', views.filee_tool_view, {'slug': 'watermark_image'}, name='watermark_image'),
    path('passport-photo/', views.filee_tool_view, {'slug': 'passport_photo'}, name='passport_photo'),
    path('signature-generator/', views.filee_tool_view, {'slug': 'signature_generator'}, name='signature_generator'),
    path('qr-code-generator/', views.filee_tool_view, {'slug': 'qr_code'}, name='qr_code'),
    path('barcode-generator/', views.filee_tool_view, {'slug': 'barcode_generator'}, name='barcode_generator'),
    path('invoice-generator/', views.filee_tool_view, {'slug': 'invoice_generator'}, name='invoice_generator'),
    path('receipt-generator/', views.filee_tool_view, {'slug': 'receipt_generator'}, name='receipt_generator'),
    path('password-generator/', views.filee_tool_view, {'slug': 'password_generator'}, name='password_generator'),
    path('case-converter/', views.filee_tool_view, {'slug': 'case_converter'}, name='case_converter'),
    path('remove-line-breaks/', views.filee_tool_view, {'slug': 'remove_line_breaks'}, name='remove_line_breaks'),
    path('text-diff/', views.filee_tool_view, {'slug': 'text_diff'}, name='text_diff'),

    # Ebook converters (tools/ebook_tools.py) — 20 formats to/from PDF
    path('azw-to-pdf/', views.filee_tool_view, {'slug': 'azw_to_pdf'}, name='azw_to_pdf'),
    path('azw3-to-pdf/', views.filee_tool_view, {'slug': 'azw3_to_pdf'}, name='azw3_to_pdf'),
    path('azw4-to-pdf/', views.filee_tool_view, {'slug': 'azw4_to_pdf'}, name='azw4_to_pdf'),
    path('cbc-to-pdf/', views.filee_tool_view, {'slug': 'cbc_to_pdf'}, name='cbc_to_pdf'),
    path('cbr-to-pdf/', views.filee_tool_view, {'slug': 'cbr_to_pdf'}, name='cbr_to_pdf'),
    path('cbz-to-pdf/', views.filee_tool_view, {'slug': 'cbz_to_pdf'}, name='cbz_to_pdf'),
    path('chm-to-pdf/', views.filee_tool_view, {'slug': 'chm_to_pdf'}, name='chm_to_pdf'),
    path('fb2-to-pdf/', views.filee_tool_view, {'slug': 'fb2_to_pdf'}, name='fb2_to_pdf'),
    path('htm-to-pdf/', views.filee_tool_view, {'slug': 'htm_to_pdf'}, name='htm_to_pdf'),
    path('htmlz-to-pdf/', views.filee_tool_view, {'slug': 'htmlz_to_pdf'}, name='htmlz_to_pdf'),
    path('lit-to-pdf/', views.filee_tool_view, {'slug': 'lit_to_pdf'}, name='lit_to_pdf'),
    path('lrf-to-pdf/', views.filee_tool_view, {'slug': 'lrf_to_pdf'}, name='lrf_to_pdf'),
    path('mobi-to-pdf/', views.filee_tool_view, {'slug': 'mobi_to_pdf'}, name='mobi_to_pdf'),
    path('pdb-to-pdf/', views.filee_tool_view, {'slug': 'pdb_to_pdf'}, name='pdb_to_pdf'),
    path('pml-to-pdf/', views.filee_tool_view, {'slug': 'pml_to_pdf'}, name='pml_to_pdf'),
    path('prc-to-pdf/', views.filee_tool_view, {'slug': 'prc_to_pdf'}, name='prc_to_pdf'),
    path('rb-to-pdf/', views.filee_tool_view, {'slug': 'rb_to_pdf'}, name='rb_to_pdf'),
    path('snb-to-pdf/', views.filee_tool_view, {'slug': 'snb_to_pdf'}, name='snb_to_pdf'),
    path('tcr-to-pdf/', views.filee_tool_view, {'slug': 'tcr_to_pdf'}, name='tcr_to_pdf'),
    path('txtz-to-pdf/', views.filee_tool_view, {'slug': 'txtz_to_pdf'}, name='txtz_to_pdf'),
    path('pdf-to-azw/', views.filee_tool_view, {'slug': 'pdf_to_azw'}, name='pdf_to_azw'),
    path('pdf-to-azw3/', views.filee_tool_view, {'slug': 'pdf_to_azw3'}, name='pdf_to_azw3'),
    path('pdf-to-azw4/', views.filee_tool_view, {'slug': 'pdf_to_azw4'}, name='pdf_to_azw4'),
    path('pdf-to-cbc/', views.filee_tool_view, {'slug': 'pdf_to_cbc'}, name='pdf_to_cbc'),
    path('pdf-to-cbr/', views.filee_tool_view, {'slug': 'pdf_to_cbr'}, name='pdf_to_cbr'),
    path('pdf-to-chm/', views.filee_tool_view, {'slug': 'pdf_to_chm'}, name='pdf_to_chm'),
    path('pdf-to-fb2/', views.filee_tool_view, {'slug': 'pdf_to_fb2'}, name='pdf_to_fb2'),
    path('pdf-to-htm/', views.filee_tool_view, {'slug': 'pdf_to_htm'}, name='pdf_to_htm'),
    path('pdf-to-htmlz/', views.filee_tool_view, {'slug': 'pdf_to_htmlz'}, name='pdf_to_htmlz'),
    path('pdf-to-lit/', views.filee_tool_view, {'slug': 'pdf_to_lit'}, name='pdf_to_lit'),
    path('pdf-to-lrf/', views.filee_tool_view, {'slug': 'pdf_to_lrf'}, name='pdf_to_lrf'),
    path('pdf-to-mobi/', views.filee_tool_view, {'slug': 'pdf_to_mobi'}, name='pdf_to_mobi'),
    path('pdf-to-pdb/', views.filee_tool_view, {'slug': 'pdf_to_pdb'}, name='pdf_to_pdb'),
    path('pdf-to-pml/', views.filee_tool_view, {'slug': 'pdf_to_pml'}, name='pdf_to_pml'),
    path('pdf-to-prc/', views.filee_tool_view, {'slug': 'pdf_to_prc'}, name='pdf_to_prc'),
    path('pdf-to-rb/', views.filee_tool_view, {'slug': 'pdf_to_rb'}, name='pdf_to_rb'),
    path('pdf-to-snb/', views.filee_tool_view, {'slug': 'pdf_to_snb'}, name='pdf_to_snb'),
    path('pdf-to-tcr/', views.filee_tool_view, {'slug': 'pdf_to_tcr'}, name='pdf_to_tcr'),
    path('pdf-to-txtz/', views.filee_tool_view, {'slug': 'pdf_to_txtz'}, name='pdf_to_txtz'),

    # Client-side tools (tools/client_tools.py) — run 100% in the browser
    path('compress-image-to-20kb/', views.filee_tool_view, {'slug': 'compress_image_20kb'}, name='compress_image_20kb'),
    path('compress-image-to-50kb/', views.filee_tool_view, {'slug': 'compress_image_50kb'}, name='compress_image_50kb'),
    path('compress-image-to-100kb/', views.filee_tool_view, {'slug': 'compress_image_100kb'}, name='compress_image_100kb'),
    path('compress-image-to-150kb/', views.filee_tool_view, {'slug': 'compress_image_150kb'}, name='compress_image_150kb'),
    path('compress-image-to-200kb/', views.filee_tool_view, {'slug': 'compress_image_200kb'}, name='compress_image_200kb'),
    path('compress-image-to-250kb/', views.filee_tool_view, {'slug': 'compress_image_250kb'}, name='compress_image_250kb'),
    path('compress-image-to-300kb/', views.filee_tool_view, {'slug': 'compress_image_300kb'}, name='compress_image_300kb'),
    path('compress-image-to-350kb/', views.filee_tool_view, {'slug': 'compress_image_350kb'}, name='compress_image_350kb'),
    path('compress-pdf-to-20kb/', views.filee_tool_view, {'slug': 'compress_pdf_20kb'}, name='compress_pdf_20kb'),
    path('compress-pdf-to-50kb/', views.filee_tool_view, {'slug': 'compress_pdf_50kb'}, name='compress_pdf_50kb'),
    path('compress-pdf-to-100kb/', views.filee_tool_view, {'slug': 'compress_pdf_100kb'}, name='compress_pdf_100kb'),
    path('compress-pdf-to-150kb/', views.filee_tool_view, {'slug': 'compress_pdf_150kb'}, name='compress_pdf_150kb'),
    path('compress-pdf-to-200kb/', views.filee_tool_view, {'slug': 'compress_pdf_200kb'}, name='compress_pdf_200kb'),
    path('compress-pdf-to-250kb/', views.filee_tool_view, {'slug': 'compress_pdf_250kb'}, name='compress_pdf_250kb'),
    path('compress-pdf-to-300kb/', views.filee_tool_view, {'slug': 'compress_pdf_300kb'}, name='compress_pdf_300kb'),
    path('compress-pdf-to-350kb/', views.filee_tool_view, {'slug': 'compress_pdf_350kb'}, name='compress_pdf_350kb'),
    path('pdf-to-images/', views.filee_tool_view, {'slug': 'pdf_to_images'}, name='pdf_to_images'),
    path('images-to-pdf/', views.filee_tool_view, {'slug': 'images_to_pdf'}, name='images_to_pdf'),
    path('pdf-to-text/', views.filee_tool_view, {'slug': 'pdf_to_text'}, name='pdf_to_text'),
    path('pdf-inspector/', views.filee_tool_view, {'slug': 'pdf_inspector'}, name='pdf_inspector'),
    path('pdf-to-markdown-browser/', views.filee_tool_view, {'slug': 'pdf_to_markdown_browser'}, name='pdf_to_markdown_browser'),
    path('extract-zip/', views.filee_tool_view, {'slug': 'extract_zip'}, name='extract_zip'),
    path('word-count/', views.filee_tool_view, {'slug': 'word_count'}, name='word_count'),

    # Scan to PDF Routes
    path('scan-pdf/', views.scan_to_pdf_view, name='scan_pdf'),
    # path('scan-pdf-file/', views.scan_to_pdf_include, name='scan_pdf_include'),
    # SEO friendly aliases
    # path('scan-to-pdf/', views.scan_to_pdf_view, name='scan_to_pdf_alias'),
    # path('tools/scan-pdf/', views.scan_to_pdf_view, name='scan_to_pdf_full'),


]

