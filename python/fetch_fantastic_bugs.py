"""Download the Fantastic Bugs data needed for RQ2, and nothing else.

WHY THIS IS NOT A PLAIN snapshot_download

The `stair-lab/fantastic-bugs` dataset repository contains `raw/long.pkl` at
roughly 40 GB and `raw/library.tar.gz` at roughly 172 MB. Neither is needed
here: `long.pkl` holds per-response detail that feeds the authors' LLM-judge
pipeline, which this project does not reproduce. An unrestricted
`snapshot_download` pulls both.

What RQ2 needs is about 385 MB:

    raw/*_results*.pkl   binary response matrices, models x items
    raw/model_info.csv   model metadata
    data/*.parquet       the 404 curated anomalous items with expert reviews

WHY THE REVISION IS PINNED

A dataset on the Hub can change under a fixed name. Recording the resolved
commit hash is what makes an RQ2 result reproducible later; the package
versions alone are not enough. The resolved revision is written to
notes/data_provenance.md by this script's output rather than left implicit.

Usage:
    python python/fetch_fantastic_bugs.py
"""

from pathlib import Path
import sys

from huggingface_hub import snapshot_download
from huggingface_hub import HfApi

PROJECT_ROOT = Path(__file__).resolve().parents[1]

LOCAL_DIRECTORY = PROJECT_ROOT / "data" / "fantastic-bugs-hf"

REPO_ID = "stair-lab/fantastic-bugs"

ALLOW_PATTERNS = [
    "data/*.parquet",
    "raw/*_results*.pkl",
    "raw/model_info.csv",
]

# Files that must NOT be present afterwards. Asserting their absence turns a
# silent 40 GB download into a loud failure.
FORBIDDEN_FILES = [
    "raw/long.pkl",
    "raw/library.tar.gz",
]

EXPECTED_MAXIMUM_BYTES = 600 * 1024 * 1024


# ------------------------------------------------------------
# 1. RESOLVE AND RECORD THE REVISION
# ------------------------------------------------------------

api = HfApi()

repo_info = api.repo_info(
    repo_id=REPO_ID,
    repo_type="dataset",
)

resolved_revision = repo_info.sha

print(f"Repository: {REPO_ID}")
print(f"Resolved revision: {resolved_revision}")
print()


# ------------------------------------------------------------
# 2. DOWNLOAD ONLY WHAT IS NEEDED
# ------------------------------------------------------------

print("Downloading the response matrices, model metadata, and curated items.")
print("Deliberately excluded: raw/long.pkl (~40 GB), raw/library.tar.gz.")
print()

download_path = snapshot_download(
    repo_id=REPO_ID,
    repo_type="dataset",
    revision=resolved_revision,
    local_dir=str(LOCAL_DIRECTORY),
    allow_patterns=ALLOW_PATTERNS,
)

download_root = Path(download_path)


# ------------------------------------------------------------
# 3. VERIFY WHAT ARRIVED
# ------------------------------------------------------------

problems = []

for forbidden in FORBIDDEN_FILES:
    candidate = download_root / forbidden
    if candidate.exists():
        problems.append(
            f"{forbidden} was downloaded despite being excluded "
            f"({candidate.stat().st_size / 1024**3:.1f} GB)"
        )

downloaded_files = [
    path for path in download_root.rglob("*")
    if path.is_file() and ".cache" not in path.parts
]

total_bytes = sum(path.stat().st_size for path in downloaded_files)

print(f"Files downloaded: {len(downloaded_files)}")
print(f"Total size: {total_bytes / 1024**2:.1f} MB")
print()

if total_bytes > EXPECTED_MAXIMUM_BYTES:
    problems.append(
        f"total download is {total_bytes / 1024**3:.1f} GB, "
        f"far above the expected size"
    )

parquet_files = sorted(download_root.glob("data/*.parquet"))
pickle_files = sorted(download_root.glob("raw/*.pkl"))

print(f"Curated parquet splits: {len(parquet_files)}")
for path in parquet_files:
    print(f"  {path.name:52s} {path.stat().st_size / 1024:8.1f} KB")

print()
print(f"Response matrices: {len(pickle_files)}")
for path in pickle_files:
    print(f"  {path.name:52s} {path.stat().st_size / 1024**2:8.1f} MB")

if len(parquet_files) != 9:
    problems.append(
        f"expected 9 curated parquet splits, found {len(parquet_files)}"
    )

model_info_path = download_root / "raw" / "model_info.csv"
if not model_info_path.exists():
    problems.append("raw/model_info.csv is missing")

print()

if problems:
    print("VERIFICATION FAILED:")
    for problem in problems:
        print(f"  - {problem}")
    sys.exit(1)

print("PASS: only the required files were downloaded and all are present.")
print()
print("Record this in notes/data_provenance.md:")
print(f"  dataset revision: {resolved_revision}")
print(f"  local path:       data/fantastic-bugs-hf/")
print(f"  total size:       {total_bytes / 1024**2:.1f} MB")
