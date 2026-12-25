import json
from unittest import mock

from django.test import TestCase, override_settings

from .models import Account, AuthToken, RoleProfile, Student

KID = {"id": "kid1", "s": {"name": "Pooja Kumari", "g": "F", "cls": 10, "school": "s1", "state": "Bihar", "district": "Gaya",
                           "income": 90000, "marks": 82, "reg": {"cls": 10, "marks": 82}, "parent": "Ramesh Prasad",
                           "mobile": "9999999999", "marksheet": "digilocker"}, "school": None}
FB = {"projectId": "setu-test", "apiKey": "k", "authDomain": "setu-test.firebaseapp.com", "appId": "a"}


class Api(TestCase):
    def call(self, method, path, data=None, token=None, **extra):
        headers = {"HTTP_AUTHORIZATION": f"Bearer {token}"} if token else {}
        return self.client.generic(method, "/api/" + path, json.dumps(data) if data is not None else "",
                                   content_type="application/json", **headers, **extra)

    @override_settings(SETU_TEST_LOGIN=True)
    def login(self, phone="9876543210"):
        r = self.call("POST", "auth/test", {"phone": phone, "code": "123456"})
        self.assertEqual(r.status_code, 200, r.content)
        return r.json()["token"]


class LoginTests(Api):
    def test_config_without_firebase(self):
        r = self.call("GET", "config").json()
        self.assertIsNone(r["firebase"])
        self.assertFalse(r["test_login"])

    @override_settings(FIREBASE=FB)
    def test_config_with_firebase(self):
        self.assertEqual(self.call("GET", "config").json()["firebase"]["projectId"], "setu-test")

    def test_test_login_off_by_default(self):
        self.assertEqual(self.call("POST", "auth/test", {"phone": "9876543210", "code": "123456"}).status_code, 404)

    @override_settings(SETU_TEST_LOGIN=True)
    def test_test_login_validates(self):
        self.assertEqual(self.call("POST", "auth/test", {"phone": "12345", "code": "123456"}).status_code, 400)
        self.assertEqual(self.call("POST", "auth/test", {"phone": "9876543210", "code": "12"}).status_code, 400)
        self.assertEqual(self.call("POST", "auth/test", {"phone": "5876543210", "code": "123456"}).status_code, 400)

    def test_login_creates_one_account_per_number(self):
        self.login()
        self.login()
        self.assertEqual(Account.objects.filter(phone="+919876543210").count(), 1)
        self.assertEqual(AuthToken.objects.count(), 2)

    def test_token_stored_as_hash_only(self):
        raw = self.login()
        self.assertFalse(AuthToken.objects.filter(key_hash=raw).exists())
        self.assertTrue(AuthToken.objects.filter(key_hash=AuthToken.hash(raw)).exists())

    def test_me_requires_login(self):
        self.assertEqual(self.call("GET", "me").status_code, 401)
        self.assertEqual(self.call("GET", "me", token="nonsense").status_code, 401)

    def test_logout_ends_that_login(self):
        t = self.login()
        self.assertEqual(self.call("POST", "auth/logout", token=t).status_code, 200)
        self.assertEqual(self.call("GET", "me", token=t).status_code, 401)

    def test_firebase_not_configured(self):
        self.assertEqual(self.call("POST", "auth/firebase", {"id_token": "x"}).status_code, 503)

    @override_settings(FIREBASE=FB)
    def test_firebase_phone_login(self):
        claims = {"iss": "https://securetoken.google.com/setu-test", "phone_number": "+919123456780",
                  "firebase": {"sign_in_provider": "phone"}}
        with mock.patch("accounts.firebase.id_token.verify_firebase_token", return_value=claims) as v:
            r = self.call("POST", "auth/firebase", {"id_token": "good"})
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(v.call_args.kwargs["audience"], "setu-test")
        self.assertEqual(r.json()["account"]["phone"], "9123456780")

    @override_settings(FIREBASE=FB)
    def test_firebase_rejects_bad_tokens(self):
        cases = [
            ({"iss": "https://securetoken.google.com/setu-test", "phone_number": "+919123456780", "firebase": {"sign_in_provider": "password"}}, 401),
            ({"iss": "https://securetoken.google.com/other", "phone_number": "+919123456780", "firebase": {"sign_in_provider": "phone"}}, 401),
            ({"iss": "https://securetoken.google.com/setu-test", "phone_number": "+14155550100", "firebase": {"sign_in_provider": "phone"}}, 400),
        ]
        for claims, status in cases:
            with mock.patch("accounts.firebase.id_token.verify_firebase_token", return_value=claims):
                self.assertEqual(self.call("POST", "auth/firebase", {"id_token": "t"}).status_code, status, claims)
        with mock.patch("accounts.firebase.id_token.verify_firebase_token", side_effect=ValueError("expired")):
            self.assertEqual(self.call("POST", "auth/firebase", {"id_token": "t"}).status_code, 401)
        self.assertEqual(Account.objects.count(), 0)


