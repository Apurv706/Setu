"""JSON API used by the Setu web app.

All endpoints live under /api/. A logged-in request sends
``Authorization: Bearer <token>``; the token comes from one of the login
endpoints and is kept by the app on that phone.
"""
import json
import logging
import re
from decimal import Decimal, InvalidOperation
from functools import wraps

from django.conf import settings
from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from .firebase import FirebaseError, verify_phone_token
from .models import Account, AuthToken, Draft, RoleProfile, Student

log = logging.getLogger(__name__)

MOBILE = re.compile(r"^[6-9]\d{9}$")
OTP = re.compile(r"^\d{6}$")
ROLES = {r for r, _ in RoleProfile.ROLES}
DRAFT_KEYS = ROLES | {"student"}
MAX_STUDENTS = 10


class ApiError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def api(methods, auth=True):
    """Decorator: allowed methods, JSON errors, optional login check."""

    def deco(fn):
        @csrf_exempt
        @wraps(fn)
        def view(request, *args, **kwargs):
            if request.method not in methods:
                return JsonResponse({"error": "method_not_allowed"}, status=405)
            try:
                if auth:
                    raw = request.headers.get("Authorization", "")
                    tok = AuthToken.lookup(raw[7:].strip() if raw.startswith("Bearer ") else "")
                    if not tok:
                        raise ApiError(401, "login_required", "Please log in again.")
                    request.account, request.token = tok.account, tok
                return fn(request, *args, **kwargs)
            except ApiError as e:
                return JsonResponse({"error": e.code, "message": e.message}, status=e.status)

        return view

    return deco


def body(request):
    try:
        data = json.loads(request.body or b"{}")
    except (ValueError, UnicodeDecodeError):
        raise ApiError(400, "bad_json", "The request was not valid JSON.")
    if not isinstance(data, dict):
        raise ApiError(400, "bad_json", "Expected a JSON object.")
    return data


def text(v, n):
    return v.strip()[:n] if isinstance(v, str) else ""


def small_int(v, lo, hi):
    try:
        x = int(v)
    except (TypeError, ValueError):
        return None
    return x if lo <= x <= hi else None


def percent(v):
    try:
        x = Decimal(str(v))
    except (InvalidOperation, ValueError):
        return None
    return x.quantize(Decimal("0.01")) if Decimal(0) <= x <= Decimal(100) else None


# ---------------------------------------------------------------- serialising
def account_doc(acct):
    return {
        "phone": acct.local_number,
        "created_at": acct.created_at.isoformat(),
        "students": [
            {"id": s.client_id, "s": {**s.client, "mobile": acct.local_number}, "school": s.client_school}
            for s in acct.students.all()
        ],
        "profiles": {
            p.role: {**p.data, "name": p.data.get("name", p.name), "mobile": acct.local_number, "status": p.status}
            for p in acct.profiles.all()
        },
        "drafts": {d.key: {"step": d.step, "data": d.data} for d in acct.drafts.all()},
    }


def login_response(acct):
    acct.last_login_at = timezone.now()
    acct.save(update_fields=["last_login_at"])
    token = AuthToken.issue(acct)
    return JsonResponse({"token": token, "account": account_doc(acct)})


# ---------------------------------------------------------------- endpoints
@api(["GET"], auth=False)
def health(request):
    return JsonResponse({"ok": True})


@api(["GET"], auth=False)
def config(request):
    fb = settings.FIREBASE
    return JsonResponse(
        {
            "firebase": fb if fb["projectId"] and fb["apiKey"] else None,
            "test_login": settings.SETU_TEST_LOGIN,
        }
    )


@api(["POST"], auth=False)
def login_firebase(request):
    d = body(request)
    try:
        phone = verify_phone_token(d.get("id_token", ""))
    except FirebaseError as e:
        raise ApiError(e.status, e.code, str(e))
    acct, _ = Account.objects.get_or_create(phone=phone)
    return login_response(acct)


@api(["POST"], auth=False)
def login_test(request):
    if not settings.SETU_TEST_LOGIN:
        raise ApiError(404, "not_found", "Test login is switched off.")
    d = body(request)
    mobile, code = text(d.get("phone"), 10), text(d.get("code"), 6)
    if not MOBILE.match(mobile):
        raise ApiError(400, "bad_phone", "Enter a 10-digit mobile number starting with 6, 7, 8 or 9.")
    if not OTP.match(code):
        raise ApiError(400, "bad_code", "Enter the 6-digit code.")
    acct, _ = Account.objects.get_or_create(phone="+91" + mobile)
    return login_response(acct)


@api(["POST"])
def logout(request):
    request.token.delete()
    return JsonResponse({"ok": True})


