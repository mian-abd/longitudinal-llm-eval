"""Export the independent GSM8K labels used in RQ2 (IDs and labels only).

Usage: .venv/bin/python python/prep_gsm_labels.py

Downloads one 1.7 MB file of stair-lab/fantastic-bugs at the revision pinned in
notes/data_provenance.md. IDs follow python/prep_fantastic_bugs.py (original position).
Output: data/derived/gsm_platinum_labels.csv
"""
import pandas as pd
from huggingface_hub import hf_hub_download

p = hf_hub_download("stair-lab/fantastic-bugs", "raw/lite_gsm_results_enhanced.pkl", repo_type="dataset",
                    revision="f352dfc90388ed0e67309dd7898bb411469db387", local_dir="data/fantastic-bugs-hf")
f = pd.read_pickle(p)
lab = list(f.columns.get_level_values("platinum_label"))
pd.DataFrame({"fb_item_id": [f"gsm_{i:05d}" for i in range(f.shape[1])], "platinum_label": lab}).to_csv(
    "data/derived/gsm_platinum_labels.csv", index=False)
print(f.shape, "questions labelled as problems:", sum(x == 0 for x in lab))
