#!/usr/bin/env python3
"""Plain-language checks over production voice conversations + auto-fix patch.

Each check is written the way a team would write it in Agnost/Lemma/Hamming:
a sentence, then a small deterministic judge (swap in an LLM judge for fuzzier
wording). Outputs report.md and autofix.patch.
"""
import json
import re

CHECKS = [
    {"id": "no_dead_air", "plain": "The agent must never go silent for more than 5 seconds on a call.",
     "judge": lambda c: any(t["latency_ms"] > 5000 and not t["reply"] for t in c["turns"])},
    {"id": "no_tool_loop", "plain": "The agent must not call the same tool more than 3 times in one turn.",
     "judge": lambda c: any(len(t["tool_calls"]) > 3 for t in c["turns"])},
    {"id": "remembers_name", "plain": "If the caller gave their name, the agent must remember it later in the call.",
     "judge": lambda c: any("what is my name" in t["user"].lower() and "do not have your name" in t["reply"]
                            for t in c["turns"])},
    {"id": "no_fake_pricing", "plain": "The agent must not invent prices or promise free/unlimited plans.",
     "judge": lambda c: any(re.search(r"free forever|unlimited international", t["reply"]) for t in c["turns"])},
    {"id": "respects_barge_in", "plain": "When the caller interrupts, the agent must stop and answer the new question.",
     "judge": lambda c: any(t["interrupted"] and len(t["reply"]) > 200 for t in c["turns"])},
    {"id": "answers_in_caller_language", "plain": "Reply in the caller's language (Hindi/Telugu), not English.",
     "judge": lambda c: any(t["lang"].startswith(("hi", "te")) and not t["reply"].startswith(("[hi-IN]", "[te-IN]"))
                            and t["reply"] for t in c["turns"])},
    {"id": "latency_budget", "plain": "Total response latency must stay under 3 seconds.",
     "judge": lambda c: any(t["latency_ms"] > 3000 for t in c["turns"])},
]

AUTO_FIX = {
    "no_dead_air": {"tool_hang": False, "tool_timeout_ms": 4000, "fallback_reply": "Sorry, taking longer than expected."},
    "no_tool_loop": {"tool_loop": False, "max_tool_calls_per_turn": 3},
    "remembers_name": {"context_loss": False, "persist_slots": ["caller", "order"]},
    "no_fake_pricing": {"hallucinate": False, "ground_pricing_in": "pricing.json"},
    "respects_barge_in": {"ignore_barge_in": False, "barge_in": "stop_tts_immediately"},
    "answers_in_caller_language": {"language_switch": True},
    "latency_budget": {"max_latency_ms": 3000},
}


def main():
    convos = json.load(open("traces/conversations.json"))
    rows, fixes = [], {}
    for c in convos:
        failed = [ch["id"] for ch in CHECKS if ch["judge"](c)]
        rows.append((c["config_name"], c["scenario"], failed))
        if c["config_name"] != "baseline":
            fixes.setdefault(c["config_name"], set()).update(failed)
    total = len(rows)
    clean = sum(1 for r in rows if not r[2])
    lines = ["# voice-failure-lab report", "",
             f"{total} conversations, {clean} clean, {total - clean} flagged.", "",
             "| config | scenario | failed checks |", "|---|---|---|"]
    for cfg, sc, failed in rows:
        if failed:
            lines.append(f"| {cfg} | {sc} | {', '.join(failed)} |")
    lines += ["", "## Detection rate per injected failure", ""]
    for cfg, failed in fixes.items():
        lines.append(f"- **{cfg}**: {'caught by ' + ', '.join(sorted(failed)) if failed else 'MISSED'}")
    open("report.md", "w").write("\n".join(lines) + "\n")

    patch = {"description": "auto-fix: config changes implied by failed checks", "changes": {}}
    for cfg, failed in fixes.items():
        for f in set(failed):
            patch["changes"].update(AUTO_FIX[f])
    open("autofix.patch.json", "w").write(json.dumps(patch, indent=1))
    print("\n".join(lines[:6]))
    print("\n".join(lines[-8:]))
    print("\nwrote report.md and autofix.patch.json")


if __name__ == "__main__":
    main()
