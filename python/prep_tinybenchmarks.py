"""Convert tinyBenchmarks lb.pickle into six binary response CSV files."""

from pathlib import Path
import pickle

import numpy as np
import pandas as pd


# ------------------------------------------------------------
# 1. LOCATE THE PROJECT FILES
# ------------------------------------------------------------

# This script lives inside project/python/.
# parents[1] therefore points to the project root.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Path to the downloaded tinyBenchmarks pickle.
PICKLE_PATH = (
    PROJECT_ROOT
    / "data"
    / "tinyBenchmarks"
    / "tutorials"
    / "data"
    / "lb.pickle"
)

# Directory where processed benchmark CSVs will be stored.
CSV_DIRECTORY = PROJECT_ROOT / "csv"


# ------------------------------------------------------------
# 2. VALIDATE THE INPUT
# ------------------------------------------------------------

if not PICKLE_PATH.exists():
    raise FileNotFoundError(
        f"Could not find the tinyBenchmarks pickle at:\n{PICKLE_PATH}"
    )

CSV_DIRECTORY.mkdir(
    parents=True,
    exist_ok=True,
)


# ------------------------------------------------------------
# 3. LOAD THE PICKLE
# ------------------------------------------------------------

print(f"Loading: {PICKLE_PATH}")

with PICKLE_PATH.open("rb") as pickle_file:
    leaderboard_data = pickle.load(pickle_file)

# The pickle should contain a list of model names.
models = leaderboard_data["models"]

print(f"Number of models: {len(models)}")

if len(models) != 395:
    raise ValueError(
        f"Expected 395 models, but found {len(models)}."
    )


# ------------------------------------------------------------
# 4. IDENTIFY BENCHMARK KEYS
# ------------------------------------------------------------

available_keys = list(
    leaderboard_data["data"].keys()
)

# MMLU is split into 57 subject-specific matrices.
# Detecting them automatically avoids manually mistyping a subject name.
mmlu_keys = sorted(
    key
    for key in available_keys
    if key.startswith("harness_hendrycksTest_")
    and key.endswith("_5")
)

print(f"Number of MMLU subject keys: {len(mmlu_keys)}")

if len(mmlu_keys) != 57:
    raise ValueError(
        f"Expected 57 MMLU subject keys, but found {len(mmlu_keys)}."
    )

benchmark_keys = {
    "arc": [
        "harness_arc_challenge_25",
    ],
    "hellaswag": [
        "harness_hellaswag_10",
    ],
    "winogrande": [
        "harness_winogrande_5",
    ],
    "gsm8k": [
        "harness_gsm8k_5",
    ],
    "truthfulqa": [
        "harness_truthfulqa_mc_0",
    ],
    "mmlu": mmlu_keys,
}


# ------------------------------------------------------------
# 5. DEFINE THE EXPECTED FINAL SHAPES
# ------------------------------------------------------------

expected_shapes = {
    "arc": (395, 1172),
    "hellaswag": (395, 10042),
    "winogrande": (395, 1267),
    "gsm8k": (395, 1319),
    "truthfulqa": (395, 817),
    "mmlu": (395, 14042),
}


# ------------------------------------------------------------
# 6. CONVERT EACH BENCHMARK
# ------------------------------------------------------------

shape_records = []

