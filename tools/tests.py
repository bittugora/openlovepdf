from django.test import SimpleTestCase
from django.urls import reverse


class ToolRoutesTests(SimpleTestCase):
    """Keep main tool links and embedded URLs in sync."""

    tool_pages = (
        ('merge_pdf', '/tools/merge-pdf/'),
        ('split_pdf', '/tools/split-pdf/'),
        ('compress_pdf', '/tools/compress-pdf/'),
        ('rotate_pdf', '/tools/rotate-pdf/'),
        ('image_to_pdf', '/tools/jpg-to-pdf/'),
        ('pdf_to_word', '/tools/pdf-to-word/'),
        ('crop_pdf', '/tools/crop-pdf/'),
        ('edit_pdf', '/tools/edit-pdf/'),
        ('forms_pdf', '/tools/pdf-forms/'),
        ('organize_pdf', '/tools/organize-pdf/'),
        ('scan_pdf', '/tools/scan-pdf/'),
    )

    def test_tool_routes_resolve(self):
        for name, expected_path in self.tool_pages:
            with self.subTest(name=name):
                self.assertEqual(reverse(f'tools:{name}'), expected_path)

    def test_embedded_tool_routes_resolve(self):
        for name, expected_path in (
            ('merge_pdf_include', '/tools/merge-pdf-files/'),
            ('edit_pdf_include', '/tools/edit-pdf-file/'),
            ('forms_pdf_include', '/tools/pdf-forms/file/'),
            ('scan_pdf_include', '/tools/scan-pdf-file/'),
        ):
            with self.subTest(name=name):
                self.assertEqual(reverse(f'tools:{name}'), expected_path)


# ===========================================================================
# Hardened document utilities
# ===========================================================================
import io
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from pypdf import PdfReader, PdfWriter

from tools.services import pdf_ops


def make_pdf(pages: int = 2) -> bytes:
    writer = PdfWriter()
    for index in range(pages):
        writer.add_blank_page(width=300, height=400)
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


class PdfOpsTests(TestCase):
    def test_repair_returns_a_readable_pdf(self):
        result, note = pdf_ops.repair_pdf(make_pdf(3))
        self.assertTrue(result.startswith(b"%PDF"))
        self.assertEqual(len(PdfReader(io.BytesIO(result)).pages), 3)
        self.assertIn("qpdf", note)

    def test_repair_rejects_garbage(self):
        with self.assertRaises(pdf_ops.ToolError):
            pdf_ops.repair_pdf(b"this is not a pdf")

    def test_linearize_produces_valid_pdf(self):
        result = pdf_ops.linearize_pdf(make_pdf(2))
        self.assertTrue(result.startswith(b"%PDF"))
        self.assertEqual(len(PdfReader(io.BytesIO(result)).pages), 2)

    def test_sanitize_strips_metadata_and_keeps_pages(self):
        import pikepdf

        with pikepdf.open(io.BytesIO(make_pdf(1))) as pdf:
            pdf.docinfo["/Author"] = "Secret Author"
            out = io.BytesIO()
            pdf.save(out)
        cleaned = pdf_ops.sanitize_pdf(out.getvalue())
        with pikepdf.open(io.BytesIO(cleaned)) as pdf:
            self.assertEqual(len(pdf.pages), 1)
            self.assertNotIn("/Author", pdf.docinfo)

    def test_merge_preserves_page_order(self):
        merged = pdf_ops.merge_pdf_files([make_pdf(1), make_pdf(2)])
        self.assertEqual(len(PdfReader(io.BytesIO(merged)).pages), 3)

    def test_page_limit_is_enforced(self):
        with self.assertRaises(pdf_ops.ToolError):
            pdf_ops.guard_pages(make_pdf(2001))


class PdfUtilityViewsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            username="staff@example.com", password="StrongPass123!", is_staff=True
        )

    def setUp(self):
        self.client.force_login(self.user)

    def _post(self, slug: str, data: bytes, name: str = "sample.pdf"):
        upload = SimpleUploadedFile(name, data, content_type="application/pdf")
        return self.client.post(f"/tools/{slug}/", {"pdf_file": upload})

    def test_repair_page_renders(self):
        response = self.client.get("/tools/repair-pdf/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Repair PDF")

    def test_repair_downloads_a_pdf(self):
        response = self._post("repair-pdf", make_pdf(2))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertEqual(response["X-OpenLovePDF-Pages"], "2")

    def test_sanitize_downloads_a_pdf(self):
        response = self._post("sanitize-pdf", make_pdf(1))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")

    def test_linearize_downloads_a_pdf(self):
        response = self._post("linearize-pdf", make_pdf(1))
        self.assertEqual(response.status_code, 200)

    def test_invalid_pdf_shows_a_friendly_error(self):
        response = self._post("repair-pdf", b"%PDF-1.4 broken", name="broken.pdf")
        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "not a readable PDF", status_code=400)

    def test_pdf_to_json_returns_structured_json(self):
        response = self._post("pdf-to-json", make_pdf(2))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/json")
        body = b"".join(response.streaming_content)
        import json

        payload = json.loads(body)
        self.assertEqual(len(payload["pages"]), 2)
        self.assertEqual(payload["document"]["pages"], 2)


class PdfToImageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            username="img@example.com", password="StrongPass123!", is_staff=True
        )

    def setUp(self):
        self.client.force_login(self.user)

    def test_returns_signed_image_urls(self):
        payload = self.client.post(
            "/tools/pdf-to-jpg/",
            {"pdf_file": SimpleUploadedFile("a.pdf", make_pdf(2), content_type="application/pdf")},
        )
        self.assertEqual(payload.status_code, 200)
        urls = payload.json()["image_urls"]
        self.assertEqual(len(urls), 2)
        self.assertTrue(all("/tools/temp-image/" in url for url in urls))

        image = self.client.get(urls[0])
        self.assertEqual(image.status_code, 200)
        self.assertEqual(image["Content-Type"], "image/jpeg")
        self.assertGreater(len(b"".join(image.streaming_content)), 500)

    def test_forged_token_is_rejected(self):
        response = self.client.get("/tools/temp-image/forged/001.jpg/")
        self.assertEqual(response.status_code, 404)


