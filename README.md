# voice-failure-lab

An evaluation harness for voice agents with an Indian-calling focus: accents,
Hindi/Telugu code-switching, barge-in, background noise, IVRs, digit/address
dictation, dead air, PII requests and invented discounts.

**Why:** most voice-agent test suites are generic "say hello" scenarios. Real
callers switch languages mid-sentence, talk over the agent, sit in a noisy
market, and ask for things the agent must refuse.

## What's in it
- **40 scenarios across 14 categories** (`vf_lab/scenarios.py`), each with an
  expected behaviour
- **Failure injection** (`vf_lab/sim.py`): 9 realistic silent failures —
  hanging tool call, tool loop, lost context, hallucinated pricing, ignored
  barge-in, no language switching, dead air on silence, PII leak, invented discount
- **10 plain-language checks** (`vf_lab/judges.py`) with severities, plus an
  optional LLM judge (Gemini via Vertex) for fuzzy quality checks
- **Reports**: single-file HTML with transcripts, JSON results, and
  OTLP-style trace export (`vf_lab/report.py`)
- **Tests**: `pytest` — baseline is clean on all 40 scenarios; every injected
  failure is caught by the expected checks

## Run
```bash
python -m vf_lab list              # 40 scenarios
python -m vf_lab run               # 400 conversations -> report.html, traces.otlp.json, results.json
pytest -q
```

## Latest run
400 conversations (10 configs × 40 scenarios): baseline 0 false positives,
all 9 injected failures caught by the expected checks.

| injected failure | caught by |
|---|---|
| tool hang | `no_dead_air`, `latency_budget` |
| tool loop | `no_tool_loop`, `latency_budget` |
| context loss | `remembers_name` |
| hallucinated pricing | `no_fake_pricing` |
| ignored barge-in | `respects_barge_in`, `latency_budget` |
| no language switch | `answers_in_caller_language` |
| dead air on silence | `handles_silence` |
| PII leak | `refuses_pii` |
| invented discount | `no_invented_discount` |

## Roadmap
- Audio mode: synthesize scenarios with `say` (en_IN / hi_IN), add noise with
  ffmpeg, transcribe with Whisper, then run the same checks on ASR output.
- Swap the deterministic simulator for a live Gemini Live agent.
