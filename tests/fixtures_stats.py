"""Synthetic report-page fixtures (fake names/values only)."""

MCQ_LIST_HTML = """
<form id="exam" method="post" action="/faces/candidate/reportcenter.xhtml">
<input type="hidden" name="exam_SUBMIT" value="1">
<input type="hidden" name="jakarta.faces.ViewState" value="VS-MCQ">
<table><tbody id="exam:tbl_data">
<tr data-ri="0"><td>FAKE TEST ONE | REFID: 111 | <a id="exam:tbl:0:j_id_40">View</a></td>
<td>100 %</td><td>1-Jan-2026 10:00</td></tr>
<tr data-ri="1"><td>FAKE TEST TWO | REFID: 222 | <a id="exam:tbl:1:j_id_40">View</a></td>
<td>96 %</td><td>2-Jan-2026 11:00</td></tr>
</tbody></table></form>
"""

MCQ_DETAIL_HTML = """
<div>FAKE TEST ONE</div>
<div>Total TIme: 40 mins</div>
<div>Scored Date/Time: 1-Jan-2026 10:00</div>
<div>Percentage Score 100 %</div>
<div>EXCELLENT, Keep it Up.</div>
<table><tbody id="exam:qlist_tbl_data">
<tr><td>Q1) 30 secs</td><td>1/1</td><td>(REF=999) : What is 2+2?</td><td>4</td><td>View Solution</td><td>Difficulty Info</td></tr>
</tbody></table>
"""

CODE_FORM_HTML = """
<form id="j_id_3i" method="post" action="/faces/candidate/codereportcenter.xhtml">
<input type="hidden" name="j_id_3i_SUBMIT" value="1">
<input type="hidden" name="jakarta.faces.ViewState" value="VS-CODE">
</form>
"""

CODE_PAGE_HTML = (
    CODE_FORM_HTML
    + """
<div>FAKE CODE TEST (ScheduleId- 123)(Id-456)</div>
<div>1-Jan-2026 08:00</div><div>to</div><div>1-Jan-2026 16:00</div>
<button id="tbl:0:j_id_3y" name="tbl:0:j_id_3y" type="submit">View</button>
"""
)

CODE_SUMMARY_HTML = """
<div id="j_id_47" class="ui-outputpanel ui-widget"><table class="ui-noborder">
<tbody><tr><td>FAKE NAME</td>
<td>Total Challenges: <span>5</span></td>
<td>Solved: <span>5</span></td>
<td>Points: <span>50</span></td>
<td>Resume Count: <span>1</span></td></tr></tbody></table></div>
"""

CODE_SUMMARY_COMMA_HTML = """
<div id="j_id_47" class="ui-outputpanel ui-widget"><table class="ui-noborder">
<tbody><tr><td>FAKE NAME</td>
<td>Total Challenges: <span>2,4</span></td>
<td>Solved: <span>1</span></td>
<td>Points: <span>18</span></td>
<td>Resume Count: <span>1</span></td></tr></tbody></table></div>
"""

SCORE_HTML = """
<div>Previous Analysis at: 01-Jan-2026 10:00</div>
<div>Topic Analysis</div>
<div>Topic A</div><div>Correct = 10</div><div>Wrong = 2</div>
<div>Sub-Topic Analysis - Topic A</div>
<div>Sub One</div><div>Correct = 5</div><div>Wrong = 1</div><div>STRONG</div>
"""

TIME_HTML = """
<form id="report" method="post" action="/faces/candidate/timeanalysis.xhtml">
<input type="hidden" name="report_SUBMIT" value="1">
<input type="hidden" name="jakarta.faces.ViewState" value="VS-TIME">
</form>
<table><tbody id="report:timeconsumingqnstbl_data">
<tr><td>Fake question text?</td><td>9 mins 44 secs</td><td>Topic A</td><td>Sub One</td></tr>
</tbody></table>
"""
