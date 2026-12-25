"""Accounts and profiles.

One Account per mobile number. An account can hold several student profiles
(siblings share a parent's phone) and at most one profile for each staff role:
teacher, funder, reviewer and Setu team.

Student details that the operations team needs to search and check are stored
as real columns. Everything else the app sends is kept as-is in ``client`` so
nothing is lost between the app and the server.
"""
import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone


class Account(models.Model):
    phone = models.CharField("mobile number", max_length=16, unique=True, help_text="With country code, e.g. +919876543210")
    created_at = models.DateTimeField("created", auto_now_add=True)
    last_login_at = models.DateTimeField("last login", null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.phone

    @property
    def local_number(self):
        """The 10-digit number the app uses (+91 removed)."""
        return self.phone[3:] if self.phone.startswith("+91") else self.phone


class AuthToken(models.Model):
    """A login on one device. Only a hash of the token is stored."""

    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="tokens")
    key_hash = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(auto_now=True)
    expires_at = models.DateTimeField()

    @staticmethod
    def hash(raw):
        return hashlib.sha256(raw.encode()).hexdigest()

    @classmethod
    def issue(cls, account):
        raw = secrets.token_urlsafe(32)
        cls.objects.create(
            account=account,
            key_hash=cls.hash(raw),
            expires_at=timezone.now() + timedelta(days=settings.SETU_TOKEN_DAYS),
        )
        return raw

    @classmethod
    def lookup(cls, raw):
        if not raw:
            return None
        tok = cls.objects.select_related("account").filter(key_hash=cls.hash(raw)).first()
        if not tok or tok.expires_at < timezone.now():
            return None
        return tok


class Student(models.Model):
    GENDERS = [("F", "Girl"), ("M", "Boy"), ("O", "Other")]

    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="students")
    client_id = models.CharField(max_length=64, help_text="The id the app uses for this child")
    name = models.CharField(max_length=120)
    cls = models.PositiveSmallIntegerField("class", null=True, blank=True)
    gender = models.CharField(max_length=1, choices=GENDERS, blank=True)
    state = models.CharField(max_length=40, blank=True)
    district = models.CharField(max_length=60, blank=True)
    school_name = models.CharField(max_length=160, blank=True)
    school_ref = models.CharField("school id in app", max_length=40, blank=True)
    udise = models.CharField("UDISE code", max_length=11, blank=True)
    marks = models.DecimalField("marks (%)", max_digits=5, decimal_places=2, null=True, blank=True)
    income = models.PositiveIntegerField("family income (₹ per year)", null=True, blank=True)
    parent_name = models.CharField(max_length=120, blank=True)
    consent_at = models.DateTimeField("parent consent given", null=True, blank=True)
    consent_method = models.CharField(max_length=40, blank=True, help_text="How consent was checked, e.g. OTP at login")
    marksheet = models.CharField(max_length=20, blank=True, help_text="digilocker or upload")
    client = models.JSONField("app data", default=dict, blank=True)
    client_school = models.JSONField("new school details", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["account", "created_at"]
        constraints = [models.UniqueConstraint(fields=["account", "client_id"], name="student_unique_per_account")]

    def __str__(self):
        return self.name


class RoleProfile(models.Model):
    ROLES = [("teacher", "Teacher"), ("funder", "Funder"), ("reviewer", "Reviewer"), ("team", "Setu team")]
    STATUSES = [("pending", "Waiting for approval"), ("active", "Approved"), ("rejected", "Not approved")]

    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="profiles")
    role = models.CharField(max_length=10, choices=ROLES)
    name = models.CharField(max_length=160, blank=True)
    status = models.CharField(max_length=10, choices=STATUSES, default="pending")
    data = models.JSONField("profile details", default=dict, blank=True)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["status", "-created_at"]
        constraints = [models.UniqueConstraint(fields=["account", "role"], name="one_profile_per_role")]
        verbose_name = "staff profile"

    def __str__(self):
        return f"{self.name or self.account.phone} ({self.get_role_display()})"


class Draft(models.Model):
    """A profile someone started but has not finished, so they can carry on later."""

    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="drafts")
    key = models.CharField(max_length=10, help_text="student, teacher, funder, reviewer or team")
    step = models.PositiveSmallIntegerField(default=1)
    data = models.JSONField(default=dict, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["account", "key"], name="one_draft_per_key")]

    def __str__(self):
        return f"{self.account.phone} {self.key} step {self.step}"
