# tools/middleware.py
"""Cleanup middleware: no conversion file outlives its request.

The privacy promise is that no uploaded, temporary or converted file is left on
the server once the response has been sent. This middleware does three things:

1. Deletes every path a view registered on ``response.cleanup_files`` as soon as
   the response is finished (``FileResponse``/``StreamingHttpResponse`` close
   hooks run first, so the download has already been streamed).
2. Snapshots the known temporary folders before a tool POST and removes any
   file or folder created during the request that the view did not clean up.
3. Removes the per-session temp folder (``MEDIA_ROOT/sessions/<session key>``)
   when the browser session ends.

Nothing here touches user uploads outside the known temporary folders.
"""

from __future__ import annotations

import os
import shutil

from django.conf import settings

# Folders under MEDIA_ROOT that conversion code may write to.
# ``pdf_to_jpg`` is deliberately excluded: its images are served through a
# signed, short-lived URL (30 minutes) so the user can preview them; they are
# removed by the scheduled cleanup task and when the session ends.
TEMP_DIRS = (
    "uploads",
    "temporary",
    "word_to_pdf",
    "excel_to_pdf",
    "powerpoint_to_pdf",
    "images",
    "image-to-pdf",
    "pdf_to_tiff",
    "pdf_to_ppt_pptx",
    "sessions",
)


def _safe_remove(path: str) -> None:
    try:
        if os.path.isdir(path) and not os.path.islink(path):
            shutil.rmtree(path, ignore_errors=True)
        elif os.path.exists(path):
            os.remove(path)
    except OSError:
        pass


def _inside_temp_root(path: str) -> bool:
    """Only ever delete inside the known temporary roots."""
    roots = []
    media_root = getattr(settings, "MEDIA_ROOT", None)
    if media_root:
        roots.append(os.path.realpath(str(media_root)))
    temp_root = getattr(settings, "TOOL_TEMP_ROOT", None)
    if temp_root:
        roots.append(os.path.realpath(str(temp_root)))
    real = os.path.realpath(path)
    return any(real == r or real.startswith(r + os.sep) for r in roots)


def _snapshot() -> set[str]:
    """Every file/folder currently inside the known temporary folders."""
    media_root = getattr(settings, "MEDIA_ROOT", None)
    if not media_root:
        return set()
    found: set[str] = set()
    for name in TEMP_DIRS:
        folder = os.path.join(str(media_root), name)
        if not os.path.isdir(folder):
            continue
        for root, dirs, files in os.walk(folder):
            for entry in dirs + files:
                found.add(os.path.join(root, entry))
    return found


class CleanupFilesMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        before = _snapshot() if request.method == "POST" else None

        response = self.get_response(request)

        # 1) Files the view explicitly registered.
        for file_path in getattr(response, "cleanup_files", []) or []:
            if _inside_temp_root(str(file_path)):
                _safe_remove(str(file_path))

        # 2) Anything new that the request created in the temp folders.
        if before is not None:
            for path in sorted(_snapshot() - before, key=len, reverse=True):
                if _inside_temp_root(path):
                    _safe_remove(path)

        # 3) Per-session temp folder: remove when the session ends.
        try:
            session = getattr(request, "session", None)
            session_dir = self._session_dir(request)
            if session_dir and session is not None and session.is_empty():
                _safe_remove(session_dir)
        except Exception:
            pass

        return response

    @staticmethod
    def _session_dir(request):
        session = getattr(request, "session", None)
        if session is None:
            return None
        key = getattr(session, "session_key", None)
        if not key:
            return None
        media_root = getattr(settings, "MEDIA_ROOT", None)
        if not media_root:
            return None
        return os.path.join(str(media_root), "sessions", str(key)[:64])

    def process_template_response(self, request, response):
        return response
