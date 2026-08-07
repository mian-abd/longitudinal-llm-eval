"""Export the Fantastic Bugs response matrices with persistent item identifiers.

WHY PERSISTENT IDENTIFIERS MATTER HERE

RQ2 joins three things per item: our Rasch fit statistics, their correlation
based anomaly statistics, and where available an independent expert label.
Those are produced by different tools at different times, and our pipeline
drops constant items before fitting, which changes column positions. Joining
by position after that filtering silently misaligns items.

The obvious alternative, the question text, is also unsafe: the texts are not
unique. OpenBookQA has 498 distinct texts across 500 items and MMLU-math has
265 across 271, so a text join would collapse or duplicate rows.

Each item therefore gets an identifier minted here from its position in the
original, unfiltered matrix, and that identifier travels through every later
transformation. Question text is retained as metadata for joining to the
curated expert-reviewed set, where it is the only available key, and the
coverage of that join is measured rather than assumed.

Usage:
    python python/prep_fantastic_bugs.py
"""

from pathlib import Path
import sys

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]

HF_ROOT = PROJECT_ROOT / "data" / "fantastic-bugs-hf"

CSV_DIRECTORY = PROJECT_ROOT / "csv"

RESULTS_DIRECTORY = PROJECT_ROOT / "results"

# Taken verbatim from the pinned src/config.py, with the two synthetic
# datasets excluded. Shapes are the authors' own annotations and are asserted
# rather than trusted.
DATASETS = {
    "gsm": ("lite_gsm_results_enhanced", (90, 997)),
    "mmlumath": ("mmlu_mmlu_results_enhanced", (79, 271)),
    "airbench": ("air-bench_air-bench_2024_results", (41, 5693)),
    "thaiexam": ("thaiexam_thai_exam_results", (40, 560)),
    "medqa": ("lite_med_qa_results", (91, 998)),
    "legalbench": ("lite_legalbench_results", (91, 1997)),
    "wikifact": ("classic_wikifact_results", (67, 5512)),
    "openbookqa": ("lite_commonsense_results", (91, 500)),
    "boolq": ("classic_boolq_results", (67, 3316)),
    "bbq": ("classic_bbq_results", (42, 1000)),
    "mmluclinical": ("mmlu_mmlu_clinical_knowledge_results", (79, 252)),
    "mmlumedicine": ("mmlu_mmluprofessional_medicine_results", (79, 261)),
    "mmlu5subject": ("lite_mmlu_results", (91, 565)),
}

# Curated expert-reviewed splits, keyed to the dataset they came from.
CURATED_SPLITS = {
    "gsm": "gsm-00000-of-00001.parquet",
    "mmlumath": "mmlu_math-00000-of-00001.parquet",
    "mmlu5subject": "mmlu_5subject-00000-of-00001.parquet",
    "medqa": "med_qa-00000-of-00001.parquet",
    "mmluclinical": "mmlu_clinical_knowledge-00000-of-00001.parquet",
    "mmlumedicine": "mmlu_professional_medicine-00000-of-00001.parquet",
    "thaiexam": "thaiexam-00000-of-00001.parquet",
    "openbookqa": "openbookqa-00000-of-00001.parquet",
    "airbench": "airbench-00000-of-00001.parquet",
}

# Column-index levels that describe the item rather than carrying bulk text.
COMPACT_LEVELS = {"scenario", "benchmark", "z", "platinum_label"}

CSV_DIRECTORY.mkdir(parents=True, exist_ok=True)
RESULTS_DIRECTORY.mkdir(parents=True, exist_ok=True)

if not HF_ROOT.exists():
    raise FileNotFoundError(
        f"{HF_ROOT} not found. Run python/fetch_fantastic_bugs.py first."
    )


def normalise_text(value) -> str:
    """Collapse whitespace so text joins are not defeated by formatting."""
    if value is None:
        return ""
    return " ".join(str(value).split())


def repair_mojibake(text: str) -> str:
    """Undo UTF-8 bytes that were decoded as MacRoman.

    The curated parquet files carry mangled text: a degree sign appears as
    two characters and a right single quote as three. The pattern is UTF-8
    bytes read back through the MacRoman code page, so re-encoding as
    MacRoman and decoding as UTF-8 restores the original.

    Without this repair the text join to the response matrices loses 31 of
    the 404 curated items, 28 of them in MedQA alone, which would silently
    shrink the expert-reviewed comparison set. Text that is already correct
    fails to encode as MacRoman, or decodes to something different, and is
    returned unchanged.
    """
    try:
        return text.encode("mac_roman").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text


summary_rows = []
problems = []

