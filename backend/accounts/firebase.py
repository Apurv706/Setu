"""Check a Firebase phone sign-in token and return the verified mobile number.

The app signs in with Firebase (Firebase sends the OTP by SMS), then sends us
the ID token Firebase gave it. We check the token's signature against Google's
public keys, so no Firebase secret key is needed on the server: only the
project id.
"""
from django.conf import settings
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

_session = None


class FirebaseError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status, self.code = status, code


def _request():
    global _session
    if _session is None:
        _session = google_requests.Request()
    return _session


def verify_phone_token(token):
    project = settings.FIREBASE.get("projectId")
    if not project:
        raise FirebaseError(503, "firebase_not_configured", "Phone login is not set up on the server yet.")
    if not isinstance(token, str) or not token:
        raise FirebaseError(400, "missing_token", "No sign-in token was sent.")
    try:
        claims = id_token.verify_firebase_token(token, _request(), audience=project)
    except ValueError as e:
        raise FirebaseError(401, "bad_token", f"The sign-in could not be checked: {e}") from e
    if not claims or claims.get("iss") != f"https://securetoken.google.com/{project}":
        raise FirebaseError(401, "bad_token", "The sign-in came from a different project.")
    if (claims.get("firebase") or {}).get("sign_in_provider") != "phone":
        raise FirebaseError(401, "not_phone", "Only phone number sign-in is accepted.")
    phone = claims.get("phone_number") or ""
    if not phone.startswith("+91") or len(phone) != 13:
        raise FirebaseError(400, "bad_phone", "Only Indian mobile numbers (+91) are accepted.")
    return phone
