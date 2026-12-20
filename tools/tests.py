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
        page.insert_text((72, 72), "Hello twin flame")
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
        self.assertIn("Hello twin flame", body)
        self.assertIn("Page two", body)

    def test_pdf_to_epub_is_a_valid_epub_zip(self):
        import zipfile

        response = self.client.post(
            "/tools/pdf-to-epub/",
            {"files": SimpleUploadedFile("doc.pdf", self._pdf(), content_type="application/pdf"), "title": "Twin Flame"},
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
            {"files": SimpleUploadedFile("notes.md", b"# Twin flame\n\n- one\n- two\n", content_type="text/markdown")},
        )
        self.assertEqual(response.status_code, 200)
        body = b"".join(response.streaming_content).decode("utf-8")
        self.assertIn("<h1>Twin flame</h1>", body)

    def test_upload_without_file_is_rejected(self):
        response = self.client.post("/tools/image-convert/", {})
        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "Choose a file", status_code=400)
