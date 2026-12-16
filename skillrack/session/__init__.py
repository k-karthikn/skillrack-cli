"""HTTP session: cookie persistence, login, and the profile re-auth gate.

SkillRack is server-rendered Jakarta Faces behind an AWS ALB, so auth is:

* ``POST /j_security_check`` with ``j_username`` / ``j_password``
  (container FORM auth, no captcha),
* cookies ``JSESSIONID`` + ``AWSALB*`` keep the session alive,
* ``/faces/candidate/manageprofile.xhtml`` then asks for the password again.

The password itself is never handled here -- callers pass it in from the
keyring. Nothing in this module prints or logs a secret.

Layout: ``forms`` (HTML scraping), ``client`` (constants + cookies),
``login`` (FORM auth + identity), ``flow`` (host fallback / reuse),
``profile`` (re-auth gate + text rendering).
"""

from .client import (
    BASE_URL,
    BASE_URLS,
    GATE_PASSWORD_PLACEHOLDER,
    HOME_PATH,
    LOGIN_PAGE_PATH,
    LOGIN_PATH,
    PROFILE_PATH,
    USER_AGENT,
    clear_cookies,
    has_saved_cookies,
    load_cookies,
    new_client,
    save_cookies,
    saved_base_url,
)
from .flow import authenticate, ensure_session, login_and_identify
from .forms import Form, find_form_with_field, parse_forms
from .login import Account, AuthError, RejectedLogin, identify, is_authenticated, login
from .profile import (
    fetch_resume,
    html_to_text,
    load_profile,
    profile_info,
    unlock_profile,
)
from .profile_parse import ProfileInfo, format_profile, parse_profile
from .resume_parse import Certificate, ResumeInfo, parse_resume

__all__ = [
    "BASE_URL",
    "BASE_URLS",
    "GATE_PASSWORD_PLACEHOLDER",
    "HOME_PATH",
    "LOGIN_PAGE_PATH",
    "LOGIN_PATH",
    "PROFILE_PATH",
    "USER_AGENT",
    "Account",
    "AuthError",
    "Certificate",
    "Form",
    "ProfileInfo",
    "RejectedLogin",
    "ResumeInfo",
    "authenticate",
    "clear_cookies",
    "ensure_session",
    "fetch_resume",
    "find_form_with_field",
    "format_profile",
    "has_saved_cookies",
    "html_to_text",
    "identify",
    "is_authenticated",
    "load_cookies",
    "load_profile",
    "login",
    "login_and_identify",
    "new_client",
    "parse_forms",
    "parse_profile",
    "parse_resume",
    "profile_info",
    "save_cookies",
    "saved_base_url",
    "unlock_profile",
]
