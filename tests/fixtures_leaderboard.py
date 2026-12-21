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
    '<tr data-ri="2"><td>USER THREE</td><td>CSE</td><td>333</td>'
    "<td><span>5</span></td></tr>"
)

DAILY_BOARD_PAGE_HTML = """
<html><body>
<div>Last updated on: 01-Jan-2026 00:01</div>
<form id="status" method="post" action="/faces/candidate/leaderboarddailychallenge.xhtml?RT=DAILYCHALLENGE">
<input type="hidden" name="status_SUBMIT" value="1">
<input type="hidden" name="jakarta.faces.ViewState" value="VS-BOARD">
</form>
<table><tbody>
<tr data-ri="0"><td>Some Program - X<br />Solved Count: 5</td></tr>
<tr data-ri="0"><td></td><td>USER ONE</td><td><span>56</span></td>
<td>St.Joseph's Institute of Technology, Chennai</td><td>IT</td></tr>
<tr data-ri="1"><td></td><td>USER TWO</td><td><span>38</span></td>
<td>Sairam Engineering College, Chennai</td><td>ECE</td></tr>
</tbody></table>
</body></html>
"""

DAILY_BOARD_PAGE2_FRAGMENT = (
    '<tr data-ri="2"><td></td><td>USER THREE</td><td><span>5</span></td>'
    "<td>Sairam Engineering College, Chennai</td><td>ECE</td></tr>"
)

DAILY_RECENT_PAGE_HTML = (
    '<div id="j_id_40:recentstatustbl">'
    '<tr data-ri="0"><td></td><td>RECENT ONE</td><td><span>4</span></td>'
    "<td>Sairam Engineering College, Chennai</td><td>AI</td></tr>"
    '<tr data-ri="1"><td></td><td>RECENT TWO</td><td><span>3</span></td>'
    "<td>National Engineering College, Kovilpatti</td><td>CSE</td></tr>"
    "</div>"
)

DAILY_RECENT_PAGE2_FRAGMENT = (
    '<tr data-ri="2"><td></td><td>RECENT THREE</td><td><span>2</span></td>'
    "<td>National Engineering College, Kovilpatti</td><td>CSE</td></tr>"
    '<tr data-ri="3"><td></td><td>RECENT FOUR</td><td><span>1</span></td>'
    "<td>National Engineering College, Kovilpatti</td><td>IT</td></tr>"
)