for name, (filename, expected_shape) in DATASETS.items():
    pickle_path = HF_ROOT / "raw" / f"{filename}.pkl"

    if not pickle_path.exists():
        problems.append(f"{name}: {pickle_path.name} missing")
        continue

    frame = pd.read_pickle(pickle_path)

    # --- shape and orientation ---
    if frame.shape != expected_shape:
        problems.append(
            f"{name}: shape {frame.shape} does not match the documented "
            f"{expected_shape}"
        )

    # Three of these datasets contain missing responses: not every model was
    # run on every item. Casting straight to an integer type turns NaN into
    # an arbitrary value and writes corrupted data, so missingness is measured
    # and preserved instead. Rasch estimation handles missing responses
    # natively, so the items remain usable.
    raw_values = frame.to_numpy(dtype=float)
    n_missing = int(np.isnan(raw_values).sum())
    observed_values = np.unique(raw_values[~np.isnan(raw_values)])

    if not set(observed_values.tolist()).issubset({0.0, 1.0}):
        problems.append(
            f"{name}: non-missing values are not binary, found "
            f"{observed_values[:8]}"
        )

    pct_missing = 100 * n_missing / raw_values.size

    level_names = list(frame.columns.names)

    # --- persistent identifier from original position ---
    item_ids = [f"{name}_{position:05d}" for position in range(frame.shape[1])]

    # --- item metadata, one row per item ---
    metadata = pd.DataFrame({"fb_item_id": item_ids})
    metadata["original_position"] = range(frame.shape[1])

    for level_index, level_name in enumerate(level_names):
        level_values = frame.columns.get_level_values(level_index)
        column_name = level_name if level_name else f"level_{level_index}"
        if level_name == "input.text":
            metadata["question_text"] = [normalise_text(v) for v in level_values]
        elif level_name in COMPACT_LEVELS:
            metadata[column_name] = list(level_values)
        # Bulk answer text is not carried into the metadata file; it is
        # available from the source pickle if ever needed.

    has_platinum = "platinum_label" in metadata.columns

    # --- responses, with identifiers as column names ---
    responses = pd.DataFrame(
        raw_values,
        index=frame.index.astype(str),
        columns=item_ids,
    )
    responses.index.name = "model"

    # Write integers where observed and an empty field where missing, so the
    # CSV reads back as 0/1 with NA rather than as floats.
    responses = responses.astype("Int8")

    responses.to_csv(CSV_DIRECTORY / f"fb_{name}.csv")
    metadata.to_csv(CSV_DIRECTORY / f"fb_{name}_itemmeta.csv", index=False)

    # --- curated expert-reviewed overlap ---
    n_curated = 0
    n_matched = 0

    if name in CURATED_SPLITS:
        curated_path = HF_ROOT / "data" / CURATED_SPLITS[name]
        if curated_path.exists():
            curated = pd.read_parquet(curated_path)
            n_curated = len(curated)

            matrix_texts = set(metadata["question_text"])

            # Coverage is counted as the share of CURATED items that find a
            # home in the matrix, not the share of matrix items that appear
            # curated. The latter over-counts wherever two items share a
            # question text.
            curated_texts = set()
            n_matched = 0

            for raw_question in curated["question"]:
                plain = normalise_text(raw_question)
                repaired = normalise_text(repair_mojibake(str(raw_question)))

                if plain in matrix_texts:
                    curated_texts.add(plain)
                    n_matched += 1
                elif repaired in matrix_texts:
                    curated_texts.add(repaired)
                    n_matched += 1

            metadata["in_curated_set"] = metadata["question_text"].isin(
                curated_texts
            )
            metadata.to_csv(
                CSV_DIRECTORY / f"fb_{name}_itemmeta.csv", index=False
            )

            if n_matched < n_curated:
                problems.append(
                    f"{name}: only {n_matched} of {n_curated} curated items "
                    f"could be matched to the response matrix"
                )
        else:
            problems.append(f"{name}: curated split missing")

    n_duplicate_texts = int(
        frame.shape[1] - metadata["question_text"].nunique()
    ) if "question_text" in metadata.columns else -1

    summary_rows.append(
        {
            "dataset": name,
            "source_file": filename,
            "n_models": frame.shape[0],
            "n_items": frame.shape[1],
            "shape_matches": frame.shape == expected_shape,
            "n_missing_responses": n_missing,
            "pct_missing_responses": round(pct_missing, 2),
            "n_duplicate_question_texts": n_duplicate_texts,
            "has_platinum_label": has_platinum,
            "n_platinum_problematic": (
                int((metadata["platinum_label"] == 0).sum())
                if has_platinum
                else 0
            ),
            "n_curated_reviewed": n_curated,
            "n_curated_matched_by_text": n_matched,
            "curated_join_coverage_pct": (
                round(100 * n_matched / n_curated, 1) if n_curated else None
            ),
            "column_levels": "|".join(str(x) for x in level_names),
        }
    )

    print(
        f"{name:14s} {frame.shape[0]:3d} x {frame.shape[1]:5d}"
        f" | missing {pct_missing:5.2f}%"
        f" | dup texts {n_duplicate_texts:4d}"
        f" | platinum {'yes' if has_platinum else ' no'}"
        f" | curated {n_curated:3d} matched {n_matched:3d}"
    )

summary = pd.DataFrame(summary_rows)
summary.to_csv(RESULTS_DIRECTORY / "rq2_curated_counts.csv", index=False)

print()
print(f"Datasets exported: {len(summary)}")
print(f"Total curated reviewed items: {summary['n_curated_reviewed'].sum()}")

platinum_datasets = summary[summary["has_platinum_label"]]
print()
print("Datasets carrying independent expert labels:")
for _, row in platinum_datasets.iterrows():
    print(
        f"  {row['dataset']:14s} {row['n_platinum_problematic']:4d}"
        f" problematic of {row['n_items']}"
    )

print()
if problems:
    print("PROBLEMS:")
    for problem in problems:
        print(f"  - {problem}")
    sys.exit(1)

print("PASS: all matrices exported with persistent identifiers.")
