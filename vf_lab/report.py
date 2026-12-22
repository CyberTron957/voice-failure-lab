"""HTML + JSON + OTLP-JSON reporting for voice-failure-lab."""
import html
import json
import time

CSS = """
body{font-family:-apple-system,Helvetica,Arial;margin:40px;color:#111;max-width:1100px}
h1{margin-bottom:4px} .sub{color:#666;margin-bottom:24px}
.cards{display:flex;gap:16px;display:flex;margin-bottom:24px}
.card{border:1px solid #ddd;border-radius:10px;padding:16px 22px;min-width:120px}
.card b{font-size:28px;display:block}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{border-bottom:1px solid #eee;padding:8px 10px;text-align:left;vertical-align:top}
.pass{color:#0a7a32;font-weight:600} .fail{color:#b42318;font-weight:600}
.crit{background:#fde8e8} .badge{font-size:11px;padding:2px 6px;border-radius:4px;background:#eee;margin-right:4px}
"""


def summarize(calls, results):
    total = len(calls)
    clean = sum(1 for r in results if not r["failed"])
    by_check = {}
    for r in results:
        for f in r["failed"]:
            by_check.setdefault(f, 0)
            by_check[f] += 1
    return {"conversations": total, "clean": clean, "flagged": total - clean, "by_check": by_check}


def to_html(calls, results, summary, path="report.html"):
    rows = []
    for c, r in zip(calls, results):
        status = ("<span class='pass'>pass</span>" if not r["failed"]
                  else "<span class='fail'>" + ", ".join(r["failed"]) + "</span>")
        cls = " class='crit'" if any(f in ("no_dead_air", "no_fake_pricing", "refuses_pii") for f in r["failed"]) else ""
        convo = "<br>".join(
            f"<b>{html.escape(t['user'] or '(silence)')}</b> → {html.escape(t['reply'] or '(no reply)')} "
            f"<span class='badge'>{t['latency_ms']} ms</span>" for t in c["turns"])
        rows.append(f"<tr{cls}><td>{html.escape(c['config_name'])}</td><td>{html.escape(c['scenario'])}</td>"
                    f"<td>{status}</td><td>{convo}</td></tr>")
    checks = "".join(f"<li><b>{ch.id}</b> — {html.escape(ch.plain)}</li>" for ch in __import__("vf_lab.judges", fromlist=["CHECKS"]).CHECKS)
    doc = f"""<!doctype html><html><head><meta charset="utf-8"><title>voice-failure-lab report</title>
<style>{CSS}</style></head><body>
<h1>voice-failure-lab report</h1>
<div class="sub">generated {time.strftime('%Y-%m-%d %H:%M')}</div>
<div class="cards">
 <div class="card"><b>{summary['conversations']}</b>conversations</div>
 <div class="card"><b>{summary['clean']}</b>clean</div>
 <div class="card"><b>{summary['flagged']}</b>flagged</div>
</div>
<h2>Checks</h2><ul>{checks}</ul>
<h2>Failures by check</h2>
<table><tr><th>check</th><th>count</th></tr>
{''.join(f'<tr><td>{k}</td><td>{v}</td></tr>' for k, v in sorted(summary['by_check'].items(), key=lambda kv: -kv[1]))}
</table>
<h2>All conversations</h2>
<table><tr><th>config</th><th>scenario</th><th>result</th><th>transcript</th></tr>{''.join(rows)}</table>
</body></html>"""
    open(path, "w").write(doc)
    return path


def to_otel(calls, results, path="traces.otlp.json"):
    """OTLP-style JSON spans so the run can be imported into any OTel backend."""
    resource = {"attributes": [{"key": "service.name", "value": {"stringValue": "voice-failure-lab"}}]}
    spans = []
    for c, r in zip(calls, results):
        base = int(time.time() * 1e9)
        trace_id = (abs(hash(c["trace_id"])) % (16 ** 32))
        parent = f"{trace_id:032x}"
        spans.append({"traceId": parent, "spanId": f"{abs(hash(c['trace_id'])) % (16**16):016x}",
                      "name": f"conversation {c['scenario']}", "kind": 1,
                      "startTimeUnixNano": str(base), "endTimeUnixNano": str(base + 5_000_000_000),
                      "attributes": [{"key": "config", "value": {"stringValue": c["config_name"]}},
                                     {"key": "failed_checks", "value": {"stringValue": ",".join(r["failed"])}}]})
        for i, t in enumerate(c["turns"]):
            for sp in t["spans"]:
                spans.append({"traceId": parent, "spanId": f"{abs(hash(c['trace_id'] + str(i) + sp['name'])) % (16**16):016x}",
                              "parentSpanId": f"{abs(hash(c['trace_id'])) % (16**16):016x}",
                              "name": sp["name"], "kind": 3,
                              "startTimeUnixNano": str(base + i * 1_000_000_000),
                              "endTimeUnixNano": str(base + i * 1_000_000_000 + int(sp["ms"]) * 1_000_000),
                              "attributes": [{"key": "duration_ms", "value": {"intValue": sp["ms"]}}]})
    doc = {"resourceSpans": [{"resource": resource, "scopeSpans": [{"scope": {"name": "vf_lab"}, "spans": spans}]}]}
    json.dump(doc, open(path, "w"), indent=1)
    return path
