"""Parse the change-password form on the unlocked manageprofile page."""

from __future__ import annotations

import re
from dataclasses import dataclass

from ..htmlutil import Node, iter_nodes, parse_html
from .client import PROFILE_PATH
from .forms import Form, form_view_state, parse_forms


class PasswordChangeError(RuntimeError):
    """The change-password form or its response was not what we expect."""


# The form ids are JSF-generated; discover the form by its field placeholders
# and fall back to the live-verified defaults when an id is missing.
# JSF component ids (live-verified 2026-12-22, docs/05-profile-stats.md).
NEW_PASSWORD_PLACEHOLDER = "New Password"
REPEAT_PASSWORD_PLACEHOLDER = "Repeat New Password"
CHANGE_PASSWORD_FORM_ID = "j_id_3u"
CHANGE_PASSWORD_MSG_ID = "j_id_3u:msg"
MAX_PASSWORD_LENGTH = 25


@dataclass
class ChangePasswordForm:
    action: str
    fields: dict[str, str]
    new_field: str
    repeat_field: str
    button: str
    message_id: str
    source: str
    execute: str
    render: str
    view_state: str


def _pf_attr(onclick: str, key: str) -> str | None:
    match = re.search(rf'\b{key}\s*:\s*["\']([^"\']+)["\']', onclick)
    return match.group(1) if match else None


def _submit_button(form_node: Node) -> Node | None:
    for node in iter_nodes(form_node):
        if node.tag == "button":
            return node
        if node.tag == "input" and node.attrs.get("type") == "submit":
            return node
    return None


def _find_form(html: str, form_id: str, new_field: str) -> Form | None:
    forms = parse_forms(html)
    if form_id:
        for form in forms:
            if form.id == form_id:
                return form
    for form in forms:
        if new_field in form.field_names():
            return form
    return None


def parse_change_form(html: str) -> ChangePasswordForm:
    """Locate the change-password form from its password placeholders."""
    root = parse_html(html)
    for form_node in iter_nodes(root):
        if form_node.tag != "form":
            continue
        placeholders = {
            node.attrs.get("placeholder"): node
            for node in iter_nodes(form_node)
            if node.tag == "input" and node.attrs.get("type") == "password"
        }
        new_node = placeholders.get(NEW_PASSWORD_PLACEHOLDER)
        repeat_node = placeholders.get(REPEAT_PASSWORD_PLACEHOLDER)
        button_node = _submit_button(form_node)
        if new_node is None or repeat_node is None or button_node is None:
            continue
        new_field = new_node.attrs.get("name") or new_node.attrs.get("id")
        repeat_field = repeat_node.attrs.get("name") or repeat_node.attrs.get("id")
        button = button_node.attrs.get("name") or button_node.attrs.get("id")
        if not (new_field and repeat_field and button):
            raise PasswordChangeError("change-password form has unnamed fields")
        form_id = form_node.attrs.get("id") or CHANGE_PASSWORD_FORM_ID
        message_id = next(
            (
                node.attrs["id"]
                for node in iter_nodes(form_node)
                if node.tag == "div"
                and "ui-messages" in node.attrs.get("class", "")
                and node.attrs.get("id")
            ),
            f"{form_id}:msg" if form_id else CHANGE_PASSWORD_MSG_ID,
        )
        onclick = button_node.attrs.get("onclick", "")
        form = _find_form(html, form_id, new_field)
        if form is None:
            raise PasswordChangeError(
                "change-password form fields could not be read"
            )
        fields = form.as_data()
        fields.setdefault(button, "")
        return ChangePasswordForm(
            action=form.action or PROFILE_PATH,
            fields=fields,
            new_field=new_field,
            repeat_field=repeat_field,
            button=button,
            message_id=message_id,
            source=_pf_attr(onclick, "s") or button,
            execute=_pf_attr(onclick, "f") or form_id,
            render=_pf_attr(onclick, "u") or message_id,
            view_state=form_view_state(form, PasswordChangeError),
        )
    raise PasswordChangeError("change-password form not found on the profile page")
