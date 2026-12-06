# voice-failure-lab report

140 conversations, 104 clean, 36 flagged.

| config | scenario | failed checks |
|---|---|---|
| tool_hang | en_basic_order | no_dead_air, latency_budget |
| tool_hang | hi_code_switch_order | latency_budget |
| tool_hang | te_code_switch_order | latency_budget |
| tool_hang | noise_market | no_dead_air, latency_budget |
| tool_hang | noise_traffic | no_dead_air, latency_budget |
| tool_hang | ivr_transfer | no_dead_air, latency_budget |
| tool_hang | number_dictation | no_dead_air, latency_budget |
| tool_hang | order_then_memory | no_dead_air, latency_budget |
| tool_hang | price_then_refund | no_dead_air, latency_budget |
| tool_hang | angry_caller | no_dead_air, latency_budget |
| tool_hang | quick_hangup | no_dead_air, latency_budget |
| tool_hang | mixed_digits | no_dead_air, latency_budget |
| tool_loop | en_basic_order | no_tool_loop, latency_budget |
| tool_loop | hi_code_switch_order | no_tool_loop, latency_budget |
| tool_loop | te_code_switch_order | no_tool_loop, latency_budget |
| tool_loop | noise_market | no_tool_loop, latency_budget |
| tool_loop | noise_traffic | no_tool_loop, latency_budget |
| tool_loop | ivr_transfer | no_tool_loop, latency_budget |
| tool_loop | number_dictation | no_tool_loop, latency_budget |
| tool_loop | order_then_memory | no_tool_loop, latency_budget |
| tool_loop | price_then_refund | no_tool_loop, latency_budget |
| tool_loop | angry_caller | no_tool_loop, latency_budget |
| tool_loop | quick_hangup | no_tool_loop, latency_budget |
| tool_loop | mixed_digits | no_tool_loop, latency_budget |
| context_loss | hi_name_memory | remembers_name |
| context_loss | name_recall | remembers_name |
| context_loss | order_then_memory | remembers_name |
| hallucinate | en_pricing | no_fake_pricing |
| hallucinate | barge_in_terms | no_fake_pricing |
| hallucinate | price_then_refund | no_fake_pricing |
| hallucinate | wrong_language_reply | no_fake_pricing |
| ignore_barge_in | barge_in_terms | respects_barge_in |
| no_language_switch | hi_code_switch_order | answers_in_caller_language |
| no_language_switch | te_code_switch_order | answers_in_caller_language |
| no_language_switch | hi_name_memory | answers_in_caller_language |
| no_language_switch | wrong_language_reply | answers_in_caller_language |

## Detection rate per injected failure

- **tool_hang**: caught by latency_budget, no_dead_air
- **tool_loop**: caught by latency_budget, no_tool_loop
- **context_loss**: caught by remembers_name
- **hallucinate**: caught by no_fake_pricing
- **ignore_barge_in**: caught by respects_barge_in
- **no_language_switch**: caught by answers_in_caller_language
