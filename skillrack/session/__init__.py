"""HTTP session: cookie persistence, login, and the profile re-auth gate.

SkillRack is server-rendered Jakarta Faces behind an AWS ALB, so auth is:

* ``POST /j_security_check`` with ``j_username`` / ``j_password``
  (container FORM auth, no captcha),
* cookies ``JSESSIONID`` + ``AWSALB*`` keep the session alive,
* ``/faces/candidate/manageprofile.xhtml`` then asks for the password again.

The password itself is never handled here -- callers pass it in from the
keyring. Nothing in this module prints or logs a secret.

Layout: ``forms`` (HTML scraping), ``client`` (constants + cookies),
``account`` (auth models + identity), ``login`` (FORM auth), ``flow``
(host fallback / reuse), ``profile`` (re-auth gate + text rendering),
``password`` (change-password form).
"""

from .account import (
    Account,
    AuthError,
    RejectedLogin,
    identify,
    is_authenticated,
    probe_session,
)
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
    clone_factory,
    has_saved_cookies,
    load_cookies,
    new_client,
    save_cookies,
    saved_base_url,
)
from .flow import authenticate, ensure_session
from .forms import (
    Form,
    FormError,
    find_form_with_field,
    form_view_state,
    parse_forms,
)
from .login import login
from .password import change_password
from .password_form import MAX_PASSWORD_LENGTH, PasswordChangeError
from .profile import (
    fetch_resume,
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
    "MAX_PASSWORD_LENGTH",
    "PROFILE_PATH",
    "USER_AGENT",
    "Account",
    "AuthError",
    "Certificate",
    "Form",
    "FormError",
    "PasswordChangeError",
    "ProfileInfo",
    "RejectedLogin",
    "ResumeInfo",
    "authenticate",
    "change_password",
    "clear_cookies",
    "clone_factory",
    "ensure_session",
    "fetch_resume",
    "find_form_with_field",
    "form_view_state",
    "format_profile",
    "has_saved_cookies",
    "identify",
    "is_authenticated",
    "load_cookies",
    "load_profile",
    "login",
    "new_client",
    "parse_forms",
    "parse_profile",
    "parse_resume",
    "probe_session",
    "profile_info",
    "save_cookies",
    "saved_base_url",
    "unlock_profile",
]
