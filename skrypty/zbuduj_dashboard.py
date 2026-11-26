import json, os, glob

SCR = os.path.dirname(os.path.abspath(__file__))
dest_dir = glob.glob(r"C:\Users\48519\Documents\Monika\WYK*ADY")[0]
OUT = os.path.join(dest_dir, "Asseco_Poland_dashboard.html")

page = open(os.path.join(SCR, "dashboard_szablon.html"), encoding="utf-8").read()
page = page.replace('<meta name="dash-one-writer">', "").replace("const reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: no-preference)').matches;", 'const reduce = false;')
d3 = open(os.path.join(SCR, "lib", "d3.min.js"), encoding="utf-8").read()
kw = json.load(open(os.path.join(SCR, "asseco_kwartalnie.json"), encoding="utf-8"))["rows"]
br = json.load(open(os.path.join(SCR, "asseco_biznesradar.json"), encoding="utf-8"))["rows"]
data = json.dumps({"kwartaly": kw, "biznesradar": br}, ensure_ascii=False).replace("</", "<\\/")

head = """<!doctype html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Asseco Poland Wyniki</title>
<style>
/* Układ: jedna kolumna, maks. 1180 px; grafit + żółty akcent (styl raportów CFO) */
:root {
  --color-fg: #1d1d1f; --color-fg-muted: #5f6064; --color-bg: #f6f6f4; --color-panel: #ffffff;
  --color-border-line: #e1e1dc; --color-ok: #1f7a3a; --color-warn: #a86b00; --color-bad: #b3261e;
  --c0: #262626; --c1: #e0aa00; --c2: #b5482e; --c3: #8c8c8c;
  --cds-chart-muted: #c9c9c4; --cds-chart-grid: #ececE8; --cds-chart-axis: #b9b9b3; --cds-chart-reference: #8f8f89;
  --cds-text-secondary: #5f6064; --cds-surface-popover: #ffffff; --cds-border: #d6d6d0; --cds-shadow-popover: 0 4px 16px rgba(0,0,0,.12);
  --font-anthropic-sans: "Segoe UI", Arial, Helvetica, sans-serif; --font-anthropic-serif: Georgia, "Times New Roman", serif;
  --cds-font-size-caption: 12px; --cds-font-size-body: 14px; --cds-font-size-heading: 17px; --cds-font-size-title: 30px; --cds-font-weight-medium: 600;
  --cds-gap-xs: 4px; --cds-gap-sm: 8px; --cds-gap-md: 12px; --cds-gap-lg: 20px; --cds-gap-xl: 32px;
  --cds-pad-sm: 6px; --cds-pad-md: 10px; --cds-pad-lg: 16px; --cds-radius: 6px; --accent: #ffd400;
}
@media (prefers-color-scheme: dark) { :root {
  --color-fg: #ececea; --color-fg-muted: #a5a6a2; --color-bg: #161616; --color-panel: #202020;
  --color-border-line: #333331; --color-ok: #5cc27a; --color-warn: #e0a640; --color-bad: #f07167;
  --c0: #e6e6e3; --c1: #ffd400; --c2: #f08a6c; --c3: #8f8f8a;
  --cds-chart-muted: #4a4a47; --cds-chart-grid: #2b2b29; --cds-chart-axis: #4f4f4c; --cds-chart-reference: #7b7b77;
  --cds-text-secondary: #a5a6a2; --cds-surface-popover: #262626; --cds-border: #3d3d3a; --cds-shadow-popover: 0 4px 16px rgba(0,0,0,.5);
  color-scheme: dark;
} }
html, body { margin: 0; background: var(--color-bg); color: var(--color-fg); font-family: var(--font-anthropic-sans); font-size: 14px; }
#dash-root { max-width: 1180px; margin: 0 auto; padding: 28px max(16px, env(safe-area-inset-left, 0px)) 48px max(16px, env(safe-area-inset-right, 0px)); }
#dash-root .as-head { border-top: 4px solid var(--accent); padding-top: 14px; }
.dash-select { font: inherit; color: var(--color-fg); background-color: var(--color-panel); border: 1px solid var(--color-border-line); border-radius: var(--cds-radius); padding: 6px 10px; }
.dash-select:focus-visible { outline: 2px solid var(--c1); outline-offset: 1px; }
.as-foot { margin-top: 32px; font-size: 12px; color: var(--color-fg-muted); }
</style>
<script>""" + d3 + """</script>
<script>
window.__DATA = """ + data + """;
window.dash = (function () {
  const calcs = {}, draws = {};
  const cs = getComputedStyle(document.documentElement);
  const api = {
    colors: ['var(--c0)', 'var(--c1)', 'var(--c2)', 'var(--c3)'],
    data(id) {
      if (calcs[id]) {
        const c = calcs[id];
        if (c.v === undefined) c.v = c.fn(...c.inputs.map((i) => api.data(i).data));
        return { status: 'ok', data: c.v };
      }
      return { status: 'ok', data: window.__DATA[id] || [] };
    },
    calc(id, o) { calcs[id] = o; },
    draw(name, fn) {
      if (fn) { draws[name] = fn; return; }
      document.querySelectorAll('[data-draw="' + name + '"]').forEach((el) => { try { draws[name](el); } catch (e) { console.error(name, e); } });
    },
    runAll() { Object.keys(draws).forEach((n) => api.draw(n)); },
    onData(fn) { fn(); },
  };
  return api;
})();
</script>
</head>
<body>
<div id="dash-root">
"""

foot = """
<p class="as-foot">Plik wygenerowany 22.11.2026 z pliku Dane źródłowe/Asseco_Poland_dane_finansowe_2025-2026.xlsx. Działa bez internetu.</p>
</div>
<script>
dash.runAll();
let __w = window.innerWidth, __t;
window.addEventListener('resize', () => { clearTimeout(__t); __t = setTimeout(() => { if (window.innerWidth !== __w) { __w = window.innerWidth; ['trend', 'zysk', 'bilans'].forEach((n) => dash.draw(n)); } }, 150); });
</script>
</body>
</html>
"""
open(OUT, "w", encoding="utf-8").write(head + page + foot)
print("saved", OUT, os.path.getsize(OUT))
