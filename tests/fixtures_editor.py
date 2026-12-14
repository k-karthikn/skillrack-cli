"""Trimmed real-markup editor fixtures (free + multifib shapes)."""

FREE_EDITOR_HTML = """
<form id="code" method="post" action="/faces/candidate/codeprogram.xhtml">
<button id="j_id_62" name="j_id_62" type="submit"><span>Back To Challenges List</span></button>
<textarea id="txtCode" name="txtCode">#include &lt;stdio.h&gt;
int main(){}</textarea>
<select id="langs_input" name="langs_input">
<option value="2" selected="selected">C ( gcc 8.x)</option>
<option value="9">CPP23</option>
<option value="1">Java</option>
<option value="7">Python3</option>
</select>
<input id="customtc_input" name="customtc_input" type="checkbox">
<button id="j_id_bf" name="j_id_bf" type="submit" onclick="PrimeFaces.ab({s:&quot;j_id_bf&quot;,f:&quot;code&quot;,p:&quot;txtCode j_id_bf&quot;,u:&quot;srmsg&quot;});"><span>Save</span></button>
<button id="j_id_bg" name="j_id_bg" type="submit" onclick="PrimeFaces.ab({s:&quot;j_id_bg&quot;,f:&quot;code&quot;,p:&quot;txtCode langs customtcpanel j_id_bg&quot;,u:&quot;progresspanel srmsg&quot;});"><span>Run</span></button>
<div id="solndiv" style="display:none">
<div id="solnC"><pre><code>#include&lt;stdio.h&gt;
int main(){printf("x");}</code></pre></div>
<div id="solnPython3"><pre><code>print(1)</code></pre></div>
</div>
<input type="hidden" name="code_SUBMIT" value="1">
<input type="hidden" name="jakarta.faces.ViewState" value="VS-FREE">
</form>
"""

MULTIFIB_EDITOR_HTML = """
<form id="code" method="post" action="/faces/candidate/codeprogram.xhtml">
<button id="j_id_62" name="j_id_62" type="submit"><span>Back To Challenges List</span></button>
<select id="langs_input" name="langs_input">
<option value="2" selected="selected">C ( gcc 8.x)</option>
</select>
<div id="multifibpanel">
<pre>#include &lt;stdio.h&gt;</pre>
<input id="j_id_8c:0:j_id_8e" name="j_id_8c:0:j_id_8e" type="text" size="5">
<pre>print1ToN(</pre>
<input id="j_id_8c:1:j_id_8e" name="j_id_8c:1:j_id_8e" type="text" size="5">
<pre>) { if(</pre>
<input id="j_id_8c:2:j_id_8e" name="j_id_8c:2:j_id_8e" type="text" size="5">
<pre>) { print1ToN(</pre>
<input id="j_id_8c:3:j_id_8e" name="j_id_8c:3:j_id_8e" type="text" size="5">
<pre>); printf("%d ", N); } }</pre>
<pre>int main(){ int N; scanf("%d",&amp;N); print1ToN(</pre>
<input id="j_id_8c:4:j_id_8e" name="j_id_8c:4:j_id_8e" type="text" size="5">
<pre>); return 0; }</pre>
</div>
<input id="customtc_input" name="customtc_input" type="checkbox">
<button id="j_id_bj" name="j_id_bj" type="submit" onclick="PrimeFaces.bcn(this,event,[function(event){hideBtns();},function(event){PrimeFaces.ab({s:&quot;j_id_bj&quot;,f:&quot;code&quot;,p:&quot;codeeditorpanel,j_id_bj&quot;,u:&quot;progresspanel,srmsg&quot;});return false;}]);"><span>Run</span></button>
<input type="hidden" name="code_SUBMIT" value="1">
<input type="hidden" name="jakarta.faces.ViewState" value="VS-MULTI">
</form>
"""
