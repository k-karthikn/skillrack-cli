"""Synthetic manageprofile gate + change-password form fixtures."""

from __future__ import annotations

GATE_HTML = """
<html><body>
<form id="j_id_14" method="post" action="/faces/candidate/manageprofile.xhtml">
  <input type="hidden" name="jakarta.faces.ViewState" value="VS-NAV">
</form>
<form id="j_id_3i" method="post" action="/faces/candidate/manageprofile.xhtml">
  <input id="j_id_3i:j_id_3l" name="j_id_3i:j_id_3l" type="password"
         placeholder="Your Current Password">
  <button id="j_id_3i:j_id_3m" name="j_id_3i:j_id_3m" type="submit">Proceed</button>
  <input type="hidden" name="j_id_3i_SUBMIT" value="1">
  <input type="hidden" name="jakarta.faces.ViewState" value="VS-GATE">
</form>
</body></html>
"""

CHANGE_PASSWORD_HTML = """
<html><body>
<form id="j_id_14" method="post" action="/faces/candidate/manageprofile.xhtml">
  <input type="hidden" name="j_id_14_SUBMIT" value="1">
  <input type="hidden" name="jakarta.faces.ViewState" value="VS-NAV">
</form>
<div class="ui-card-body"><div class="ui-card-title">
    Change Password:
  </div><div class="ui-card-content">
  <form id="j_id_3u" name="j_id_3u" method="post"
        action="/faces/candidate/manageprofile.xhtml">
    <div id="j_id_3u:msg" class="ui-messages ui-widget" aria-live="polite"></div>
    <table class="padtbl"><tbody><tr><td>
      <input id="j_id_3u:j_id_3x" name="j_id_3u:j_id_3x" type="password"
             maxlength="25" placeholder="New Password">
    </td></tr><tr><td>
      <input id="j_id_3u:j_id_3y" name="j_id_3u:j_id_3y" type="password"
             maxlength="25" placeholder="Repeat New Password">
    </td></tr><tr><td>
      <button id="j_id_3u:j_id_3z" name="j_id_3u:j_id_3z"
              onclick="PrimeFaces.ab({s:&quot;j_id_3u:j_id_3z&quot;,f:&quot;j_id_3u&quot;,u:&quot;j_id_3u:msg&quot;});return false;"
              type="submit"><span>Change Password</span></button>
    </td></tr></tbody></table>
    <input type="hidden" name="j_id_3u_SUBMIT" value="1">
    <input type="hidden" name="jakarta.faces.ViewState"
           id="j_id__v_0:jakarta.faces.ViewState:2" value="VS-CHANGE">
  </form>
  </div></div>
<form id="j_id_42" method="post" action="/faces/candidate/manageprofile.xhtml">
  <input id="j_id_42:email" name="j_id_42:email" type="text"
         placeholder="Password Recovery Email" value="fake@example.com">
  <input type="hidden" name="j_id_42_SUBMIT" value="1">
  <input type="hidden" name="jakarta.faces.ViewState" value="VS-RECOVERY">
</form>
</body></html>
"""

SUCCESS_MESSAGE = (
    '<div class="ui-messages-info ui-corner-all" role="alert">'
    '<span class="ui-messages-info-icon"></span>'
    "<ul><li>Password Changed Successfully</li></ul></div>"
)

ERROR_MESSAGE = (
    '<div class="ui-messages-error ui-corner-all" role="alert">'
    '<span class="ui-messages-error-icon"></span>'
    "<ul><li>New Password and Repeat New Password do not match</li></ul></div>"
)
