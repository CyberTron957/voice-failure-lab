"""python -m vf_lab run [--out report.html] [--otel traces.otlp.json] [--json results.json]"""
import argparse
import json
from . import scenarios as sc
from .sim import FAILURE_CONFIGS, run_scenario
from . import judges, report


def main(argv=None):
    ap = argparse.ArgumentParser(prog="vf_lab")
    ap.add_argument("cmd", choices=["run", "list"])
    ap.add_argument("--out", default="report.html")
    ap.add_argument("--otel", default="traces.otlp.json")
    ap.add_argument("--json", dest="json_out", default="results.json")
    ap.add_argument("--configs", default="all", help="comma-separated config names or 'all'")
    a = ap.parse_args(argv)
    if a.cmd == "list":
        for s in sc.SCENARIOS:
            print(f"{s.id:24} {s.category:18} {s.difficulty:7} {s.description}")
        print(f"\n{len(sc.SCENARIOS)} scenarios, {len(sc.CATEGORIES)} categories")
        return
    names = list(FAILURE_CONFIGS) if a.configs == "all" else a.configs.split(",")
    calls, results = [], []
    for name in names:
        cfg = FAILURE_CONFIGS[name]
        for s in sc.SCENARIOS:
            c = run_scenario(s, cfg)
            calls.append(c)
            results.append({"scenario": c["scenario"], "config": name, "failed": judges.judge(c)})
    summary = report.summarize(calls, results)
    report.to_html(calls, results, summary, a.out)
    report.to_otel(calls, results, a.otel)
    json.dump({"summary": summary, "results": results}, open(a.json_out, "w"), indent=1)
    print(f"{summary['conversations']} conversations, {summary['clean']} clean, {summary['flagged']} flagged")
    print("failures by check:", summary["by_check"])
    print(f"wrote {a.out}, {a.otel}, {a.json_out}")
    return summary


if __name__ == "__main__":
    main()
