"""Synthetic leaderboard fixtures (fake names/rolls)."""

BOARD_PAGE_HTML = """
<html><body>
<div>Last updated on: 01-Jan-2026 00:01</div>
<form id="status" method="post" action="/faces/candidate/leaderboardtest.xhtml?RT=codetest">
<input type="hidden" name="status_SUBMIT" value="1">
<input type="hidden" name="jakarta.faces.ViewState" value="VS-BOARD">
</form>
<table><tbody>
<tr data-ri="0"><td>USER ONE</td><td>IT</td><td>111</td><td><span>56</span></td></tr>
<tr data-ri="1"><td>USER TWO</td><td>ECE</td><td>222</td><td><span>38</span></td></tr>
</tbody></table>
</body></html>
"""

BOARD_PAGE2_FRAGMENT = (
    '<tr data-ri="0"><td>USER THREE</td><td>CSE</td><td>333</td>'
    "<td><span>5</span></td></tr>"
)
