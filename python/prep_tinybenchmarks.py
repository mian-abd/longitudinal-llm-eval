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