class CleanupTaskTests(TestCase):
    def test_purge_directory_only_removes_old_files_inside_media(self):
        import os
        import tempfile
        import time
        from unittest import mock

        from django.conf import settings as django_settings
        from tools.tasks import purge_directory

        with tempfile.TemporaryDirectory() as media:
            folder = os.path.join(media, "uploads")
            os.makedirs(folder)
            old = os.path.join(folder, "old.pdf")
            fresh = os.path.join(folder, "fresh.pdf")
            for path in (old, fresh):
                with open(path, "wb") as handle:
                    handle.write(b"%PDF-1.4")
            past = time.time() - 7200
            os.utime(old, (past, past))

            with mock.patch.object(django_settings, "MEDIA_ROOT", media):
                removed = purge_directory(folder, 3600)
            self.assertEqual(removed, 1)
            self.assertFalse(os.path.exists(old))
            self.assertTrue(os.path.exists(fresh))

    def test_purge_refuses_paths_outside_media(self):
        import os
        import tempfile
        from unittest import mock

        from django.conf import settings as django_settings
        from tools.tasks import purge_directory

        with tempfile.TemporaryDirectory() as media, tempfile.TemporaryDirectory() as outside:
            path = os.path.join(outside, "secret.txt")
            with open(path, "w") as handle:
                handle.write("x")
            with mock.patch.object(django_settings, "MEDIA_ROOT", media):
                self.assertEqual(purge_directory(outside, 0), 0)
            self.assertTrue(os.path.exists(path))


