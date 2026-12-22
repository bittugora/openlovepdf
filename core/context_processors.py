"""Template context for SEO, branding and navigation."""

from __future__ import annotations

import os
from urllib.parse import urlsplit, urlunsplit

from django.conf import settings
from django.urls import reverse
from django.utils.translation import get_language

from tools.catalog import POPULAR_TOOLS, tools_by_category


def seo(request):
    """Expose stable, host-independent canonical URLs to shared templates.

    The canonical host is always the configured production domain, never the
    value of the Host header, so staging hosts and ``www`` variants collapse on
    the correct URL and cannot create duplicate-content signals.
    """
    scheme = getattr(settings, "SEO_SITE_PROTOCOL", "https")
    host = getattr(settings, "SEO_SITE_DOMAIN", "openlovepdf.com")
    path = urlsplit(request.get_full_path()).path or "/"
    if not path.startswith("/"):
        path = f"/{path}"
    if path != "/" and not path.endswith("/"):
        path += "/"

    canonical = urlunsplit((scheme, host, path, "", ""))
    return {
        "seo_canonical": canonical,
        "seo_site_name": getattr(settings, "BRAND_NAME", "OpenLovePDF"),
        "seo_site_domain": host,
        "seo_default_description": getattr(
            settings,
            "SEO_DEFAULT_DESCRIPTION",
            "Private online PDF tools to merge, split, compress, convert and edit PDFs.",
        ),
        "seo_default_image": f"{scheme}://{host}{getattr(settings, 'META_DEFAULT_IMAGE', '/static/img/brand/openlovepdf-og.png')}",
        "seo_language": get_language() or "en",
    }


def current_tool(request):
    """Resolve the catalogue tool for the current URL, if any.

    Used by the shared shell to show the per-tool feedback form on every tool
    page (old and new templates alike) without each view passing the slug.
    """
    from django.urls import Resolver404, resolve

    from tools.catalog import TOOLS_BY_SLUG

    slug = ""
    try:
        match = resolve(request.path)
        if match.namespace == "tools" and match.url_name:
            slug = match.url_name
            for suffix in ("_include", "_view"):
                if slug.endswith(suffix):
                    slug = slug[: -len(suffix)]
    except Resolver404:
        slug = ""
    tool = TOOLS_BY_SLUG.get(slug) if slug else None
    return {"current_tool": tool, "current_tool_slug": tool.slug if tool else ""}


def brand(request):
    """Brand assets, navigation groups and account links."""
    return {
        "nav_tool_groups": tools_by_category(),
        "nav_popular_tools": POPULAR_TOOLS,
        "BRAND_NAME": getattr(settings, "BRAND_NAME", "OpenLovePDF"),
        "BRAND_TAGLINE": getattr(settings, "BRAND_TAGLINE", "Every PDF tool. One open place."),
        "BRAND_ICON": "/static/img/brand/openlovepdf-icon.svg",
        "BRAND_LOGO": "/static/img/brand/openlovepdf-logo.svg",
        "BRAND_OG_IMAGE": getattr(
            settings, "META_DEFAULT_IMAGE", "/static/img/brand/openlovepdf-og.png"
        ),
        "SUPPORT_EMAIL": getattr(settings, "SUPPORT_EMAIL", "support@openlovepdf.com"),
        "GOOGLE_SITE_VERIFICATION": os.getenv("GOOGLE_SITE_VERIFICATION", ""),
        "BING_SITE_VERIFICATION": os.getenv("BING_SITE_VERIFICATION", ""),
        "ANALYTICS_ID": os.getenv("GA_MEASUREMENT_ID", ""),
        "social_links": {
            "facebook": os.getenv("SOCIAL_FACEBOOK", "https://facebook.com/openlovepdf"),
            "x": os.getenv("SOCIAL_X", "https://x.com/openlovepdf"),
            "linkedin": os.getenv("SOCIAL_LINKEDIN", "https://linkedin.com/company/openlovepdf"),
            "instagram": os.getenv("SOCIAL_INSTAGRAM", "https://instagram.com/openlovepdf"),
            "youtube": os.getenv("SOCIAL_YOUTUBE", "https://youtube.com/@openlovepdf"),
            "pinterest": os.getenv("SOCIAL_PINTEREST", "https://pinterest.com/openlovepdf"),
            "reddit": os.getenv("SOCIAL_REDDIT", "https://reddit.com/r/openlovepdf"),
        },
        "account_urls": {
            "login": reverse("monetization:login"),
            "signup": reverse("monetization:signup"),
            "account": reverse("monetization:account"),
            "pricing": reverse("monetization:pricing"),
        },
    }

