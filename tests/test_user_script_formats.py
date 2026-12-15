"""Offline checks for answer-format handling in user_scripts (no network)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "user_scripts"))

import easy_formats as fmt  # noqa: E402

C_SKELETON = "int findSequence(int SIZE, int *arr)\n{\n}\n"
PY_SKELETON = "def solve(n):\n    pass\n"
C_TEMPLATE = "#include<stdio.h>\n#include<stdlib.h>\nint main()\n{\n}\n"
C_SAMPLE = ('#include <stdio.h>\nint main(){ int X; scanf("%d",&X);'
            " printf(\"%d\",X*X); return 0; }\n")
PY_FULL = "import sys\n\ndef main():\n    print(int(sys.stdin.read()))\n\nmain()\n"
BODY_ONLY = "    printf(\"%d\", SIZE);\n"


class ClassifyTests(unittest.TestCase):

    def test_empty(self) -> None:
        self.assertEqual(fmt.classify(""), "empty")
        self.assertEqual(fmt.classify("  \n"), "empty")

    def test_marker(self) -> None:
        self.assertEqual(fmt.classify("#Your code below"), "marker")
        self.assertEqual(fmt.classify("//Your code below\n"), "marker")

    def test_skeleton(self) -> None:
        self.assertEqual(fmt.classify(C_SKELETON), "skeleton")
        self.assertEqual(fmt.classify(PY_SKELETON), "skeleton")

    def test_template_and_sample_are_programs(self) -> None:
        self.assertEqual(fmt.classify(C_TEMPLATE), "program")
        self.assertEqual(fmt.classify(C_SAMPLE), "program")

    def test_entry_point_detection(self) -> None:
        self.assertTrue(fmt.has_entry_point(PY_FULL))
        self.assertTrue(fmt.has_entry_point(C_SAMPLE))
        self.assertFalse(fmt.has_entry_point(BODY_ONLY))
        self.assertFalse(fmt.has_entry_point(C_SKELETON))


class ComposeTests(unittest.TestCase):

    def test_empty_editor_pastes_payload(self) -> None:
        text, action = fmt.compose("", PY_FULL)
        self.assertEqual(text, PY_FULL)
        self.assertIn("empty", action)

    def test_marker_insert_keeps_scaffolding(self) -> None:
        initial = "class Hello {\n    //Your code below\n}\n"
        text, action = fmt.compose(initial, "int x = 1;")
        self.assertIn("int x = 1;", text)
        self.assertIn("class Hello {", text)          # context survives
        self.assertGreater(text.index("int x"), text.index("class Hello"))
        self.assertIn("marker", action)

    def test_skeleton_payload_with_signature_is_used_as_is(self) -> None:
        payload = "int findSequence(int SIZE, int *arr)\n{\n    return SIZE;\n}\n"
        self.assertEqual(fmt.compose(C_SKELETON, payload)[0], payload)

    def test_bare_body_is_merged_into_c_skeleton(self) -> None:
        text, action = fmt.compose(C_SKELETON, "    return arr[0];")
        self.assertIn("return arr[0];", text)
        self.assertIn("int findSequence", text)       # skeleton kept
        self.assertNotIn("{\n}", text)                # body filled in
        self.assertIn("merged", action)

    def test_bare_body_is_merged_into_python_skeleton(self) -> None:
        text, _ = fmt.compose(PY_SKELETON, "    return n * n")
        self.assertIn("def solve(n):", text)
        self.assertIn("return n * n", text)
        self.assertNotIn("pass", text)

    def test_whole_program_replaces_prefilled_template(self) -> None:
        text, action = fmt.compose(C_TEMPLATE, PY_FULL)
        self.assertEqual(text, PY_FULL)
        self.assertIn("whole program", action)

    def test_fragment_into_prefilled_program_is_refused(self) -> None:
        with self.assertRaises(fmt.FormatRefused):
            fmt.compose(C_SAMPLE, BODY_ONLY)

    def test_allow_replace_overrides_the_refusal(self) -> None:
        text, action = fmt.compose(C_SAMPLE, BODY_ONLY, allow_replace=True)
        self.assertEqual(text, BODY_ONLY)
        self.assertIn("--allow-replace", action)

    def test_skeleton_that_cannot_be_filled_is_refused(self) -> None:
        # A lone signature with no body slot to inject into.
        initial = "int f(void);\n"
        with self.assertRaises(fmt.FormatRefused):
            fmt.compose(initial, BODY_ONLY)


class ContractTests(unittest.TestCase):
    """Shapes taken verbatim from docs/ANSWER-FORMATS.md (C3 variants)."""

    MARKED = "int remainderMod11(char *input1) {\n    // Write your code here\n}\n"
    WHOLE_FN = "int remainderMod11(char *input1)\n{\n    return 0;\n}\n"
    ONE_LINE = "void printNode(Node currNode, int N) {\n    \n}\n"
    PRINT_FN = "void printNode(Node currNode, int N)\n{\n    if (!currNode) return;\n}\n"

    def test_signature_marker_with_whole_function_is_as_is(self) -> None:
        text, action = fmt.compose(self.MARKED, self.WHOLE_FN)
        self.assertEqual(text, self.WHOLE_FN)
        self.assertIn("signature", action)
        self.assertEqual(text.count("int remainderMod11"), 1)  # no nesting

    def test_signature_marker_with_body_fills_after_the_marker(self) -> None:
        text, action = fmt.compose(self.MARKED, "return input1[0] - 48;")
        self.assertIn("marker", action)
        self.assertIn("// Write your code here", text)
        self.assertGreater(text.index("return input1"), text.index("// Write"))
        self.assertLess(text.index("return input1"), text.rindex("}"))

    def test_empty_braces_one_line_with_whole_function(self) -> None:
        text, _ = fmt.compose(self.ONE_LINE, self.PRINT_FN)
        self.assertEqual(text, self.PRINT_FN)
        self.assertEqual(text.count("void printNode"), 1)


if __name__ == "__main__":
    unittest.main()
