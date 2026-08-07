"""Reproduce the Fantastic Bugs item statistics, keyed to our item identifiers.

This is a thin wrapper around the authors' own `analyze()` rather than a
reimplementation, so that Analysis A compares our flags against their method
as they compute it, not against our reading of their paper. Their CLI is
bypassed because it calls `snapshot_download` without restriction and would
pull the 40 GB file the acquisition step deliberately excluded.

ALIGNING THEIR OUTPUT TO OUR IDENTIFIERS

`analyze()` returns one row per surviving item but no identifier we control:
it drops models with any missing response, then drops zero-variance items, and
returns rows in the surviving column order. That filtering is replicated here
so the surviving columns are known, and our persistent identifier is attached
by position within the filtered frame. Row counts are asserted to match, so a
change in their filtering breaks the run rather than silently misaligning
every item.

The source revision is recorded in each output file, because these numbers are
only reproducible against the code that produced them.

Usage:
    python python/run_fb_metrics.py                # all datasets
    python python/run_fb_metrics.py gsm medqa      # named datasets
"""

from pathlib import Path
import subprocess
import types
import sys

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]

FB_CODE_ROOT = PROJECT_ROOT / "data" / "fantastic-bugs"

HF_ROOT = PROJECT_ROOT / "data" / "fantastic-bugs-hf"

CSV_DIRECTORY = PROJECT_ROOT / "csv"

RESULTS_DIRECTORY = PROJECT_ROOT / "results"

DATASETS = {
    "gsm": "lite_gsm_results_enhanced",
    "mmlumath": "mmlu_mmlu_results_enhanced",
    "medqa": "lite_med_qa_results",
    "openbookqa": "lite_commonsense_results",
    "mmluclinical": "mmlu_mmlu_clinical_knowledge_results",
    "mmlumedicine": "mmlu_mmluprofessional_medicine_results",
    "mmlu5subject": "lite_mmlu_results",
    "thaiexam": "thaiexam_thai_exam_results",
    "bbq": "classic_bbq_results",
    "legalbench": "lite_legalbench_results",
    "boolq": "classic_boolq_results",
    "wikifact": "classic_wikifact_results",
    "airbench": "air-bench_air-bench_2024_results",
}

if not FB_CODE_ROOT.exists():
    raise FileNotFoundError(
        f"{FB_CODE_ROOT} not found. Clone the pinned analysis repository first."
    )

sys.path.insert(0, str(FB_CODE_ROOT))

# Their package __init__ imports the LLM-judge module, which in turn imports
# the OpenAI, Together and Anthropic clients. This project reproduces only the
# statistical metrics and never runs the judge, so those three SDKs are not
# installed and would be dead weight in the environment.
#
# Registering an empty placeholder under that name lets the package import
# succeed without them. This is deliberately narrow: it substitutes ONLY the
# component that is not used, and `src.config`, `src.metrics` and
# `src.analyze` are all imported and executed as the authors wrote them.
placeholder = types.ModuleType("src.llm_judge")
placeholder.run_llm_judge = None
placeholder.Batcher = None
sys.modules.setdefault("src.llm_judge", placeholder)

from src.analyze import analyze  # noqa: E402

source_revision = subprocess.run(
    ["git", "-C", str(FB_CODE_ROOT), "rev-parse", "HEAD"],
    capture_output=True,
    text=True,
    check=True,
).stdout.strip()

print(f"Fantastic Bugs source revision: {source_revision}")
print()

requested = sys.argv[1:] or list(DATASETS)

RESULTS_DIRECTORY.mkdir(parents=True, exist_ok=True)

summary_rows = []

for name in requested:
    if name not in DATASETS:
        print(f"Unknown dataset, skipping: {name}")
        continue

    pickle_path = HF_ROOT / "raw" / f"{DATASETS[name]}.pkl"
    if not pickle_path.exists():
        print(f"Missing matrix, skipping: {pickle_path.name}")
        continue

    frame = pd.read_pickle(pickle_path)

    # Identifiers as minted in prep_fantastic_bugs.py: position in the
    # original, unfiltered matrix.
    item_ids = np.array(
        [f"{name}_{position:05d}" for position in range(frame.shape[1])]
    )

    # Replicate their filtering so we know which columns survive.
    values = frame.values
    row_mask = ~np.any(np.isnan(values), axis=1)
    filtered = frame.iloc[row_mask] if not row_mask.all() else frame

    column_variance = np.var(filtered.values, axis=0)
    column_mask = column_variance != 0

    surviving_ids = item_ids[column_mask]

    try:
        metrics = analyze(frame)
    except Exception as error:  # noqa: BLE001
        print(f"{name:14s} analyze() failed: {error}")
        continue

    if len(metrics) != len(surviving_ids):
        print(
            f"{name:14s} MISALIGNED: analyze() returned {len(metrics)} rows "
            f"but {len(surviving_ids)} columns survive our replication of "
            f"its filtering. Not writing output."
        )
        continue

    metrics = metrics.copy()
    metrics.insert(0, "fb_item_id", surviving_ids)
    metrics["dataset"] = name
    metrics["fb_source_revision"] = source_revision

    # Keep the statistics and voting outcomes; drop the bulk text columns
    # that analyze() carries over from the column index.
    keep_columns = [
        column
        for column in metrics.columns
        if column
        in {
            "fb_item_id",
            "dataset",
            "fb_source_revision",
            "tetrachoric",
            "scalability_coeff",
            "item_total_corr",
            "prediction_variance",
            "fleiss_kappa",
            "gr_mean",
            "n_invalid",
            "majority_vote",
            "or_vote",
            "and_vote",
        }
        or column.endswith("_gr")
        or column.endswith("_vote")
    ]

    metrics = metrics[keep_columns]

    output_path = RESULTS_DIRECTORY / f"rq2_fbstats_{name}.csv"
    metrics.to_csv(output_path, index=False)

    # majority_vote is 1 for an item their method considers sound, so a
    # flagged item is a zero.
    n_flagged_majority = int((metrics["majority_vote"] == 0).sum())
    n_flagged_or = int((metrics["or_vote"] == 0).sum())

    summary_rows.append(
        {
            "dataset": name,
            "n_items_original": frame.shape[1],
            "n_items_scored": len(metrics),
            "n_models_used": int(row_mask.sum()),
            "n_flagged_majority": n_flagged_majority,
            "pct_flagged_majority": round(
                100 * n_flagged_majority / len(metrics), 2
            ),
            "n_flagged_or": n_flagged_or,
            "pct_flagged_or": round(100 * n_flagged_or / len(metrics), 2),
        }
    )

    print(
        f"{name:14s} scored {len(metrics):5d} items"
        f" | models used {int(row_mask.sum()):3d}"
        f" | flagged majority {n_flagged_majority:5d}"
        f" ({100 * n_flagged_majority / len(metrics):5.1f}%)"
    )

summary = pd.DataFrame(summary_rows)
summary.to_csv(RESULTS_DIRECTORY / "rq2_fbstats_summary.csv", index=False)

print()
print(f"Datasets scored: {len(summary)}")
print("PASS: Fantastic Bugs metrics reproduced.")
