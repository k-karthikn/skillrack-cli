"""Profile password-gate tests (mocked transport)."""

from __future__ import annotations

import unittest
from urllib.parse import parse_qs

import httpx

from skillrack_cli import session
from tests.support import make_client

GATE_HTML = """
<html><body>
<form id="j_id_14" method="post" action="/faces/candidate/manageprofile.xhtml">
  <input type="hidden" name="jakarta.faces.ViewState" value="VS-NAV">
</form>
<form id="j_id_3i" method="post" action="/faces/candidate/manageprofile.xhtml">
  <input id="j_id_3i:j_id_3l" name="j_id_3i:j_id_3l" type="password" placeholder="Your Current Password">
  <button id="j_id_3i:j_id_3m" name="j_id_3i:j_id_3m" type="submit">Proceed</button>
  <input type="hidden" name="j_id_3i_SUBMIT" value="1">
  <input type="hidden" name="jakarta.faces.ViewState" value="VS-GATE">
</form>
</body></html>
"""


class ProfileGateTests(unittest.TestCase):
    def test_form_parser_picks_gate_form(self) -> None:
        form = session.find_form_with_field(GATE_HTML, "j_id_3i:j_id_3l")
        assert form is not None
        self.assertEqual(form.id, "j_id_3i")
        self.assertEqual(dict(form.fields)["jakarta.faces.ViewState"], "VS-GATE")
        self.assertIn("j_id_3i:j_id_3m", form.field_names())

    def test_unlock_success_posts_gate_viewstate(self) -> None:
        captured: dict[str, list[str]] = {}

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=GATE_HTML)
            captured.update(parse_qs(request.read().decode()))
            return httpx.Response(200, text="<div>My Profile</div>")

        html = session.unlock_profile(make_client(handler), "secret")
        self.assertIn("My Profile", html)
        self.assertEqual(captured["jakarta.faces.ViewState"], ["VS-GATE"])
        self.assertEqual(captured["j_id_3i_SUBMIT"], ["1"])
        self.assertEqual(captured["j_id_3i:j_id_3l"], ["secret"])
        self.assertFalse(session.has_saved_cookies())

    def test_unlock_rejects_bad_password(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, text=GATE_HTML)

        with self.assertRaises(session.AuthError):
            session.unlock_profile(make_client(handler), "wrong")


if __name__ == "__main__":
    unittest.main()
