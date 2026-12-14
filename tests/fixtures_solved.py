"""Trimmed fixtures: View Solved selector page + tracks result table."""

SOLVED_PAGE_HTML = """
<form id="solcnt" method="post" action="/faces/candidate/viewsolved.xhtml">
<select id="solcnt:j_id_3k_input" name="solcnt:j_id_3k_input">
<option value="tr">Programming Tracks</option>
<option value="co">Programming Tutorials</option>
<option value="te">Programming Tests</option>
</select>
<button id="solcnt:j_id_3o" name="solcnt:j_id_3o" type="submit"><span>Show</span></button>
<input type="hidden" name="solcnt_SUBMIT" value="1">
<input type="hidden" name="jakarta.faces.ViewState" value="VS-SOLVED">
</form>
"""

SOLVED_TRACKS_HTML = """
<span class="ui label violet circular">121</span> Programs Solved
<table><tbody id="solcnt:tbl_data">
<tr><td>Backtracking SET - 001</td>
<td><span class="ui label black circular">1</span></td>
<td><input id="solcnt:tbl:0:j_id_43" name="solcnt:tbl:0:j_id_43" type="submit" value="Check"></td></tr>
<tr><td>Cognizant CTS 35 PROGRAMS</td>
<td><span class="ui label black circular">34</span></td>
<td><input id="solcnt:tbl:1:j_id_43" name="solcnt:tbl:1:j_id_43" type="submit" value="Check"></td></tr>
</tbody></table>
"""
