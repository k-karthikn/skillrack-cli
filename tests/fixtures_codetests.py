"""Trimmed real-markup fixtures for the scheduled code-test flow (docs/04)."""

import base64

from tests.support import partial_xml

PNG_BYTES = b"\x89PNG\r\n\x1a\nfake-captcha"
PNG_B64 = base64.b64encode(PNG_BYTES).decode()

CODE_HOME_HTML = """
<form id="j_id_3j" name="j_id_3j" method="post" action="/faces/candidate/testhome.xhtml">
<table id="examtbl"><tbody><tr><td>
  <div>(Very Easy) Programming Test - 1434 (15070268)</div>
  <div>24-Dec-2026 06:00 to 2-Jan-2027 12:00</div>
  <button id="examtbl:0:j_id_47" name="examtbl:0:j_id_47" type="submit">Take Test</button>
</td></tr></tbody></table>
<input type="hidden" name="j_id_3j_SUBMIT" value="1" />
<input type="hidden" name="jakarta.faces.ViewState" value="VS-HOME" />
</form>
"""

CODE_MULTI_HOME_HTML = """
<form id="j_id_3j" name="j_id_3j" method="post" action="/faces/candidate/testhome.xhtml">
<table id="examtbl"><tbody><tr><td>
<div class="ui-datagrid-content">
  <div class="ui-card ui-widget"><div class="ui-card-body">
    <div class="ui-card-title"><b>(Very Easy) Programming Test - 1434 (15070070)</b></div>
    <div class="ui-card-content">24-Dec-2026 06:00 to 2-Jan-2027 12:00
      <button id="examtbl:0:j_id_47" name="examtbl:0:j_id_47" type="submit">Take Test</button>
    </div>
  </div></div>
  <div class="ui-card ui-widget"><div class="ui-card-body">
    <div class="ui-card-title"><b>PseudoCode 003 Infy CAPGEMINI TCS-NQT ACCENTURE (21824350)</b></div>
    <div class="ui-card-content">
      <button id="examtbl:1:j_id_47" name="examtbl:1:j_id_47" type="submit">Take Test</button>
    </div>
  </div></div>
</div>
</td></tr></tbody></table>
<input type="hidden" name="j_id_3j_SUBMIT" value="1" />
<input type="hidden" name="jakarta.faces.ViewState" value="VS-HOME" />
</form>
"""

CODE_MCQ_HOME_HTML = CODE_HOME_HTML.replace(
    "(Very Easy) Programming Test - 1434 (15070268)",
    "CHAIN RULE - 001 (22083348)",
)

CODE_INSTRUCTIONS_HTML = """
<div>Programming Test Instructions</div>
<div>(Very Easy) Programming Test - 1434 (Id=29832)</div>
<div>Time Remaining: 30 mins</div>
<div>Total Challenges: 2</div>
<div>24-Dec-2026 06:00 to 2-Jan-2027 12:00</div>
<form id="j_id_3i" name="j_id_3i" method="post" action="/faces/candidate/testhome.xhtml">
<button id="j_id_3i:j_id_4k" name="j_id_3i:j_id_4k" type="submit">Start Test</button>
<input type="hidden" name="j_id_3i_SUBMIT" value="1" />
<input type="hidden" name="jakarta.faces.ViewState" value="VS-INSTR" />
</form>
"""

CODE_MCQ_INSTRUCTIONS_HTML = """
<div>Test Instructions: CHAIN RULE - 001</div>
<table><tbody>
<tr><td>Duration</td><td>10 minutes</td></tr>
<tr><td>Negative Marking</td><td>No</td></tr>
<tr><td>Section Wise Cut-Off</td><td>No</td></tr>
</tbody></table>
<form id="j_id_51" method="post" action="/faces/candidate/examcenter.xhtml">
<button id="j_id_51:j_id_66" name="j_id_51:j_id_66" type="submit">Start Test</button>
<input type="hidden" name="j_id_51_SUBMIT" value="1" />
<input type="hidden" name="jakarta.faces.ViewState" value="VS-MCQ" />
</form>
"""

