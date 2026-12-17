"""Profile password-gate tests (mocked transport)."""

from __future__ import annotations

import unittest
from urllib.parse import parse_qs

import httpx

from skillrack import session
from tests.fixtures_resume import RESUME_HTML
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
            captured.update(
                parse_qs(request.read().decode(), keep_blank_values=True)
            )
            # JSF only invokes the Proceed action when the submit button
            # field is present; otherwise it re-renders the gate.
            if "j_id_3i:j_id_3m" not in captured:
                return httpx.Response(200, text=GATE_HTML)
            return httpx.Response(200, text="<div>My Profile</div>")

        html = session.unlock_profile(make_client(handler), "secret")
        self.assertIn("My Profile", html)
        self.assertEqual(captured["jakarta.faces.ViewState"], ["VS-GATE"])
        self.assertEqual(captured["j_id_3i_SUBMIT"], ["1"])
        self.assertEqual(captured["j_id_3i:j_id_3m"], [""])
        self.assertEqual(captured["j_id_3i:j_id_3l"], ["secret"])
        self.assertFalse(session.has_saved_cookies())

    def test_unlock_rejects_bad_password(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, text=GATE_HTML)

        with self.assertRaises(session.AuthError):
            session.unlock_profile(make_client(handler), "wrong")

    def test_expired_session_on_get_raises_auth_error(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, text='<form><input name="j_password"></form>')

        with self.assertRaises(session.AuthError) as ctx:
            session.unlock_profile(make_client(handler), "secret")
        self.assertIn("session expired", str(ctx.exception))

    def test_expired_session_on_post_raises_auth_error(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=GATE_HTML)
            return httpx.Response(200, text='<input name="j_password">')

        with self.assertRaises(session.AuthError) as ctx:
            session.unlock_profile(make_client(handler), "secret")
        self.assertIn("session expired", str(ctx.exception))

    def test_missing_viewstate_raises_auth_error(self) -> None:
        html = GATE_HTML.replace(
            '<input type="hidden" name="jakarta.faces.ViewState" value="VS-GATE">',
            "",
        )
        with self.assertRaises(session.AuthError):
            session.unlock_profile(
                make_client(lambda r: httpx.Response(200, text=html)), "secret"
            )

    def test_profile_get_transport_error_raises_auth_error(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            raise httpx.ConnectError("offline", request=request)

        with self.assertRaises(session.AuthError) as ctx:
            session.unlock_profile(make_client(handler), "secret")
        self.assertIn("profile page request failed", str(ctx.exception))


class FetchResumeTests(unittest.TestCase):
    URL = "https://www.skillrack.com/profile/123/KEY"

    def test_skips_missing_or_foreign_urls(self) -> None:
        client = make_client(lambda r: httpx.Response(200, text=RESUME_HTML))
        self.assertIsNone(session.fetch_resume(client, None))
        self.assertIsNone(
            session.fetch_resume(client, "https://www.skillrack.com/faces/ui/x.xhtml")
        )

    def test_success_parses_resume(self) -> None:
        seen: list[str] = []

        def handler(request: httpx.Request) -> httpx.Response:
            seen.append(request.url.raw_path.decode())
            return httpx.Response(200, text=RESUME_HTML)

        resume = session.fetch_resume(make_client(handler), self.URL)
        assert resume is not None
        self.assertEqual(resume.gender, "Male")
        self.assertEqual(resume.stats["PROGRAMS SOLVED"], "45")
        self.assertEqual(len(resume.certificates), 1)
        self.assertIn("/faces/resume.xhtml?id=123&key=KEY", seen[0])

    def test_transport_error_warns_and_returns_none(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            raise httpx.ConnectError("offline", request=request)

        with self.assertLogs("skillrack.session.profile", level="WARNING") as logs:
            result = session.fetch_resume(make_client(handler), self.URL)
        self.assertIsNone(result)
        self.assertIn("resume fetch failed", "\n".join(logs.output))

    def test_non_200_warns_and_returns_none(self) -> None:
        client = make_client(lambda r: httpx.Response(500, text="err"))
        with self.assertLogs("skillrack.session.profile", level="WARNING") as logs:
            result = session.fetch_resume(client, self.URL)
        self.assertIsNone(result)
        self.assertIn("HTTP 500", "\n".join(logs.output))


if __name__ == "__main__":
    unittest.main()
