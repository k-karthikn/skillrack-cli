"""Example solutions for template (Very Easy) Programming Test - 1434.

Not part of the library: pass ``SOLUTIONS`` explicitly, e.g.
``codetests.solve_test(client, solutions=SOLUTIONS)``, dump it to JSON
for ``codetest solve --solutions-file``, or copy it as a starting point
for your own provider.
"""

from __future__ import annotations

ALTERNATE_LOWER_UPPER = """\
import sys

def main():
    lines = sys.stdin.read().splitlines()
    if len(lines) < 2:
        return
    s, n = lines[0], int(lines[1].strip())
    lowers, uppers = [], []
    for ch in s:
        if 'a' <= ch <= 'z' and len(lowers) < n:
            lowers.append(ch)
        elif 'A' <= ch <= 'Z' and len(uppers) < n:
            uppers.append(ch)
    sys.stdout.write(''.join(a + b for a, b in zip(lowers, uppers)))

main()
"""

TENTH_DIGIT_GREATER = """\
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    values = data[1:1 + data[0]]
    out = [str(v) for i, v in enumerate(values)
           if (v // 10) % 10 > (values[i - 1] // 10) % 10]
    sys.stdout.write(" ".join(out))

main()
"""

SOLUTIONS: dict[int, str] = {
    12114: ALTERNATE_LOWER_UPPER,
    12115: TENTH_DIGIT_GREATER,
}
