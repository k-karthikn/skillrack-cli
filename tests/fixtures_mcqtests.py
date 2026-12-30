"""Representative MCQ self-schedule HTML (shape live-verified 2026-12-25)."""

from __future__ import annotations

VS = "TEST_VS1"


def _card(row: int, title: str, level: str, mins: int, desc: str) -> str:
    return f"""
    <div id="j_id_3w:j_id_3x:{row}:j_id_40" class="ui-card ui-widget">
      <div class="ui-card-body">
        <div class="ui-card-title">{title}</div>
        <div class="ui-card-content">
          Level: <span class="ui-badge"><span class="ui-badge-label">{level}</span></span>
          Duration: <span class="ui-badge"><span class="ui-badge-label">{mins} mins</span></span>
          <br/>{desc}<br/>
          <button id="j_id_3w:j_id_3x:{row}:j_id_49" name="j_id_3w:j_id_3x:{row}:j_id_49"
                  type="submit"><span class="ui-button-text ui-c">Schedule</span></button>
        </div>
      </div>
    </div>"""


def catalog_page(
    cards: list[tuple[int, str, str, int, str]], rows: int = 5, total: int = 10
) -> str:
    body = "".join(_card(*card) for card in cards)
    return f"""<html><body>
    <form id="j_id_3k" name="j_id_3k" method="post" action="/faces/candidate/selfschedule.xhtml">
      <input id="j_id_3k:options:0" name="j_id_3k:options" type="radio" value="u"/>
      <input id="j_id_3k:options:1" name="j_id_3k:options" type="radio" value="f" checked="checked"/>
      <button id="j_id_3k:j_id_3u" name="j_id_3k:j_id_3u" type="submit">Show Tests</button>
      <input type="hidden" name="j_id_3k_SUBMIT" value="1"/>
      <input type="hidden" name="jakarta.faces.ViewState" value="{VS}"/>
    </form>
    <form id="j_id_3w" name="j_id_3w" method="post" action="/faces/candidate/selfschedule.xhtml">
      <div id="j_id_3w:j_id_3x" class="ui-datagrid ui-widget">
        <div class="ui-datagrid-content">{body}</div>
      </div>
      <script>PrimeFaces.cw("DataGrid","widget_j_id_3w_j_id_3x",
        {{id:"j_id_3w:j_id_3x",paginator:{{rows:{rows},rowCount:{total},page:0}}}});</script>
      <input type="hidden" name="j_id_3w_SUBMIT" value="1"/>
      <input type="hidden" name="jakarta.faces.ViewState" value="{VS}"/>
    </form>
    </body></html>"""


CATALOG_P1 = catalog_page(
    [
        (
            0,
            "CHAIN RULE - 001",
            "Easy",
            10,
            "Contains 10 questions related to Chain Rule",
        ),
        (
            1,
            "PARA JUMBLES-FL-001",
            "Moderate",
            10,
            "Contains 10 questions related to Para Jumbles",
        ),
    ],
    rows=2,
    total=4,
)

CATALOG_P2 = catalog_page(
    [
        (
            2,
            "SPOT THE ERROR-FL-001",
            "Easy",
            10,
            "Contains 10 questions related to Spot the error",
        ),
        (
            3,
            "BLOOD RELATIONSHIP-FL-001",
            "Moderate",
            10,
            "Contains 10 questions related to Blood Relations",
        ),
    ],
    rows=2,
    total=4,
)

MCQ_INSTRUCTIONS_HTML = """
<div>Test Instructions: CHAIN RULE - 001</div>
<table><tbody>
<tr><td>Duration</td><td>10 minutes</td></tr>
<tr><td>Negative Marking</td><td>No</td></tr>
<tr><td>Section Wise Cut-Off</td><td>No</td></tr>
</tbody></table>
<form id="z9" method="post" action="/faces/candidate/examcenter.xhtml">
<input id="z9:t1" type="checkbox" />
<button id="z9:start" type="submit">Start Test</button>
<input type="hidden" name="z9_SUBMIT" value="1" />
<input type="hidden" name="jakarta.faces.ViewState" value="VS-MCQ" />
</form>
"""

MCQ_TERMS_HTML = """
<form id="chrome" method="post" action="/faces/ui/profile.xhtml">
<input type="hidden" name="jakarta.faces.ViewState" value="VS-CHROME" />
</form>
<form id="j_id_51" method="post" action="/faces/candidate/examcenter.xhtml">
<div id="j_id_51:j_id_60" class="ui-selectbooleanbutton">
<input id="j_id_51:j_id_60_input" name="j_id_51:j_id_60_input" type="checkbox"
onchange="PrimeFaces.ab({s:&quot;j_id_51:j_id_60&quot;,e:&quot;valueChange&quot;,f:&quot;j_id_51&quot;,p:&quot;j_id_51:j_id_60&quot;,u:&quot;j_id_51:startbtn&quot;});" />
</div>
<input type="hidden" name="j_id_51_SUBMIT" value="1" />
<input type="hidden" name="jakarta.faces.ViewState" value="VS-TERMS" />
</form>
"""

MCQ_EXAM_HTML = """
<form id="exam" method="post" action="/faces/candidate/takeexamskillrack.xhtml">
<div>Time Left: 09:41:22</div>
<a class="ui-paginator-page">1</a><a class="ui-paginator-page">2</a>
<input id="confirmstr" name="confirmstr" type="text" />
<input type="hidden" name="exam_SUBMIT" value="1" />
<input type="hidden" name="jakarta.faces.ViewState" value="VS-EXAM" />
<table id="qlisttbl"><tbody>
<tr data-ri="0">
<td><span id="qlist_tbl:0:name"><span>Q1)</span> What is 2+2?</span>
<span id="qlist_tbl:0:weightage">1.0 marks</span></td>
<td><input id="qlist_tbl:0:opt:0" name="qlist_tbl:0:SelAnswerRadiobox"
type="radio" value="101" /><label for="qlist_tbl:0:opt:0">3</label>
<input id="qlist_tbl:0:opt:1" name="qlist_tbl:0:SelAnswerRadiobox"
type="radio" value="102" /><label for="qlist_tbl:0:opt:1">4</label></td>
<td><button id="qlist_tbl:0:clear">Clear</button></td>
</tr>
</tbody></table>
<script>PrimeFaces.cw("DataTable","qlisttbl",{id:"qlisttbl"});</script>
</form>
"""

MCQ_END_HTML = """
<form id="exam" method="post" action="/faces/candidate/takeexamskillrack.xhtml">
<a id="j_id_1i" href="#" onclick="PF('endmodal').show();PrimeFaces.ab({s:&quot;j_id_1i&quot;,f:&quot;exam&quot;,p:&quot;j_id_1i&quot;,u:&quot;submitbtnpanel&quot;});return false;"><span>End Test</span></a>
<input id="confirmstr" name="confirmstr" type="text" />
<button id="j_id_3j" type="submit" onclick="PrimeFaces.ab({s:&quot;j_id_3j&quot;,f:&quot;exam&quot;,p:&quot;confirmstr,j_id_3j&quot;,u:&quot;submitbtnpanel,msg2&quot;});return false;"><span>Proceed</span></button>
<input type="hidden" name="exam_SUBMIT" value="1" />
<input type="hidden" name="jakarta.faces.ViewState" value="VS-END" />
</form>
"""