class ProfileTests(Api):
    def test_save_and_read_back_from_another_phone(self):
        t = self.login()
        r = self.call("PUT", "me", {"students": [KID], "drafts": {"teacher": {"step": 2, "data": {"name": "Sunita"}}}}, token=t)
        self.assertEqual(r.status_code, 200, r.content)
        t2 = self.login()  # same number, new phone
        doc = self.call("GET", "me", token=t2).json()
        self.assertEqual(doc["students"][0]["s"]["name"], "Pooja Kumari")
        self.assertEqual(doc["students"][0]["s"]["mobile"], "9876543210")  # always the account's number
        self.assertEqual(doc["drafts"]["teacher"], {"step": 2, "data": {"name": "Sunita"}})
        s = Student.objects.get()
        self.assertEqual((s.cls, s.district, float(s.marks), s.income), (10, "Gaya", 82.0, 90000))
        self.assertIsNotNone(s.consent_at)

    def test_accounts_are_separate(self):
        t1, t2 = self.login("9876543210"), self.login("9123456780")
        self.call("PUT", "me", {"students": [KID]}, token=t1)
        self.assertEqual(self.call("GET", "me", token=t2).json()["students"], [])

    def test_removed_student_is_deleted(self):
        t = self.login()
        self.call("PUT", "me", {"students": [KID, {**KID, "id": "kid2"}]}, token=t)
        self.call("PUT", "me", {"students": [KID]}, token=t)
        self.assertEqual(list(Student.objects.values_list("client_id", flat=True)), ["kid1"])

    def test_bad_student_data(self):
        t = self.login()
        self.assertEqual(self.call("PUT", "me", {"students": [{"id": "x", "s": {}}]}, token=t).status_code, 400)
        self.assertEqual(self.call("PUT", "me", {"students": "nope"}, token=t).status_code, 400)
        self.assertEqual(self.call("PUT", "me", {"students": [KID] * 11}, token=t).status_code, 400)
        bad = {**KID, "s": {**KID["s"], "marks": 250, "cls": "ten"}}
        self.assertEqual(self.call("PUT", "me", {"students": [bad]}, token=t).status_code, 200)
        s = Student.objects.get()
        self.assertIsNone(s.marks)
        self.assertIsNone(s.cls)

    def test_staff_profile_waits_for_approval(self):
        t = self.login()
        r = self.call("PUT", "me", {"profiles": {"teacher": {"name": "Sunita Devi", "schoolName": "GHS Bodh Gaya", "status": "active"}}}, token=t)
        self.assertEqual(r.json()["profiles"]["teacher"]["status"], "pending")  # the app cannot approve itself
        RoleProfile.objects.filter(role="teacher").update(status="active")
        r = self.call("PUT", "me", {"profiles": {"teacher": {"name": "Sunita Devi", "schoolName": "GHS Bodh Gaya", "status": "pending"}}}, token=t)
        self.assertEqual(r.json()["profiles"]["teacher"]["status"], "active")  # an edit keeps the approval

    @override_settings(SETU_TEST_LOGIN=True)
    def test_demo_approval_only_in_test_mode(self):
        t = self.login()
        r = self.call("PUT", "me", {"profiles": {"funder": {"name": "Asha", "org": "Gaya Alumni", "status": "active"}}}, token=t)
        self.assertEqual(r.json()["profiles"]["funder"]["status"], "active")
        self.assertEqual(RoleProfile.objects.get().name, "Gaya Alumni")

    def test_unknown_role_and_delete_profile(self):
        t = self.login()
        self.assertEqual(self.call("PUT", "me", {"profiles": {"admin": {"name": "x"}}}, token=t).status_code, 400)
        self.call("PUT", "me", {"profiles": {"reviewer": {"name": "Dr. A"}}}, token=t)
        self.call("PUT", "me", {"profiles": {"reviewer": None}}, token=t)
        self.assertEqual(RoleProfile.objects.count(), 0)

    def test_delete_account_needs_confirmation(self):
        t = self.login()
        self.call("PUT", "me", {"students": [KID]}, token=t)
        self.assertEqual(self.call("DELETE", "me", {}, token=t).status_code, 400)
        self.assertEqual(self.call("DELETE", "me", {"confirm": "DELETE"}, token=t).status_code, 200)
        self.assertEqual((Account.objects.count(), Student.objects.count()), (0, 0))

    def test_bad_json(self):
        t = self.login()
        r = self.client.generic("PUT", "/api/me", "{not json", content_type="application/json", HTTP_AUTHORIZATION=f"Bearer {t}")
        self.assertEqual(r.status_code, 400)

    @override_settings(CORS_ALLOWED_ORIGINS=["https://apurv706.github.io"])
    def test_cors_allows_the_website_only(self):
        ok = self.call("GET", "health", HTTP_ORIGIN="https://apurv706.github.io")
        self.assertEqual(ok.headers.get("Access-Control-Allow-Origin"), "https://apurv706.github.io")
        other = self.call("GET", "health", HTTP_ORIGIN="https://evil.example")
        self.assertIsNone(other.headers.get("Access-Control-Allow-Origin"))


