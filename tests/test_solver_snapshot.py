"""Free-editor snapshot-before-Run + Growl summary extraction tests."""

from __future__ import annotations

import unittest
from urllib.parse import parse_qs

import httpx

from skillrack_cli import solver
from skillrack_cli.partial import result_text
from tests.fixtures_editor import FREE_EDITOR_HTML
from tests.support import make_client

VS_UPDATE = "j_id__v_0:jakarta.faces.ViewState:1"


def _partial(updates: dict[str, str]) -> str:
    body = "".join(
        f'<update id="{uid}"><![CDATA[{content}]]></update>'
        for uid, content in updates.items()
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<partial-response><changes>{body}</changes></partial-response>'
    )


class GrowlTests(unittest.TestCase):
    def test_summaries_extracted_from_script_json(self) -> None:
        srmsg = (
            '<span id="srmsg"></span><script>PrimeFaces.cw("Growl",'
            '{msgs:[{summary:"Code Saved Successfully!!",detail:""}]});'
            "</script>"
        )
        text = result_text({"srmsg": srmsg})
        self.assertIn("Code Saved Successfully!!", text)


class FreeRunSnapshotTests(unittest.TestCase):
    def test_snapshot_fires_before_run(self) -> None:
        editor = solver.parse_editor(FREE_EDITOR_HTML)
        editor.snapshot_poll = "snappoll"
        editor.snapshot_execute = "txtCode,snappoll"
        editor.snapshot_render = "txtCode,srmsg"
        sources: list[str] = []

        def handler(request: httpx.Request) -> httpx.Response:
            body = parse_qs(request.read().decode())
            source = body.get("jakarta.faces.source", [""])[0]
            sources.append(source)
            if source == "snappoll":
                return httpx.Response(200, text=_partial({VS_UPDATE: "VS1"}))
            if source == "j_id_bg":
                return httpx.Response(
                    200,
                    text=_partial(
                        {"progresspanel": "Please wait...", VS_UPDATE: "VS2"}
                    ),
                )
            if source == "j_id_9c":
                return httpx.Response(
                    200,
                    text=_partial(
                        {
                            "progresspanel": (
                                "Great! Your code has passed. SUCCESS "
                                "Congratulations! Your Code has passed."
                            ),
                            VS_UPDATE: "VS3",
                        }
                    ),
                )
            return httpx.Response(500, text="unexpected")

        result = solver.run_solution(
            make_client(handler),
            editor,
            code="int main(){}",
            sleep=lambda _s: None,
        )
        self.assertTrue(result.success)
        self.assertEqual(sources, ["snappoll", "j_id_bg", "j_id_9c"])


if __name__ == "__main__":
    unittest.main()
