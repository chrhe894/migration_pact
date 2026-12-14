"""HTML helpers and the look of the demo. Every dynamic value goes through e() (escaping)."""
from __future__ import annotations

from datetime import datetime
from html import escape
from urllib.parse import urlencode

CSS = """
:root { --blue:#1f4e79; --blue2:#2e75b6; --bg:#f4f6f9; --line:#d9dee5; --text:#1d2733; --muted:#5b6b7c;
        --green:#2e7d32; --orange:#e08600; --red:#c62828; --grey:#8a96a3; }
* { box-sizing: border-box; }
body { margin:0; font-family: "Segoe UI", Arial, sans-serif; font-size:14px; color:var(--text); background:var(--bg); }
a { color: var(--blue2); text-decoration:none; } a:hover { text-decoration:underline; }
header { background:var(--blue); color:#fff; padding:10px 20px; display:flex; align-items:center; gap:24px; flex-wrap:wrap; }
header h1 { font-size:17px; margin:0; font-weight:600; }
header .proto { background:#ffd54f; color:#5d4300; font-size:11px; padding:2px 6px; border-radius:3px; margin-left:8px; }
.clock { margin-left:auto; display:flex; align-items:center; gap:8px; flex-wrap:wrap; }
.clock .now { font-size:15px; font-weight:600; background:rgba(255,255,255,.12); padding:4px 10px; border-radius:4px; }
.clock form { display:inline; margin:0; }
.clock button, .clock input { font-size:12px; }
nav { background:#fff; border-bottom:1px solid var(--line); padding:0 20px; display:flex; gap:2px; }
nav a { padding:10px 14px; color:var(--text); border-bottom:3px solid transparent; }
nav a.active { border-bottom-color: var(--blue2); font-weight:600; }
main { padding:18px 20px 40px; max-width:1400px; }
h2 { font-size:19px; margin:4px 0 14px; } h3 { font-size:15px; margin:18px 0 8px; }
.grid { display:grid; grid-template-columns: 2fr 1fr; gap:18px; } @media (max-width: 1000px) { .grid { grid-template-columns: 1fr; } }
.card { background:#fff; border:1px solid var(--line); border-radius:6px; padding:14px 16px; margin-bottom:16px; }
.cards { display:flex; gap:12px; flex-wrap:wrap; margin-bottom:16px; }
.kpi { background:#fff; border:1px solid var(--line); border-radius:6px; padding:12px 16px; min-width:150px; }
.kpi .n { font-size:26px; font-weight:600; } .kpi .l { color:var(--muted); font-size:12px; }
.kpi.warn .n { color:var(--orange); } .kpi.bad .n { color:var(--red); } .kpi.ok .n { color:var(--green); }
table { border-collapse:collapse; width:100%; background:#fff; }
th, td { text-align:left; padding:6px 8px; border-bottom:1px solid var(--line); vertical-align:top; }
th { background:#eef2f6; font-weight:600; font-size:12px; color:#33414f; white-space:nowrap; }
tr:hover td { background:#fafbfd; }
.muted { color:var(--muted); } .small { font-size:12px; } .code { font-family: Consolas, monospace; font-size:12px; color:#455565; }
.badge { display:inline-block; padding:1px 7px; border-radius:10px; font-size:11px; font-weight:600; white-space:nowrap; }
.l-NORMAL { background:#e6f4ea; color:var(--green); } .l-WARNING { background:#fff3e0; color:var(--orange); }
.l-EXPIRED { background:#fdecea; color:var(--red); } .l-none { background:#eceff1; color:var(--grey); }
.s { background:#e8eef6; color:#2b4a6b; } .flag { background:#ede7f6; color:#4527a0; }
.unknown { background:#fff8e1; color:#8d6e00; border:1px dashed #d4a800; }
.flash { padding:10px 14px; border-radius:5px; margin-bottom:14px; } .flash.ok { background:#e6f4ea; } .flash.err { background:#fdecea; }
form.inline { display:inline; } label { display:block; font-size:12px; color:var(--muted); margin:8px 0 3px; }
input[type=text], input[type=number], input[type=datetime-local], select, textarea { font:inherit; padding:5px 7px; border:1px solid #b8c2cc; border-radius:4px; background:#fff; }
input[type=text], select, textarea { min-width:220px; max-width:100%; } textarea { width:100%; min-height:60px; }
.card { overflow-x:auto; } td select, td input[type=text] { min-width:120px; width:100%; } td input[type=number] { width:56px; }
.card select { max-width:100%; } .grid > div { min-width:0; } .card form > select { width:100%; } .nw, a[href^="/individ/"] { white-space:nowrap; }
.tl .more { position:absolute; right:2px; top:3px; font-size:11px; color:#2e7d32; font-weight:600; }
button, .btn { font:inherit; padding:5px 12px; border:1px solid var(--blue2); background:var(--blue2); color:#fff; border-radius:4px; cursor:pointer; }
button.secondary, .btn.secondary { background:#fff; color:var(--blue2); }
button.danger { background:#fff; color:var(--red); border-color:var(--red); }
.row { display:flex; gap:14px; flex-wrap:wrap; align-items:flex-end; } .row > div { min-width:180px; }
.tl { position:relative; height:22px; background:#f1f4f8; border-radius:3px; margin:2px 0; }
.tl .bar { position:absolute; top:4px; height:14px; border-radius:3px; opacity:.9; }
.tl .now { position:absolute; top:0; bottom:0; width:2px; background:#c62828; }
.tl .warn { position:absolute; top:2px; height:18px; width:2px; background:var(--orange); }
.b-RUNNING { background:#66bb6a; } .b-WARNING { background:#ffa726; } .b-SHADOWED { background:#a5d6a7; }
.b-PENDING { background:#cfd8dc; } .b-FROZEN { background:#90caf9; } .b-OVERDUE, .b-EXPIRED, .b-CONSEQUENCE_PENDING { background:#ef5350; }
.b-MET { background:#2e7d32; } .b-MET_LATE { background:#8d6e63; } .b-other { background:#b0bec5; }
.axis { display:flex; justify-content:space-between; font-size:11px; color:var(--muted); }
details summary { cursor:pointer; color:var(--blue2); } .steps li { margin:2px 0; }
.chart { display:flex; align-items:flex-end; gap:2px; height:140px; border-bottom:1px solid var(--line); }
.chart .col { flex:1; display:flex; flex-direction:column-reverse; min-width:6px; }
.chart .seg { width:100%; } .legend span { margin-right:12px; font-size:12px; }
.legend i { display:inline-block; width:10px; height:10px; margin-right:4px; border-radius:2px; }
.sys { border-left:4px solid var(--blue2); } .err { color:var(--red); }
footer { color:var(--muted); font-size:12px; padding:10px 20px; }
"""