class AdminTests(Api):
    def setUp(self):
        from django.contrib.auth.models import Group, User

        self.ops = User.objects.create_user("aunt", password="a-long-test-password", is_staff=True)
        self.ops.groups.add(Group.objects.get(name="Operations"))
        self.client.force_login(self.ops)

    def make_teacher(self):
        acct = Account.objects.create(phone="+919801112233")
        return RoleProfile.objects.create(account=acct, role="teacher", name="Sunita Devi", data={"schoolName": "GHS Bodh Gaya"})

    def test_operations_group_can_search_and_approve(self):
        p = self.make_teacher()
        for url in ["/admin/", "/admin/accounts/account/", "/admin/accounts/student/?q=Pooja", "/admin/accounts/roleprofile/?status__exact=pending"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)
        r = self.client.post("/admin/accounts/roleprofile/", {"action": "approve", "_selected_action": [p.pk]}, follow=True)
        self.assertContains(r, "Approved 1 profile")
        p.refresh_from_db()
        self.assertEqual((p.status, p.approved_by), ("active", self.ops))

    def test_operations_group_cannot_delete(self):
        p = self.make_teacher()
        self.assertEqual(self.client.get(f"/admin/accounts/roleprofile/{p.pk}/delete/").status_code, 403)
        self.assertEqual(self.client.get("/admin/auth/user/").status_code, 403)

    def test_admin_in_hindi(self):
        self.assertEqual(self.client.get("/admin/", HTTP_ACCEPT_LANGUAGE="hi").headers.get("Content-Language"), "hi")
