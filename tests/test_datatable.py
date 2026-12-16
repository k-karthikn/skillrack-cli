"""Datatable shared helper: payload shapes + post_page."""

from __future__ import annotations

import unittest

import httpx

from skillrack.datatable import VIEWSTATE_FIELD, page_payload, post_page
from tests.support import VS_UPDATE, partial_xml


def _board_data() -> dict[str, str]:
    return page_payload(
        "statustbl", view_state="VS", form_marker="status_SUBMIT",
        first=50, rows=100, table_value=True, encode_feature=True,
    )


class PagePayloadTests(unittest.TestCase):
    def test_board_payload_matches_original(self) -> None:
        expected = {
            "jakarta.faces.partial.ajax": "true",
            "jakarta.faces.source": "statustbl",
            "jakarta.faces.partial.execute": "statustbl",
            "jakarta.faces.partial.render": "statustbl",
            "statustbl": "statustbl",
            "statustbl_pagination": "true",
            "statustbl_skipChildren": "true",
            "statustbl_encodeFeature": "true",
            "statustbl_first": "50",
            "statustbl_rows": "100",
            "status_SUBMIT": "1",
            VIEWSTATE_FIELD: "VS",
        }
        self.assertEqual(_board_data(), expected)

    def test_code_reports_payload(self) -> None:
        data = page_payload(
            "tbl", view_state="VS", form_marker="exam_SUBMIT",
            first=3, rows=50, render="reportpanel tbl", events=True,
            encode_feature=True,
        )
        self.assertEqual(data["jakarta.faces.behavior.event"], "page")
        self.assertEqual(data["jakarta.faces.partial.event"], "page")
        self.assertEqual(data["jakarta.faces.partial.render"], "reportpanel tbl")
        self.assertEqual(data["tbl_first"], "3")
        self.assertEqual(data["tbl_rows"], "50")
        self.assertNotIn("tbl", data)

    def test_problems_payload_has_no_events_or_encode(self) -> None:
        data = page_payload(
            "pctbl", view_state="VS", form_marker="pcform_SUBMIT",
            first=20, rows=20,
        )
        self.assertNotIn("pctbl", data)
        self.assertNotIn("pctbl_encodeFeature", data)
        self.assertNotIn("jakarta.faces.behavior.event", data)
        self.assertEqual(data["pctbl_first"], "20")
        self.assertEqual(data["pctbl_rows"], "20")


class PostPageTests(unittest.TestCase):
    def test_post_page_returns_fragment_and_view_state(self) -> None:
        fragment = '<tr data-ri="0"><td>X</td></tr>'
        xml_text = partial_xml({"statustbl": fragment, VS_UPDATE: "VS2"})

        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, text=xml_text)

        client = httpx.Client(transport=httpx.MockTransport(handler))
        data = _board_data()
        out, vs = post_page(
            client, "http://x/url", data,
            table_id="statustbl", error=RuntimeError, what="test",
        )
        self.assertEqual(out, fragment)
        self.assertEqual(vs, "VS2")


if __name__ == "__main__":
    unittest.main()
