# Data Provenance

> Exact versions of every external input used to produce results in this
> repository. Package versions alone are not sufficient for reproducibility:
> upstream datasets and analysis repositories change, and a result is only
> reproducible if the input revision that produced it is recorded.
>
> Each entry lists the pinned revision, the verification command, and the
> checksum observed at the time of recording. If a checksum stops matching, the
> upstream data changed and downstream results must be re-derived rather than
> assumed still valid.

Last updated: 2026-08-06.

---

## Environment

| Component | Version |
|---|---|
| R | 4.5.1 (aarch64-apple-darwin20) |
| mirt | 1.46.1 |
| equateIRT | 2.5.2 |
| data.table | 1.18.4 |
| ggplot2 | 4.0.3 |
| future | 1.75.0 |
| future.apply | 1.20.2 |
| Python | 3.11.15 (conda env `psy`, arm64) |
| numpy | 2.4.6 |
| pandas | 3.0.5 |
| macOS | Tahoe 26.6 |

Full R package state is pinned in `renv.lock`; full session details in
`notes/sessionInfo.txt`; Python environment in `python/environment.yml`.

---

## 1. tinyBenchmarks (RQ1 primary data)

| Field | Value |
|---|---|
| Source | `https://github.com/felipemaiapolo/tinyBenchmarks.git` |
| Local path | `data/tinyBenchmarks/` (gitignored) |
| Pinned commit | `e9a8b1031b0340571beb6c9ca3a27891be09a8fd` |
| Commit date | 2026-07-04 |
| Commit subject | Merge pull request #14 from gukgurgel/main |
| Input file | `tutorials/data/lb.pickle` (~86 MB) |
| Input checksum (MD5) | `e41999a5837c62cacba07cb17e8881fb` |
| License | MIT |
| Paper | Maia Polo et al., arXiv:2402.14992 |

Verify:

```bash
git -C data/tinyBenchmarks rev-parse HEAD
md5 data/tinyBenchmarks/tutorials/data/lb.pickle
```

**Contents used.** `data['models']` (395 model names) and
`data['data'][subscenario]['correctness']`, stored items × models and
transposed to models × items during preparation. Six benchmarks are extracted
from 62 subscenario keys (five single-key benchmarks plus 57
`harness_hendrycksTest_<subject>_5` keys forming MMLU).

**Known limitation.** Correctness is stored as collapsed 0/1 only. The model's
selected answer option is **not** present. Any analysis requiring the chosen
option — notably re-scoring MMLU under corrected answer keys — cannot be run
from this source and must route through Open LLM Leaderboard `details_*`
parquets or HELM per-instance outputs.

### Derived matrices

Produced by `python/prep_tinybenchmarks.py`; gitignored and regenerable.

| File | Shape (models × items) | MD5 |
|---|---|---|
| `csv/arc.csv` | 395 × 1172 | `eaccbeaae96fda6c1b650f6527cb3e58` |
| `csv/gsm8k.csv` | 395 × 1319 | `de03f5e09afe07f91666a786e41efd88` |
| `csv/hellaswag.csv` | 395 × 10042 | `55c4bc56b16913995949b173af514e03` |
| `csv/mmlu.csv` | 395 × 14042 | `77519da853fc29434817bcdd6f1b8954` |
| `csv/truthfulqa.csv` | 395 × 817 | `e4450a7548313bf9969188c8e7f3c37b` |
| `csv/winogrande.csv` | 395 × 1267 | `39e699e100abbf1d72a22c40005ea17c` |
| `csv/benchmark_shapes.csv` | 6 rows | `e5c021e41e5101937f9600df33f3d7a9` |

Total items: 28,659.

Verify:

```bash
md5 csv/*.csv
```

**Binarization.** TruthfulQA correctness is not natively binary and is
thresholded at ≥ 0.5. The same threshold is applied uniformly to all
benchmarks, with an explicit check that every other benchmark was already 0/1
before thresholding, so the operation is a no-op for them.

---

## 2. Fantastic Bugs (RQ2 comparison target)

Acquired 2026-08-07.

