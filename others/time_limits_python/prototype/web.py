"""A small web server for the demo. Standard library only. Listens on 127.0.0.1 only.

Every page reads the service (Service) the same way a real user interface would read the HTTP API.
Commands from the forms are sent as the client handlaggare. A preview runs the command on a
rebuilt copy of the case and saves nothing.
"""
from __future__ import annotations

import json
import traceback
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from time_limits import commands
from time_limits.service import SYSTEM
from time_limits.statistics import level_at

from . import journeys
from .sim import UI, Demo
from .ui import dt, e, flags, labelled, level, options, page, remaining, status, table, url, when

OPEN = ("PENDING", "RUNNING", "FROZEN", "SHADOWED", "OVERDUE", "CONSEQUENCE_PENDING")
UNITS = [("hours", "timmar"), ("days", "dagar"), ("working_days", "arbetsdagar"), ("weeks", "veckor"),
         ("months", "månader"), ("years", "år")]


class App:
    def __init__(self, demo: Demo):
        self.demo = demo

    @property
    def svc(self):
        return self.demo.svc

    @property
    def lab(self):
        return self.demo.cfg.label("sv")

    @property
    def now(self) -> datetime:
        return self.demo.now

    def nowtext(self) -> str:
        return self.now.isoformat(sep=" ")

    # ------------------------------------------------------------------ shared pieces
    def lvl(self, d) -> str | None:
        return level_at(d, self.nowtext())

    def domains(self, d) -> str:
        lab = d.get("labels", {}).get("references", {})
        a, b = lab.get("domain_start"), lab.get("domain_end")
        return f"{e(a or '—')} → {e(b or '—')}" if a or b else '<span class="muted">—</span>'

    def deadline_rows(self, ds, with_case=True) -> list[list[str]]:
        rows = []
        for d in ds:
            r = []
            if with_case:
                r.append(f'<a href="/individ/{e(d["case"])}">{e(d["case"])}</a>')
            r += [f'{e(d["name"])}<br><span class="code">{e(d["template"])}'
                  + (f' v{e(d["template_version"])}' if d.get("template_version") else "") + "</span>",
                  self.domains(d), status(d["status"], self.lab), level(self.lvl(d), self.lab),
                  flags(d.get("flags"), self.lab), when(d["start"]), when(d["end"]),
                  e(remaining(d["end"], self.now)) if d["status"] in OPEN else ""]
            rows.append(r)
        return rows

    def unit_text(self, pair) -> str:
        forms = (self.lab.data.get("units") or {}).get(pair[1], [pair[1], pair[1]])
        return f"{pair[0]} {forms[0] if pair[0] == 1 else forms[1]}"

    HEAD = ["Kortnamn", "Processlista", "Status", "Nivå", "Egenskap", "Start", "Slut", "Återstår"]

    def all_deadlines(self, **filters) -> list[dict]:
        return self.svc.find(SYSTEM, **{k: v for k, v in filters.items() if v not in (None, "", [], {})})

    def templates(self) -> list[dict]:
        return self.svc.templates(SYSTEM, "sv")

    def template(self, tid) -> dict | None:
        return next((t for t in self.svc.templates(SYSTEM, "sv", include_drafts=True) if t["id"] == tid), None)

    def catalog(self) -> dict:
        return self.svc.catalog(SYSTEM, "sv")

    def ref_options(self, ref_type: str) -> list[tuple[str, str]]:
        rt = next(r for r in self.catalog()["reference_types"] if r["type"] == ref_type)
        return [(x["id"], f'{x["label"]} ({x["id"]})') for x in rt.get("entries", [])]

    def code_options(self, groups=("events", "start_points")) -> list[tuple[str, str]]:
        cat = self.catalog()["codes"]
        items = {}
        for g in groups:
            for c in cat[g]:
                items[c["id"]] = f'{c["label"]} ({c["id"]})'
        return sorted(items.items(), key=lambda x: x[1].lower())

    # ------------------------------------------------------------------ overview
    def overview(self, q) -> tuple[str, str]:
        ds = self.all_deadlines()
        open_ = [d for d in ds if d["status"] in OPEN]
        counts = {k: 0 for k in ("NORMAL", "WARNING", "EXPIRED")}
        for d in open_:
            lv = self.lvl(d)
            if lv in counts:
                counts[lv] += 1
        pending = sum(1 for d in open_ if d["status"] in ("PENDING", "FROZEN"))
        done = len(ds) - len(open_)
        cards = f"""<div class="cards">
          <div class="kpi ok"><div class="n">{counts["NORMAL"]}</div><div class="l">Löper normalt</div></div>
          <div class="kpi warn"><div class="n">{counts["WARNING"]}</div><div class="l">I varning</div></div>
          <div class="kpi bad"><div class="n">{counts["EXPIRED"]}</div><div class="l">Passerade, inte avslutade</div></div>
          <div class="kpi"><div class="n">{pending}</div><div class="l">Väntar eller frysta</div></div>
          <div class="kpi"><div class="n">{done}</div><div class="l">Avslutade</div></div>
          <div class="kpi"><div class="n">{len(self.demo.individuals())}</div><div class="l">Individer</div></div></div>"""
        attention = sorted([d for d in open_ if self.lvl(d) in ("WARNING", "EXPIRED")], key=lambda d: d["end"] or "")
        horizon = (self.now + timedelta(days=21)).isoformat(sep=" ")
        soon = sorted([d for d in open_ if self.lvl(d) == "NORMAL" and d["end"] and d["end"] <= horizon],
                      key=lambda d: d["end"])
        inbox = self.demo.inbox(10)
        log = self.demo.log(limit=12)
        side = f"""<div class="card"><h3>Notiser</h3>
          {table(["Tid", "Individ", "Notis"], [[when(i["at"]), f'<a href="/individ/{e(i["individual"])}">{e(i["individual"])}</a>',
                 f'<span class="badge s">{e({"warning": "varning", "outcome": "följd", "retraction": "återkallad"}.get(i["kind"], i["kind"]))}</span> {e(i["text"])}']
                for i in inbox], "Inga notiser ännu")}</div>
          <div class="card"><h3>Senast från anslutna system</h3>{self.log_table(log)}
          <p class="small"><a href="/system">Alla anslutna system →</a></p></div>"""
        main = f"""{cards}<div class="card"><h3>Behöver åtgärd: i varning eller passerade</h3>
          {table(["Individ"] + self.HEAD, self.deadline_rows(attention), "Inga frister i varning eller passerade")}</div>
          <div class="card"><h3>Går ut inom tre veckor</h3>{table(["Individ"] + self.HEAD, self.deadline_rows(soon), "Inga")}</div>"""
        return "Översikt", f'<div class="grid"><div>{main}</div><div>{side}</div></div>'

    def log_table(self, rows) -> str:
        return table(["Tid", "System", "Individ", "Vad"],
                     [[when(r["at"]), e(journeys.SYSTEMS.get(r["system"], "Handläggare" if r["system"] == UI else r["system"])),
                       f'<a href="/individ/{e(r["individual"])}">{e(r["individual"])}</a>',
                       e(r["text"]) + (f'<br><span class="err small">{e(r["detail"])}</span>' if not r["ok"] else "")]
                      for r in rows], "Inget ännu")

    # ------------------------------------------------------------------ deadline list
    def deadlines(self, q) -> tuple[str, str]:
        text, st, lv, tpl, proc, dom = (q.get(k, "") for k in ("q", "status", "level", "template", "process", "domain"))
        refs = {}
        if proc:
            refs["process"] = proc
        if dom:
            refs["domain_end"] = dom
        ds = self.all_deadlines(text=text or None, status=st or None, template=tpl or None, references=refs or None)
        if lv:
            ds = [d for d in ds if self.lvl(d) == lv]
        ds.sort(key=lambda d: (d["status"] not in OPEN, d["end"] or "9999"))
        procs = sorted({d["references"].get("process") for d in self.all_deadlines() if d["references"].get("process")})
        lab = self.lab
        form = f"""<form class="card row" method="get">
          <div><label>Sök (kortnamn, individ, mall, beskrivning)</label><input type="text" name="q" value="{e(text)}"></div>
          <div><label>Status</label><select name="status">{options([(s, lab.enum("status", s)) for s in
              ("PENDING", "RUNNING", "FROZEN", "SHADOWED", "OVERDUE", "CONSEQUENCE_PENDING", "MET", "MET_LATE", "EXPIRED",
               "SUPERSEDED", "CANCELLED", "STOPPED", "PROCEDURE_CHANGED")], st, "Alla")}</select></div>
          <div><label>Nivå</label><select name="level">{options([(x, lab.enum("level", x)) for x in ("NORMAL", "WARNING", "EXPIRED")], lv, "Alla")}</select></div>
          <div><label>Processlista stopp</label><select name="domain">{options(self.ref_options("domain_end"), dom, "Alla")}</select></div>
          <div><label>Process</label><select name="process">{options([(p, p) for p in procs], proc, "Alla")}</select></div>
          <div><label>Mall (mönster, t.ex. F-AMMR-*)</label><input type="text" name="template" value="{e(tpl)}"></div>
          <div><button>Sök</button> <a class="btn secondary" href="/frister">Rensa</a></div></form>"""
        return "Frister", form + f'<p class="muted">{len(ds)} frister</p>' + table(["Individ"] + self.HEAD, self.deadline_rows(ds))

    # ------------------------------------------------------------------ individuals
    def individuals(self, q) -> tuple[str, str]:
        rows = []
        last = {}
        for r in reversed(self.demo.log(limit=100_000)):
            last[r["individual"]] = r
        for p in self.demo.individuals():
            phase = ", ".join(f'{e(d["name"])} {level(self.lvl(d), self.lab)}' for d in p["open"]) or \
                ('<span class="muted">Inga öppna frister</span>' if p["started"] else '<span class="muted">Inga frister</span>')
            n = last.get(p["id"])
            rows.append([f'<a href="/individ/{e(p["id"])}">{e(p["id"])}</a>', e(p["journey_name"]),
                         phase, str(len(p["deadlines"])),
                         (when(n["at"]) + "<br><span class='small'>" + e(n["text"]) + "</span>") if n else "—"])
        return "Individer", table(["Individ", "Process", "Öppna frister", "Antal frister", "Senaste händelse"], rows)

    def individual(self, ind, q, preview=None, form=None) -> tuple[str, str]:
        p = next((x for x in self.demo.individuals() if x["id"] == ind), None)
        if p is None:
            return "Okänd individ", f'<p>Individen {e(ind)} finns inte. <a href="/ny?individ={e(ind)}">Skapa en frist för den</a>.</p>'
        case = self.svc.get_case(ind, SYSTEM, "sv") if self.demo.store.get_case(ind) else {"deadlines": [], "log": [],
                                                                                           "outcomes": [], "counters": []}
        ds = case["deadlines"]
        body = f'<p>{e(p["journey_name"])}. <span class="muted">{e(p["description"])}</span></p>'
        body += self.timeline(ds)
        body += '<div class="card"><h3>Frister</h3>' + table(self.HEAD + ["Detaljer"],
                [r + [self.details(d)] for r, d in zip(self.deadline_rows(ds, with_case=False), ds)], "Inga frister") + "</div>"
        if case.get("counters"):
            body += '<div class="card"><h3>Räknare (sammanlagd tid)</h3>' + table(
                ["Räknare", "Tak", "Taket nås", "Perioder"],
                [[e(c["name"]), e(self.unit_text(c["cap"])),
                  e(dt(c["cap_reached_at"])), e("; ".join(f"{dt(a)} – {dt(b) if b else 'pågår'}" for a, b in c["periods"]))]
                 for c in case["counters"]]) + "</div>"
        body += self.forms(ind, ds, preview, form)
        outs = case.get("outcomes") or []
        if outs:
            body += '<div class="card"><h3>Följder</h3>' + table(["Tid", "Frist", "Kategori", "Följd", ""],
                    [[e(dt(o["at"])), e(o["name"]), e(o["label"]), e(o["text"]), "ÅTERKALLAD" if o["retracted"] else ""]
                     for o in outs]) + "</div>"
        body += '<div class="grid"><div class="card"><h3>Tjänstens logg</h3>' + table(
            ["Tid", "Vad", "Aktör"], [[e(dt(x["at"])), e(x["text"]), e(x["actor"])] for x in reversed(case.get("log") or [])][:60],
            "Ingen logg") + '</div><div class="card"><h3>Kommandon från anslutna system</h3>' + self.log_table(
            self.demo.log(ind, 60)) + f'<p class="small"><a href="/api/individer/{e(ind)}">Ärendet som JSON →</a></p></div></div>'
        return f"Individ {ind}", body

    def timeline(self, ds) -> str:
        started = [d for d in ds if d["start"]]
        if not started:
            return ""
        t0 = min(datetime.fromisoformat(d["start"]) for d in started)
        ends = [datetime.fromisoformat(d["end"]) for d in started if d["end"]]
        # The axis ends at the latest end, but at most four months after now, so that a three-year
        # time limit does not squeeze the others. Longer bars get an arrow.
        t1 = min(max(ends + [self.now]), self.now + timedelta(days=120)) + timedelta(days=3)
        span = (t1 - t0).total_seconds() or 1

        def pct(t):
            return max(0.0, min(100.0, (t - t0).total_seconds() / span * 100))
        rows = []
        for d in started:
            s = datetime.fromisoformat(d["start"])
            end = datetime.fromisoformat(d["end"]) if d["end"] else self.now
            lv = self.lvl(d)
            cls = "WARNING" if lv == "WARNING" and d["status"] == "RUNNING" else d["status"]
            cls = cls if cls in ("RUNNING", "WARNING", "SHADOWED", "PENDING", "FROZEN", "OVERDUE", "EXPIRED",
                                 "CONSEQUENCE_PENDING", "MET", "MET_LATE") else "other"
            more = f'<span class="more" title="Slutar {e(dt(d["end"]))}">→ {e(dt(d["end"]))}</span>' if end > t1 else ""
            warn = ""
            if d.get("warn_at") and d["status"] in ("RUNNING", "SHADOWED"):
                warn = f'<div class="warn" style="left:{pct(datetime.fromisoformat(d["warn_at"])):.2f}%" title="Varning från {e(dt(d["warn_at"]))}"></div>'
            rows.append(f"""<tr><td style="width:24%">{e(d["name"])}<br><span class="small muted">{e(self.lab.enum("status", d["status"]))}</span></td><td>
              <div class="tl"><div class="bar b-{cls}" style="left:{pct(s):.2f}%;width:{max(pct(end) - pct(s), 0.6):.2f}%"
                title="{e(dt(d["start"]))} – {e(dt(d["end"]))}"></div>{warn}{more}<div class="now" style="left:{pct(self.now):.2f}%" title="Nu"></div></div></td></tr>""")
        axis = f'<div class="axis"><span>{e(dt(t0.isoformat(sep=" ")))}</span><span>röd linje = nu, orange streck = varning</span><span>{e(dt(t1.isoformat(sep=" ")))}</span></div>'
        return f'<div class="card"><h3>Tidslinje</h3><table>{"".join(rows)}</table>{axis}</div>'

    def details(self, d) -> str:
        lab = d.get("labels", {})
        refs = "".join(f'<li>{e(k)}: {labelled(lab.get("references", {}).get(k), v)}</li>' for k, v in d["references"].items())
        codes = "".join(f'<li>{labelled(v, k)}</li>' for k, v in (lab.get("codes") or {}).items())
        attrs = "".join(f'<li>{labelled(v, k)}</li>' for k, v in (lab.get("attributes") or {}).items())
        steps = "".join(f"<li>{e(s)}</li>" for s in d.get("steps") or [])
        hist = "".join(f'<li>{e(dt(h["at"]))}: {e(h["text"])}</li>' for h in d.get("history") or [])
        desc = f'<p>{e(lab.get("description"))}</p>' if lab.get("description") else ""
        return f"""<details><summary>Visa</summary>{desc}
          <p class="small">Följd om fristen passeras: <b>{e(d["consequence"]["label"])}</b>. {e(d["consequence"]["text"])}</p>
          <b class="small">Varför slutar fristen då?</b><ol class="steps small">{steps or "<li>—</li>"}</ol>
          <b class="small">Referenser</b><ul class="small">{refs or "<li>—</li>"}</ul>
          <b class="small">Händelser</b><ul class="small">{codes or "<li>—</li>"}</ul>
          <b class="small">Åtgärdsattribut</b><ul class="small">{attrs or "<li>—</li>"}</ul>
          <b class="small">Historik</b><ul class="small">{hist}</ul>
          <p class="small muted">{e(d["id"])} · regel {e(d["rule"])} · typ {e(self.lab.enum("kind", d["kind"]))}</p></details>"""

    def forms(self, ind, ds, preview, form) -> str:
        form = form or {}
        menu = []
        for d in ds:
            if d["status"] not in ("RUNNING", "PENDING", "SHADOWED", "OVERDUE"):
                continue
            t = self.template(d["template"])
            for a in (t or {}).get("actions", []):
                codes = [x["id"] for x in a["attributes"]]
                names = " + ".join(x["label"] or x["id"] for x in a["attributes"])
                dur = a["duration"]["text"] if a["duration"] else ""
                what = f'{a["type"]["label"]}' + (f' {"högst " if a["cap"] else ""}{dur}' if dur else "")
                menu.append((f'{d["id"]}|{"+".join(codes)}', f'{d["name"]} → {names}: {what}'))
        menu = sorted(set(menu), key=lambda x: x[1])
        pv = self.preview_html(preview) if preview else ""
        return f"""{pv}<div class="grid"><div class="card"><h3>Lägg på åtgärdsattribut</h3>
          <form method="post" action="/individ/{e(ind)}/attribut">
            <label>Frist och åtgärd (ur fristens meny)</label><select name="choice">{options(menu, form.get("choice"), "Välj …")}</select>
            <div class="row"><div><label>Begärd längd (om åtgärden har ett tak eller kräver en längd)</label>
              <input type="number" name="req_value" min="0" style="width:80px" value="{e(form.get("req_value"))}">
              <select name="req_unit">{options(UNITS, form.get("req_unit") or "months")}</select></div>
              <div><label>Inträffade (om tidigare än nu)</label><input type="datetime-local" name="occurred" value="{e(form.get("occurred"))}"></div></div>
            <p><button name="action" value="preview" class="secondary">Förhandsvisa</button> <button name="action" value="apply">Lägg på</button></p>
          </form></div>
          <div class="card"><h3>Registrera händelse</h3>
          <form method="post" action="/individ/{e(ind)}/handelse">
            <label>Händelse</label><select name="code">{options(self.code_options(), form.get("code"), "Välj …")}</select>
            <div class="row"><div><label>Inträffade (om tidigare än nu)</label><input type="datetime-local" name="occurred" value="{e(form.get("occurred"))}"></div>
            <div><label>Data (JSON, bara för förvarets händelser)</label><input type="text" name="data" placeholder='{{"ground": "FG-03", "applicant": true, "child": false, "security": false}}' value="{e(form.get("data"))}"></div></div>
            <p><button name="action" value="preview" class="secondary">Förhandsvisa</button> <button name="action" value="apply">Registrera</button>
            <a class="btn secondary" href="/ny?individ={e(ind)}">Ny frist för {e(ind)}</a></p>
          </form></div></div>"""

    def preview_html(self, preview) -> str:
        result, before, after = preview
        old = {d["id"]: d for d in before["deadlines"]}
        rows = []
        for d in after["deadlines"]:
            p = old.get(d["id"])
            if p and (p["status"], p["end"], p["flags"]) == (d["status"], d["end"], d["flags"]):
                continue
            rows.append([e(d["name"]) + ("" if p else ' <span class="badge s">ny</span>'),
                         (f'{status(p["status"], self.lab)} → ' if p and p["status"] != d["status"] else "") + status(d["status"], self.lab),
                         (f'{e(dt(p["end"]))} → ' if p and p["end"] != d["end"] else "") + e(dt(d["end"])),
                         flags(d["flags"], self.lab), "<ol class='steps small'>" + "".join(f"<li>{e(s)}</li>" for s in d["steps"]) + "</ol>"])
        logs = after["log"][len(before["log"]):]
        rejected = [r for r in result.get("results", []) if r.get("rejected")]
        msg = "".join(f'<p class="err">Avvisas: {e(r["text"])}</p>' for r in rejected)
        return (f'<div class="card" style="border-color:#2e75b6"><h3>Förhandsvisning: inget är sparat</h3>{msg}'
                + table(["Frist", "Status", "Slut", "Egenskap", "Beräkning"], rows, "Inga frister ändras")
                + "<p class='small muted'>Loggen får:</p><ul class='small'>"
                + "".join(f"<li>{e(dt(x['at']))}: {e(x['text'])}</li>" for x in logs) + "</ul></div>")

    # ------------------------------------------------------------------ new deadline
    def new(self, q, preview=None, error=None) -> tuple[str, str]:
        ind, tid = q.get("individ", ""), q.get("template", "")
        people = [(p["id"], f'{p["id"]} · {p["journey_name"]}') for p in self.demo.individuals()]
        groups: dict[str, list] = {}
        for t in self.templates():
            dom = next((r["label"] for r in t["references"] if r["type"] == "domain_start"), None) or "Övrigt"
            groups.setdefault(dom, []).append(t)
        opts = '<option value="">Välj mall …</option>' + "".join(
            f'<optgroup label="{e(g)}">' + "".join(
                f'<option value="{e(t["id"])}"{" selected" if t["id"] == tid else ""}>{e(t["name"])} · {e(t["duration"]["text"] if t["duration"] else "ingen fast längd")} ({e(t["id"])})</option>'
                for t in sorted(ts, key=lambda x: x["name"])) + "</optgroup>" for g, ts in sorted(groups.items()))
        body = f"""<div class="card"><form method="get" class="row">
          <div><label>Individ</label><select name="individ">{options(people, ind, "Ny individ …")}</select></div>
          <div><label>eller nytt individnummer</label><input type="text" name="ny" placeholder="IND-0021" value="{e(q.get("ny", ""))}"></div>
          <div><label>Mall</label><select name="template">{opts}</select></div><div><button>Välj</button></div></form>
          <p class="small muted">Frister utan mall skapas längst ner.</p></div>"""
        ind = q.get("ny") or ind
        if error:
            body = f'<div class="flash err">{e(error)}</div>' + body
        t = self.template(tid) if tid else None
        if t:
            body += f"""<div class="card"><h3>Skapa {e(t["name"])} för {e(ind or "…")}</h3>
              <form method="post" action="/ny"><input type="hidden" name="template" value="{e(tid)}"><input type="hidden" name="individ" value="{e(ind)}">
              <div class="row"><div><label>Startpunkt</label><select name="start_code">{options([(s["id"], f'{s["label"]} ({s["id"]})') for s in t["start"]], q.get("start_code"))}</select></div>
              <div><label>Start</label><select name="when">{options([("now", "Nu"), ("occurred", "Inträffade tidigare"), ("wait", "Vänta på startpunkten")], q.get("when") or "now")}</select></div>
              <div><label>Inträffade</label><input type="datetime-local" name="occurred" value="{e(q.get("occurred"))}"></div>
              <div><label>Egen varningsgräns</label><input type="number" name="w_value" min="0" style="width:70px" value="{e(q.get("w_value"))}"><select name="w_unit">{options(UNITS, q.get("w_unit") or "days")}</select></div></div>
              <div class="row"><div><label>Aktivitet start</label><select name="activity_start">{options(self.ref_options("activity_start"), q.get("activity_start"), "—")}</select></div>
              <div><label>Flöde start</label><select name="flow_start">{options(self.ref_options("flow_start"), q.get("flow_start"), "—")}</select></div></div>
              <p><button name="action" value="preview" class="secondary">Provräkna</button> <button name="action" value="create">Skapa frist</button></p></form></div>"""
            if preview:
                body += self.preview_html(preview)
            body += self.template_card(t, compact=True)
        cat = self.catalog()
        body += f"""<div class="card"><h3>Frist utan mall (on demand)</h3>
          <form method="post" action="/ny/adhoc"><div class="row">
          <div><label>Individ</label><input type="text" name="individ" value="{e(ind)}" placeholder="IND-0001"></div>
          <div><label>Kortnamn</label><input type="text" name="name" placeholder="Komplettering av ansökan"></div>
          <div><label>Längd</label><input type="number" name="value" min="0" style="width:70px" value="10"><select name="unit">{options(UNITS, "days")}</select></div>
          <div><label>Beräkningsregel</label><select name="rule">{options([(r["id"], r["label"]) for r in cat["rules"]], "EU_PACT")}</select></div>
          <div><label>Följd</label><select name="category">{options([(c["id"], c["label"]) for c in cat["categories"]], "NONE_STATED")}</select></div>
          <div><label>Stopphändelse</label><select name="stop">{options(self.code_options(), "", "—")}</select></div>
          <div><label>Processlista start</label><select name="domain_start">{options(self.ref_options("domain_start"), "", "—")}</select></div>
          <div><label>Processlista stopp</label><select name="domain_end">{options(self.ref_options("domain_end"), "", "—")}</select></div>
          </div><p><button>Skapa frist</button></p></form></div>"""
        return "Ny frist", body

    # ------------------------------------------------------------------ templates
    def templates_page(self, q) -> tuple[str, str]:
        text = q.get("q", "").lower()
        ts = self.svc.templates(SYSTEM, "sv", include_drafts=True)
        if text:
            ts = [t for t in ts if text in (t["id"] + t["name"] + t["description"]).lower()]
        rows = [[f'<a href="/mall/{e(t["id"])}">{e(t["id"])}</a>', e(t["name"]),
                 " → ".join(e(r["label"] or "—") for r in t["references"] if r["type"] in ("domain_start", "domain_end")),
                 e(t["duration"]["text"] if t["duration"] else (t["no_fixed_length"] or "ingen fast längd")),
                 ", ".join(e(s["id"]) for s in t["start"]), str(len(t["actions"])),
                 "konfiguration" if t["origin"] == "config" else f'gränssnittet v{e(t["version"])}', e(t["status"])]
                for t in ts]
        return "Mallar", (f'<form class="card row" method="get"><div><label>Sök</label><input type="text" name="q" value="{e(q.get("q", ""))}"></div>'
                          f'<div><button>Sök</button> <a class="btn" href="/mallar/ny">+ Ny mall</a></div></form>'
                          + table(["Id", "Kortnamn", "Processlista", "Längd", "Startpunkt", "Åtgärder", "Ursprung", "Status"], rows))

    def template_card(self, t, compact=False) -> str:
        acts = [[" + ".join(labelled(x["label"], x["id"]) for x in a["attributes"]), e(a["type"]["label"]),
                 e(a["mode"]["label"]) + (f' {"högst " if a["cap"] else ""}{e(a["duration"]["text"])}' if a["duration"] else ""),
                 labelled(a["new_start"]["label"], a["new_start"]["id"]) if a["new_start"] else '<span class="muted">oförändrad</span>',
                 labelled(a["until"]["label"], a["until"]["id"]) if a["until"] else "—", "✓" if a["cap"] else "",
                 e(a["requirement"]) + (f'<br><span class="small muted">Oklart: {e(a["unclear"])}</span>' if a["unclear"] else ""),
                 e(a["source"])] for a in t["actions"]]
        refs = ", ".join(f'{e(r["type_label"])}: {labelled(r["label"], r["value"])}' for r in t["references"])
        rule = t["rule"]
        return f"""<div class="card"><h3>{e(t["name"])} <span class="code">{e(t["id"])}</span></h3>
          {f'<p>{e(t["description"])}</p>' if t["description"] else ""}
          <p><b>{e(t["duration"]["text"] if t["duration"] else (t["no_fixed_length"] or "Ingen fast längd"))}</b> från
          {", ".join(labelled(s["label"], s["id"]) for s in t["start"])}. Uppfylls av {", ".join(labelled(s["label"], s["id"]) for s in t["stop"]) or "—"}.
          Regel {e(rule["label"])} ({e(rule["id"])}){"" if rule["verified"] else ' <span class="badge unknown">inte kontrollerad mot källtext</span>'}.
          Källa: {e(t["source"])}.</p>
          <p class="small">Följd om fristen passeras: <b>{e(t["consequence"]["label"])}</b>. {e(t["consequence"]["text"])}</p>
          <p class="small">{refs}</p>
          {f'<p class="small muted">Startpunkt: {e(t["start_note"])}</p>' if t["start_note"] else ""}
          <h3>Åtgärdsmeny</h3>{table(["Namn (attribut)", "Effekt", "Tid", "Start", "Stopp", "Maxtak", "Krav", "Källa"], acts, "Inga åtgärder: fristen kan inte förlängas, förkortas eller frysas")}
          {"" if compact else f'<p><a class="btn" href="/ny?template={e(t["id"])}">Skapa frist från mallen</a> <a class="btn secondary" href="/api/mallar/{e(t["id"])}">Som JSON</a></p>'}</div>"""

    def template_page(self, tid) -> tuple[str, str]:
        t = self.template(tid)
        if not t:
            return "Okänd mall", f"<p>Mallen {e(tid)} finns inte.</p>"
        return f"Mall {tid}", self.template_card(t)

    def new_template(self, form=None, error=None, notes=None) -> tuple[str, str]:
        f = form or {}
        cat = self.catalog()
        attrs = [(a["id"], f'{a["label"]} ({a["id"]})') for a in cat["codes"]["attributes"]]
        types = [(x["id"], x["label"]) for x in cat["enums"]["action_type"]]
        modes = [(x["id"], x["label"]) for x in cat["enums"]["mode"]]
        rows = ""
        for i in range(3):
            g = lambda k: f.get(f"a{i}_{k}", "")  # noqa: E731
            rows += f"""<tr><td><select name="a{i}_attr">{options(attrs, g("attr"), "—")}</select></td>
              <td><select name="a{i}_type">{options(types, g("type") or "EXTEND")}</select></td>
              <td><select name="a{i}_mode">{options(modes, g("mode") or "ADD")}</select></td>
              <td><input type="number" name="a{i}_value" min="0" style="width:60px" value="{e(g("value"))}"><select name="a{i}_unit">{options(UNITS, g("unit") or "days")}</select></td>
              <td><select name="a{i}_new_start">{options(self.code_options(), g("new_start"), "oförändrad")}</select></td>
              <td><select name="a{i}_until">{options(self.code_options(), g("until"), "—")}</select></td>
              <td><input type="checkbox" name="a{i}_cap"{" checked" if g("cap") else ""}></td></tr>"""
        err = f'<div class="flash err">{e(error)}</div>' if error else ""
        nts = "".join(f'<div class="flash ok">Notering: {e(n)}</div>' for n in notes or [])
        body = f"""{err}{nts}<form method="post" action="/mallar/ny" class="card">
          <h3>Identitet</h3><div class="row">
          <div><label>Id (versaler, siffror, - _ . :)</label><input type="text" name="id" value="{e(f.get("id", "T-"))}"></div>
          <div><label>Kortnamn</label><input type="text" name="name" value="{e(f.get("name"))}"></div>
          <div style="flex:1"><label>Beskrivande text</label><input type="text" name="description" style="width:100%" value="{e(f.get("description"))}"></div></div>
          <h3>Koppling</h3><div class="row">
          <div><label>Processlista start</label><select name="domain_start">{options(self.ref_options("domain_start"), f.get("domain_start"), "—")}</select></div>
          <div><label>Processlista stopp</label><select name="domain_end">{options(self.ref_options("domain_end"), f.get("domain_end"), "—")}</select></div>
          <div><label>Aktivitet start</label><select name="activity_start">{options(self.ref_options("activity_start"), f.get("activity_start"), "—")}</select></div>
          <div><label>Aktivitet stopp</label><select name="activity_end">{options(self.ref_options("activity_end"), f.get("activity_end"), "—")}</select></div>
          <div><label>Flöde start</label><select name="flow_start">{options(self.ref_options("flow_start"), f.get("flow_start"), "—")}</select></div>
          <div><label>Händelse start (startpunkt)</label><select name="start">{options(self.code_options(), f.get("start"), "Välj …")}</select></div>
          <div><label>Händelse stopp</label><select name="stop">{options(self.code_options(), f.get("stop"), "—")}</select></div></div>
          <h3>Längd och beräkning</h3><div class="row">
          <div><label>Längd (tom = ingen fast längd)</label><input type="number" name="value" min="0" style="width:70px" value="{e(f.get("value", "10"))}"><select name="unit">{options(UNITS, f.get("unit") or "days")}</select></div>
          <div><label>Beräkningsregel</label><select name="rule">{options([(r["id"], r["label"]) for r in cat["rules"]] + [("NATIONAL", "Nationell regel")], f.get("rule") or "EU_PACT")}</select></div>
          <div><label>Följd</label><select name="category">{options([(c["id"], c["label"]) for c in cat["categories"]], f.get("category") or "NONE_STATED")}</select></div>
          <div><label>Varning före slut</label><input type="number" name="w_value" min="0" style="width:70px" value="{e(f.get("w_value"))}"><select name="w_unit">{options(UNITS, f.get("w_unit") or "working_days")}</select></div>
          <div><label>Källa</label><input type="text" name="source" value="{e(f.get("source"))}"></div></div>
          <h3>Åtgärdsmeny (villkor och åtgärdsattribut)</h3>
          <table><thead><tr><th>Namn (attribut)</th><th>Effekt</th><th>Sätt</th><th>Tid</th><th>Ny start</th><th>Stopp (till händelse)</th><th>Maxtak</th></tr></thead><tbody>{rows}</tbody></table>
          <p><label><input type="checkbox" name="publish" checked> Publicera direkt (annars sparas ett utkast)</label></p>
          <p><button>Spara</button> <a class="btn secondary" href="/mallar">Avbryt</a></p></form>"""
        return "Ny mall", body

    # ------------------------------------------------------------------ statistics
    def statistics(self, q) -> tuple[str, str]:
        until = (self.now + timedelta(days=1)).date().isoformat()
        k = self.svc.stats_kpis(SYSTEM, since="2026-01-01", until=until, group_by=["template"])
        names = {t["id"]: t["name"] for t in self.svc.templates(SYSTEM, "sv", include_drafts=True)}
        rows = [[e(names.get(r["template"], r["template"] or "(utan frist)")) + f'<br><span class="code">{e(r["template"])}</span>',
                 str(r["decided"]), str(r["met"]), str(r["met_late"]), str(r["expired"]), str(r["overdue"]),
                 "—" if r["met_in_time_rate"] is None else f'{r["met_in_time_rate"] * 100:.0f} %',
                 "—" if r["lead_days_median"] is None else f'{r["lead_days_median"]:.1f}',
                 str(r["extended"]), str(r["warning"]), str(r["retracted"]), str(r["backdated_event"])]
                for r in k["rows"]]
        cur = self.svc.stats_current(SYSTEM, ["ref.domain_end", "level"], at=self.nowtext())
        dom_labels = dict(self.ref_options("domain_end"))
        cur_rows = [[e(dom_labels.get(r["ref.domain_end"], r["ref.domain_end"] or "—")), level(r["level"], self.lab), str(r["count"])]
                    for r in cur["rows"] if r["level"]]
        daily = self.svc.stats_daily(SYSTEM, since=(self.now - timedelta(days=45)).date().isoformat(),
                                     until=self.now.date().isoformat(), group_by=["level"])
        days: dict[str, dict] = {}
        for r in daily["rows"]:
            if r["level"]:
                days.setdefault(r["day"], {})[r["level"]] = r["count"]
        top = max([sum(v.values()) for v in days.values()] + [1])
        colors = {"NORMAL": "#66bb6a", "WARNING": "#ffa726", "EXPIRED": "#ef5350"}
        cols = "".join('<div class="col" title="' + e(day) + ": " + e(", ".join(f"{self.lab.enum('level', k2)} {v}" for k2, v in vals.items())) + '">'
                       + "".join(f'<div class="seg" style="height:{vals.get(lv, 0) / top * 130:.1f}px;background:{c}"></div>'
                                 for lv, c in colors.items()) + "</div>" for day, vals in sorted(days.items()))
        legend = "".join(f'<span><i style="background:{c}"></i>{e(self.lab.enum("level", lv))}</span>' for lv, c in colors.items())
        meta = k["meta"]
        body = f"""<p class="muted">Definitioner {e(meta["definitions"])} · pseudonymer {"på" if meta["pseudonymized"] else "av"} · senaste dygnsräkning {e(meta["last_daily"])}.</p>
          <div class="card"><h3>Öppna frister per nivå, dygnsräkning de senaste 45 dagarna</h3><div class="chart">{cols}</div>
          <div class="legend">{legend}</div></div>
          <div class="grid"><div class="card"><h3>Nyckeltal per mall (hela perioden)</h3>
          {table(["Frist", "Avgjorda", "I tid", "Sent", "Utgångna", "Försenade", "Andel i tid", "Ledtid (median, dagar)", "Förlängda", "Varningar", "Återkallade", "Bakdaterade"], rows)}
          <p class="small muted">Andel i tid = uppfyllda i tid / avgjorda. En frist räknas när dess slutresultat inträffade. Bakdaterade händelser räknas på den frist de gäller när det går.</p></div>
          <div class="card"><h3>Läget nu per processlista</h3>{table(["Processlista stopp", "Nivå", "Antal"], cur_rows)}
          <p class="small"><a href="/api/statistik/kpis">Nyckeltalen som JSON →</a></p></div></div>"""
        return "Statistik", body

    # ------------------------------------------------------------------ systems and about
    def systems(self, q) -> tuple[str, str]:
        clients = self.demo.cfg.clients
        log = self.demo.log(limit=100_000)
        cards = ""
        for cid, name in list(journeys.SYSTEMS.items()) + [(UI, "Handläggare")]:
            c = clients[cid]
            mine = [r for r in log if r["system"] == cid]
            cards += f"""<div class="card sys"><h3>{e(name)} <span class="code">{e(cid)}</span></h3>
              <p class="small">Mallar: {e(", ".join(c.get("templates") or []) or "—")} ·
              händelser: {e(", ".join(c.get("events") or []) or "—")} · attribut: {e(", ".join(c.get("attributes") or []) or "—")}</p>
              <p class="small muted">{len(mine)} kommandon</p>{self.log_table(mine[:5])}</div>"""
        meta = self.svc.stats_kpis("statistik", since=self.now.date().isoformat(), until=self.now.date().isoformat())["meta"]
        cards += f"""<div class="card sys"><h3>Statistik <span class="code">statistik</span></h3>
          <p class="small">Läser läget nu, historik, nyckeltal och dygnsräkning. Ärende-id är pseudonymiserade.</p>
          <p class="small muted">Senaste dygnsräkning {e(meta["last_daily"])} · definitioner {e(meta["definitions"])}</p></div>"""
        subs = self.demo.store.subscriptions()
        cards += '<div class="card sys"><h3>Prenumerationer</h3>' + table(
            ["System", "Mottagare", "Notiser"], [[e(journeys.SYSTEMS.get(x["client"], x["client"])), e(x["target"]),
                                                  e(", ".join(x["kinds"]))] for x in subs]) + "</div>"
        return "Anslutna system", ("""<p class="muted">Systemen är anslutna till tjänstens API med egna klientuppgifter.
          Behörigheten styr vilka mallar, händelser och attribut varje system får använda.</p>""" + cards)

    def about(self, q) -> tuple[str, str]:
        cfg = self.demo.cfg
        fws = ", ".join(self.lab.text(v) for v in cfg.frameworks.values())
        jur = ", ".join(self.lab.text(j.get("name"), jid) for jid, j in cfg.jurisdictions.items())
        procs = ", ".join(self.lab.text(p.name) for p in cfg.processes)
        return "Om", f"""<div class="card">
          <p>Tidsfristtjänsten räknar ut när frister går ut, varnar innan och visar vad som händer när en frist passeras.
          De anslutna systemen rapporterar vad som händer i ärendena, och tjänsten räknar.</p>
          {table(["", ""], [["Konfiguration", e(cfg.config_version)], ["Regelverk", e(fws)], ["Jurisdiktion", e(jur)],
                           ["Processer", e(procs)], ["Mallar", str(len(self.svc.templates(SYSTEM, "sv")))],
                           ["Anslutna system", e(", ".join(list(journeys.SYSTEMS.values()) + ["Statistik", "Handläggare"]))],
                           ["Språk", e(", ".join(cfg.languages))]])}
          <h3>Tid</h3><p>Knapparna överst flyttar systemtiden framåt. <b>Återställ</b> går tillbaka till startläget.</p>
          <h3>API</h3><ul class="small">
          <li><a href="/api/catalog">/api/catalog</a> · <a href="/api/frister">/api/frister</a> · <a href="/api/individer/IND-0011">/api/individer/IND-0011</a>
          · <a href="/api/mallar/F-AMMR-46">/api/mallar/F-AMMR-46</a> · <a href="/api/statistik/kpis">/api/statistik/kpis</a></li></ul></div>"""


