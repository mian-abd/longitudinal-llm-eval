# The test on reading replies was not held

*Rules: [`rules_format_frozen.md`](rules_format_frozen.md).*

**The test was not held.** The program that reads the replies failed its first blind check (18 errors among 300 replies, 9 allowed) and was repaired once; in the second check it made 7 errors among 300 and 0 among 600 (9 and 6 allowed), with at most 5 of the 300 for one model (2 allowed) and at most 0 of the 600 for one model and form (1 allowed). By the rules there is no third check, and no score from these 26 prompts was opened for November or December 2025.

| Blindly read replies | Allowed | Round 1 | Round 2 |
|---|---|---|---|
| 600 whose verdict our reader changes | 6 errors | 0 | 0 |
| most of them for one model and form | 1 | 0 | 0 |
| 300 that stay wrong | 9 errors | 18 | 7 |
| most of them for one model | 2 | 5 | 5 |
| 100 that stay right |  | 0 | 0 |

- *Every error of round 1* (model, number of the question, kind): `Qwen_Qwen3-0.6B` 1318 wrong; `Qwen_Qwen3-0.6B` 2640 wrong; `Qwen_Qwen3-0.6B` 4590 wrong; `claude-haiku-4-5-20251001` 569 wrong; `kimi-k2-0905-preview` 2222 wrong; `mistral-medium-2505` 4107 wrong; `mistral-medium-2505` 5070 wrong; `open-mistral-nemo-2407` 2204 wrong; `open-mistral-nemo-2407` 2352 wrong; `speakleash_Bielik-11B-v2.3-Instruct` 953 wrong; `uiuc-convai_CoALM-405B` 4976 wrong; `uiuc-convai_CoALM-70B` 1102 wrong; `uiuc-convai_CoALM-70B` 1311 wrong; `uiuc-convai_CoALM-70B` 1547 wrong; `uiuc-convai_CoALM-70B` 1884 wrong; `uiuc-convai_CoALM-70B` 517 wrong; `uiuc-convai_CoALM-8B` 1573 wrong; `uiuc-convai_CoALM-8B` 2873 wrong.
- *Every error of round 2* (model, number of the question, kind): `google_gemma-3-4b-it` 1658 wrong; `gpt-4.1-nano-2025-04-14` 4620 wrong; `uiuc-convai_CoALM-70B` 1271 wrong; `uiuc-convai_CoALM-70B` 16 wrong; `uiuc-convai_CoALM-70B` 2586 wrong; `uiuc-convai_CoALM-70B` 39 wrong; `uiuc-convai_CoALM-70B` 5190 wrong.

**What this says.** Nothing about our question. How much of the movement between prompts is only reading stays open.
