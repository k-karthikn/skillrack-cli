"""Change-password session tests (mocked transport)."""

from __future__ import annotations

import unittest
import unittest.mock
from urllib.parse import parse_qs

import httpx

from skillrack import Skillrack, credentials, session
from skillrack.credentials import store as credential_store
from tests.fixtures_password import (
    CHANGE_PASSWORD_HTML,
    ERROR_MESSAGE,
    GATE_HTML,
    SUCCESS_MESSAGE,
)
from tests.support import make_client, partial_xml


def _unlocked_handler(state: dict, message: str):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            text = CHANGE_PASSWORD_HTML if state["unlocked"] else GATE_HTML
            return httpx.Response(200, text=text)
        body = parse_qs(request.read().decode(), keep_blank_values=True)
        if "j_id_3i:j_id_3l" in body:
            state["unlocked"] = True
            return httpx.Response(200, text=CHANGE_PASSWORD_HTML)
        state["body"] = body
        state["path"] = request.url.path
        state["headers"] = dict(request.headers)
        return httpx.Response(200, text=partial_xml({"j_id_3u:msg": message}))

    return handler


class ChangePasswordSessionTests(unittest.TestCase):
    def test_unlocks_gate_then_posts_ajax_payload(self) -> None:
        state: dict = {"unlocked": False}
        handler = _unlocked_handler(state, SUCCESS_MESSAGE)
        message = session.change_password(
            make_client(handler), "current-secret", "new-secret"
        )
        self.assertIn("Password Changed Successfully", message)
        self.assertEqual(state["path"], session.PROFILE_PATH)
        self.assertEqual(state["headers"]["faces-request"], "partial/ajax")
        self.assertEqual(
            state["headers"]["x-requested-with"], "XMLHttpRequest"
        )
        body = state["body"]
        self.assertEqual(body["j_id_3u:j_id_3x"], ["new-secret"])
        self.assertEqual(body["j_id_3u:j_id_3y"], ["new-secret"])
        self.assertEqual(body["j_id_3u:j_id_3z"], [""])
        self.assertEqual(body["j_id_3u_SUBMIT"], ["1"])
        self.assertEqual(body["jakarta.faces.ViewState"], ["VS-CHANGE"])
        self.assertEqual(body["jakarta.faces.partial.ajax"], ["true"])
        self.assertEqual(body["jakarta.faces.source"], ["j_id_3u:j_id_3z"])
        self.assertEqual(body["jakarta.faces.partial.execute"], ["j_id_3u"])
        self.assertEqual(body["jakarta.faces.partial.render"], ["j_id_3u:msg"])

    def test_error_message_raises_password_change_error(self) -> None:
        state: dict = {"unlocked": True}
        handler = _unlocked_handler(state, ERROR_MESSAGE)
        with self.assertRaises(session.PasswordChangeError) as ctx:
            session.change_password(
                make_client(handler), "current-secret", "new-secret"
            )
        self.assertIn("do not match", str(ctx.exception))

    def test_default_info_message_with_failure_words_is_rejected(self) -> None:
        state: dict = {"unlocked": True}
        message = (
            '<div class="ui-messages-info"><ul><li>'
            "Password not changed: invalid password"
            "</li></ul></div>"
        )
        handler = _unlocked_handler(state, message)
        with self.assertRaises(session.PasswordChangeError):
            session.change_password(
                make_client(handler), "current-secret", "new-secret"
            )

    def test_info_severity_without_keyword_is_success(self) -> None:
        state: dict = {"unlocked": True}
        message = '<div class="ui-messages-info"><ul><li>Done</li></ul></div>'
        handler = _unlocked_handler(state, message)
        self.assertEqual(
            session.change_password(
                make_client(handler), "current-secret", "new-secret"
            ),
            "Done",
        )

    def test_rejects_bad_inputs_before_network(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            raise AssertionError("no request expected")

        client = make_client(handler)
        for args in (
            ("current", "", None),
            ("current", "x" * 26, None),
            ("current", "new-secret", "different"),
        ):
            current, new, repeat = args
            with self.subTest(new=new), self.assertRaises(
                session.PasswordChangeError
            ):
                session.change_password(
                    client, current, new, repeat_password=repeat
                )

    def test_missing_form_raises_password_change_error(self) -> None:
        client = make_client(
            lambda request: httpx.Response(200, text="<html>no form</html>")
        )
        with self.assertRaises(session.PasswordChangeError) as ctx:
            session.change_password(client, "current", "new-secret")
        self.assertIn("form not found", str(ctx.exception))

    def test_dynamic_ids_are_discovered_by_placeholder(self) -> None:
        html = CHANGE_PASSWORD_HTML.replace("j_id_3u", "abc:xyz")
        state: dict = {"unlocked": True, "body": None, "path": None}

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=html)
            body = parse_qs(request.read().decode(), keep_blank_values=True)
            state["body"] = body
            return httpx.Response(
                200, text=partial_xml({"abc:xyz:msg": SUCCESS_MESSAGE})
            )

        message = session.change_password(
            make_client(handler), "current", "new-secret"
        )
        self.assertIn("Password Changed Successfully", message)
        self.assertEqual(state["body"]["abc:xyz:j_id_3x"], ["new-secret"])
        self.assertEqual(state["body"]["abc:xyz:j_id_3z"], [""])
        self.assertEqual(
            state["body"]["jakarta.faces.source"], ["abc:xyz:j_id_3z"]
        )
        self.assertEqual(
            state["body"]["jakarta.faces.partial.render"], ["abc:xyz:msg"]
        )

    def test_malformed_partial_response_raises(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=CHANGE_PASSWORD_HTML)
            return httpx.Response(200, text="<not-xml")

        with self.assertRaises(session.PasswordChangeError):
            session.change_password(make_client(handler), "current", "new-secret")

    def test_empty_updates_raises(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=CHANGE_PASSWORD_HTML)
            return httpx.Response(200, text=partial_xml({}))

        with self.assertRaises(session.PasswordChangeError) as ctx:
            session.change_password(make_client(handler), "current", "new-secret")
        self.assertIn("did not include a message", str(ctx.exception))

    def test_expired_session_on_post_raises_auth_error(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=CHANGE_PASSWORD_HTML)
            return httpx.Response(200, text='<input name="j_password">')

        with self.assertRaises(session.AuthError) as ctx:
            session.change_password(make_client(handler), "current", "new-secret")
        self.assertIn("session expired", str(ctx.exception))


