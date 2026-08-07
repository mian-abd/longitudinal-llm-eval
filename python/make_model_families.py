"""Assign each evaluated model to a base-architecture family.

WHY THIS EXISTS

Every uncertainty estimate in this project treats the 395 evaluated models as
if they were 395 independent respondents. They are not. The Open LLM
Leaderboard pool contains base models alongside their instruction-tuned,
chat-tuned, quantised, LoRA-adapted, and merged descendants, and those share
most of their weights. Their responses to the same item are correlated, so the
effective sample size is smaller than the nominal count and any interval
computed under independence is too narrow.

WHY NOT GROUP BY ORGANISATION

The obvious grouping is the account that published the model, and it is wrong
in both directions. Accounts that publish quantisations or merges host
derivatives of many unrelated base models, so grouping by account would pool
models that share nothing. Conversely a single base architecture is fine-tuned
by dozens of unrelated accounts, so grouping by account would split models that
are nearly identical. In this pool no account holds more than 13 of 395 models,
which is far too fragmented to capture the real dependence.

WHAT THIS DOES INSTEAD

Model names are parsed for base-architecture markers. Assignment is by an
ordered rule list, most specific first, and every model records which rule
matched so the mapping can be audited and corrected by hand.

This is a heuristic and is treated as one. Many fine-tunes and merges do not
name their base architecture at all; those are assigned to `unknown` and are
NOT silently pooled, because pooling unrelated models into one cluster would
understate dependence just as badly as ignoring it. The complementary
data-driven clustering, which groups models by the similarity of their actual
response patterns, is computed separately in R and does not depend on names.

Usage:
    python python/make_model_families.py
"""

from pathlib import Path
import csv
import re

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Any benchmark CSV carries the same model list in its first column.
SOURCE_CSV = PROJECT_ROOT / "csv" / "arc.csv"

OUTPUT_CSV = PROJECT_ROOT / "results" / "model_families.csv"

LEADERBOARD_PREFIX = "open-llm-leaderboard/details_"


# ------------------------------------------------------------
# 1. FAMILY RULES
# ------------------------------------------------------------

# Ordered most specific first; the first match wins. The second element is the
# family assigned, which is the BASE ARCHITECTURE rather than the fine-tune
# lineage: a Vicuna checkpoint is a Llama derivative and its responses
# correlate with other Llama derivatives, which is the dependence being
# captured here.
#
# Patterns are matched against the lower-cased model name with separators
# normalised to hyphens.
FAMILY_RULES = [
    # Mixture-of-experts Mistral variants. Checked before plain mistral
    # because their names usually contain both.
    (r"mixtral|8x7b|8x22b|4x7b|2x7b|7bx2|7bx8", "mixtral"),

    # Llama lineage, most specific version first.
    (r"codellama|code-llama", "codellama"),
    (r"llama-?3", "llama3"),
    (r"llama-?2|(?<![a-z])l2(?![a-z])", "llama2"),
    (r"tinyllama", "tinyllama"),
    (r"llama", "llama"),

    # Known Llama-derived fine-tune lineages that do not say "llama".
    (r"vicuna|alpaca|airoboros|wizardlm|platypus|orca|guanaco", "llama-derived"),

    # Mistral lineage and its common fine-tune names.
    (r"mistral|zephyr|openhermes|neural-chat|starling|openchat|dolphin",
     "mistral"),

    # Upstage SOLAR and its depth-upscaled descendants.
    (r"solar|(?<![a-z])sus(?![a-z])", "solar"),

    # Other distinct base architectures.
    (r"qwen", "qwen"),
    (r"(?<![a-z])yi-|(?<![a-z])yi(?![a-z])", "yi"),
    (r"deepseek", "deepseek"),
    (r"falcon", "falcon"),
    (r"(?<![a-z])mpt(?![a-z])", "mpt"),
    (r"pythia", "pythia"),
    (r"(?<![a-z])phi(?![a-z])|phi-?[23]", "phi"),
    (r"gemma", "gemma"),
    (r"aquila", "aquila"),
    (r"baichuan", "baichuan"),
    (r"internlm", "internlm"),
    (r"stablelm|stable-lm", "stablelm"),
    (r"bloom", "bloom"),
    (r"opt-\d", "opt"),
    (r"gpt-?neox|neox", "gpt-neox"),
    (r"gpt-?j", "gpt-j"),
    (r"nous-?hermes|hermes", "mistral"),
]