@api(["GET", "PUT", "DELETE"])
def me(request):
    acct = request.account
    if request.method == "GET":
        return JsonResponse(account_doc(acct))
    if request.method == "DELETE":
        if body(request).get("confirm") != "DELETE":
            raise ApiError(400, "confirm_required", 'Send {"confirm": "DELETE"} to delete the account and all its profiles.')
        acct.delete()
        return JsonResponse({"ok": True, "deleted": True})

    d = body(request)
    with transaction.atomic():
        if "students" in d:
            save_students(acct, d["students"])
        if "profiles" in d:
            save_profiles(acct, d["profiles"])
        if "drafts" in d:
            save_drafts(acct, d["drafts"])
    return JsonResponse(account_doc(acct))


# ---------------------------------------------------------------- saving
def save_students(acct, items):
    if not isinstance(items, list) or len(items) > MAX_STUDENTS:
        raise ApiError(400, "bad_students", f"Send a list of at most {MAX_STUDENTS} student profiles.")
    keep = []
    for it in items:
        if not isinstance(it, dict) or not isinstance(it.get("s"), dict):
            raise ApiError(400, "bad_students", "Each student needs an id and details.")
        cid, s = text(it.get("id"), 64), it["s"]
        name = text(s.get("name"), 120)
        if not cid or not name:
            raise ApiError(400, "bad_students", "Each student needs an id and a name.")
        school = it.get("school") if isinstance(it.get("school"), dict) else None
        school_ref = text(s.get("school"), 40)
        fields = {
            "name": name,
            "cls": small_int(s.get("cls"), 1, 12),
            "gender": s.get("g") if s.get("g") in ("F", "M", "O") else "",
            "state": text(s.get("state"), 40),
            "district": text(s.get("district"), 60),
            "school_ref": school_ref,
            "school_name": text((school or {}).get("name") or s.get("schoolName"), 160),
            "udise": re.sub(r"\D", "", text((school or {}).get("udise") or s.get("udise"), 20))[:11],
            "marks": percent(s.get("marks")),
            "income": small_int(s.get("income"), 0, 100_000_000),
            "parent_name": text(s.get("parent"), 120),
            "marksheet": text(s.get("marksheet"), 20),
            "client": {k: v for k, v in s.items() if k != "mobile"},
            "client_school": school,
        }
        obj, created = Student.objects.update_or_create(account=acct, client_id=cid, defaults=fields)
        if created or not obj.consent_at:
            # The parent's consent is checked by the OTP on this mobile number.
            obj.consent_at, obj.consent_method = timezone.now(), "OTP on parent's mobile at login"
            obj.save(update_fields=["consent_at", "consent_method"])
        keep.append(cid)
    acct.students.exclude(client_id__in=keep).delete()


def save_profiles(acct, profiles):
    if not isinstance(profiles, dict):
        raise ApiError(400, "bad_profiles", "Profiles must be an object keyed by role.")
    for role, p in profiles.items():
        if role not in ROLES:
            raise ApiError(400, "bad_role", f"Unknown role: {role}")
        if p is None:
            acct.profiles.filter(role=role).delete()
            continue
        if not isinstance(p, dict):
            raise ApiError(400, "bad_profiles", "Each profile must be an object.")
        # Approval is decided by the Setu team in the admin screens, never by the app,
        # except in test mode where the demo "approve now" link is allowed.
        data = {k: v for k, v in p.items() if k not in ("status", "mobile", "verified")}
        name = text(p.get("org") if role == "funder" and p.get("org") else p.get("name"), 160)
        obj = acct.profiles.filter(role=role).first()
        if obj is None:
            status = "active" if settings.SETU_TEST_LOGIN and p.get("status") == "active" else "pending"
            RoleProfile.objects.create(account=acct, role=role, name=name, data=data, status=status)
        else:
            obj.name, obj.data = name, data
            if settings.SETU_TEST_LOGIN and p.get("status") == "active":
                obj.status = "active"
            obj.save()


def save_drafts(acct, drafts):
    if not isinstance(drafts, dict):
        raise ApiError(400, "bad_drafts", "Drafts must be an object.")
    for key, dr in drafts.items():
        if key not in DRAFT_KEYS:
            raise ApiError(400, "bad_draft", f"Unknown draft: {key}")
        if not dr:
            acct.drafts.filter(key=key).delete()
            continue
        if not isinstance(dr, dict) or not isinstance(dr.get("data", {}), dict):
            raise ApiError(400, "bad_draft", "A draft needs a step and data.")
        Draft.objects.update_or_create(
            account=acct, key=key,
            defaults={"step": small_int(dr.get("step"), 1, 20) or 1, "data": dr.get("data") or {}},
        )