NAV = [("/", "Översikt"), ("/frister", "Frister"), ("/individer", "Individer"), ("/ny", "Ny frist"),
       ("/mallar", "Mallar"), ("/statistik", "Statistik"), ("/system", "Anslutna system"), ("/om", "Om")]
WEEKDAYS = ["mån", "tis", "ons", "tor", "fre", "lör", "sön"]


def e(x) -> str:
    return "" if x is None else escape(str(x), quote=True)


def url(path: str, **q) -> str:
    q = {k: v for k, v in q.items() if v not in (None, "")}
    return path + ("?" + urlencode(q) if q else "")


def dt(text, with_day: bool = False) -> str:
    """'2027-03-16 23:59:59' → '2027-03-16' (end of day), otherwise date and time."""
    if not text:
        return "—"
    t = datetime.fromisoformat(str(text))
    day = f"{WEEKDAYS[t.weekday()]} " if with_day else ""
    if t.hour == 23 and t.minute == 59:
        return f"{day}{t:%Y-%m-%d}"
    return f"{day}{t:%Y-%m-%d %H:%M}"


def when(text) -> str:
    """A time that does not wrap."""
    return f'<span class="nw">{e(dt(text))}</span>'


def remaining(end, now: datetime) -> str:
    if not end:
        return "—"
    delta = datetime.fromisoformat(str(end)) - now
    s = delta.total_seconds()
    sign = "−" if s < 0 else ""
    s = abs(s)
    if s < 86400:
        return f"{sign}{int(s // 3600)} tim"
    days = int(s // 86400)
    if days < 60:
        return f"{sign}{days} dagar" if days != 1 else f"{sign}1 dag"
    return f"{sign}{days // 30} mån"


def level(code, lab) -> str:
    if not code:
        return '<span class="badge l-none">—</span>'
    return f'<span class="badge l-{e(code)}">{e(lab.enum("level", code))}</span>'


def status(code, lab) -> str:
    return f'<span class="badge s">{e(lab.enum("status", code))}</span>'


def flags(codes, lab) -> str:
    return " ".join(f'<span class="badge flag">{e(lab.enum("flag", f))}</span>' for f in codes or [])


def labelled(text, code) -> str:
    """A text with its id. An id without a text is marked as unknown."""
    if text:
        return f'{e(text)} <span class="code">{e(code)}</span>'
    return f'<span class="badge unknown" title="Id:t finns inte i katalogen">{e(code)} · okänt id</span>'


def options(items, selected=None, empty: str | None = None) -> str:
    out = [f'<option value="">{e(empty)}</option>'] if empty is not None else []
    sel = set(selected) if isinstance(selected, (list, set, tuple)) else {selected}
    for value, text in items:
        out.append(f'<option value="{e(value)}"{" selected" if value in sel else ""}>{e(text)}</option>')
    return "".join(out)


def page(title: str, body: str, *, active: str, now: datetime, flash: tuple | None = None) -> str:
    nav = "".join(f'<a href="{href}" class="{"active" if href == active else ""}">{e(text)}</a>' for href, text in NAV)
    msg = ""
    if flash and flash[1]:
        msg = f'<div class="flash {e(flash[0])}">{e(flash[1])}</div>'
    clock = f"""
    <div class="clock">
      <span class="now" title="Systemtid">⏱ {e(dt(now.isoformat(sep=" "), True))}</span>
      <form method="post" action="/tid"><input type="hidden" name="hours" value="1"><button class="secondary">+1 tim</button></form>
      <form method="post" action="/tid"><input type="hidden" name="days" value="1"><button class="secondary">+1 dag</button></form>
      <form method="post" action="/tid"><input type="hidden" name="days" value="7"><button class="secondary">+1 vecka</button></form>
      <form method="post" action="/tid"><input type="hidden" name="days" value="30"><button class="secondary">+30 dagar</button></form>
      <form method="post" action="/tid"><input type="datetime-local" name="to" value="{now:%Y-%m-%dT%H:%M}"><button class="secondary">Gå till</button></form>
      <form method="post" action="/aterstall" onsubmit="return confirm('Återställa till startläget? Allt som har registrerats tas bort.')"><button class="danger">Återställ</button></form>
    </div>"""
    return f"""<!doctype html><html lang="sv"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{e(title)} · Tidsfrister</title>
<style>{CSS}</style></head><body>
<header><h1>Tidsfristtjänsten</h1>{clock}</header>
<nav>{nav}</nav><main>{msg}<h2>{e(title)}</h2>{body}</main>
</body></html>"""


def table(head: list[str], rows: list[list[str]], empty: str = "Inga rader") -> str:
    if not rows:
        return f'<p class="muted">{e(empty)}</p>'
    th = "".join(f"<th>{h}</th>" for h in head)
    trs = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table>"