# ---------------------------------------------------------------------- HTTP
def _when(value):
    return value.replace("T", " ") if value else None


class Handler(BaseHTTPRequestHandler):
    app: App = None

    def log_message(self, fmt, *args):      # quieter console
        pass

    def _send(self, code: int, body: str, ctype: str = "text/html; charset=utf-8") -> None:
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _redirect(self, to: str) -> None:
        self.send_response(303)
        self.send_header("Location", to)
        self.end_headers()

    def _json(self, obj) -> None:
        self._send(200, json.dumps(obj, ensure_ascii=False, indent=2, default=str), "application/json; charset=utf-8")

    def _page(self, title_body, active, q) -> None:
        title, body = title_body
        flash = ("ok", q.get("ok")) if q.get("ok") else ("err", q.get("err")) if q.get("err") else None
        self._send(200, page(title, body, active=active, now=self.app.now, flash=flash))

    def _back(self) -> str:
        ref = urlparse(self.headers.get("Referer") or "/")
        path = ref.path if ref.path.startswith("/") else "/"
        return path + (f"?{ref.query}" if ref.query else "")

    def do_GET(self):
        try:
            u = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            p, a = u.path.rstrip("/") or "/", self.app
            routes = {"/": (a.overview, "/"), "/frister": (a.deadlines, "/frister"), "/individer": (a.individuals, "/individer"),
                      "/ny": (a.new, "/ny"), "/mallar": (a.templates_page, "/mallar"), "/statistik": (a.statistics, "/statistik"),
                      "/system": (a.systems, "/system"), "/om": (a.about, "/om")}
            if p in routes:
                fn, active = routes[p]
                return self._page(fn(q), active, q)
            if p.startswith("/individ/"):
                return self._page(a.individual(p.split("/", 2)[2], q), "/individer", q)
            if p == "/mallar/ny":
                return self._page(a.new_template(), "/mallar", q)
            if p.startswith("/mall/"):
                return self._page(a.template_page(p.split("/", 2)[2]), "/mallar", q)
            if p == "/api/catalog":
                return self._json(a.svc.catalog(UI, "sv"))
            if p == "/api/frister":
                return self._json(a.all_deadlines(text=q.get("q") or None, status=q.get("status") or None))
            if p.startswith("/api/individer/"):
                return self._json(a.svc.get_case(p.split("/", 3)[3], UI, "sv"))
            if p.startswith("/api/mallar/"):
                return self._json(a.template(p.split("/", 3)[3]))
            if p == "/api/statistik/kpis":
                return self._json(a.svc.stats_kpis("statistik", since="2026-01-01",
                                                   until=(a.now + timedelta(days=1)).date().isoformat()))
            self._send(404, page("Finns inte", "<p>Sidan finns inte.</p>", active="", now=a.now))
        except Exception:      # noqa: BLE001 - show the error in the browser, it is a local demo
            self._send(500, "<pre>" + e(traceback.format_exc()) + "</pre>")

    def do_POST(self):
        try:
            u = urlparse(self.path)
            length = int(self.headers.get("Content-Length") or 0)
            f = {k: v[0] for k, v in parse_qs(self.rfile.read(length).decode("utf-8")).items()}
            a = self.app
            p = u.path.rstrip("/")
            if p == "/tid":
                if f.get("to"):
                    to = datetime.fromisoformat(f["to"])
                else:
                    to = a.now + timedelta(days=int(f.get("days") or 0), hours=int(f.get("hours") or 0))
                if to <= a.now:
                    return self._redirect(url("/", err="Tiden kan bara gå framåt"))
                r = a.demo.advance(to)
                back = self._back().split("?")[0]
                return self._redirect(url(back, ok=f"Tiden är {dt(to.isoformat(sep=' '))}. {r['steps']} kommandon från anslutna system."))
            if p == "/aterstall":
                db = a.demo.store.path
                a.demo.store.close()
                a.demo = Demo(db, reset=True)
                return self._redirect(url("/", ok="Återställd till startläget"))
            if p.startswith("/individ/") and p.endswith("/attribut"):
                return self._attribute(p.split("/")[2], f)
            if p.startswith("/individ/") and p.endswith("/handelse"):
                return self._event(p.split("/")[2], f)
            if p == "/ny":
                return self._create(f)
            if p == "/ny/adhoc":
                return self._adhoc(f)
            if p == "/mallar/ny":
                return self._template(f)
            self._send(404, "Finns inte")
        except Exception:      # noqa: BLE001
            self._send(500, "<pre>" + e(traceback.format_exc()) + "</pre>")

    # ------------------------------------------------------------------ form handlers
    def _do(self, ind, cmd, text, preview, on_preview, ok_to, active="/individer"):
        a = self.app
        try:
            if preview:
                pv = a.demo.preview(ind, cmd)
                title, body = on_preview(pv)
                return self._send(200, page(title, body, active=active, now=a.now))
            res = a.demo.ui(ind, cmd, text)
            rejected = [r for r in res.get("results", []) if r.get("rejected")]
            if rejected:
                return self._redirect(url(ok_to, err="Avvisades: " + rejected[0]["text"]))
            return self._redirect(url(ok_to, ok=text))
        except Exception as exc:      # noqa: BLE001
            return self._redirect(url(ok_to, err=f"{exc}"))

    def _attribute(self, ind, f):
        if not f.get("choice"):
            return self._redirect(url(f"/individ/{ind}", err="Välj en frist och en åtgärd"))
        did, codes = f["choice"].split("|", 1)
        cmd = {"type": "attribute", "deadline": did, "codes": codes.split("+")}
        if f.get("req_value"):
            cmd["requested"] = [int(f["req_value"]), f.get("req_unit") or "months"]
        if f.get("occurred"):
            cmd["occurred"] = _when(f["occurred"])
        a = self.app
        return self._do(ind, cmd, f"Attribut {codes} på {did.split('/', 1)[1]}", f.get("action") == "preview",
                        lambda pv: a.individual(ind, {}, pv, f), f"/individ/{ind}")

    def _event(self, ind, f):
        if not f.get("code"):
            return self._redirect(url(f"/individ/{ind}", err="Välj en händelse"))
        cmd = {"type": "event", "code": f["code"]}
        if f.get("occurred"):
            cmd["occurred"] = _when(f["occurred"])
        if f.get("data"):
            try:
                cmd["data"] = json.loads(f["data"])
            except ValueError:
                return self._redirect(url(f"/individ/{ind}", err="Data måste vara JSON"))
        a = self.app
        return self._do(ind, cmd, f"Händelse {f['code']}", f.get("action") == "preview",
                        lambda pv: a.individual(ind, {}, pv, f), f"/individ/{ind}")

    def _create(self, f):
        a = self.app
        ind = (f.get("individ") or "").strip().upper()
        if not ind:
            return self._redirect(url("/ny", template=f.get("template"), err="Ange en individ"))
        cmd = {"type": "create", "template": f["template"], "start_code": f.get("start_code") or None}
        when = f.get("when") or "now"
        if when == "wait":
            cmd["wait"] = True
        elif when == "occurred":
            if not f.get("occurred"):
                return self._redirect(url("/ny", individ=ind, template=f["template"], err="Ange när startpunkten inträffade"))
            cmd["occurred"] = _when(f["occurred"])
        if f.get("w_value"):
            cmd["warning"] = [int(f["w_value"]), f.get("w_unit") or "days"]
        refs = {k: f[k] for k in ("activity_start", "flow_start") if f.get(k)}
        if refs:
            cmd["references"] = refs
        q = dict(f, individ=ind)
        return self._do(ind, cmd, f"Ny frist {f['template']}", f.get("action") == "preview",
                        lambda pv: a.new(q, pv), f"/individ/{ind}", active="/ny")

    def _adhoc(self, f):
        ind = (f.get("individ") or "").strip().upper()
        if not ind or not f.get("name"):
            return self._redirect(url("/ny", err="Ange individ och kortnamn"))
        refs = {k: f[k] for k in ("domain_start", "domain_end") if f.get(k)}
        cmd = {"type": "adhoc", "name": f["name"], "duration": [int(f["value"]), f["unit"]] if f.get("value") else None,
               "rule": f.get("rule"), "category": f.get("category"), "stop": [f["stop"]] if f.get("stop") else None,
               "references": refs or None}
        return self._do(ind, {k: v for k, v in cmd.items() if v is not None}, f"Ny frist utan mall: {f['name']}",
                        False, None, f"/individ/{ind}")

    def _template(self, f):
        a = self.app
        d = {"id": (f.get("id") or "").strip().upper(), "name": {"sv": f.get("name") or f.get("id")},
             "rule": f.get("rule") or "EU_PACT", "consequence": {"category": f.get("category") or "NONE_STATED"}}
        if f.get("description"):
            d["description"] = {"sv": f["description"]}
        d["duration"] = [int(f["value"]), f["unit"]] if f.get("value") else None
        if f.get("start"):
            d["start"] = [f["start"]]
        if f.get("stop"):
            d["stop"] = [f["stop"]]
        if f.get("w_value"):
            d["warning"] = [int(f["w_value"]), f["w_unit"]]
        if f.get("source"):
            d["source"] = f["source"]
        refs = {k: f[k] for k in ("domain_start", "domain_end", "activity_start", "activity_end", "flow_start") if f.get(k)}
        if refs:
            d["references"] = refs
        acts = []
        for i in range(3):
            if not f.get(f"a{i}_attr"):
                continue
            x = {"attributes": [f[f"a{i}_attr"]], "type": f.get(f"a{i}_type"), "mode": f.get(f"a{i}_mode"),
                 "trigger": "AUTHORITY"}
            if f.get(f"a{i}_value"):
                x["duration"] = [int(f[f"a{i}_value"]), f[f"a{i}_unit"]]
            if f.get(f"a{i}_new_start"):
                x["new_start"] = f[f"a{i}_new_start"]
            if f.get(f"a{i}_until"):
                x["until"] = f[f"a{i}_until"]
            if f.get(f"a{i}_cap"):
                x["cap"] = True
            acts.append(x)
        if acts:
            d["actions"] = acts
        if not d.get("start"):
            return self._send(200, page(*a.new_template(f, "Välj en startpunkt"), active="/mallar", now=a.now))
        try:
            r = a.svc.save_template(UI, d)
            if f.get("publish"):
                a.svc.publish_template(UI, r["id"], r["version"])
            msg = f"Mallen {r['id']} version {r['version']} är {'publicerad' if f.get('publish') else 'sparad som utkast'}"
            if r["notes"]:
                msg += ". " + " ".join(r["notes"])
            return self._redirect(url(f"/mall/{r['id']}", ok=msg))
        except Exception as exc:      # noqa: BLE001
            return self._send(200, page(*a.new_template(f, str(exc)), active="/mallar", now=a.now))


def run(port: int = 8080, db=None, reset: bool = False) -> None:
    demo = Demo(db, reset=reset) if db else Demo(reset=reset)
    Handler.app = App(demo)
    server = HTTPServer(("127.0.0.1", port), Handler)
    print(f"Tidsfristtjänsten: http://127.0.0.1:{port}/  (tid {demo.now:%Y-%m-%d %H:%M}). Avsluta med Ctrl+C.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        demo.store.close()
