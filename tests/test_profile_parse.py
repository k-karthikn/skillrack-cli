"""Profile field parsing tests (synthetic fixture, no network)."""

from __future__ import annotations

import unittest

from skillrack_cli import session
from tests.fixtures_profile import PROFILE_HTML
from tests.fixtures_resume import RESUME_HTML


class ParseProfileTests(unittest.TestCase):
    def test_fields(self) -> None:
        info = session.parse_profile(PROFILE_HTML)
        self.assertEqual(info.name, "TEST USER")
        self.assertEqual(info.login_id, "999888777@vec")
        self.assertEqual(info.user_id, "111")
        self.assertEqual(info.resume_id, "222")
        self.assertEqual(info.registration, "999888777")
        self.assertEqual(info.valid_till, "31-Dec-2030")
        self.assertEqual(info.profile_url, "https://example.invalid/profile/222/abc")
        self.assertEqual(info.recovery_email, "fake@example.com")
        self.assertEqual(
            info.plans,
            {"STANDARD": "Yes", "PRO": "No", "Daily Challenge/Test": "Yes"},
        )
        self.assertEqual(info.college, "Example College, Somewhere")
        self.assertEqual(info.mentor, "Dr Example")

    def test_format_excludes_chrome(self) -> None:
        text = session.format_profile(session.parse_profile(PROFILE_HTML))
        self.assertIn("Plans:", text)
        self.assertNotIn("ANGULAR", text)
        self.assertNotIn("Valid Till: 31-May", text)


class ParseResumeTests(unittest.TestCase):
    def test_stats_and_certificates(self) -> None:
        info = session.parse_resume(RESUME_HTML)
        self.assertEqual(info.stats["RANK"], "123")
        self.assertEqual(info.stats["PROGRAMS SOLVED"], "45")
        self.assertEqual(len(info.certificates), 1)
        self.assertEqual(info.certificates[0].title, "Fake Course (Hands-On)")
        self.assertEqual(info.certificates[0].date, "01-02-2026 10:00")

    def test_format_merges_resume(self) -> None:
        profile = session.parse_profile(PROFILE_HTML)
        resume = session.parse_resume(RESUME_HTML)
        text = session.format_profile(profile, resume)
        self.assertIn("Rank/Level/Medals:", text)
        self.assertIn("Languages:", text)
        self.assertIn("Certificates (1):", text)
        self.assertIn("Fake Course", text)


if __name__ == "__main__":
    unittest.main()
