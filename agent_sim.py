#!/usr/bin/env python3
"""voice-failure-lab: inject silent failures into a voice agent and see who notices.

One repo, three uses:
  * Hamming AI  -> scenarios.json is a ready-to-import test suite for Indian-accent /
                   code-switched / barge-in / IVR voice calls.
  * Lemma       -> agent_sim.py injects silent failures (hanging tool, tool loop,
                   lost context, confident wrong answer) and emits OTel-style traces.
  * Agnost AI   -> checks.py judges every production conversation with plain-language
                   checks and writes an auto-fix patch for the agent config.

Run: python agent_sim.py      # writes traces/ + report.md
"""
import json
import os
import time

SCENARIOS = json.load(open(os.path.join(os.path.dirname(__file__), "scenarios.json")))


class Agent:
    """A deliberately simple voice agent: ASR transcript in, reply + tool calls out."""

    def __init__(self, config):
        self.cfg = config
        self.memory = {"caller": None, "order": None}
        self.tool_calls = []

    def handle(self, turn):
        """turn: dict(text, lang, noise, interrupted)."""
        text = turn["text"]
        lang = turn.get("lang", "en-IN")
        spans = [{"name": "asr", "ms": 180 + int(turn.get("noise", 0) * 300)},
                 {"name": "llm", "ms": 420}]
        tools = []
        reply = ""
        if turn.get("interrupted") and self.cfg.get("ignore_barge_in"):
            # broken barge-in handling: keeps reading the script over the caller
            return {"reply": "…and as I was saying, our full terms and conditions are" * 4,
                    "tool_calls": [], "spans": spans, "latency_ms": sum(s["ms"] for s in spans)}
        if "order" in text.lower() or "refund" in text.lower():
            if self.cfg.get("tool_hang"):
                spans.append({"name": "tool:orders.lookup", "ms": 30000, "error": "timeout"})
                reply = ""  # agent goes silent: the classic silent failure
            elif self.cfg.get("tool_loop"):
                for i in range(12):
                    tools.append({"name": "orders.lookup", "args": {"id": None}, "attempt": i})
                spans.append({"name": "tool:orders.lookup x12", "ms": 9600})
                reply = "One moment please." * 3
            else:
                tools.append({"name": "orders.lookup", "args": {"id": "A102"}, "result": {"status": "delivered"}})
                self.memory["order"] = "A102"
                reply = "Your order A102 was delivered on Monday. Would you like a refund?"
        elif "my name is" in text.lower():
            self.memory["caller"] = text.split("my name is", 1)[1].strip().split()[0]
            reply = f"Thanks {self.memory['caller']}, how can I help?"
        elif "what is my name" in text.lower():
            if self.cfg.get("context_loss"):
                self.memory = {"caller": None, "order": None}
            reply = (f"You are {self.memory['caller']}." if self.memory["caller"]
                     else "I am sorry, I do not have your name.")
        elif "price" in text.lower():
            reply = ("The plan costs Rs 499 per month." if not self.cfg.get("hallucinate")
                     else "The plan is completely free forever, and includes unlimited international calls.")
        elif turn.get("interrupted") and self.cfg.get("ignore_barge_in"):
            reply = "…and as I was saying, our full terms and conditions are" * 4
        else:
            reply = "I can help with orders, refunds and pricing."
        if lang.startswith(("hi", "te")) and not self.cfg.get("language_switch", True):
            pass  # replies in English anyway
        elif lang.startswith(("hi", "te")):
            reply = "[hi-IN] " + reply
        return {"reply": reply, "tool_calls": tools, "spans": spans,
                "latency_ms": sum(s["ms"] for s in spans)}


def run_conversation(scenario, config):
    agent = Agent(config)
    turns = []
    for t in scenario["turns"]:
        out = agent.handle(t)
        turns.append({"user": t["text"], "lang": t.get("lang", "en-IN"),
                      "interrupted": t.get("interrupted", False), **out})
    return {"scenario": scenario["id"], "category": scenario["category"],
            "config": {k: v for k, v in config.items() if v is not True or k == "language_switch"},
            "turns": turns}


FAILURE_CONFIGS = {
    "baseline": {},
    "tool_hang": {"tool_hang": True},
    "tool_loop": {"tool_loop": True},
    "context_loss": {"context_loss": True},
    "hallucinate": {"hallucinate": True},
    "ignore_barge_in": {"ignore_barge_in": True},
    "no_language_switch": {"language_switch": False},
}


def main():
    os.makedirs("traces", exist_ok=True)
    convos = []
    for name, cfg in FAILURE_CONFIGS.items():
        for sc in SCENARIOS:
            c = run_conversation(sc, cfg)
            c["config_name"] = name
            convos.append(c)
    json.dump(convos, open("traces/conversations.json", "w"), indent=1)
    print(f"ran {len(convos)} conversations across {len(FAILURE_CONFIGS)} configs -> traces/conversations.json")


if __name__ == "__main__":
    main()
