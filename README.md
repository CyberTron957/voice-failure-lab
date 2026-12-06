# voice-failure-lab

Test suite + silent-failure injector + plain-language checks for voice agents,
with an Indian-calling focus (accents, Hindi/Telugu code-switching, barge-in,
background noise, IVRs, digit/address dictation, dead air).

- `scenarios.json` — 20 scenarios, import-ready as a Hamming test suite
- `agent_sim.py` — runs 7 agent configs (baseline + 6 injected silent failures)
  over all 20 scenarios, emits OTel-style spans + transcripts to `traces/`
- `checks.py` — 7 plain-language checks judge every conversation, writes
  `report.md` and `autofix.patch.json` (the config diff that fixes each failure)

```bash
python agent_sim.py && python checks.py
```

Latest run: 140 conversations, 6 injected failure modes, all detected —
tool hang (dead air + latency), tool loop, context loss, hallucinated pricing,
ignored barge-in, no language switch.

**Why this is useful to a voice-AI team:** the scenarios are the part most teams
don't have — real Indian call behaviour, not generic "say hello" tests.
