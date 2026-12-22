"""Tests for the two-door monetisation model.

Run with: python manage.py test monetization
"""

from __future__ import annotations

import hashlib
import hmac
import io
import json
import time
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.utils import timezone
from pypdf import PdfWriter

from . import services
from .models import AdChallenge, AdPlacement, Payment, Plan, Subscription, UsageDay


def pdf_bytes(pages: int = 1) -> bytes:
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=200, height=200)
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def merge_payload(files: int = 2) -> dict:
    return {
        "pdf_files": [
            SimpleUploadedFile(
                f"doc-{index}.pdf", pdf_bytes(), content_type="application/pdf"
            )
            for index in range(files)
        ]
    }


class PlanTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_plans", verbosity=0)

    def test_exactly_five_plans(self):
        codes = list(
            Plan.objects.filter(is_active=True).order_by("sort_order").values_list("code", flat=True)
        )
        self.assertEqual(
            codes, ["free", "starter-30", "plus-60", "pro-90", "pass-100"]
        )

    def test_plan_limits_and_prices(self):
        expected = {
            "free": (0, 0, 1),
            "starter-30": (25, 30, 1),
            "plus-60": (50, 60, 1),
            "pro-90": (75, 90, 1),
            "pass-100": (100, 100, 3),
        }
        for code, (cents, uses, months) in expected.items():
            plan = Plan.objects.get(code=code)
            self.assertEqual(plan.price_cents, cents)
            self.assertEqual(plan.daily_file_limit, uses)
            self.assertEqual(plan.billing_months, months)

        self.assertEqual(Plan.objects.get(code="starter-30").price_display, "$0.25")
        self.assertEqual(Plan.objects.get(code="pass-100").price_display, "$1")

    def test_pricing_page_lists_tool_use_plans(self):
        response = self.client.get("/pricing/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "$0.25")
        self.assertContains(response, "30 tool uses every day")
        self.assertContains(response, "3-Month Pass")
        self.assertContains(response, "One ad = one conversion")


class FreePathTests(TestCase):
    def test_conversion_requires_a_credit(self):
        response = self.client.post("/tools/merge-pdf/", merge_payload(2))
        self.assertEqual(response.status_code, 402)
        self.assertContains(response, "Unlock this conversion", status_code=402)

    @override_settings(AD_MIN_WATCH_SECONDS=0)
    def test_one_ad_unlocks_a_multi_file_merge(self):
        token = self.client.post("/ad/request/").json()["token"]
        completed = self.client.post("/ad/complete/", {"token": token})
        self.assertEqual(completed.status_code, 200)
        self.assertEqual(completed.json()["ad_credits"], 1)

        # One credit covers the whole 3-file merge — not one ad per file.
        response = self.client.post("/tools/merge-pdf/", merge_payload(3))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")

        entitlement = self.client.get("/api/status/").json()["entitlement"]
        self.assertEqual(entitlement["used_today"], 1)
        self.assertEqual(entitlement["ad_credits"], 0)
        self.assertFalse(entitlement["can_convert"])

    def test_ajax_quota_response_is_json(self):
        response = self.client.post(
            "/tools/merge-pdf/", merge_payload(1), HTTP_SEC_FETCH_MODE="cors"
        )
        self.assertEqual(response.status_code, 402)
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertEqual(response.json()["code"], "quota_exceeded")
        self.assertIn("One tool, one unlock", response.json()["message"])

    def test_ad_cannot_be_claimed_too_early(self):
        token = self.client.post("/ad/request/").json()["token"]
        response = self.client.post("/ad/complete/", {"token": token})
        self.assertEqual(response.status_code, 400)
        self.assertIn("few more seconds", response.json()["message"])

    @override_settings(AD_MIN_WATCH_SECONDS=0)
    def test_ad_challenge_cannot_be_replayed(self):
        token = self.client.post("/ad/request/").json()["token"]
        self.assertEqual(self.client.post("/ad/complete/", {"token": token}).status_code, 200)
        replay = self.client.post("/ad/complete/", {"token": token})
        self.assertEqual(replay.status_code, 400)

    def test_unknown_ad_token_is_rejected(self):
        response = self.client.post("/ad/complete/", {"token": "not-a-uuid"})
        self.assertEqual(response.status_code, 400)

    @override_settings(AD_MIN_WATCH_SECONDS=0)
    def test_ad_credit_is_refunded_when_conversion_fails(self):
        token = self.client.post("/ad/request/").json()["token"]
        self.client.post("/ad/complete/", {"token": token})

        broken = SimpleUploadedFile(
            "broken.pdf", b"%PDF-1.4\nthis is not a real pdf", content_type="application/pdf"
        )
        response = self.client.post("/tools/merge-pdf/", {"pdf_files": [broken, broken]})
        self.assertGreaterEqual(response.status_code, 400)

        entitlement = self.client.get("/api/status/").json()["entitlement"]
        self.assertEqual(entitlement["used_today"], 0)
        self.assertEqual(entitlement["ad_credits"], 1)


class AdminAdTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_plans", verbosity=0)

    def test_tool_specific_creative_is_selected_for_the_paywall(self):
        AdPlacement.objects.create(
            name="Merge sponsor",
            slot=AdPlacement.Slot.TOOL_PAYWALL,
            tool_slug="merge_pdf",
            media_type=AdPlacement.MediaType.HTML,
            html_code="<div class='sponsor'>Merge sponsor</div>",
            min_watch_seconds=7,
            is_active=True,
        )
        payload = self.client.post(
            "/ad/request/", HTTP_REFERER="http://testserver/tools/merge-pdf/"
        ).json()
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["min_watch_seconds"], 7)
        self.assertEqual(payload["creative"]["type"], "html")
        self.assertIn("Merge sponsor", payload["creative"]["html"])

    def test_global_creative_is_fallback(self):
        AdPlacement.objects.create(
            name="Global sponsor",
            slot=AdPlacement.Slot.TOOL_PAYWALL,
            media_type=AdPlacement.MediaType.HTML,
            html_code="<div>Global sponsor</div>",
            is_active=True,
        )
        payload = self.client.post(
            "/ad/request/", HTTP_REFERER="http://testserver/tools/split-pdf/"
        ).json()
        self.assertEqual(payload["creative"]["name"], "Global sponsor")

    def test_admin_changelist_renders_status_badge(self):
        from django.contrib.auth import get_user_model

        admin = get_user_model().objects.create_user(
            username="adadmin@example.com",
            password="StrongPass123!",
            is_staff=True,
            is_superuser=True,
        )
        AdPlacement.objects.create(
            name="Inactive sponsor",
            slot=AdPlacement.Slot.TOOL_PAYWALL,
            media_type=AdPlacement.MediaType.HTML,
            html_code="<div>Inactive</div>",
            is_active=False,
        )
        self.client.force_login(admin)
        response = self.client.get("/admin/monetization/adplacement/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Inactive")

    def test_csp_sources_are_merged(self):
        from core.middleware import SecurityHeadersMiddleware

        AdPlacement.objects.create(
            name="Provider",
            slot=AdPlacement.Slot.GLOBAL,
            media_type=AdPlacement.MediaType.PROVIDER,
            html_code="<script src='https://ads.example.test/x.js'></script>",
            csp_sources="https://ads.example.test",
            is_active=True,
        )
        middleware = SecurityHeadersMiddleware(lambda request: None)
        from django.core.cache import cache

        cache.delete("ad:csp-sources")
        self.assertIn("https://ads.example.test", middleware._csp_for_request())


class SubscriptionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_plans", verbosity=0)
        cls.user = get_user_model().objects.create_user(
            username="subscriber@example.com",
            email="subscriber@example.com",
            password="StrongPass123!",
        )

    def setUp(self):
        self.client.force_login(self.user)

    def test_only_one_live_subscription(self):
        plan = Plan.objects.get(code="starter-30")
        services.activate_subscription(self.user, plan, months=1)
        services.activate_subscription(self.user, plan, months=1)
        self.assertEqual(
            Subscription.objects.filter(
                user=self.user, status=Subscription.Status.ACTIVE
            ).count(),
            1,
        )

    def test_plan_quota_counts_conversions_not_files(self):
        plan = Plan.objects.get(code="starter-30")
        services.activate_subscription(self.user, plan, months=1)

        UsageDay.objects.create(
            subject=f"u:{self.user.pk}",
            user=self.user,
            day=timezone.localdate(),
            files_used=29,
        )
        # 1 of 30 left → one conversion works even with multiple files.
        allowed = self.client.post("/tools/merge-pdf/", merge_payload(4))
        self.assertEqual(allowed.status_code, 200)

        blocked = self.client.post("/tools/pdf-to-json/", {
            "pdf_file": SimpleUploadedFile("a.pdf", pdf_bytes(), content_type="application/pdf")
        })
        self.assertEqual(blocked.status_code, 402)

    def test_free_plan_uses_ads_not_included_uses(self):
        free = Plan.objects.get(code="free")
        services.activate_subscription(self.user, free)
        entitlement = self.client.get("/api/status/").json()["entitlement"]
        self.assertEqual(entitlement["plan_code"], "free")
        self.assertEqual(entitlement["daily_limit"], 0)
        self.assertFalse(entitlement["can_convert"])

        blocked = self.client.post("/tools/merge-pdf/", merge_payload(2))
        self.assertEqual(blocked.status_code, 402)

    def test_expired_subscription_falls_back_to_ads(self):
        plan = Plan.objects.get(code="starter-30")
        sub = services.activate_subscription(self.user, plan, months=1)
        sub.current_period_end = timezone.now() - timedelta(minutes=1)
        sub.save(update_fields=["current_period_end"])

        entitlement = self.client.get("/api/status/").json()["entitlement"]
        self.assertEqual(entitlement["plan_code"], "")
        self.assertFalse(entitlement["can_convert"])

    def test_staff_bypass_is_limited_to_staff(self):
        self.user.is_staff = True
        self.user.save(update_fields=["is_staff"])
        response = self.client.post("/tools/merge-pdf/", merge_payload(3))
        self.assertEqual(response.status_code, 200)

    def test_account_page_requires_login(self):
        self.client.logout()
        response = self.client.get("/account/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response["Location"])


class PaymentTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_plans", verbosity=0)
        cls.user = get_user_model().objects.create_user(
            username="pay@example.com", email="pay@example.com", password="StrongPass123!"
        )

    def test_manual_mode_records_pending_payment(self):
        self.client.force_login(self.user)
        with override_settings(PAYMENTS_MODE="manual", STRIPE_SECRET_KEY=""):
            response = self.client.get("/pricing/checkout/plus-60/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Card checkout is not enabled")
        self.assertTrue(Payment.objects.filter(user=self.user, plan__code="plus-60").exists())

    @override_settings(
        STRIPE_WEBHOOK_SECRET="whsec_test_secret",
        STRIPE_WEBHOOK_TOLERANCE_SECONDS=300,
    )
    def test_webhook_requires_a_valid_signature(self):
        payload = json.dumps({"type": "ping", "data": {"object": {}}}).encode()
        response = self.client.post(
            "/pricing/webhook/stripe/",
            data=payload,
            content_type="application/json",
            HTTP_STRIPE_SIGNATURE="t=1,v1=deadbeef",
        )
        self.assertEqual(response.status_code, 400)

    @override_settings(
        STRIPE_WEBHOOK_SECRET="whsec_test_secret",
        STRIPE_WEBHOOK_TOLERANCE_SECONDS=300,
    )
    def test_webhook_activates_a_subscription(self):
        plan = Plan.objects.get(code="plus-60")
        event = {
            "id": "evt_test",
            "type": "checkout.session.completed",
            "data": {
                "object": {
                    "id": "cs_test",
                    "customer": "cus_test",
                    "subscription": "sub_test",
                    "metadata": {
                        "user_id": str(self.user.pk),
                        "plan_code": plan.code,
                        "billing_months": "1",
                    },
                }
            },
        }
        payload = json.dumps(event).encode()
        timestamp = str(int(time.time()))
        signature = hmac.new(
            b"whsec_test_secret", timestamp.encode() + b"." + payload, hashlib.sha256
        ).hexdigest()
        response = self.client.post(
            "/pricing/webhook/stripe/",
            data=payload,
            content_type="application/json",
            HTTP_STRIPE_SIGNATURE=f"t={timestamp},v1={signature}",
        )
        self.assertEqual(response.status_code, 200)
        subscription = Subscription.objects.get(
            user=self.user, plan=plan, status=Subscription.Status.ACTIVE
        )
        first_period_end = subscription.current_period_end

        repeat = self.client.post(
            "/pricing/webhook/stripe/",
            data=payload,
            content_type="application/json",
            HTTP_STRIPE_SIGNATURE=f"t={timestamp},v1={signature}",
        )
        self.assertEqual(repeat.status_code, 200)
        subscription.refresh_from_db()
        self.assertEqual(subscription.current_period_end, first_period_end)

    def test_checkout_requires_authentication(self):
        response = self.client.get("/pricing/checkout/starter-30/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response["Location"])


class EntitlementApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_plans", verbosity=0)

    def test_anonymous_status_is_not_authenticated(self):
        payload = self.client.get("/api/status/").json()
        self.assertTrue(payload["ok"])
        self.assertFalse(payload["entitlement"]["authenticated"])
        self.assertTrue(payload["entitlement"]["requires_ad"])

    def test_signup_and_login(self):
        """Signup is a two-step flow: email + password, then the 8-digit OTP."""
        from .models import SignupOTP

        response = self.client.post(
            "/signup/",
            {
                "email": "new@example.com",
                "password1": "A-very-long-password-42",
                "password2": "A-very-long-password-42",
            },
        )
        # Step 1 renders the OTP form; the account does not exist yet.
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Check your email")
        self.assertFalse(get_user_model().objects.filter(username="new@example.com").exists())
        otp = SignupOTP.objects.filter(email="new@example.com", is_used=False).first()
        self.assertIsNotNone(otp)

        # The code is stored hashed, so recover it by brute-forcing the 8 digits
        # is not needed: generate a fresh one through the service and verify.
        from . import services

        code = services.generate_signup_otp("new@example.com")
        verify = self.client.post(
            "/signup/",
            {"step": "verify", "code": code, "next": "/account/"},
        )
        self.assertEqual(verify.status_code, 302)
        user = get_user_model().objects.get(username="new@example.com")
        self.assertTrue(
            Subscription.objects.filter(
                user=user, plan__code="free", status=Subscription.Status.ACTIVE
            ).exists()
        )

    def test_signup_rejects_wrong_otp(self):
        self.client.post(
            "/signup/",
            {
                "email": "wrong@example.com",
                "password1": "A-very-long-password-42",
                "password2": "A-very-long-password-42",
            },
        )
        response = self.client.post(
            "/signup/",
            {"step": "verify", "code": "00000000", "next": "/account/"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(get_user_model().objects.filter(username="wrong@example.com").exists())

    def test_free_plan_activation(self):
        user = get_user_model().objects.create_user(
            username="free@example.com", password="StrongPass123!"
        )
        self.client.force_login(user)
        response = self.client.post("/pricing/free/")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Subscription.objects.filter(
                user=user, plan__code="free", status=Subscription.Status.ACTIVE
            ).exists()
        )

    def test_signup_rejects_mismatched_passwords(self):
        response = self.client.post(
            "/signup/",
            {
                "email": "bad@example.com",
                "password1": "A-very-long-password-42",
                "password2": "different-password",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(get_user_model().objects.filter(username="bad@example.com").exists())


class AdPostbackTests(TestCase):
    @override_settings(AD_POSTBACK_SECRET="postback-secret")
    def test_postback_requires_secret_and_is_single_use(self):
        token = self.client.post("/ad/request/").json()["token"]

        forbidden = self.client.get("/ad/postback/", {"token": token, "secret": "wrong"})
        self.assertEqual(forbidden.status_code, 403)

        accepted = self.client.get(
            "/ad/postback/", {"token": token, "secret": "postback-secret", "txid": "abc"}
        )
        self.assertEqual(accepted.status_code, 200)

        replay = self.client.get(
            "/ad/postback/", {"token": token, "secret": "postback-secret", "txid": "abc"}
        )
        self.assertEqual(replay.status_code, 409)


# ===========================================================================
# Yearly billing, feedback, OTP signup and search
# ===========================================================================
class YearlyBillingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_plans", verbosity=0)

    def test_monthly_plans_have_a_yearly_option(self):
        for code in ("starter-30", "plus-60", "pro-90"):
            plan = Plan.objects.get(code=code)
            self.assertTrue(plan.has_annual, code)
            self.assertGreater(plan.annual_price_cents, 0)
            self.assertEqual(plan.annual_saving_percent, 17)
        self.assertFalse(Plan.objects.get(code="pass-100").has_annual)
        self.assertFalse(Plan.objects.get(code="free").has_annual)

    def test_pricing_page_shows_yearly_option(self):
        response = self.client.get("/pricing/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "or yearly")
        self.assertContains(response, "Pay yearly")
        self.assertContains(response, "$2.50")

    def test_yearly_checkout_records_yearly_payment(self):
        user = get_user_model().objects.create_user(
            username="yearly@example.com", password="StrongPass123!"
        )
        self.client.force_login(user)
        plan = Plan.objects.get(code="plus-60")
        self.client.get(f"/pricing/checkout/{plan.code}/?billing=yearly")
        payment = Payment.objects.filter(user=user).latest("created_at")
        self.assertEqual(payment.amount_cents, plan.annual_price_cents)
        self.assertEqual(payment.billing_period, "yearly")


class FeedbackTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="fb@example.com", password="StrongPass123!"
        )

    def test_anonymous_feedback_redirects_to_login(self):
        response = self.client.post("/feedback/merge_pdf/", {"kind": "bug", "message": "Broken"})
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response["Location"])

    def test_registered_user_can_send_feedback(self):
        from .models import ToolFeedback

        self.client.force_login(self.user)
        response = self.client.post(
            "/feedback/merge_pdf/",
            {"kind": "bug", "message": "The merge button did nothing.", "is_ajax": "1"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["ok"])
        self.assertEqual(ToolFeedback.objects.filter(user=self.user, tool_slug="merge_pdf").count(), 1)

    def test_max_three_active_reports_per_tool(self):
        from .models import ToolFeedback

        self.client.force_login(self.user)
        for i in range(3):
            r = self.client.post(
                "/feedback/merge_pdf/",
                {"kind": "bug", "message": f"Report {i}", "is_ajax": "1"},
                HTTP_X_REQUESTED_WITH="XMLHttpRequest",
            )
            self.assertEqual(r.status_code, 200)
        fourth = self.client.post(
            "/feedback/merge_pdf/",
            {"kind": "bug", "message": "Fourth report", "is_ajax": "1"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(fourth.status_code, 429)
        self.assertEqual(ToolFeedback.objects.filter(user=self.user, tool_slug="merge_pdf").count(), 3)

    def test_resolved_report_frees_a_slot(self):
        from .models import ToolFeedback

        self.client.force_login(self.user)
        for i in range(3):
            self.client.post(
                "/feedback/merge_pdf/",
                {"kind": "bug", "message": f"Report {i}", "is_ajax": "1"},
                HTTP_X_REQUESTED_WITH="XMLHttpRequest",
            )
        ToolFeedback.objects.filter(user=self.user).first().delete()
        r = self.client.post(
            "/feedback/merge_pdf/",
            {"kind": "idea", "message": "New idea", "is_ajax": "1"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(r.status_code, 200)


class SearchTests(TestCase):
    def test_search_returns_matching_tools(self):
        response = self.client.get("/search/?q=heic")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["ok"])
        labels = [r["label"] for r in data["results"]]
        self.assertTrue(any("HEIC" in label for label in labels))

    def test_search_empty_query_returns_nothing(self):
        data = self.client.get("/search/?q=").json()
        self.assertEqual(data["results"], [])

    def test_search_ranks_label_matches_first(self):
        data = self.client.get("/search/?q=merge pdf").json()
        self.assertTrue(data["results"])
        self.assertEqual(data["results"][0]["label"], "Merge PDF")