| Field | Value |
|---|---|
| Analysis code | `https://github.com/sangttruong/fantastic-bugs` |
| Local path | `data/fantastic-bugs/` (gitignored) |
| **Pinned commit** | `cf7f9a822ba18bf670802685021d470df53832df` |
| Commit date | 2026-01-21 |
| Commit subject | Add unit tests and consolidate HF datasets |
| Dataset | HuggingFace `stair-lab/fantastic-bugs` (dataset repo) |
| **Dataset revision** | `f352dfc90388ed0e67309dd7898bb411469db387` |
| Local path | `data/fantastic-bugs-hf/` (gitignored) |
| Downloaded size | 368.6 MB across 23 files |
| License | MIT |
| Paper | Truong et al., NeurIPS 2025, arXiv:2511.16842 |

Verify:

```bash
git -C data/fantastic-bugs rev-parse HEAD
md5 data/fantastic-bugs/src/config.py data/fantastic-bugs/src/analyze.py data/fantastic-bugs/src/metrics.py
```

**Contents verified.** All 13 non-synthetic response matrices load with the
shapes documented in the authors' `src/config.py`, all non-missing values are
binary, and the nine curated splits contain exactly 404 expert-reviewed items.

**Missing responses.** Three matrices are not fully observed: `boolq` (1.24%
of cells), `legalbench` (0.53%), and `wikifact` (0.14%). Missingness is
preserved as NA rather than coerced, because Rasch estimation handles it
natively and coercing it to an integer type silently corrupts the data.

**Independent expert labels.** Only two matrices carry `platinum_label`:
`gsm` with 88 problematic items of 997, and `mmlumath` with 3 of 271. The
MMLU-math count is too small to support precision or recall estimates, so the
independent-ground-truth analysis rests on GSM8K.

**Text-join repair.** The curated parquet files store question text with
UTF-8 bytes decoded through the MacRoman code page, so a degree sign appears
as `¬∞` and a right single quote as `‚Äô`. Joining on the text as stored
matches only 373 of the 404 curated items, losing 28 of MedQA's 49. Re-encoding
as MacRoman and decoding as UTF-8 restores the original text and brings the
join to **404 of 404**. The repair is applied in
`python/prep_fantastic_bugs.py` and the coverage is asserted rather than
assumed.

### Source-code checksums

The authors' metric implementations are executed directly, so the three
imported modules are checksummed at acquisition. Any change means the metrics
being reproduced are not the ones reviewed, and analysis stops for re-review.

| File | MD5 at acquisition |
|---|---|
| `src/config.py` | `d4db5e39d9337dcea6ad6d71c7ce21e1` |
| `src/analyze.py` | `0430281b729427af9f23feda636e1f7b` |
| `src/metrics.py` | `30708bd8efec3ac1d09dea9f2aab981b` |

**Selective download is required.** The dataset contains `raw/long.pkl` at
approximately 40 GB and `raw/library.tar.gz` at approximately 172 MB, neither of
which is needed: `long.pkl` feeds their LLM-judge pipeline only. Acquisition
restricts to `data/*.parquet`, `raw/*_results*.pkl`, and `raw/model_info.csv`
(approximately 385 MB total) and asserts the excluded files are absent
afterward.

**Source-code checksums.** Because their metric implementations are executed
directly, the three imported modules are checksummed at acquisition and
compared against the versions reviewed during planning. Any difference halts
analysis for re-review rather than silently computing something else.

| File | MD5 at acquisition |
|---|---|
| `src/config.py` | *(to record)* |
| `src/analyze.py` | *(to record)* |
| `src/metrics.py` | *(to record)* |

---

## 3. Planned sources (not yet acquired)

Recorded so their provenance requirements are known before use.

| Source | Purpose | Provenance to pin |
|---|---|---|
| EvalPlus | RQ3 flagship: HumanEval → HumanEval+ | Release tag (v0.1.0) and per-model asset checksums |
| MMLU-Redux 2.0 | RQ3 re-keying pair | HuggingFace dataset revision (`edinburgh-dawg/mmlu-redux-2.0`) |
| Open LLM Leaderboard details | Predicted choices for re-keying | Per-model dataset revisions; leaderboard retired March 2025, snapshots persist |
| metabench | Replication and item text | Zenodo DOI 10.5281/zenodo.12819251; **license CC BY-NC-SA 4.0** — academic use fine, redistribution restricted |

