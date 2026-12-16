"""Form ViewState helpers: missing-value errors and domain translation."""

from __future__ import annotations

import unittest

from skillrack.session import Form, FormError, form_view_state


class FormViewStateTests(unittest.TestCase):
    def test_viewstate_returns_hidden_value(self) -> None:
        form = Form(
            id="f",
            action=None,
            method="post",
            fields=[("jakarta.faces.ViewState", "VS-1")],
        )
        self.assertEqual(form.view_state(), "VS-1")

    def test_missing_viewstate_raises_form_error(self) -> None:
        form = Form(id="gate", action=None, method="post", fields=[("x", "1")])
        with self.assertRaises(FormError) as ctx:
            form.view_state()
        self.assertIn("'gate' has no jakarta.faces.ViewState", str(ctx.exception))

    def test_unnamed_missing_viewstate_message(self) -> None:
        form = Form(id="", action=None, method="post", fields=[])
        with self.assertRaises(FormError) as ctx:
            form.view_state()
        self.assertIn("'(unnamed)'", str(ctx.exception))

    def test_form_view_state_wraps_domain_error(self) -> None:
        form = Form(id="gate", action=None, method="post", fields=[])
        with self.assertRaises(ValueError) as ctx:
            form_view_state(form, ValueError)
        self.assertIn("has no jakarta.faces.ViewState", str(ctx.exception))
        self.assertIsInstance(ctx.exception.__cause__, FormError)


if __name__ == "__main__":
    unittest.main()
