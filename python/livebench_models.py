"""The 38 models that answered both the June 2024 and the November 2024 questions of LiveBench, with family and release month.
Months are public release dates, most of them part of the name. Written before any score was read. Output: results/livebench_models.csv"""
import csv
M = """Qwen2.5-72B-Instruct-Turbo qwen 2024-09|Qwen2.5-7B-Instruct-Turbo qwen 2024-09|Qwen2.5-Coder-32B-Instruct qwen 2024-11|chatgpt-4o-latest-2025-03-27 openai 2025-03
claude-3-5-haiku-20241022 anthropic 2024-10|claude-3-5-sonnet-20240620 anthropic 2024-06|claude-3-5-sonnet-20241022 anthropic 2024-10|claude-3-haiku-20240307 anthropic 2024-03|claude-3-opus-20240229 anthropic 2024-02
command-r-03-2024 cohere 2024-03|command-r-08-2024 cohere 2024-08|command-r-plus-04-2024 cohere 2024-04|command-r-plus-08-2024 cohere 2024-08|deepseek-chat deepseek 2024-09
gemini-1.5-flash-001 gemini 2024-05|gemini-1.5-flash-002 gemini 2024-09|gemini-1.5-flash-8b-exp-0827 gemini 2024-08|gemini-1.5-flash-exp-0827 gemini 2024-08|gemini-1.5-pro-001 gemini 2024-05|gemini-1.5-pro-002 gemini 2024-09|gemini-1.5-pro-exp-0827 gemini 2024-08|gemini-exp-1114 gemini 2024-11|gemini-exp-1121 gemini 2024-11
gemma-2-27b-it gemma 2024-06|gemma-2-9b-it gemma 2024-06|gpt-4-0125-preview openai 2024-01|gpt-4-turbo-2024-04-09 openai 2024-04|gpt-4o-2024-05-13 openai 2024-05|gpt-4o-2024-08-06 openai 2024-08|gpt-4o-2024-11-20 openai 2024-11|gpt-4o-mini-2024-07-18 openai 2024-07
grok-3-beta xai 2025-02|mistral-large-2407 mistral 2024-07|mistral-small-2402 mistral 2024-02|o1-mini-2024-09-12 openai 2024-09|o1-preview-2024-09-12 openai 2024-09|sonar perplexity 2025-01|step-2-16k-202411 stepfun 2024-11"""
rows = [x.split() for x in M.replace("\n", "|").split("|")]
assert len(rows) == 38 and all(len(r) == 3 for r in rows)
with open("results/livebench_models.csv", "w", newline="") as f:
    csv.writer(f).writerows([["model", "family", "released"]] + rows)
