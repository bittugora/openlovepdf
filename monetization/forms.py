from __future__ import annotations

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


class SignupForm(forms.ModelForm):
    """Email-first account creation.

    Django's default User model keeps ``username``; we use the email address
    for it so a visitor only ever types one identifier.
    """

    password1 = forms.CharField(
        label=_("Password"),
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text=_("At least 8 characters. Avoid common or personal passwords."),
    )
    password2 = forms.CharField(
        label=_("Confirm password"),
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    class Meta:
        model = get_user_model()
        fields = ("email",)
        widgets = {
            "email": forms.EmailInput(
                attrs={"autocomplete": "email", "placeholder": "you@example.com"}
            )
        }

    def clean_email(self):
        email = (self.cleaned_data.get("email") or "").strip().lower()
        if get_user_model().objects.filter(username__iexact=email).exists():
            raise ValidationError(_("An account with this email already exists."))
        return email

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get("password1")
        p2 = cleaned.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", _("The two passwords do not match."))
        if p1:
            from django.contrib.auth.password_validation import validate_password

            try:
                validate_password(p1)
            except ValidationError as exc:
                self.add_error("password1", exc)
        return cleaned

    def save(self, commit: bool = True):
        user = super().save(commit=False)
        user.username = self.cleaned_data["email"]
        user.email = self.cleaned_data["email"]
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


class EmailAuthenticationForm(AuthenticationForm):
    username = forms.EmailField(
        label=_("Email"),
        widget=forms.EmailInput(
            attrs={"autocomplete": "email", "autofocus": True, "placeholder": "you@example.com"}
        ),
    )


class ContactForm(forms.Form):
    name = forms.CharField(max_length=80, label=_("Your name"))
    email = forms.EmailField(label=_("Email"))
    subject = forms.CharField(max_length=140, label=_("Subject"))
    message = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 6}), max_length=4000, label=_("Message")
    )
    # Simple honeypot: real people leave it empty.
    website = forms.CharField(required=False, widget=forms.HiddenInput)


class OTPForm(forms.Form):
    """The 8-digit code emailed to the visitor during signup."""

    code = forms.CharField(
        label=_("Verification code"),
        max_length=8,
        min_length=8,
        widget=forms.TextInput(
            attrs={
                "inputmode": "numeric",
                "autocomplete": "one-time-code",
                "placeholder": "12345678",
                "pattern": "[0-9]{8}",
                "maxlength": "8",
            }
        ),
    )

    def clean_code(self):
        code = (self.cleaned_data.get("code") or "").strip()
        if not (len(code) == 8 and code.isdigit()):
            raise ValidationError(_("Enter the 8-digit code from your email."))
        return code


class FeedbackForm(forms.Form):
    """A registered user's report about one tool."""

    kind = forms.ChoiceField(
        label=_("What is this about?"),
        choices=(
            ("bug", "Something is broken"),
            ("conversion", "Wrong or poor conversion"),
            ("idea", "Feature idea"),
            ("other", "Other"),
        ),
        initial="bug",
    )
    message = forms.CharField(
        label=_("Describe the issue"),
        max_length=2000,
        widget=forms.Textarea(
            attrs={"rows": 4, "placeholder": "What happened? What did you expect instead?"}
        ),
    )
