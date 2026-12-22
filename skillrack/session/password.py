"""Submit the change-password form and classify its Ajax response (docs/05)."""

from __future__ import annotations

import httpx

from ..htmltext import html_to_text
from ..partial import PartialResponseError, partial_updates
from .account import AuthError
from .password_form import (
    MAX_PASSWORD_LENGTH,
    PasswordChangeError,
    parse_change_form,
)
from .profile import unlock_profile

_ERROR_MARKERS = (
    "ui-messages-error",
    "ui-message-error",
    "ui-messages-fatal",
    "ui-message-fatal",
)
_INFO_MARKERS = ("ui-messages-info", "ui-message-info")
_FAILURE_WORDS = (
    "not match",
    "mismatch",
    "not changed",
    "not updated",
    "not saved",
    "incorrect",
    "invalid",
    "wrong",
    "failed",
    "error",
    "cannot",
    "can't",
    "must",
    "required",
    "does not",
    "same as",
    "try again",
    "too short",
    "too long",
    "minimum",
    "maximum",
    "reject",
    "denied",
)
_SUCCESS_WORDS = ("success", "changed", "updated")
AJAX_HEADERS = {
    "Faces-Request": "partial/ajax",
    "X-Requested-With": "XMLHttpRequest",
}


def _check_response(response: httpx.Response) -> None:
    if "/viewexpire.xhtml" in str(response.url):
        raise PasswordChangeError(
            "the site expired the profile view (stale ViewState) -- retry"
        )
    if response.status_code != 200:
        raise PasswordChangeError(
            f"change-password request returned HTTP {response.status_code}"
        )
    if 'name="j_password"' in response.text and "Logout" not in response.text:
        raise AuthError("session expired -- run 'skillrack-cli login'")


def _classify_message(msg_html: str) -> tuple[bool, str]:
    text = html_to_text(msg_html).strip()
    lowered = text.lower()
    if any(marker in msg_html for marker in _ERROR_MARKERS):
        return False, text
    if any(word in lowered for word in _FAILURE_WORDS):
        return False, text
    if any(marker in msg_html for marker in _INFO_MARKERS):
        return True, text
    if any(word in lowered for word in _SUCCESS_WORDS):
        return True, text
    return False, text


def _message_html(updates: dict[str, str], message_id: str, render: str) -> str:
    msg_html = updates.get(message_id, "")
    if msg_html:
        return msg_html
    fallback_id = render.split()[0]
    return next(
        (
            value
            for key, value in updates.items()
            if key == message_id or key.endswith(":msg") or key == fallback_id
        ),
        "",
    )


def change_password(
    client: httpx.Client,
    current_password: str,
    new_password: str,
    *,
    repeat_password: str | None = None,
) -> str:
    """Unlock the profile gate, then submit the change-password form.

    Returns the site's success message. One attempt only: a rejected current
    password risks an account lockout, so it is never retried.
    """
    if not new_password:
        raise PasswordChangeError("the new password must not be empty")
    if len(new_password) > MAX_PASSWORD_LENGTH:
        raise PasswordChangeError(
            f"the site accepts at most {MAX_PASSWORD_LENGTH} characters "
            "for the password"
        )
    if repeat_password is not None and repeat_password != new_password:
        raise PasswordChangeError("passwords do not match")

    html = unlock_profile(client, current_password)
    form = parse_change_form(html)
    data = dict(form.fields)
    data[form.new_field] = new_password
    data[form.repeat_field] = new_password
    data[form.button] = data.get(form.button, "")
    data.update(
        {
            "jakarta.faces.partial.ajax": "true",
            "jakarta.faces.source": form.source,
            "jakarta.faces.partial.execute": form.execute,
            "jakarta.faces.partial.render": form.render,
            "jakarta.faces.ViewState": form.view_state,
        }
    )
    try:
        response = client.post(form.action, data=data, headers=AJAX_HEADERS)
    except httpx.HTTPError as exc:
        raise PasswordChangeError(
            f"change-password request failed: {exc}"
        ) from exc
    _check_response(response)
    try:
        updates = partial_updates(response.text)
    except PartialResponseError as exc:
        raise PasswordChangeError(str(exc)) from exc
    msg_html = _message_html(updates, form.message_id, form.render)
    if not msg_html:
        raise PasswordChangeError(
            "the change-password response did not include a message "
            f"({', '.join(sorted(updates)) or 'no updates'})"
        )
    ok, message = _classify_message(msg_html)
    if not ok:
        raise PasswordChangeError(
            message or "the site rejected the new password"
        )
    return message