class CredentialUpdateTests(unittest.TestCase):
    def test_updates_saved_id_and_canonical_login_id(self) -> None:
        with unittest.mock.patch.object(
            credential_store, "saved_username", return_value="123456789012"
        ), unittest.mock.patch.object(
            credential_store, "store_password", return_value="file"
        ) as store:
            stored = credentials.update_password(
                "new-secret", login_id="123456789012@vec"
            )
        self.assertEqual(stored, "file")
        self.assertEqual(
            store.call_args_list,
            [
                unittest.mock.call("123456789012", "new-secret"),
                unittest.mock.call("123456789012@vec", "new-secret"),
            ],
        )

    def test_requires_a_login_id(self) -> None:
        with unittest.mock.patch.object(
            credential_store, "saved_username", return_value=None
        ), self.assertRaises(credentials.CredentialStoreError):
            credentials.update_password("new-secret")


class FacadeChangePasswordTests(unittest.TestCase):
    def test_change_password_saves_session_and_updates_store(self) -> None:
        state: dict = {"unlocked": True}
        handler = _unlocked_handler(state, SUCCESS_MESSAGE)
        site = Skillrack(make_client(handler))
        with unittest.mock.patch.object(
            credentials, "get_password", return_value="old-secret"
        ), unittest.mock.patch.object(
            credentials, "update_password", return_value="file"
        ) as update, unittest.mock.patch.object(session, "save_cookies"):
            message = site.change_password("new-secret")
        self.assertIn("Password Changed Successfully", message)
        update.assert_called_once_with("new-secret", login_id=None)


if __name__ == "__main__":
    unittest.main()
