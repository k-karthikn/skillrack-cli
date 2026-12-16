"""Browser constants and injected JavaScript for watch page operations."""

from __future__ import annotations

PAGE_LOAD_TIMEOUT_MS = 60_000

CLICK_ID_JS = """(id) => {
  const el = document.getElementById(id);
  if (!el) return false;
  el.click();
  return true;
}"""

CLICK_NTH_JS = """([p, s, n]) => {
  const all = [...document.querySelectorAll('[id^="' + p + '"]')]
    .filter(e => e.id.endsWith(s));
  if (!all[n]) return false;
  all[n].click();
  return true;
}"""

CLICK_LEVEL_JS = """(n) => {
  const re = new RegExp('[?&]lev=' + n + '(&|$)');
  const a = [...document.querySelectorAll('a[href]')]
    .find(a => re.test(a.href));
  if (!a) return false;
  a.click();
  return true;
}"""

SHOW_CODE_JS = """(c) => {
  const t = document.querySelector('textarea[name=txtCode]');
  if (t) t.value = c;
  if (window.ace) for (const id of ['ctracktxtCode', 'ctutortxtCode']) {
    try { ace.edit(id).setValue(c, -1); } catch (e) {}
  }
}"""

SHOW_BLANKS_JS = """(vals) => {
  const inputs = document.querySelectorAll(
    '#multifibpanel input[type=text]');
  vals.forEach((v, i) => { if (inputs[i]) inputs[i].value = v; });
}"""