for benchmark_name, source_keys in benchmark_keys.items():
    print(f"\nProcessing {benchmark_name}...")

    # Confirm every requested source key exists.
    missing_keys = [
        key
        for key in source_keys
        if key not in leaderboard_data["data"]
    ]

    if missing_keys:
        raise KeyError(
            f"{benchmark_name} is missing keys: {missing_keys}"
        )

    # Each source correctness array is stored as:
    #
    #     items x models
    #
    # Stack all item rows and then transpose to:
    #
    #     models x items
    source_arrays = [
        np.asarray(
            leaderboard_data["data"][key]["correctness"]
        )
        for key in source_keys
    ]

    # Record how many items each source key contributes, in the exact
    # order the blocks are stacked.
    #
    # This is captured here, at the point of generation, rather than
    # reconstructed later from the finished matrix. The code that builds
    # the concatenation is the only code that knows the mapping for
    # certain, so provenance is emitted alongside the data it describes.
    source_block_sizes = [
        source_array.shape[0]
        for source_array in source_arrays
    ]

    response_matrix = np.vstack(
        source_arrays
    ).T

    # Fail instead of silently converting missing or invalid values.
    if not np.isfinite(response_matrix).all():
        raise ValueError(
            f"{benchmark_name} contains NaN or infinite values."
        )

    # Rasch models require binary responses.
    # Values at or above 0.5 become 1; lower values become 0.
    response_matrix = (
        response_matrix >= 0.5
    ).astype(np.int8)

    actual_shape = response_matrix.shape
    expected_shape = expected_shapes[benchmark_name]

    print(f"Actual shape:   {actual_shape}")
    print(f"Expected shape: {expected_shape}")

    if actual_shape != expected_shape:
        raise ValueError(
            f"{benchmark_name} has shape {actual_shape}, "
            f"but expected {expected_shape}."
        )

    unique_values = np.unique(
        response_matrix
    )

    if not set(unique_values).issubset({0, 1}):
        raise ValueError(
            f"{benchmark_name} contains non-binary values: "
            f"{unique_values}"
        )

    # Give every item a stable, readable name.
    item_names = [
        f"{benchmark_name}_{item_number}"
        for item_number in range(
            1,
            response_matrix.shape[1] + 1,
        )
    ]

    # Create the CSV table.
    benchmark_frame = pd.DataFrame(
        response_matrix,
        columns=item_names,
    )

    # Add model names as the first column.
    benchmark_frame.insert(
        0,
        "model",
        models,
    )

    output_path = (
        CSV_DIRECTORY
        / f"{benchmark_name}.csv"
    )

    benchmark_frame.to_csv(
        output_path,
        index=False,
    )

    shape_records.append(
        {
            "benchmark": benchmark_name,
            "models": actual_shape[0],
            "items": actual_shape[1],
            "file": str(output_path),
        }
    )

    print(f"Saved: {output_path}")

    # --------------------------------------------------------
    # 6b. EMIT THE MMLU SUBJECT MAP
    # --------------------------------------------------------

    # MMLU is a concatenation of 57 subject blocks, but the exported
    # column names carry only a running index. A Rasch model fit to the
    # pooled matrix would assume a single latent trait spanning abstract
    # algebra through world religions, which is not defensible, so the
    # per-subject fits are the primary analysis and they need to know
    # which columns belong to which subject.

    if benchmark_name == "mmlu":
        subject_names = [
            source_key
            .removeprefix("harness_hendrycksTest_")
            .removesuffix("_5")
            for source_key in source_keys
        ]

        subject_map = pd.DataFrame(
            {
                "column_name": item_names,
                "subject": np.repeat(
                    subject_names,
                    source_block_sizes,
                ),
                "subject_position": np.concatenate(
                    [
                        np.arange(
                            1,
                            block_size + 1,
                        )
                        for block_size in source_block_sizes
                    ]
                ),
                "global_position": np.arange(
                    1,
                    len(item_names) + 1,
                ),
            }
        )

        # Validate the map against the matrix it describes.
        if len(subject_map) != response_matrix.shape[1]:
            raise ValueError(
                f"Subject map has {len(subject_map)} rows but the MMLU "
                f"matrix has {response_matrix.shape[1]} columns."
            )

        if subject_map["subject"].nunique() != 57:
            raise ValueError(
                "Subject map does not contain exactly 57 subjects: "
                f"{subject_map['subject'].nunique()}"
            )

        # Every subject must occupy one contiguous run of columns.
        # If a subject's positions were interleaved, slicing a subject
        # out of the matrix by its range would silently mix subjects.
        block_boundaries = subject_map.groupby(
            "subject",
            sort=False,
        )["global_position"].agg(["min", "max", "count"])

        noncontiguous = block_boundaries[
            (block_boundaries["max"] - block_boundaries["min"] + 1)
            != block_boundaries["count"]
        ]

        if len(noncontiguous) > 0:
            raise ValueError(
                f"These subjects are not contiguous:\n{noncontiguous}"
            )

        # The number of subject changes when reading the columns in
        # order must be exactly 56 for 57 contiguous blocks.
        subject_changes = int(
            (
                subject_map["subject"].values[1:]
                != subject_map["subject"].values[:-1]
            ).sum()
        )

        if subject_changes != 56:
            raise ValueError(
                f"Expected 56 subject transitions, found {subject_changes}."
            )

        subject_map_path = (
            CSV_DIRECTORY
            / "mmlu_subject_map.csv"
        )

        subject_map.to_csv(
            subject_map_path,
            index=False,
        )

        print(f"Saved: {subject_map_path}")
        print(f"Subjects mapped: {subject_map['subject'].nunique()}")
        print(
            "Smallest subject: "
            f"{block_boundaries['count'].idxmin()} "
            f"({block_boundaries['count'].min()} items)"
        )
        print(
            "Largest subject:  "
            f"{block_boundaries['count'].idxmax()} "
            f"({block_boundaries['count'].max()} items)"
        )


# ------------------------------------------------------------
# 7. SAVE AND VALIDATE THE SHAPE REPORT
# ------------------------------------------------------------

shape_report = pd.DataFrame(
    shape_records
)

shape_report_path = (
    CSV_DIRECTORY
    / "benchmark_shapes.csv"
)

shape_report.to_csv(
    shape_report_path,
    index=False,
)

total_items = int(
    shape_report["items"].sum()
)

print("\nFinal benchmark shape report:")
print(
    shape_report.to_string(
        index=False
    )
)

print(f"\nTotal items: {total_items}")

if total_items != 28659:
    raise ValueError(
        f"Expected 28,659 total items, but found {total_items}."
    )

print(
    "\nPASS: all six benchmark matrices have the expected shapes."
)
