import json
from collections import defaultdict
from vf_lab import scenarios as sc
from vf_lab.sim import FAILURE_CONFIGS, run_scenario
from vf_lab import judges, report


def test_scenario_library():
    assert len(sc.SCENARIOS) == 40
    assert len({s.id for s in sc.SCENARIOS}) == 40
    assert len(sc.CATEGORIES) >= 10
    assert all(s.turns and s.expected for s in sc.SCENARIOS)


def test_baseline_is_clean():
    for s in sc.SCENARIOS:
        c = run_scenario(s, FAILURE_CONFIGS["baseline"])
        assert judges.judge(c) == [], f"baseline false positive on {s.id}"


def test_every_injected_failure_is_caught():
    for name, cfg in FAILURE_CONFIGS.items():
        if name == "baseline":
            continue
        fired = set()
        for s in sc.SCENARIOS:
            fired.update(judges.judge(run_scenario(s, cfg)))
        assert judges.EXPECTED[name] <= fired, f"{name}: expected {judges.EXPECTED[name]}, got {fired}"


def test_report_and_otel(tmp_path):
    calls, results = [], []
    for s in sc.SCENARIOS[:5]:
        c = run_scenario(s, FAILURE_CONFIGS["hallucinate"])
        calls.append(c)
        results.append({"scenario": c["scenario"], "config": "hallucinate", "failed": judges.judge(c)})
    summary = report.summarize(calls, results)
    html_path = report.to_html(calls, results, summary, str(tmp_path / "r.html"))
    otel_path = report.to_otel(calls, results, str(tmp_path / "t.json"))
    assert "<html" in open(html_path).read()
    doc = json.load(open(otel_path))
    spans = doc["resourceSpans"][0]["scopeSpans"][0]["spans"]
    assert spans and all("traceId" in s and "spanId" in s for s in spans)
