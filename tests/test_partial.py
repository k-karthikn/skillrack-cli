"""Direct tests for PrimeFaces partial-response parsing helpers."""

from __future__ import annotations

import unittest

from skillrack import partial
from tests.support import VS_UPDATE, partial_xml


class PartialUpdatesTests(unittest.TestCase):
    def test_parses_update_map_and_viewstate(self) -> None:
        xml = partial_xml(
            {"progresspanel": "<div>Working</div>", VS_UPDATE: " VS2 "}
        )
        updates = partial.partial_updates(xml)
        self.assertEqual(updates["progresspanel"], "<div>Working</div>")
        self.assertEqual(partial.viewstate_of_partial(xml, "VS1"), "VS2")

    def test_malformed_xml_raises_with_snippet(self) -> None:
        with self.assertRaises(partial.PartialResponseError) as ctx:
            partial.partial_updates("<partial-response><broken")
        self.assertIn("malformed partial response", str(ctx.exception))
        self.assertIn("<partial-response>", str(ctx.exception))

    def test_viewstate_falls_back_when_missing(self) -> None:
        xml = partial_xml({"progresspanel": "Working"})
        self.assertEqual(partial.viewstate_of_partial(xml, "VS1"), "VS1")


class PartialTextTests(unittest.TestCase):
    def test_result_text_combines_progress_and_growl(self) -> None:
        srmsg = (
            '<span id="srmsg"></span><script>PrimeFaces.cw("Growl",'
            '{msgs:[{summary:"Code Saved Successfully!!",detail:""}]});'
            "</script>"
        )
        text = partial.result_text(
            {"progresspanel": "<div>Please wait</div>", "srmsg": srmsg}
        )
        self.assertIn("Please wait", text)
        self.assertIn("Code Saved Successfully!!", text)

    def test_terminal_and_success_markers(self) -> None:
        self.assertTrue(partial.is_terminal("Your code has passed"))
        self.assertFalse(partial.is_terminal("Please wait"))
        self.assertTrue(partial.is_success("has passed"))
        self.assertFalse(partial.is_success("did not pass"))
        self.assertIsNone(partial.is_success("Please wait"))

    def test_find_poll_id_variants_and_missing(self) -> None:
        self.assertEqual(
            partial.find_poll_id('<div id="j_id_9c"></div>'), "j_id_9c"
        )
        self.assertEqual(
            partial.find_poll_id('PrimeFaces.ab({s:"pollx",f:"code",p:"pollx"'),
            "pollx",
        )
        self.assertIsNone(partial.find_poll_id("<div>none</div>"))


if __name__ == "__main__":
    unittest.main()
