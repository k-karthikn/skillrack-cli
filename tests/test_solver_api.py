"""Solver flow tests (mocked transport; no network, nothing solved)."""

from __future__ import annotations

import unittest
from urllib.parse import parse_qs

import httpx

from skillrack_cli import problems, solver
from tests.fixtures_detail import DETAIL_HTML, LIST_HTML
from tests.fixtures_editor import FREE_EDITOR_HTML, MULTIFIB_EDITOR_HTML
from tests.fixtures_pages import CATEGORIES_HTML, SETS_HTML, TRACKS_HTML
from tests.support import make_client


def _partial(updates: dict[str, str]) -> str:
    body = "".join(
        f'<update id="{uid}"><![CDATA[{content}]]></update>'
        for uid, content in updates.items()
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<partial-response><changes>{body}</changes></partial-response>'
    )


VS_UPDATE = "j_id__v_0:jakarta.faces.ViewState:1"


class OpenEditorTests(unittest.TestCase):
    def test_captcha_to_editor_chain(self) -> None:
        seen: list[dict] = []

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=CATEGORIES_HTML)
            body = parse_qs(request.read().decode())
            seen.append(body)
            keys = set(body)
            if "capval" in keys:
                self.assertEqual(body["capval"], ["48"])
                return httpx.Response(200, text=MULTIFIB_EDITOR_HTML)
            if "pkglistform:cttbl:0:j_id_41" in keys:
                return httpx.Response(200, text=TRACKS_HTML)
            if "pkglistform:j_id_49:1:j_id_4h" in keys:
                return httpx.Response(200, text=SETS_HTML)
            if "cttbl:0:j_id_4u" in keys:
                return httpx.Response(200, text=LIST_HTML)
            return httpx.Response(200, text=DETAIL_HTML)

        editor = solver.open_editor(
            make_client(handler), 2, 0, 1, 0, program_id=9862,
            captcha_answer=48,
        )
        self.assertEqual(editor.kind, "multifib")
        self.assertEqual(len(editor.blank_fields), 5)


class RunFlowTests(unittest.TestCase):
    def test_custom_run_space_joined_and_polls(self) -> None:
        editor = solver.parse_editor(MULTIFIB_EDITOR_HTML)
        seen: list[dict] = []

        def handler(request: httpx.Request) -> httpx.Response:
            body = parse_qs(request.read().decode())
            seen.append(body)
            source = body.get("jakarta.faces.source", [""])[0]
            if source == "customtc":
                panel = (
                    '<textarea name="j_id_bt"></textarea>'
                    '<textarea name="j_id_bv"></textarea>'
                )
                return httpx.Response(
                    200, text=_partial({"customtcpanel": panel, VS_UPDATE: "VS2"})
                )
            if source == "j_id_bj":
                return httpx.Response(
                    200,
                    text=_partial(
                        {"progresspanel": "Please wait...", VS_UPDATE: "VS3"}
                    ),
                )
            if source == "j_id_9c":
                return httpx.Response(
                    200,
                    text=_partial(
                        {
                            "progresspanel": "Custom test case has passed.",
                            VS_UPDATE: "VS4",
                        }
                    ),
                )
            return httpx.Response(500, text="unexpected")

        result = solver.run_solution(
            make_client(handler),
            editor,
            blanks=["void", "int N", "N>0", "N-1", "N"],
            custom=("5", "1 2 3 4 5"),
            sleep=lambda _s: None,
        )
        self.assertTrue(result.success)
        self.assertTrue(result.custom)
        self.assertEqual(result.polls, 1)
        run_body = seen[1]
        # PrimeFaces space-joins execute/render (comma = one bogus id).
        self.assertEqual(
            run_body["jakarta.faces.partial.execute"],
            ["codeeditorpanel j_id_bj"],
        )
        self.assertEqual(run_body["customtc_input"], ["on"])
        self.assertEqual(run_body["j_id_bt"], ["5"])
        poll_body = seen[2]
        self.assertEqual(
            poll_body["jakarta.faces.partial.render"],
            ["progresspanel hintsoln"],
        )
        self.assertEqual(poll_body["j_id_8c:0:j_id_8e"], ["void"])


class SaveFlowTests(unittest.TestCase):
    def test_save_free_editor(self) -> None:
        editor = solver.parse_editor(FREE_EDITOR_HTML)
        seen: list[dict] = []

        def handler(request: httpx.Request) -> httpx.Response:
            body = parse_qs(request.read().decode())
            seen.append(body)
            return httpx.Response(
                200,
                text=_partial(
                    {"srmsg": "Code Saved Successfully!!", VS_UPDATE: "VS9"}
                ),
            )

        text = solver.save_solution(make_client(handler), editor, "int main(){}")
        self.assertIn("Saved Successfully", text)
        self.assertEqual(
            seen[0]["jakarta.faces.partial.execute"], ["txtCode j_id_bf"]
        )
        self.assertEqual(seen[0]["txtCode"], ["int main(){}"])


if __name__ == "__main__":
    unittest.main()
