"""Trimmed real-markup fixtures: tutorial course + lesson pages."""

from tests.fixtures_detail import PNG_B64

COURSE_HTML = """
<form id="codetracks" method="post" action="/faces/candidate/tutorprogram.xhtml">
<table>
<tr><td><b>J-H001 Primitive Data Types</b><br><br>
Language: <span class="ui label circular violet">Java</span><br><br>
Units: <span class="ui label circular orange">3</span><br><br>
<button id="j_id_4i:cttbl:0:j_id_4q" name="j_id_4i:cttbl:0:j_id_4q" type="submit"><span>View</span></button>
</td></tr>
<tr><td><b>J-H000 Intro</b><br><br>
Language: <span class="ui label circular violet">Java</span><br><br>
Units: <span class="ui label circular orange">2</span><br><br>
<button id="j_id_4i:completedtbl:0:j_id_4z" name="j_id_4i:completedtbl:0:j_id_4z" type="submit"><span>View</span></button>
</td></tr>
</table>
<input type="hidden" name="codetracks_SUBMIT" value="1">
<input type="hidden" name="jakarta.faces.ViewState" value="VS-COURSE">
</form>
"""

LESSON_GATE_HTML = f"""
<form id="code" method="post" action="/faces/candidate/tutorprogram.xhtml">
<div id="j_id_6l" class="ui-card ui-widget">
<div class="ui label circular">ProgramID- 1626</div>
<div class="ui label">Primitive Data Types - char</div>
<p>Declare a char variable called gender and assign the value M to it.</p>
<pre>public class Hello {{
public static void main(String[] args) {{
char letter = 'J';
System.out.println(letter);
}}
}}</pre>
<div class="ui label">Max Execution Time Limit: 5000 millisecs</div>
</div>
<img id="j_id_75" src="data:image/png;base64,{PNG_B64}">
<input name="capval" type="text" value="">
<button id="proceedbtn" name="proceedbtn" type="submit">Proceed</button>
<input type="hidden" name="code_SUBMIT" value="1">
<input type="hidden" name="jakarta.faces.ViewState" value="VS-GATE">
</form>
"""

SUMMARY_HTML = """
<form id="code" method="post" action="/faces/candidate/tutorprogramsummary.xhtml">
<select id="j_id_3o_input" name="j_id_3o_input">
<option value="u1" selected="selected">Printing output</option>
<option value="u2">Variables</option>
</select>
<textarea id="txtCode" name="txtCode">System.out.println("hi");</textarea>
<p>Print the message.</p><p>Hint: use println.</p>
<div>Ambiance Chaos Cobalt Monokai Tomorrow Twilight Chrome XCode SQLServer</div>
<div>ONLY VIEW MODE</div>
<input type="hidden" name="code_SUBMIT" value="1">
<input type="hidden" name="jakarta.faces.ViewState" value="VS-SUM">
</form>
"""
