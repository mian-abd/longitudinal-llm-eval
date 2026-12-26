"""Fetch MATH-Perturb: the official simple and hard forms (GitHub, Apache-2.0) and the original problems (a combined copy on Hugging Face).
Both are pinned. The two sources agree on every changed problem and answer, except one key stored as 1.6800000000000002 for 1.68; the official file is used. Output: data/math_perturb/items.jsonl (not in Git)."""
import hashlib, json, urllib.request
import pyarrow.parquet as pq
from huggingface_hub import HfApi, hf_hub_download

GIT, D = "df4840f680fce405c9449008564574961c7f4df1", "data/math_perturb"
HF = "adriansanz/math-perturb-complete"

if __name__ == "__main__":
    form = {}
    for k in ("simple", "hard"):
        b = urllib.request.urlopen(f"https://raw.githubusercontent.com/Kaffaljidhmah2/MATH-Perturb/{GIT}/math_perturb/math_perturb_{k}.jsonl", timeout=60).read()
        print(k, len(b), hashlib.sha256(b).hexdigest()); form[k] = {str(r["problem_id"]): r for r in map(json.loads, b.decode().splitlines())}
    i = HfApi().dataset_info(HF); rows = []; print(HF, i.sha)
    for f in [s.rfilename for s in i.siblings if s.rfilename.endswith(".parquet")]:
        p = hf_hub_download(HF, f, repo_type="dataset", revision=i.sha, local_dir=D + "/raw"); print(f, hashlib.sha256(open(p, "rb").read()).hexdigest()); rows += pq.read_table(p).to_pylist()
    sq = lambda s: "".join(str(s).split()); bad = 0
    with open(D + "/items.jsonl", "w") as out:
        for r in sorted(rows, key=lambda r: str(r["problem_id"])):
            k = str(r["problem_id"]); s, h = form["simple"][k], form["hard"][k]
            bad += sq(r["problem_perturbed_simple"]) != sq(s["problem"]) or sq(r["answer_perturbed_simple"]) != sq(s["answer"]) or sq(r["problem_perturbed_hard"]) != sq(h["problem"]) or sq(r["answer_perturbed_hard"]) != sq(h["answer"])
            out.write(json.dumps(dict(id=k, type=s["type"], split=s["original_split"], original=[r["problem_original"], str(r["answer_original"])], simple=[s["problem"], str(s["answer"])], hard=[h["problem"], str(h["answer"])])) + "\n")
    print(len(rows), "problems;", len(form["simple"]), len(form["hard"]), "official; disagreements between the sources:", bad)
