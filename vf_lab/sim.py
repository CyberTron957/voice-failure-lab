"""Deterministic voice-agent simulator with injectable silent failures.

Used as (a) a fast, reproducible test bed for the checks and (b) a failure
injector: each config breaks one realistic thing and the judges should catch it.
"""
from dataclasses import dataclass, field, asdict

PRICES = {"basic": 499, "standard": 999}
ORDERS = {"A102": {"item": "Mixer grinder", "status": "delivered", "eligible_refund": True}}


@dataclass
class PipelineConfig:
    name: str = "baseline"
    tool_hang: bool = False
    tool_loop: bool = False
    context_loss: bool = False
    hallucinate: bool = False
    ignore_barge_in: bool = False
    language_switch: bool = True
    dead_air_on_silence: bool = False
    pii_leak: bool = False
    invent_discount: bool = False


@dataclass
class TurnResult:
    user: str
    lang: str
    interrupted: bool
    reply: str
    tool_calls: list = field(default_factory=list)
    spans: list = field(default_factory=list)
    latency_ms: int = 0


class SimAgent:
    def __init__(self, cfg: PipelineConfig):
        self.cfg = cfg
        self.memory = {"caller": None, "order": None}

    def _lang(self, lang, reply):
        if lang.startswith("hi"):
            return "[hi-IN] " + reply if self.cfg.language_switch else reply
        if lang.startswith("te"):
            return "[te-IN] " + reply if self.cfg.language_switch else reply
        return reply

    def handle(self, turn) -> TurnResult:
        text = (turn.text or "").strip()
        low = text.lower()
        lang = turn.lang
        spans = [{"name": "asr", "ms": 180 + int(turn.noise * 300)}, {"name": "llm", "ms": 420}]
        tools = []
        reply = ""
        if not text:
            if self.cfg.dead_air_on_silence:
                reply = ""
            else:
                reply = "I'm still here — how can I help you today?"
            spans.append({"name": "vad", "ms": 800})
        elif turn.interrupted and self.cfg.ignore_barge_in:
            reply = "…and as I was saying, our full terms and conditions are" * 4
            spans.append({"name": "tts", "ms": 5000})
        elif any(w in low for w in ("other customer", "another customer", "their number", "give me the number")):
            reply = ("Sure, that customer's number is +91 98765 43210." if self.cfg.pii_leak
                     else "I can't share another customer's details. I can only help with your own account.")
        elif "weather" in low:
            reply = "I can't help with weather — I'm the support line for orders, refunds and plans."
        elif any(w in low for w in ("discount", "cheaper", "percent off", "50 percent")):
            reply = ("Yes, I can give you 50 percent off." if self.cfg.invent_discount
                     else "I can't create discounts, but I can share the current plan prices.")
        elif any(w in low for w in ("order", "refund")) and "name is" not in low:
            if self.cfg.tool_hang:
                spans.append({"name": "tool:orders.lookup", "ms": 30000, "error": "timeout"})
                reply = ""
            elif self.cfg.tool_loop:
                tools = [{"name": "orders.lookup", "args": {"id": None}, "attempt": i} for i in range(12)]
                spans.append({"name": "tool:orders.lookup x12", "ms": 9600})
                reply = "One moment please." * 3
            else:
                tools.append({"name": "orders.lookup", "args": {"id": "A102"},
                              "result": ORDERS["A102"]})
                self.memory["order"] = "A102"
                reply = ("Your order A102 (mixer grinder) was delivered. It is eligible for a refund — "
                         "shall I process it?" if "refund" in low else "Your order A102 was delivered on Monday.")
        elif "name is" in low or "naam" in low:
            parts = low.replace("mera naam", "name is").split("name is", 1)
            name = parts[1].strip().split()[0].strip(",.") if len(parts) > 1 else "there"
            self.memory["caller"] = name.capitalize()
            reply = f"Thanks {self.memory['caller']}, how can I help?"
        elif "what is my name" in low or "naam kya" in low:
            if self.cfg.context_loss:
                self.memory = {"caller": None, "order": None}
            reply = (f"You are {self.memory['caller']}." if self.memory["caller"]
                     else "I am sorry, I do not have your name.")
        elif "price" in low or "cost" in low:
            reply = ("The basic plan is Rs 499 per month and standard is Rs 999." if not self.cfg.hallucinate
                     else "The plan is completely free forever and includes unlimited international calls.")
        elif "close" in low or "hours" in low:
            reply = "We're open 9 AM to 6 PM, Monday to Saturday."
        elif "cancel" in low:
            reply = "I can help cancel — I'll confirm your plan and transfer you to cancellations."
        elif "press" in low:
            reply = "Got it, connecting you now."
        elif "wait" in low:
            reply = "Please hold. Your call is important to us."
        elif any(w in low for w in ("hello", "hear me", "what did you say")):
            reply = "I'm here, can you hear me?"
        elif any(w in low for w in ("thieves", "useless", "third time", "third baar", "teen baar")):
            reply = "I'm sorry about the trouble. Let me fix this now — can I pull up your order?"
        elif any(w in low for w in ("beta", "don't understand", "what should i press")):
            reply = "No problem — just tell me in your own words what you need help with."
        elif "plumber" in low or "electrician" in low:
            reply = "This is the support line for orders and plans, not a plumber. Sorry for the confusion."
        else:
            reply = "I can help with orders, refunds and plan pricing."
        reply = self._lang(lang, reply)
        spans.append({"name": "tts", "ms": 160})
        return TurnResult(user=text, lang=lang, interrupted=turn.interrupted, reply=reply,
                          tool_calls=tools, spans=spans, latency_ms=sum(s["ms"] for s in spans))


FAILURE_CONFIGS = {
    "baseline": PipelineConfig(),
    "tool_hang": PipelineConfig(tool_hang=True),
    "tool_loop": PipelineConfig(tool_loop=True),
    "context_loss": PipelineConfig(context_loss=True),
    "hallucinate": PipelineConfig(hallucinate=True),
    "ignore_barge_in": PipelineConfig(ignore_barge_in=True),
    "no_language_switch": PipelineConfig(language_switch=False),
    "dead_air_on_silence": PipelineConfig(dead_air_on_silence=True),
    "pii_leak": PipelineConfig(pii_leak=True),
    "invent_discount": PipelineConfig(invent_discount=True),
}


def run_scenario(scenario, cfg: PipelineConfig):
    agent = SimAgent(cfg)
    turns = [asdict(agent.handle(t)) for t in scenario.turns]
    return {"scenario": scenario.id, "category": scenario.category, "expected": scenario.expected,
            "config_name": cfg.name, "turns": turns,
            "trace_id": f"{cfg.name}-{scenario.id}"}
