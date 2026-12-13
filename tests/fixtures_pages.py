"""Trimmed real-markup fixtures: levels / categories / tracks / sets pages."""

LEVELS_HTML = """
<div class="ui raised card sr"><div class="content"><div class="header">Level 1</div></div>
<div class="extra content"><a class="ui button" href="/faces/candidate/lev1.xhtml">View</a></div></div>
<div class="ui raised card sr"><div class="content"><div class="header">Level 2</div></div>
<div class="extra content"><a class="ui button" href="/faces/candidate/codeprogramgroup.xhtml?gt=CODETRACK&amp;lev=2">View</a></div></div>
<div class="ui raised card sr"><div class="content"><div class="header">Prime</div></div>
<div class="extra content"><a class="ui button" href="/faces/candidate/codeprogramgroup.xhtml?gt=CODETRACK&amp;lev=100">View</a></div></div>
<div class="ui raised card sr"><div class="content"><div class="header">LACS</div></div>
<div class="extra content"><a class="ui button" href="/faces/candidate/webinarcodetrack.xhtml">View</a></div></div>
"""

CATEGORIES_HTML = """
<form id="pkglistform" method="post" action="/faces/candidate/codeprogramgroup.xhtml">
<div id="pkglistform:cttbl:0:j_id_3u" class="ui-card ui-widget">
  <div class="ui header black">KICKSTART for ABSOLUTE Beginner <span class="ui label circular violet">Standard</span></div>
  <p>Contains 100+ KickStart track programs with Solution.</p>
  <button id="pkglistform:cttbl:0:j_id_41" name="pkglistform:cttbl:0:j_id_41" type="submit"><span>Show</span></button>
</div>
<div id="pkglistform:cttbl:1:j_id_3u" class="ui-card ui-widget">
  <div class="ui header black">Strings</div>
  <p>String programs.</p>
  <button id="pkglistform:cttbl:1:j_id_41" name="pkglistform:cttbl:1:j_id_41" type="submit"><span>Show</span></button>
</div>
<input type="hidden" name="pkglistform_SUBMIT" value="1">
<input type="hidden" name="jakarta.faces.ViewState" value="VS-CAT">
</form>
"""

TRACKS_HTML = """
<form id="pkglistform" method="post" action="/faces/candidate/codeprogramgroup.xhtml">
<div id="pkglistform:j_id_49:0:j_id_4a" class="ui-card ui-widget">
  <div class="ui header black">KICKSTART (Code Solution)</div>
  <p>This track contains 100 very easy level programs.</p>
  <button id="pkglistform:j_id_49:0:j_id_4h" name="pkglistform:j_id_49:0:j_id_4h" type="submit"><span>Show</span></button>
</div>
<div id="pkglistform:j_id_49:1:j_id_4a" class="ui-card ui-widget">
  <div class="ui header black">Recursion</div>
  <p>Contains programs related to Recursion.</p>
  <button id="pkglistform:j_id_49:1:j_id_4h" name="pkglistform:j_id_49:1:j_id_4h" type="submit"><span>Show</span></button>
</div>
<input type="hidden" name="pkglistform_SUBMIT" value="1">
<input type="hidden" name="jakarta.faces.ViewState" value="VS-TRACK">
</form>
"""

SETS_HTML = """
<form id="codetracks" method="post" action="/faces/candidate/codeprogram.xhtml">
<div id="cttbl:0:j_id_4s" class="ui-card ui-widget">
  <b>KICKSTART PLUS RECURSION - 001</b><br>
  Language: <span class="ui label circular orange">C</span><br>
  Challenges Count: <span class="ui label circular">5</span><br>
  <button id="cttbl:0:j_id_4u" name="cttbl:0:j_id_4u" type="submit"><span>View</span></button>
</div>
<input type="hidden" name="codetracks_SUBMIT" value="1">
<input type="hidden" name="jakarta.faces.ViewState" value="VS-SET">
</form>
"""
