"""Watch mirror-after + show-submitted tests (fake page, no network)."""

from __future__ import annotations

import io
import tempfile
import unittest
import unittest.mock
from contextlib import redirect_stderr
from pathlib import Path
from types import SimpleNamespace

import httpx

from skillrack_cli.site_mirror import mirror_after
from skillrack_cli.watch.worker import _SyncWatchSession


class _FakePage:
    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def goto(self, url, **kwargs) -> None:
        self.calls.append(("goto", url))

    def evaluate(self, script, arg=None) -> None:
        self.calls.append(("evaluate", str(script), arg))

    def wait_for_timeout(self, ms) -> None:
        self.calls.append(("wait", ms))

    def screenshot(self, path) -> None:
        self.calls.append(("shot", Path(path).name))


class MirrorAfterTests(unittest.TestCase):

    def fake_watcher(self):
        calls: dict = {}

        def recorder(name):
            def fn(**kwargs):
                calls[name] = kwargs
            return fn

        watcher = SimpleNamespace(
            mirror_to_editor=recorder("editor"),
            mirror_to_gate=recorder("gate"),
            screenshot=lambda label: calls.setdefault("shots", []).append(label))
        return watcher, calls

    def test_pre_resolved_button_skips_lookup(self) -> None:
        # Regression: after a solving run the problem has left the list, so
        # mirror_after must use the pre-resolved id, never look it up again.
        watcher, calls = self.fake_watcher()
        site = SimpleNamespace(client=object())
        with unittest.mock.patch(
                "skillrack_cli.site_mirror.final_button",
                side_effect=AssertionError("must not look up")):
            mirror_after(site, watcher, level=2, category=0, track=0,
                         set_index=0, problem_index=None, program_id=7870,
                         editor=True, final_button_id="btn-7870")
        self.assertEqual(calls["editor"]["final_button_id"], "btn-7870")
        self.assertEqual(calls["shots"], ["after"])

    def test_lookup_failure_warns_instead_of_silence(self) -> None:
        watcher, calls = self.fake_watcher()
        site = SimpleNamespace(client=object())
        err = io.StringIO()
        with unittest.mock.patch(
                "skillrack_cli.site_mirror.final_button",
                side_effect=RuntimeError("gone from list")), \
                redirect_stderr(err):
            mirror_after(site, watcher, level=2, category=0, track=0,
                         set_index=0, problem_index=None, program_id=7870,
                         editor=True)
        self.assertIn("watch mirror failed", err.getvalue())
        self.assertIn("gone from list", err.getvalue())
        self.assertNotIn("editor", calls)


class ShowSubmittedTests(unittest.TestCase):

    def session(self, tmp: str):
        watcher = _SyncWatchSession(
            httpx.Client(base_url="https://www.skillrack.com"),
            shot_dir=Path(tmp) / "shots")
        watcher._page = _FakePage()
        return watcher

    def test_show_code_sets_ace_and_textarea(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            watcher = self.session(tmp)
            watcher.show_code("print(1)\n")
        evals = [c for c in watcher._page.calls if c[0] == "evaluate"]
        self.assertEqual(evals[0][2], "print(1)\n")
        self.assertIn("textarea[name=txtCode]", evals[0][1])
        self.assertIn("ctracktxtCode", evals[0][1])
        shots = [c[1] for c in watcher._page.calls if c[0] == "shot"]
        self.assertTrue(any("submitted" in s for s in shots))

    def test_show_blanks_fills_inputs_in_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            watcher = self.session(tmp)
            watcher.show_blanks(["void", "int N"])
        evals = [c for c in watcher._page.calls if c[0] == "evaluate"]
        self.assertEqual(evals[0][2], ["void", "int N"])
        self.assertIn("multifibpanel", evals[0][1])


if __name__ == "__main__":
    unittest.main()