CODE_RESUME_INSTRUCTIONS_HTML = """
<form id="j_id_3i" method="post" action="/faces/candidate/testhome.xhtml">
<button id="j_id_3i:j_id_res" type="submit">RESUME TEST</button>
<input type="hidden" name="jakarta.faces.ViewState" value="VS-RES" />
</form>
"""


def landing_html(program_id: int, title: str, view_state: str = "VS-LAND") -> str:
    return f"""
<form id="code" name="code" method="post" action="/faces/candidate/codetest.xhtml">
<div class="ui label circular">ProgramID- {program_id}</div>
<div class="ui label">{title}</div>
<p>Write a program to solve the challenge.</p>
<div class="ui label">Max Execution Time Limit: 50 millisecs</div>
<img id="j_id_2r" src="data:image/png;base64,{PNG_B64}" alt="" />
<input id="capval" name="capval" type="text" />
<button id="proceedbtn" name="proceedbtn" type="submit">Proceed</button>
<button id="mp1" name="mp1" type="submit" style="display:none">OnBlur</button>
<input id="confirmstr" name="confirmstr" type="text" />
<input type="hidden" name="code_SUBMIT" value="1" />
<input type="hidden" name="jakarta.faces.ViewState" value="{view_state}" />
</form>
"""


def editor_html(
    code_field: str, save_btn: str, run_btn: str, view_state: str = "VS-EDITOR"
) -> str:
    return f"""
<form id="code" name="code" method="post" action="/faces/candidate/codetest.xhtml">
<select id="langs_input" name="langs_input">
<option value="1">Java 21.0</option>
<option value="7" selected="selected">Python3 ( 3.12)</option>
</select>
<div id="codediv"><textarea id="{code_field}" name="{code_field}" class="ui-inputtextarea" style="display:none">#Your code below</textarea></div>
<button id="j_id_1w" name="j_id_1w" type="button">Unsolved Programs</button>
<button id="{save_btn}" name="{save_btn}" type="submit" onclick="PrimeFaces.bcn(this,event,[function(event){{cs();}},function(event){{PrimeFaces.ab({{s:&quot;{save_btn}&quot;,f:&quot;code&quot;,p:&quot;{code_field},{save_btn}&quot;,u:&quot;srmsg&quot;}});return false;}}]);"><span>Save</span></button>
<button id="{run_btn}" name="{run_btn}" type="submit" onclick="PrimeFaces.bcn(this,event,[function(event){{oncompile();}},function(event){{PrimeFaces.ab({{s:&quot;{run_btn}&quot;,f:&quot;code&quot;,p:&quot;{code_field},langs,customtcpanel,{run_btn}&quot;,u:&quot;progresspanel,srmsg&quot;}});return false;}}]);"><span>Run</span></button>
<input id="confirmstr" name="confirmstr" type="text" />
<input type="hidden" name="code_SUBMIT" value="1" />
<input type="hidden" name="jakarta.faces.ViewState" value="{view_state}" />
</form>
"""


def save_xml(view_state: str = "VS-SAVE") -> str:
    return partial_xml({
        "srmsg": "Information / Save successful for the program",
        "j_id__v_0:jakarta.faces.ViewState:1": view_state,
    })


def success_xml(next_btn: str, view_state: str = "VS-RUN") -> str:
    progress = (
        "Great! Your code has passed. SUCCESS Congratulations! "
        "Your Code has passed."
        f'<button id="{next_btn}" name="{next_btn}" type="submit">'
        "Proceed Next</button>"
    )
    return partial_xml({
        "progresspanel": progress,
        "j_id__v_0:jakarta.faces.ViewState:1": view_state,
    })


CODE_COMPLETE_HTML = """
<div>You have successfully completed the test.</div>
"""