# Parameter-count markers, used as a secondary descriptor rather than for
# grouping. Ordered so that longer patterns match before their prefixes.
SIZE_PATTERN = re.compile(
    r"(?<![a-z0-9])("
    r"\d+x\d+b|"
    r"\d+\.?\d*b"
    r")(?![a-z])"
)


def normalise(model_name: str) -> str:
    """Lower-case and normalise separators so the rules see a stable string."""
    return re.sub(r"[_.\s]+", "-", model_name.lower())


def assign_family(model_name: str):
    """Return (family, matched_rule) for one model name."""
    normalised = normalise(model_name)

    for pattern, family in FAMILY_RULES:
        if re.search(pattern, normalised):
            return family, pattern

    return "unknown", ""


def extract_size(model_name: str) -> str:
    """Return the parameter-count marker in the name, if present."""
    match = SIZE_PATTERN.search(normalise(model_name))
    return match.group(1) if match else ""


# ------------------------------------------------------------
# 2. READ THE MODEL LIST
# ------------------------------------------------------------

if not SOURCE_CSV.exists():
    raise FileNotFoundError(
        f"Could not find {SOURCE_CSV}. Run python/prep_tinybenchmarks.py first."
    )

with SOURCE_CSV.open() as handle:
    reader = csv.reader(handle)
    next(reader)
    model_identifiers = [row[0] for row in reader]

if len(model_identifiers) != 395:
    raise ValueError(
        f"Expected 395 models, found {len(model_identifiers)}."
    )


# ------------------------------------------------------------
# 3. PARSE AND ASSIGN
# ------------------------------------------------------------

records = []

for identifier in model_identifiers:
    remainder = identifier
    if remainder.startswith(LEADERBOARD_PREFIX):
        remainder = remainder[len(LEADERBOARD_PREFIX):]

    if "__" in remainder:
        organisation, model_name = remainder.split("__", 1)
    else:
        organisation, model_name = "", remainder

    family, matched_rule = assign_family(model_name)

    records.append(
        {
            "model": identifier,
            "organisation": organisation,
            "model_name": model_name,
            "family": family,
            "size_marker": extract_size(model_name),
            "matched_rule": matched_rule,
        }
    )


# ------------------------------------------------------------
# 4. REPORT AND SAVE
# ------------------------------------------------------------

OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)

with OUTPUT_CSV.open("w", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=list(records[0].keys()))
    writer.writeheader()
    writer.writerows(records)

family_counts = {}
for record in records:
    family_counts[record["family"]] = family_counts.get(record["family"], 0) + 1

print(f"Models parsed: {len(records)}")
print(f"Families assigned: {len(family_counts)}")
print()
print("Family sizes:")
for family, count in sorted(
    family_counts.items(), key=lambda pair: (-pair[1], pair[0])
):
    print(f"  {count:4d}  {family}")

n_unknown = family_counts.get("unknown", 0)
print()
print(
    f"Unassigned: {n_unknown} of {len(records)} "
    f"({100 * n_unknown / len(records):.1f}%)"
)
print()
print("These names matched no base-architecture marker and are kept as their")
print("own cluster rather than pooled, so that dependence is not understated:")
for record in records:
    if record["family"] == "unknown":
        print(f"  {record['organisation']}/{record['model_name']}")

print()
print(f"Saved: {OUTPUT_CSV}")
print()
print("Review the assignments before using them. The mapping is a heuristic")
print("over model names and is expected to need hand correction.")
