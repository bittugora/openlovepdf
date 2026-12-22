"""Expose monetisation state and brand configuration to every template."""

from __future__ import annotations

from django.conf import settings

from . import services


def monetization(request):
    try:
        entitlement = services.entitlement_for(request)
    except Exception:  # pragma: no cover - templates must never break
        entitlement = None
    try:
        plan_list = list(services.plans())
    except Exception:  # pragma: no cover
        plan_list = []
    cheapest = next((p for p in plan_list if p.price_cents), None)
    return {
        "entitlement": entitlement,
        "plans": plan_list,
        "cheapest": cheapest,
        "is_subscriber": bool(entitlement and entitlement.plan_code),
        "ad_provider": getattr(settings, "AD_PROVIDER", "house"),
        "ad_client": getattr(settings, "ADSENSE_CLIENT", ""),
        "ad_slot": getattr(settings, "ADSENSE_REWARDED_SLOT", ""),
        "payments_enabled": services.payments_enabled(),
        "brand_name": getattr(settings, "BRAND_NAME", "OpenLovePDF"),
        "brand_domain": getattr(settings, "SEO_SITE_DOMAIN", "openlovepdf.com"),
        "support_email": getattr(settings, "SUPPORT_EMAIL", "support@openlovepdf.com"),
    }
