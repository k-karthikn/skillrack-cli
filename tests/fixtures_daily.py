"""Trimmed real-markup fixtures: Daily Challenge/Test page states + editor."""

import base64

PNG_BYTES = b"\x89PNG\r\n\x1a\nfake-captcha"
PNG_B64 = base64.b64encode(PNG_BYTES).decode()

DAILY_DETAIL_HTML = f"""
<form id="code" method="post" action="/faces/candidate/dailychallenge.xhtml">
<div id="programgrid" class="ui-panelgrid ui-widget psel">
  <div class="ui-card ui-widget">
    <div class="ui ribbon label violet">DAILY CHALLENGE</div>
    <div class="ui label circular">ProgramID- 8400</div>
    <div class="ui label">Leap Year from Y1 to Y2</div>
    <p>The program must accept two years <strong>Y1</strong> and <strong>Y2</strong>.</p>
    <div class="ui label"> Max Execution Time Limit: 4000 millisecs</div>
  </div>
  <div id="codeeditorpanel">
    <img id="j_id_4y" src="data:image/png;base64,{PNG_B64}" alt="" />
    <input id="capval" name="capval" type="text" maxlength="10" size="5" />
    <button id="proceedbtn" name="proceedbtn" type="submit">Proceed to Solve the Program</button>
    <button id="mp1" name="mp1" style="display:none" type="submit">OnBlur</button>
  </div>
</div>
<input type="hidden" name="code_SUBMIT" value="1" />
<input type="hidden" name="jakarta.faces.ViewState" value="VS-DAILY" />
</form>
"""

# Generated code textarea name (not txtCode) + dynamic snapshot poll.
DAILY_EDITOR_HTML = """
<form id="code" method="post" action="/faces/candidate/dailychallenge.xhtml">
<select id="langs_input" name="langs_input">
<option value="2" selected="selected">C ( gcc 8.x)</option>
<option value="7">Python3 ( 3.12)</option>
</select>
<div id="multifibpanel"></div>
<div id="codediv"><textarea id="nzqydny1797758772869" name="nzqydny1797758772869" style="display:none">#include&lt;stdio.h&gt;

int main()
{

}</textarea></div>
<button id="j_id_98" name="j_id_98" type="submit" onclick="PrimeFaces.bcn(this,event,[function(event){cs();},function(event){PrimeFaces.ab({s:&quot;j_id_98&quot;,f:&quot;code&quot;,p:&quot;nzqydny1797758772869,j_id_98&quot;,u:&quot;srmsg&quot;});return false;}]);"><span class="ui-button-text ui-c">Save</span></button>
<button id="j_id_99" name="j_id_99" type="submit" onclick="PrimeFaces.bcn(this,event,[function(event){oncompile();},function(event){PrimeFaces.ab({s:&quot;j_id_99&quot;,f:&quot;code&quot;,p:&quot;nzqydny1797758772869,langs,customtcpanel,j_id_99&quot;,u:&quot;progresspanel,srmsg&quot;});return false;}]);"><span class="ui-button-text ui-c">Run</span></button>
<div id="snappoll"></div>
<script>$(function(){PrimeFaces.cw("Poll","spoll",{id:"snappoll",frequency:30,autoStart:true,fn:function(){PrimeFaces.ab({s:"snappoll",f:"code",p:"nzqydny1797758772869,snappoll",u:"nzqydny1797758772869,srmsg"});}});});</script>
<input id="customtc_input" name="customtc_input" type="checkbox">
<input type="hidden" name="code_SUBMIT" value="1" />
<input type="hidden" name="jakarta.faces.ViewState" value="VS-DAILY-EDITOR" />
</form>
"""

DAILY_GATE_HTML = """
<div class="ui-card ui-widget"><div class="ui-card-body"><div class="ui-card-content">
<b>You must have solved at least 600 programs other than DC/DT.</b><br />
Please solve Tutorials, Tracks programs.<br />
You have solved only 512<br />
</div></div></div>
"""

DAILY_COMPLETED_HTML = """
<div class="ui-card ui-widget"><div class="ui-card-body"><div class="ui-card-content">
<b>You have already completed the daily challenge/test. </b><br /><br />
</div></div></div>
"""
