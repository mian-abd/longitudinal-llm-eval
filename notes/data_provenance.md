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