# ---------------------------------------------------------------------------
# Language switcher flags
# ---------------------------------------------------------------------------
# Django language code -> flag-icons country code (self-hosted SVGs under
# static/img/flags/). Languages without a country of their own use the neutral
# "un" flag. Kept in a context processor rather than a template tag library so
# the navbar never depends on a newly added templatetags module being present
# on a running server (Django caches the tag-library map per process).
LANG_FLAG: dict[str, str] = {
    "en": "gb", "en-gb": "gb", "ar": "sa", "az": "az", "bg": "bg", "be": "by",
    "bn": "bd", "br": "fr", "bs": "ba", "ca": "es-ct", "cs": "cz", "cy": "gb-wls",
    "da": "dk", "de": "de", "el": "gr", "eo": "un", "es": "es", "es-ar": "ar",
    "es-mx": "mx", "es-ni": "ni", "es-ve": "ve", "et": "ee", "eu": "es-pv",
    "fa": "ir", "fi": "fi", "fr": "fr", "fy-nl": "nl", "ga": "ie", "gl": "es-ga",
    "he": "il", "hi": "in", "hr": "hr", "hu": "hu", "ia": "un", "id": "id",
    "is": "is", "it": "it", "ja": "jp", "ka": "ge", "kk": "kz", "km": "kh",
    "kn": "in", "ko": "kr", "lb": "lu", "lt": "lt", "lv": "lv", "mk": "mk",
    "ml": "in", "mn": "mn", "nb": "no", "ne": "np", "nl": "nl", "nn": "no",
    "pa": "in", "pl": "pl", "pt": "pt", "pt-br": "br", "ro": "ro", "ru": "ru",
    "sk": "sk", "sl": "si", "sq": "al", "sr": "rs", "sr-latn": "rs", "sv": "se",
    "sw": "ke", "ta": "in", "te": "in", "th": "th", "tr": "tr", "tt": "ru",
    "udm": "ru", "uk": "ua", "ur": "pk", "vi": "vn", "zh-cn": "cn", "zh-tw": "tw",
}
FALLBACK_FLAG = "un"


def flag_code_for(language_code: str) -> str:
    """Return the flag-icons country code for a Django language code."""
    code = (language_code or "").strip().lower().replace("_", "-")
    if code in LANG_FLAG:
        return LANG_FLAG[code]
    base = code.split("-", 1)[0]
    return LANG_FLAG.get(base, FALLBACK_FLAG)


def language_flags(request):
    """Expose the language switcher options with their flag image URLs.

    ``LANG_OPTIONS`` is a list of dicts (code, name, flag, active) so the
    navbar can loop over it without needing a custom template filter or tag
    library. ``CURRENT_FLAG`` is the active language's flag.
    """
    from django.templatetags.static import static
    from django.utils.translation import get_language, get_language_info

    current = (get_language() or settings.LANGUAGE_CODE or "en").lower()
    options = []
    for code, _label in settings.LANGUAGES:
        try:
            info = get_language_info(code)
            name = info["name_local"] or info["name"]
        except Exception:
            name = code
        options.append(
            {
                "code": code,
                "name": name,
                "flag": static(f"img/flags/{flag_code_for(code)}.svg"),
                "active": code == current,
            }
        )
    current_flag = static(f"img/flags/{flag_code_for(current)}.svg")
    return {"LANG_OPTIONS": options, "CURRENT_FLAG": current_flag}
