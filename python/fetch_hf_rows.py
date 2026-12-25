"""Read a public Hugging Face split through the dataset viewer API.

Usage: python3 python/fetch_hf_rows.py DATASET CONFIG SPLIT OUT.jsonl

Standard library only. Pages of 100 rows are written to OUT.parts/ as they
arrive, so an interrupted or rate-limited run resumes where it stopped. The
row count reported by the server is checked before OUT.jsonl is written.
"""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

API = "https://datasets-server.huggingface.co/rows"
PAGE = 100


def page(dataset, config, split, offset, tries=8):
    q = urllib.parse.urlencode(dict(dataset=dataset, config=config, split=split,
                                    offset=offset, length=PAGE))
    for i in range(tries):
        try:
            with urllib.request.urlopen(f"{API}?{q}", timeout=40) as r:
                return json.load(r)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            time.sleep(min(2 ** i, 20))
    return None


def main(dataset, config, split, out):
    parts = out + ".parts"
    os.makedirs(parts, exist_ok=True)
    first = page(dataset, config, split, 0)
    if first is None:
        sys.exit("FAIL: first page unavailable")
    total = first["num_rows_total"]

    def job(offset):
        path = f"{parts}/{offset:07d}.json"
        if os.path.exists(path):
            return True
        d = first if offset == 0 else page(dataset, config, split, offset)
        if d is None:
            return False
        rows = [dict(row_idx=r["row_idx"], truncated=r["truncated_cells"], **r["row"])
                for r in d["rows"]]
        with open(path + ".tmp", "w") as f:
            json.dump(rows, f)
        os.replace(path + ".tmp", path)
        return True

    offsets = range(0, total, PAGE)
    with ThreadPoolExecutor(4) as ex:
        ok = list(ex.map(job, offsets))
    if not all(ok):
        sys.exit(f"INCOMPLETE: {ok.count(False)} of {len(ok)} pages missing; rerun to resume")
    rows = [r for o in offsets for r in json.load(open(f"{parts}/{o:07d}.json"))]
    assert [r["row_idx"] for r in rows] == list(range(total)), "row index gap"
    assert not any(r["truncated"] for r in rows), "truncated cells"
    with open(out, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(f"PASS: {dataset} {config}/{split}: {total} rows -> {out}")


if __name__ == "__main__":
    main(*sys.argv[1:5])