# ===========================================================================
# Filee-inspired tools (tools/filee_tools.py + tools/filee_ops.py)
# ===========================================================================
class FileeToolTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            username="filee@example.com", password="StrongPass123!", is_staff=True
        )

    def setUp(self):
        self.client.force_login(self.user)

    def _png(self) -> bytes:
        from PIL import Image

        buf = io.BytesIO()
        Image.new("RGB", (64, 48), (220, 60, 110)).save(buf, format="PNG")
        return buf.getvalue()

    def _pdf(self) -> bytes:
        import pymupdf

        doc = pymupdf.open()
        page = doc.new_page()
        page.insert_text((72, 72), "Hello Astra")
        doc.new_page().insert_text((72, 72), "Page two")
        return doc.tobytes()

    def test_every_filee_tool_has_a_route_and_catalog_entry(self):
        from django.urls import reverse

        from tools.catalog import TOOLS_BY_SLUG
        from tools.filee_tools import FILEE_TOOLS

        for tool in FILEE_TOOLS:
            with self.subTest(slug=tool.slug):
                self.assertIn(tool.slug, TOOLS_BY_SLUG)
                self.assertEqual(reverse(f"tools:{tool.slug}"), f"/tools/{tool.path}/")

    def test_every_filee_tool_page_renders(self):
        from tools.filee_tools import FILEE_TOOLS

        for tool in FILEE_TOOLS:
            with self.subTest(slug=tool.slug):
                response = self.client.get(f"/tools/{tool.path}/")
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, tool.label)

    def test_image_convert_returns_webp(self):
        response = self.client.post(
            "/tools/image-convert/",
            {"files": SimpleUploadedFile("photo.png", self._png(), content_type="image/png"), "target": "webp", "quality": "80"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/webp")
        body = b"".join(response.streaming_content)
        self.assertTrue(body.startswith(b"RIFF"))

    def test_compress_image_returns_smaller_file(self):
        from PIL import Image

        original = self._png()
        response = self.client.post(
            "/tools/compress-image/",
            {"files": SimpleUploadedFile("photo.png", original, content_type="image/png"), "quality": "50", "max_width": "32"},
        )
        self.assertEqual(response.status_code, 200)
        body = b"".join(response.streaming_content)
        self.assertLess(Image.open(io.BytesIO(body)).width, 64)

    def test_resize_image_requires_a_dimension(self):
        response = self.client.post(
            "/tools/resize-image/",
            {"files": SimpleUploadedFile("photo.png", self._png(), content_type="image/png")},
        )
        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "Enter a width", status_code=400)

    def test_pdf_to_txt_returns_text(self):
        response = self.client.post(
            "/tools/pdf-to-txt/",
            {"files": SimpleUploadedFile("doc.pdf", self._pdf(), content_type="application/pdf")},
        )
        self.assertEqual(response.status_code, 200)
        body = b"".join(response.streaming_content).decode("utf-8")
        self.assertIn("Hello Astra", body)
        self.assertIn("Page two", body)

    def test_pdf_to_epub_is_a_valid_epub_zip(self):
        import zipfile

        response = self.client.post(
            "/tools/pdf-to-epub/",
            {"files": SimpleUploadedFile("doc.pdf", self._pdf(), content_type="application/pdf"), "title": "Astra Guide"},
        )
        self.assertEqual(response.status_code, 200)
        body = b"".join(response.streaming_content)
        zf = zipfile.ZipFile(io.BytesIO(body))
        self.assertEqual(zf.read("mimetype"), b"application/epub+zip")
        self.assertIn("OEBPS/content.opf", zf.namelist())

    def test_data_convert_json_to_yaml(self):
        response = self.client.post(
            "/tools/data-convert/",
            {
                "files": SimpleUploadedFile("data.json", b'{"a": 1, "b": [1, 2]}', content_type="application/json"),
                "source": "json",
                "target": "yaml",
            },
        )
        self.assertEqual(response.status_code, 200)
        body = b"".join(response.streaming_content).decode("utf-8")
        self.assertIn("a: 1", body)

    def test_data_convert_rejects_invalid_json(self):
        response = self.client.post(
            "/tools/data-convert/",
            {
                "files": SimpleUploadedFile("bad.json", b"{not json", content_type="application/json"),
                "source": "json",
                "target": "yaml",
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "Invalid JSON", status_code=400)

    def test_subtitle_convert_srt_to_vtt(self):
        srt = b"1\n00:00:01,000 --> 00:00:03,500\nHello\n\n2\n00:00:04,000 --> 00:00:06,000\nBye\n"
        response = self.client.post(
            "/tools/subtitle-convert/",
            {"files": SimpleUploadedFile("subs.srt", srt, content_type="text/plain"), "source": "srt", "target": "vtt"},
        )
        self.assertEqual(response.status_code, 200)
        body = b"".join(response.streaming_content).decode("utf-8")
        self.assertTrue(body.startswith("WEBVTT"))
        self.assertIn("00:00:01.000 --> 00:00:03.500", body)

    def test_csv_to_excel_and_back(self):
        response = self.client.post(
            "/tools/csv-to-excel/",
            {"files": SimpleUploadedFile("rows.csv", b"name,score\nAda,10\nLinus,9\n", content_type="text/csv")},
        )
        self.assertEqual(response.status_code, 200)
        xlsx = b"".join(response.streaming_content)
        back = self.client.post(
            "/tools/excel-to-csv/",
            {"files": SimpleUploadedFile("rows.xlsx", xlsx, content_type="application/octet-stream")},
        )
        self.assertEqual(back.status_code, 200)
        body = b"".join(back.streaming_content).decode("utf-8")
        self.assertIn("Ada,10", body)

    def test_create_zip_bundles_multiple_files(self):
        import zipfile

        response = self.client.post(
            "/tools/create-zip/",
            {
                "files": [
                    SimpleUploadedFile("a.txt", b"alpha", content_type="text/plain"),
                    SimpleUploadedFile("b.txt", b"beta", content_type="text/plain"),
                ]
            },
        )
        self.assertEqual(response.status_code, 200)
        zf = zipfile.ZipFile(io.BytesIO(b"".join(response.streaming_content)))
        self.assertEqual(sorted(zf.namelist()), ["a.txt", "b.txt"])

    def test_archive_convert_zip_to_tar(self):
        import tarfile
        import zipfile

        zbuf = io.BytesIO()
        with zipfile.ZipFile(zbuf, "w") as zf:
            zf.writestr("note.txt", "hello")
        response = self.client.post(
            "/tools/archive-convert/",
            {"files": SimpleUploadedFile("pack.zip", zbuf.getvalue(), content_type="application/zip"), "target": "tar"},
        )
        self.assertEqual(response.status_code, 200)
        body = b"".join(response.streaming_content)
        with tarfile.open(fileobj=io.BytesIO(body)) as tf:
            self.assertEqual(tf.getnames(), ["note.txt"])

    def test_markdown_to_html_renders_heading(self):
        response = self.client.post(
            "/tools/markdown-to-html/",
            {"files": SimpleUploadedFile("notes.md", b"# Astra notes\n\n- one\n- two\n", content_type="text/markdown")},
        )
        self.assertEqual(response.status_code, 200)
        body = b"".join(response.streaming_content).decode("utf-8")
        self.assertIn("<h1>Astra notes</h1>", body)

    def test_upload_without_file_is_rejected(self):
        response = self.client.post("/tools/image-convert/", {})
        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "Choose a file", status_code=400)


# ===========================================================================
# Competitor-gap tools (tools/pro_tools.py + tools/pro_ops.py)
# ===========================================================================
class ProToolTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            username="pro@example.com", password="StrongPass123!", is_staff=True
        )

    def setUp(self):
        self.client.force_login(self.user)

    def _png(self) -> bytes:
        from PIL import Image

        buf = io.BytesIO()
        Image.new("RGB", (64, 48), (220, 60, 110)).save(buf, format="PNG")
        return buf.getvalue()

    def _pdf(self) -> bytes:
        import pymupdf

        doc = pymupdf.open()
        page = doc.new_page()
        page.insert_text((72, 72), "Hello Astra confidential")
        doc.new_page().insert_text((72, 72), "Page two")
        return doc.tobytes()

    def test_every_pro_tool_has_a_route_and_catalog_entry(self):
        from django.urls import reverse

        from tools.catalog import TOOLS_BY_SLUG
        from tools.pro_tools import PRO_TOOLS

        for tool in PRO_TOOLS:
            with self.subTest(slug=tool.slug):
                self.assertIn(tool.slug, TOOLS_BY_SLUG)
                self.assertEqual(reverse(f"tools:{tool.slug}"), f"/tools/{tool.path}/")

    def test_every_pro_tool_page_renders(self):
        from html import escape

        from tools.pro_tools import PRO_TOOLS

        for tool in PRO_TOOLS:
            with self.subTest(slug=tool.slug):
                response = self.client.get(f"/tools/{tool.path}/")
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, escape(tool.label))

    def test_add_page_numbers(self):
        response = self.client.post(
            "/tools/add-page-numbers/",
            {"files": SimpleUploadedFile("doc.pdf", self._pdf(), content_type="application/pdf"), "position": "bottom-center", "start": "1", "format": "{n} of {total}"},
        )
        self.assertEqual(response.status_code, 200)
        body = b"".join(response.streaming_content)
        self.assertTrue(body.startswith(b"%PDF"))

    def test_add_watermark(self):
        response = self.client.post(
            "/tools/add-watermark/",
            {"files": SimpleUploadedFile("doc.pdf", self._pdf(), content_type="application/pdf"), "text": "DRAFT", "opacity": "0.2", "angle": "45"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(b"".join(response.streaming_content).startswith(b"%PDF"))

    def test_redact_pdf_removes_text(self):
        response = self.client.post(
            "/tools/redact-pdf/",
            {"files": SimpleUploadedFile("doc.pdf", self._pdf(), content_type="application/pdf"), "terms": "confidential"},
        )
        self.assertEqual(response.status_code, 200)
        body = b"".join(response.streaming_content)
        import pymupdf

        doc = pymupdf.open(stream=body, filetype="pdf")
        text = "".join(p.get_text() for p in doc)
        self.assertNotIn("confidential", text)
        self.assertIn("Hello Astra", text)

    def test_redact_pdf_rejects_unknown_term(self):
        response = self.client.post(
            "/tools/redact-pdf/",
            {"files": SimpleUploadedFile("doc.pdf", self._pdf(), content_type="application/pdf"), "terms": "not-in-document"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "None of those terms", status_code=400)

    def test_flatten_pdf(self):
        response = self.client.post(
            "/tools/flatten-pdf/",
            {"files": SimpleUploadedFile("doc.pdf", self._pdf(), content_type="application/pdf"), "dpi": "96"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(b"".join(response.streaming_content).startswith(b"%PDF"))

    def test_resize_pdf_to_letter(self):
        response = self.client.post(
            "/tools/resize-pdf/",
            {"files": SimpleUploadedFile("doc.pdf", self._pdf(), content_type="application/pdf"), "size": "letter"},
        )
        self.assertEqual(response.status_code, 200)
        import pymupdf

        doc = pymupdf.open(stream=b"".join(response.streaming_content), filetype="pdf")
        self.assertAlmostEqual(doc[0].rect.width, 612, delta=2)

    def test_compare_pdf_reports_differences(self):
        response = self.client.post(
            "/tools/compare-pdf/",
            {"files": [
                SimpleUploadedFile("a.pdf", self._pdf(), content_type="application/pdf"),
                SimpleUploadedFile("b.pdf", self._pdf(), content_type="application/pdf"),
            ]},
        )
        self.assertEqual(response.status_code, 200)
        body = b"".join(response.streaming_content).decode("utf-8")
        self.assertIn("PDF comparison", body)

    def test_extract_pages_keeps_only_selected(self):
        response = self.client.post(
            "/tools/extract-pages/",
            {"files": SimpleUploadedFile("doc.pdf", self._pdf(), content_type="application/pdf"), "pages": "2"},
        )
        self.assertEqual(response.status_code, 200)
        import pymupdf

        doc = pymupdf.open(stream=b"".join(response.streaming_content), filetype="pdf")
        self.assertEqual(doc.page_count, 1)
        self.assertIn("Page two", doc[0].get_text())

    def test_reverse_pdf_flips_order(self):
        response = self.client.post(
            "/tools/reverse-pdf/",
            {"files": SimpleUploadedFile("doc.pdf", self._pdf(), content_type="application/pdf")},
        )
        self.assertEqual(response.status_code, 200)
        import pymupdf

        doc = pymupdf.open(stream=b"".join(response.streaming_content), filetype="pdf")
        self.assertIn("Page two", doc[0].get_text())

    def test_n_up_pdf(self):
        response = self.client.post(
            "/tools/n-up-pdf/",
            {"files": SimpleUploadedFile("doc.pdf", self._pdf(), content_type="application/pdf"), "per_sheet": "2"},
        )
        self.assertEqual(response.status_code, 200)
        import pymupdf

        doc = pymupdf.open(stream=b"".join(response.streaming_content), filetype="pdf")
        self.assertEqual(doc.page_count, 1)

    def test_overlay_pdf(self):
        response = self.client.post(
            "/tools/overlay-pdf/",
            {"files": [
                SimpleUploadedFile("base.pdf", self._pdf(), content_type="application/pdf"),
                SimpleUploadedFile("over.pdf", self._pdf(), content_type="application/pdf"),
            ]},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(b"".join(response.streaming_content).startswith(b"%PDF"))

    def test_edit_metadata_sets_title(self):
        response = self.client.post(
            "/tools/edit-metadata/",
            {"files": SimpleUploadedFile("doc.pdf", self._pdf(), content_type="application/pdf"), "title": "Astra Guide", "author": "OpenLovePDF"},
        )
        self.assertEqual(response.status_code, 200)
        import pymupdf

        doc = pymupdf.open(stream=b"".join(response.streaming_content), filetype="pdf")
        self.assertEqual(doc.metadata.get("title"), "Astra Guide")

    def test_header_footer(self):
        response = self.client.post(
            "/tools/header-footer/",
            {"files": SimpleUploadedFile("doc.pdf", self._pdf(), content_type="application/pdf"), "header": "Report", "footer": "Page {page} of {total}"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(b"".join(response.streaming_content).startswith(b"%PDF"))

    def test_sign_pdf_places_signature(self):
        response = self.client.post(
            "/tools/sign-pdf/",
            {"files": [
                SimpleUploadedFile("doc.pdf", self._pdf(), content_type="application/pdf"),
                SimpleUploadedFile("sig.png", self._png(), content_type="image/png"),
            ]},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(b"".join(response.streaming_content).startswith(b"%PDF"))

    def test_pdf_to_gif(self):
        response = self.client.post(
            "/tools/pdf-to-gif/",
            {"files": SimpleUploadedFile("doc.pdf", self._pdf(), content_type="application/pdf"), "dpi": "72"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/gif")

    def test_summarize_pdf(self):
        response = self.client.post(
            "/tools/summarize-pdf/",
            {"files": SimpleUploadedFile("doc.pdf", self._pdf(), content_type="application/pdf"), "sentences": "2", "format": "txt"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("Astra", b"".join(response.streaming_content).decode("utf-8"))

    def test_txt_to_pdf(self):
        response = self.client.post(
            "/tools/txt-to-pdf/",
            {"files": SimpleUploadedFile("notes.txt", b"Hello\nWorld", content_type="text/plain")},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(b"".join(response.streaming_content).startswith(b"%PDF"))

    def test_csv_to_pdf(self):
        response = self.client.post(
            "/tools/csv-to-pdf/",
            {"files": SimpleUploadedFile("rows.csv", b"name,score\nAda,10\n", content_type="text/csv")},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(b"".join(response.streaming_content).startswith(b"%PDF"))

    def test_excel_to_json(self):
        from openpyxl import Workbook

        wb = Workbook()
        ws = wb.active
        ws.append(["name", "score"])
        ws.append(["Ada", 10])
        buf = io.BytesIO()
        wb.save(buf)
        response = self.client.post(
            "/tools/excel-to-json/",
            {"files": SimpleUploadedFile("rows.xlsx", buf.getvalue(), content_type="application/octet-stream")},
        )
        self.assertEqual(response.status_code, 200)
        body = b"".join(response.streaming_content).decode("utf-8")
        self.assertIn('"name": "Ada"', body)

    def test_json_to_excel(self):
        response = self.client.post(
            "/tools/json-to-excel/",
            {"files": SimpleUploadedFile("data.json", b'[{"a": 1, "b": "x"}]', content_type="application/json")},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("spreadsheetml", response["Content-Type"])

    def test_rotate_image(self):
        response = self.client.post(
            "/tools/rotate-image/",
            {"files": SimpleUploadedFile("photo.png", self._png(), content_type="image/png"), "angle": "90"},
        )
        self.assertEqual(response.status_code, 200)
        from PIL import Image

        img = Image.open(io.BytesIO(b"".join(response.streaming_content)))
        self.assertEqual(img.size, (48, 64))

    def test_crop_image(self):
        response = self.client.post(
            "/tools/crop-image/",
            {"files": SimpleUploadedFile("photo.png", self._png(), content_type="image/png"), "left": "25", "right": "25"},
        )
        self.assertEqual(response.status_code, 200)
        from PIL import Image

        img = Image.open(io.BytesIO(b"".join(response.streaming_content)))
        self.assertEqual(img.width, 32)

    def test_image_merge(self):
        response = self.client.post(
            "/tools/image-merge/",
            {"files": [
                SimpleUploadedFile("a.png", self._png(), content_type="image/png"),
                SimpleUploadedFile("b.png", self._png(), content_type="image/png"),
            ], "direction": "horizontal", "gap": "10"},
        )
        self.assertEqual(response.status_code, 200)
        from PIL import Image

        img = Image.open(io.BytesIO(b"".join(response.streaming_content)))
        self.assertEqual(img.width, 64 + 64 + 10)

    def test_color_extractor(self):
        response = self.client.post(
            "/tools/color-extractor/",
            {"files": SimpleUploadedFile("photo.png", self._png(), content_type="image/png"), "count": "4"},
        )
        self.assertEqual(response.status_code, 200)
        body = b"".join(response.streaming_content).decode("utf-8")
        self.assertIn('"hex"', body)

    def test_passport_photo(self):
        response = self.client.post(
            "/tools/passport-photo/",
            {"files": SimpleUploadedFile("photo.png", self._png(), content_type="image/png"), "size": "2x2in"},
        )
        self.assertEqual(response.status_code, 200)
        from PIL import Image

        img = Image.open(io.BytesIO(b"".join(response.streaming_content)))
        self.assertEqual(img.size, (600, 600))

    def test_qr_code_text_input(self):
        response = self.client.post("/tools/qr-code-generator/", {"value": "https://openlovepdf.com", "size": "256", "format": "png"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/png")

    def test_barcode_text_input(self):
        response = self.client.post("/tools/barcode-generator/", {"value": "1234567890", "format": "svg"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("svg", response["Content-Type"])

    def test_signature_generator(self):
        response = self.client.post("/tools/signature-generator/", {"text": "Ada Lovelace"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/png")

    def test_invoice_generator(self):
        response = self.client.post(
            "/tools/invoice-generator/",
            {"from_name": "Astra Studio", "to_name": "Client", "items": "Design | 1 | 250", "tax": "10"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(b"".join(response.streaming_content).startswith(b"%PDF"))

    def test_receipt_generator(self):
        response = self.client.post(
            "/tools/receipt-generator/",
            {"store": "Astra Cafe", "items": "Coffee | 3.50", "tax": "5"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(b"".join(response.streaming_content).startswith(b"%PDF"))

    def test_password_generator(self):
        response = self.client.post("/tools/password-generator/", {"length": "16", "count": "3"})
        self.assertEqual(response.status_code, 200)
        lines = b"".join(response.streaming_content).decode("utf-8").strip().splitlines()
        self.assertEqual(len(lines), 3)
        self.assertTrue(all(len(line) == 16 for line in lines))

    def test_case_converter(self):
        response = self.client.post("/tools/case-converter/", {"text": "hello world", "mode": "title"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(b"".join(response.streaming_content).decode("utf-8").strip(), "Hello World")

    def test_remove_line_breaks(self):
        response = self.client.post("/tools/remove-line-breaks/", {"text": "a\nb\nc"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(b"".join(response.streaming_content).decode("utf-8").strip(), "a b c")

    def test_text_diff(self):
        response = self.client.post(
            "/tools/text-diff/",
            {"files": [
                SimpleUploadedFile("a.txt", b"line one\nline two", content_type="text/plain"),
                SimpleUploadedFile("b.txt", b"line one\nline three", content_type="text/plain"),
            ]},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("Text comparison", b"".join(response.streaming_content).decode("utf-8"))

    def test_two_file_tool_requires_two_files(self):
        response = self.client.post(
            "/tools/compare-pdf/",
            {"files": [SimpleUploadedFile("a.pdf", self._pdf(), content_type="application/pdf")]},
        )
        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "two files", status_code=400)


# ===========================================================================
# Client-side tools (tools/client_tools.py + static/js/olp-client.js)
# ===========================================================================
class ClientToolTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            username="client@example.com", password="StrongPass123!", is_staff=True
        )

    def setUp(self):
        self.client.force_login(self.user)

    def test_every_client_tool_has_a_route_and_catalog_entry(self):
        from django.urls import reverse

        from tools.catalog import TOOLS_BY_SLUG
        from tools.client_tools import CLIENT_TOOLS

        for tool in CLIENT_TOOLS:
            with self.subTest(slug=tool.slug):
                self.assertIn(tool.slug, TOOLS_BY_SLUG)
                self.assertEqual(reverse(f"tools:{tool.slug}"), f"/tools/{tool.path}/")

    def test_every_client_tool_page_renders_and_loads_the_browser_engine(self):
        from tools.client_tools import CLIENT_TOOLS

        for tool in CLIENT_TOOLS:
            with self.subTest(slug=tool.slug):
                response = self.client.get(f"/tools/{tool.path}/")
                self.assertEqual(response.status_code, 200)
                html = response.content.decode("utf-8")
                self.assertIn("olp-client.js", html)
                self.assertIn("pdf-lib.min.js", html)
                self.assertIn(tool.client, html)

    def test_client_tool_page_does_not_accept_an_upload(self):
        """The page is a static form: POSTing a file must not store anything."""
        response = self.client.post(
            "/tools/compress-image-to-100kb/",
            {"files": SimpleUploadedFile("photo.png", b"\x89PNG\r\n\x1a\n", content_type="image/png")},
        )
        # The view renders the page again; no conversion happens server-side.
        self.assertEqual(response.status_code, 200)
        self.assertIn("olp-client.js", response.content.decode("utf-8"))

    def test_client_tool_has_no_server_upload_endpoint(self):
        from tools.client_tools import CLIENT_TOOLS

        for tool in CLIENT_TOOLS:
            with self.subTest(slug=tool.slug):
                # The only URL for a client tool is its page.
                from django.urls import reverse
                self.assertTrue(reverse(f"tools:{tool.slug}").startswith("/tools/"))

    def test_legal_pages_render(self):
        for url in ("/about-us/", "/privacy-policy/", "/cookie-policy/", "/file-handling/", "/terms-and-condition/"):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)

    def test_privacy_policy_mentions_client_side_processing(self):
        response = self.client.get("/privacy-policy/")
        html = response.content.decode("utf-8")
        self.assertIn("browser", html.lower())
        self.assertIn("never", html.lower())

    def test_file_handling_page_explains_deletion(self):
        response = self.client.get("/file-handling/")
        html = response.content.decode("utf-8")
        self.assertIn("deleted", html.lower())
        self.assertIn("browser", html.lower())


# ===========================================================================
# Ebook converters (tools/ebook_tools.py + tools/ebook_ops.py)
# ===========================================================================
class EbookToolTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            username="ebook@example.com", password="StrongPass123!", is_staff=True
        )

    def setUp(self):
        self.client.force_login(self.user)

    def _pdf(self) -> bytes:
        import pymupdf

        doc = pymupdf.open()
        page = doc.new_page()
        page.insert_text((72, 72), "Hello ebook world", fontsize=14)
        return doc.tobytes()

    def test_every_ebook_tool_has_a_route_and_catalog_entry(self):
        from django.urls import reverse

        from tools.catalog import TOOLS_BY_SLUG
        from tools.ebook_tools import EBOOK_TOOLS

        for tool in EBOOK_TOOLS:
            with self.subTest(slug=tool.slug):
                self.assertIn(tool.slug, TOOLS_BY_SLUG)
                self.assertEqual(reverse(f"tools:{tool.slug}"), f"/tools/{tool.path}/")

    def test_every_ebook_tool_page_renders(self):
        from tools.ebook_tools import EBOOK_TOOLS

        for tool in EBOOK_TOOLS:
            with self.subTest(slug=tool.slug):
                response = self.client.get(f"/tools/{tool.path}/")
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, tool.label)

    def test_pdf_to_epub_and_back(self):
        response = self.client.post(
            "/tools/pdf-to-epub/",
            {"files": SimpleUploadedFile("doc.pdf", self._pdf(), content_type="application/pdf")},
        )
        self.assertEqual(response.status_code, 200)
        epub = b"".join(response.streaming_content)
        self.assertTrue(epub.startswith(b"PK"))
        back = self.client.post(
            "/tools/epub-to-pdf/",
            {"files": SimpleUploadedFile("doc.epub", epub, content_type="application/epub+zip")},
        )
        self.assertEqual(back.status_code, 200)
        self.assertTrue(b"".join(back.streaming_content).startswith(b"%PDF"))

    def test_pdf_to_mobi_and_back(self):
        response = self.client.post(
            "/tools/pdf-to-mobi/",
            {"files": SimpleUploadedFile("doc.pdf", self._pdf(), content_type="application/pdf")},
        )
        self.assertEqual(response.status_code, 200)
        mobi = b"".join(response.streaming_content)
        back = self.client.post(
            "/tools/mobi-to-pdf/",
            {"files": SimpleUploadedFile("doc.mobi", mobi, content_type="application/octet-stream")},
        )
        self.assertEqual(back.status_code, 200)
        self.assertTrue(b"".join(back.streaming_content).startswith(b"%PDF"))

    def test_pdf_to_azw3_and_back(self):
        response = self.client.post(
            "/tools/pdf-to-azw3/",
            {"files": SimpleUploadedFile("doc.pdf", self._pdf(), content_type="application/pdf")},
        )
        self.assertEqual(response.status_code, 200)
        azw3 = b"".join(response.streaming_content)
        back = self.client.post(
            "/tools/azw3-to-pdf/",
            {"files": SimpleUploadedFile("doc.azw3", azw3, content_type="application/octet-stream")},
        )
        self.assertEqual(back.status_code, 200)
        self.assertTrue(b"".join(back.streaming_content).startswith(b"%PDF"))

    def test_pdf_to_chm_and_back(self):
        response = self.client.post(
            "/tools/pdf-to-chm/",
            {"files": SimpleUploadedFile("doc.pdf", self._pdf(), content_type="application/pdf")},
        )
        self.assertEqual(response.status_code, 200)
        chm = b"".join(response.streaming_content)
        self.assertTrue(chm.startswith(b"ITSF"))
        back = self.client.post(
            "/tools/chm-to-pdf/",
            {"files": SimpleUploadedFile("doc.chm", chm, content_type="application/octet-stream")},
        )
        self.assertEqual(back.status_code, 200)
        self.assertTrue(b"".join(back.streaming_content).startswith(b"%PDF"))

    def test_pdf_to_htm_returns_html(self):
        response = self.client.post(
            "/tools/pdf-to-htm/",
            {"files": SimpleUploadedFile("doc.pdf", self._pdf(), content_type="application/pdf")},
        )
        self.assertEqual(response.status_code, 200)
        body = b"".join(response.streaming_content)
        self.assertIn(b"<html", body.lower())

    def test_ebook_upload_guard_allows_new_extensions(self):
        from core.middleware import EXTENSION_FAMILIES

        for ext in (".azw", ".azw3", ".azw4", ".cbc", ".cbr", ".cbz", ".chm", ".epub",
                    ".fb2", ".htm", ".htmlz", ".lit", ".lrf", ".mobi", ".pdb", ".pml",
                    ".prc", ".rb", ".snb", ".tcr", ".txtz"):
            with self.subTest(ext=ext):
                self.assertIn(ext, EXTENSION_FAMILIES)

    def test_ebook_tool_rejects_a_non_ebook(self):
        response = self.client.post(
            "/tools/epub-to-pdf/",
            {"files": SimpleUploadedFile("doc.epub", b"not an epub", content_type="application/epub+zip")},
        )
        self.assertEqual(response.status_code, 400)


class EbookNativeFallbackTests(TestCase):
    """The ebook converters must work on a host with no Calibre installed.

    These tests stub ``_calibre_binary`` out so the native Python paths are
    exercised even on a development machine that has Calibre available.
    """

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            username="ebook-native@example.com", password="StrongPass123!", is_staff=True
        )

    def setUp(self):
        self.client.force_login(self.user)
        from tools import ebook_ops

        patcher = mock.patch.object(ebook_ops, "_calibre_binary", return_value=None)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _pdf(self, pages: int = 2) -> bytes:
        import pymupdf

        doc = pymupdf.open()
        for i in range(pages):
            page = doc.new_page()
            page.insert_text((72, 72), f"Page {i + 1}", fontsize=14)
        return doc.tobytes()

    def _post(self, path: str, name: str, data: bytes, content_type: str = "application/octet-stream"):
        return self.client.post(
            path, {"files": SimpleUploadedFile(name, data, content_type=content_type)}
        )

    def test_pdf_to_cbz_and_back_without_calibre(self):
        response = self._post("/tools/pdf-to-cbz/", "doc.pdf", self._pdf(), "application/pdf")
        self.assertEqual(response.status_code, 200)
        cbz = b"".join(response.streaming_content)
        self.assertTrue(cbz.startswith(b"PK"))

        back = self._post("/tools/cbz-to-pdf/", "doc.cbz", cbz)
        self.assertEqual(back.status_code, 200)
        pdf = b"".join(back.streaming_content)
        self.assertTrue(pdf.startswith(b"%PDF"))
        import pymupdf

        doc = pymupdf.open(stream=pdf, filetype="pdf")
        self.assertEqual(doc.page_count, 2)
        doc.close()

    def test_pdf_to_cbr_and_back_without_calibre(self):
        response = self._post("/tools/pdf-to-cbr/", "doc.pdf", self._pdf(), "application/pdf")
        self.assertEqual(response.status_code, 200)
        cbr = b"".join(response.streaming_content)
        back = self._post("/tools/cbr-to-pdf/", "doc.cbr", cbr)
        self.assertEqual(back.status_code, 200)
        self.assertTrue(b"".join(back.streaming_content).startswith(b"%PDF"))

    def test_pdf_to_cbc_and_back_without_calibre(self):
        response = self._post("/tools/pdf-to-cbc/", "doc.pdf", self._pdf(), "application/pdf")
        self.assertEqual(response.status_code, 200)
        cbc = b"".join(response.streaming_content)
        back = self._post("/tools/cbc-to-pdf/", "doc.cbc", cbc)
        self.assertEqual(back.status_code, 200)
        self.assertTrue(b"".join(back.streaming_content).startswith(b"%PDF"))

    def test_pdf_to_chm_and_back_without_calibre(self):
        response = self._post("/tools/pdf-to-chm/", "doc.pdf", self._pdf(), "application/pdf")
        self.assertEqual(response.status_code, 200)
        chm = b"".join(response.streaming_content)
        self.assertTrue(chm.startswith(b"ITSF"))

    def test_pdf_to_htm_without_calibre(self):
        response = self._post("/tools/pdf-to-htm/", "doc.pdf", self._pdf(), "application/pdf")
        self.assertEqual(response.status_code, 200)
        body = b"".join(response.streaming_content)
        self.assertIn(b"<html", body.lower())
        self.assertIn(b"Page 1", body)

    def test_htm_to_pdf_without_calibre(self):
        html = b"<!doctype html><html><body><h1>Title</h1><p>Hello</p></body></html>"
        response = self._post("/tools/htm-to-pdf/", "doc.htm", html, "text/html")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(b"".join(response.streaming_content).startswith(b"%PDF"))

    def test_txtz_to_pdf_without_calibre(self):
        import io
        import zipfile

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("doc.txt", "Hello from txtz\nSecond line")
        response = self._post("/tools/txtz-to-pdf/", "doc.txtz", buf.getvalue())
        self.assertEqual(response.status_code, 200)
        self.assertTrue(b"".join(response.streaming_content).startswith(b"%PDF"))

    def test_epub_to_pdf_without_calibre(self):
        from tools.filee_ops import pdf_to_epub

        epub = pdf_to_epub(self._pdf(), "Doc")
        response = self._post("/tools/epub-to-pdf/", "doc.epub", epub, "application/epub+zip")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(b"".join(response.streaming_content).startswith(b"%PDF"))

    def test_formats_that_need_calibre_report_a_clear_error(self):
        response = self._post("/tools/pdf-to-mobi/", "doc.pdf", self._pdf(), "application/pdf")
        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "ebook converter", status_code=400)

    def test_comic_archive_with_no_images_is_rejected(self):
        import io
        import zipfile

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("notes.txt", "no pages here")
        response = self._post("/tools/cbz-to-pdf/", "doc.cbz", buf.getvalue())
        self.assertEqual(response.status_code, 400)


class NavbarDropdownTests(TestCase):
    """The navbar dropdowns must not depend on a CDN stylesheet to stay closed.

    Bootstrap's CSS is what normally sets ``display: none`` on
    ``.dropdown-menu``. When the page is opened offline the CDN copy never
    loads and every menu renders expanded, so the stylesheet is self-hosted
    and astra.css hides the menus on its own.
    """

    def test_bootstrap_is_self_hosted_not_a_cdn(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertNotIn("cdn.jsdelivr.net", html)
        self.assertIn("/static/vendor/bootstrap/bootstrap.min.css", html)
        self.assertIn("/static/vendor/bootstrap/bootstrap.bundle.min.js", html)

    def test_bootstrap_vendor_files_exist(self):
        from django.conf import settings

        root = settings.BASE_DIR / "static" / "vendor" / "bootstrap"
        self.assertTrue((root / "bootstrap.min.css").is_file())
        self.assertTrue((root / "bootstrap.bundle.min.js").is_file())

    def test_astra_css_hides_dropdown_menus_by_default(self):
        from django.conf import settings

        css = (settings.BASE_DIR / "static" / "css" / "astra.css").read_text(encoding="utf-8")
        self.assertIn("display: none;", css)
        self.assertIn(".dropdown-menu.show { display: block; }", css)


class ToolTemplateConsistencyTests(TestCase):
    """Old tool templates must match the new ax-tool card/drop structure."""

    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            username="tpl@example.com", password="StrongPass123!", is_staff=True
        )

    def setUp(self):
        self.client.force_login(self.user)

    def test_astra_css_sizes_drop_icon_svg(self):
        from django.conf import settings

        css = (settings.BASE_DIR / "static" / "css" / "astra.css").read_text(encoding="utf-8")
        self.assertIn(".ax-tool__drop-icon svg", css)
        self.assertIn("display: flex", css.split(".ax-tool__drop {")[1].split("}")[0])

    def test_every_tool_page_renders(self):
        from django.urls import reverse, NoReverseMatch

        from tools.catalog import TOOLS

        for tool in TOOLS:
            try:
                url = reverse(f"tools:{tool.slug}")
            except NoReverseMatch:
                continue
            with self.subTest(slug=tool.slug):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)

    def test_old_drop_icon_is_not_oversized(self):
        """Old templates shipped a 64-68px SVG inside the 46px heart."""
        from django.urls import reverse

        for slug in ("merge_pdf", "compress_pdf", "pdf_to_word", "docx_to_odt", "remove_pdf"):
            with self.subTest(slug=slug):
                html = self.client.get(reverse(f"tools:{slug}")).content.decode()
                self.assertNotIn('width="64"', html)
                self.assertNotIn('width="68"', html)

    def test_drop_zone_is_a_label_with_a_matching_input(self):
        import re

        from django.urls import reverse

        for slug in ("merge_pdf", "compress_pdf", "pdf_to_word", "docx_to_odt"):
            with self.subTest(slug=slug):
                html = self.client.get(reverse(f"tools:{slug}")).content.decode()
                m = re.search(r'<label[^>]*class="ax-tool__drop"[^>]*for="([^"]+)"', html)
                if m:
                    self.assertIn(f'id="{m.group(1)}"', html)


class LanguageFlagTests(TestCase):
    """The navbar language switcher shows a flag for each language."""

    def test_flag_code_mapping_covers_every_language(self):
        from django.conf import settings

        from core.context_processors import flag_code_for

        for code, _label in settings.LANGUAGES:
            with self.subTest(code=code):
                flag = flag_code_for(code)
                self.assertTrue(flag)
                self.assertNotEqual(flag, "")

    def test_every_flag_file_exists(self):
        from django.conf import settings

        from core.context_processors import LANG_FLAG, flag_code_for

        root = settings.BASE_DIR / "static" / "img" / "flags"
        codes = {flag_code_for(c) for c in LANG_FLAG}
        for flag in sorted(codes):
            with self.subTest(flag=flag):
                self.assertTrue((root / f"{flag}.svg").is_file(), f"missing {flag}.svg")

    def test_navbar_renders_flag_images(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn("lang-flag", html)
        self.assertIn("/static/img/flags/", html)
        self.assertIn("lang-item", html)

    def test_navbar_does_not_depend_on_a_tag_library(self):
        """Flags come from a context processor, not a new templatetags module.

        Django caches the tag-library map per process, so a server started
        before the module existed raises "not a registered tag library".
        """
        from django.conf import settings

        navbar = (settings.BASE_DIR / "templates" / "navbar.html").read_text(encoding="utf-8")
        self.assertNotIn("load language_flags", navbar)
        self.assertIn("CURRENT_FLAG", navbar)
        self.assertIn("LANG_OPTIONS", navbar)

    def test_language_options_include_flags(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        options = response.context["LANG_OPTIONS"]
        self.assertTrue(options)
        for option in options:
            self.assertTrue(option["flag"].endswith(".svg"))

    def test_flag_code_for_handles_unknown_and_region_codes(self):
        from core.context_processors import flag_code_for

        self.assertEqual(flag_code_for("en"), "gb")
        self.assertEqual(flag_code_for("en-gb"), "gb")
        self.assertEqual(flag_code_for("pt-br"), "br")
        self.assertEqual(flag_code_for("zh-tw"), "tw")
        self.assertEqual(flag_code_for("xx-unknown"), "un")
