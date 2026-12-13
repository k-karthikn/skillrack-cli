"""Trimmed real-markup fixtures: problem list + detail pages."""

import base64

PNG_BYTES = b"\x89PNG\r\n\x1a\nfake-captcha"
PNG_B64 = base64.b64encode(PNG_BYTES).decode()

LIST_HTML = """
<form id="pcform" method="post" action="/faces/candidate/codeprogram.xhtml">
<div id="pctbl:0:j_id_5p" class="ui-card ui-widget">
  <b>Recursive Function - print1ToN (Id-9862)</b><br>
  Solved By <span class="ui label circular">5560</span> Users<br>
  <button id="pctbl:0:j_id_5w" name="pctbl:0:j_id_5w" type="submit"><span>Solve</span></button>
</div>
<div id="pctbl:1:j_id_5p" class="ui-card ui-widget">
  <b>Recursive Function - printNTo1 (Id-9863)</b><br>
  Solved By <span class="ui label circular">5337</span> Users<br>
  <button id="pctbl:1:j_id_5w" name="pctbl:1:j_id_5w" type="submit"><span>Solve</span></button>
</div>
<input type="hidden" name="pcform_SUBMIT" value="1">
<input type="hidden" name="jakarta.faces.ViewState" value="VS-LIST">
</form>
"""

DETAIL_HTML = f"""
<form id="code" method="post" action="/faces/candidate/codeprogram.xhtml">
<div id="j_id_6l" class="ui-card ui-widget">
  <div class="ui ribbon label violet">KICKSTART PLUS RECURSION - 001</div>
  <div class="ui label circular">ProgramID- 9866</div>
  <div class="ui label">Recursive Function - getFactorial</div>
  <p>The recursive function <strong>getFactorial</strong> accepts N.</p>
  <p><strong>Boundary Condition(s):</strong><br>1 &lt;= N &lt;= 15</p>
  <div class="ui label">Max Execution Time Limit: 500 millisecs</div>
</div>
<img id="j_id_75" src="data:image/png;base64,{PNG_B64}">
<input name="capval" type="text" value="">
<button id="proceedbtn" name="proceedbtn" type="submit">Proceed</button>
<input type="hidden" name="code_SUBMIT" value="1">
<input type="hidden" name="jakarta.faces.ViewState" value="VS-DETAIL">
</form>
"""