---

## 4. Checksum audit log

Append a row whenever checksums are re-verified or a source is re-acquired.

| Date | Source | Result |
|---|---|---|
| 2026-08-06 | tinyBenchmarks repo + `lb.pickle` + six derived CSVs | Recorded (initial) |
| 2026-08-07 | Fantastic Bugs repo commit, dataset revision, and the three executed modules | Recorded (initial); 13 shapes and 404 curated items verified |

---

## Version 2 inputs (added 2026-12-24)

Read page by page through the Hugging Face dataset viewer API with
`python/fetch_hf_rows.py`, not as original files. Checksums are of the saved
JSON-lines files, so they verify our copy and will not match the source files.
Files live in `data/` (gitignored).

| Local file | Source, config/split | Revision at time of reading | Rows | MD5 | License |
|---|---|---|---|---|---|
| `items/mmlu_test.jsonl` | `cais/mmlu`, all/test | `c30699e8356da336a370243923dbaf21066bb9fe` | 14,042 | `d288d0bf29c0d71788b78e466857f4da` | MIT |
| `items/mmlu_validation.jsonl` | `cais/mmlu`, all/validation | same | 1,531 | `30d359d06eaf150ec31e2a0eed145548` | MIT |
| `items/mmlu_dev.jsonl` | `cais/mmlu`, all/dev | same | 285 | `e84d757b8027d37050080e86b7a1fa43` | MIT |
| `items/mmlu_pro_test.jsonl` | `TIGER-Lab/MMLU-Pro`, default/test | `b189ec765aa7ed75c8acfea42df31fdae71f97be` | 12,032 | `97fc316a7c4520c5c7b9e02b8c83a72f` | MIT |
| `items/mmlu_pro_versions/241199e1/` (**used for matching**; the row above is a later release, kept only for reference) | `TIGER-Lab/MMLU-Pro`, test and validation | `241199e1d7a6b280ed13e61c11a40841cbb58c89` (2024-06-11) | 12,032 | SHA-256 of test file `2bd1ae25ec6c21d94ccc6d29be57cd489c4983e376f12531a968f61f666d8e5c` | MIT |
| `items/gsm8k_test.jsonl` | `openai/gsm8k`, main/test | `740312add88f781978c0658806c59bc2815b9866` | 1,319 | `ec9f1421db867935a9d3561f5531a6a5` | MIT |
| `items/gsm_symbolic_main.jsonl` | `apple/GSM-Symbolic`, main/test | `93b5b3758d9d9841ffe81d6cd2ae2b030685b078` | 5,000 | `ab354ebd6712a5051bfdeae6f81e4690` | CC BY-NC-ND 4.0 |
| `meta/ollb_v1_contents.jsonl` | `open-llm-leaderboard-old/contents` | `791ca1c841030008c6c266562c2b88c9b7196550` | 7,260 | `8e963226712a9489f462a677a8a8b94a` | none listed |
| `meta/ollb_v2_contents.jsonl` | `open-llm-leaderboard/contents` | `9c09a7cae43334062a82cb164f2ef255013dafa2` | 4,576 | `6ce50a182710944c9d6ccaf1a26210c9` | none listed |

The viewer API does not take a revision, so the pinned value is the latest one
listed on the same day. GSM-Symbolic's license forbids sharing modified copies.

Models run on this Mac for the prompt test (log R-035), downloaded 2026-12-25 to
`data/models/` (gitignored): `Qwen/Qwen2-1.5B` (Apache 2.0), `Qwen/Qwen1.5-1.8B` (Tongyi
Qianwen Research licence), `stabilityai/stablelm-3b-4e1t` (CC BY-SA 4.0). Run with PyTorch 2.8.0 and
Transformers 4.57.6 in float16, in a separate environment (`.venv-lm`).
Revisions, in that order: `8a16abf2848eda07cc5253dec660bf1ce007ad7a`,
`7846de7ed421727b318d6605a0bfab659da2c067`, `fa4a6a92fca83c3b4223a3c9bf792887090ebfba`.

RQ2 labels: `raw/lite_gsm_results_enhanced.pkl` from the same pinned revision as in section 2,
MD5 `e8eacad3d8e2fef0073570dc9333ace6`.
