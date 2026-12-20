"""Synthetic Team Medals fixtures (fake names/rolls)."""

MEDALS_PAGE_HTML = """
<html><body>
<form id="repute" method="post" action="/faces/ui/reputation.xhtml">
<input type="hidden" name="recompute_SUBMIT" value="1">
<input type="hidden" name="jakarta.faces.ViewState" value="VS-MEDALS">
</form>
<div class="ui cards">
<div class="ui card"><div class="ui label ribbon grey "> Your Medals </div>
<div class="orange statistic"><div class="value">1</div><div class="label">Gold</div></div>
<div class="grey statistic"><div class="value">2</div><div class="label">Silver</div></div>
<div class="brown statistic"><div class="value">95</div><div class="label">Bronze</div></div>
</div>
</div>
<div class="ui segment raised">
<div class="ui label ribbon violet "> Branch Medal Ranking </div>
<div class="ui cards">
<div class="ui card"><div class="content"><span class="ui label black">CSE</span></div>
<div class="orange statistic"><div class="value">0</div><div class="label">Gold</div></div>
<div class="grey statistic"><div class="value">0</div><div class="label">Silver</div></div>
<div class="brown statistic"><div class="value">100</div><div class="label">Bronze</div></div></div>
<div class="ui card"><div class="content"><span class="ui label black">IT</span></div>
<div class="orange statistic"><div class="value">0</div><div class="label">Gold</div></div>
<div class="grey statistic"><div class="value">0</div><div class="label">Silver</div></div>
<div class="brown statistic"><div class="value">5</div><div class="label">Bronze</div></div></div>
</div>
</div>
<div class="ui segment raised">
<div class="ui label ribbon violet "> Teams Medal Ranking </div>
<div class="ui cards">
<div class="ui card"><div class="content"><span class="ui label black">CSE B</span><span class="ui label grey circular">A/B</span></div>
<div class="orange statistic"><div class="value">0</div><div class="label">Gold</div></div>
<div class="grey statistic"><div class="value">0</div><div class="label">Silver</div></div>
<div class="brown statistic"><div class="value">7</div><div class="label">Bronze</div></div></div>
</div>
</div>
<script id="ssform:ssresulttbl_s">PrimeFaces.cw("DataTable","widget_ssform_ssresulttbl",{id:"ssform:ssresulttbl",paginator:{rows:5,rowCount:0}});</script>
<script id="rptbl_s">PrimeFaces.cw("DataTable","widget_rptbl",{id:"rptbl",paginator:{id:['rptbl_paginator_top'],rows:50,rowCount:962}});</script>
<input id="rptbl:j_id_44:filter" type="search">
<table id="rptbl"><tbody id="rptbl_data">
<tr data-ri="0"><td>NAME ONE
IT
111</td><td><table class="ui-noborder"><tbody><tr><td>0/10</td><td>44</td><td>0</td><td>0</td><td>1375</td></tr></tbody></table></td></tr>
<tr data-ri="1"><td>NAME TWO
CSE
222</td><td><table class="ui-noborder"><tbody><tr><td>0/10</td><td>32</td><td>1</td><td>2</td><td>999</td></tr></tbody></table></td></tr>
</tbody></table>
</body></html>
"""

MEDALS_PAGE2_FRAGMENT = (
    '<tr data-ri="2"><td>NAME THREE\nCSE\n333</td><td>'
    '<table class="ui-noborder"><tbody><tr>'
    '<td>0/10</td><td>10</td><td>1</td><td>1</td><td>500</td>'
    "</tr></tbody></table></td></tr>"
)
