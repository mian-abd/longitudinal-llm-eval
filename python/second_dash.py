"""Second, independent program for the description in notes/describe_dash.md.

Written from the text alone (notes/describe_dash.md and sections 3, 4 and 6 of
notes/rules_format_frozen.md), without looking at the first program, so that the
two sets of numbers can be compared.

Run from the root of the repository (about 10 seconds):

    .venv/bin/python -I python/second_dash.py

It reads four tables straight from the zip of Dash (2026), Zenodo 23780599, and
runs nothing that comes with it. It writes
    results/second_dash_numbers.csv   S, D and E with their 90% intervals
    results/second_dash_models.csv    one row for each model
    results/second_dash_links.csv     error of a score predicted across prompts
If our changes against the baseline prompt differ from the author's table by
more than 0.05 points, it stops and writes nothing.
"""
import hashlib
import io
import math
import sys
import time
import zipfile

import numpy as np
import pandas as pd

ZIP = "data/ext/dash2026/ESWA_preprint_v3_2026-10-30_522f28a90d72.zip"
ZIP_SHA256_START = "9e5c884dbb5f"
CONDITIONS = ["baseline", "paraphrase", "formatting", "instruction_position",
              "irrelevant_context"]
SETS = ["all", "ARC-Challenge", "GSM8K"]
LARGEST_DIFFERENCE_ALLOWED = 0.05  # points


# ---------------------------------------------------------------- the measure

def movement(x):
    """S and s(m) of section 4, with every question as a group of its own.

    x has the shape models x prompts x questions, in points (0 to 100).
    Returns s(m), the movement of each model relative to the others.
    """
    M, C, N = x.shape
    # for each question by itself: off with the model's mean over prompts and the
    # prompt's mean over models, and add the mean over both
    r = (x - x.mean(axis=1, keepdims=True) - x.mean(axis=0, keepdims=True)
         + x.mean(axis=(0, 1), keepdims=True))
    total = r.sum(axis=2)                       # T(m, c)
    own_squares = (r ** 2).sum(axis=2)          # sum over questions of T_g squared
    v = ((total ** 2 - own_squares).sum(axis=1) / (N ** 2 - N)
         * M / ((M - 1) * (C - 1)))
    return np.sqrt(np.maximum(v, 0.0))


def own_movement(x):
    """The same, but only the model's own mean over the prompts is taken off.

    No other model enters, so the factor M / (M - 1) falls away.
    """
    _, C, N = x.shape
    r = x - x.mean(axis=1, keepdims=True)
    total = r.sum(axis=2)
    own_squares = (r ** 2).sum(axis=2)
    v = (total ** 2 - own_squares).sum(axis=1) / (N ** 2 - N) / (C - 1)
    return np.sqrt(np.maximum(v, 0.0))


def shares_changed(strict, lenient):
    """u: share of a model's wrong answers turned right; d: of its right ones turned wrong."""
    wrong = (strict == 0).sum(axis=(1, 2))
    right = (strict == 100).sum(axis=(1, 2))
    up = ((strict == 0) & (lenient == 100)).sum(axis=(1, 2))
    down = ((strict == 100) & (lenient == 0)).sum(axis=(1, 2))
    u = np.where(wrong > 0, up / np.maximum(wrong, 1), 0.0)
    d = np.where(right > 0, down / np.maximum(right, 1), 0.0)
    return u, d


def credit_at_random(strict, lenient):
    """The control: every strict grade becomes its expected value 100u + (1 - u - d) x."""
    u, d = shares_changed(strict, lenient)
    return 100 * u[:, None, None] + (1 - u - d)[:, None, None] * strict


NUMBERS = ["official", "left", "control", "halved", "better"]


def five_numbers(strict, lenient):
    """S(strict), S(lenient), S(control), D and E, everything computed from the start."""
    s_strict = movement(strict).mean()
    s_lenient = movement(lenient).mean()
    s_control = movement(credit_at_random(strict, lenient)).mean()
    return np.array([s_strict, s_lenient, s_control,
                     0.5 * s_strict - s_lenient, s_control - s_lenient])


# --------------------------------------------------------------- the interval

def t_cdf(t, df):
    """Student's t for any df > 0 and t >= 0, with t = sqrt(df) * tan(angle)."""
    nodes, weights = np.polynomial.legendre.leggauss(80)
    top = math.atan(t / math.sqrt(df))
    angle = 0.5 * top * (nodes + 1)
    area = 0.5 * top * np.sum(weights * np.cos(angle) ** (df - 1))
    constant = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(math.pi)
    return 0.5 + constant * area


def t_quantile(p, df):
    """Quantile above one half, by halving the interval."""
    low, high = 0.0, 1.0
    while t_cdf(high, df) < p:
        high *= 2
    for _ in range(200):
        middle = 0.5 * (low + high)
        if t_cdf(middle, df) < p:
            low = middle
        else:
            high = middle
    return 0.5 * (low + high)


def leave_one_out_variance(values):
    """(K - 1) / K times the sum of squares around the mean of the K values."""
    values = np.asarray(values)
    K = len(values)
    return (K - 1) / K * ((values - values.mean(axis=0)) ** 2).sum(axis=0)


def numbers_with_intervals(strict, lenient, makers):
    M, _, N = strict.shape
    estimate = five_numbers(strict, lenient)

    names = sorted(set(makers))
    without_maker = []
    for name in names:
        keep = makers != name
        without_maker.append(five_numbers(strict[keep], lenient[keep]))
    var_makers = leave_one_out_variance(without_maker)

    without_question = []
    for i in range(N):
        keep = np.arange(N) != i
        without_question.append(five_numbers(strict[:, :, keep], lenient[:, :, keep]))
    var_questions = leave_one_out_variance(without_question)

    sizes = np.array([(makers == name).sum() for name in names])
    df = M ** 2 / (sizes ** 2).sum() - 1
    half_width = t_quantile(0.95, df) * np.sqrt(var_makers + var_questions)
    return pd.DataFrame({
        "what": NUMBERS, "estimate": estimate,
        "se_families": np.sqrt(var_makers), "se_questions": np.sqrt(var_questions),
        "low": estimate - half_width, "high": estimate + half_width, "df": df})


# ---------------------------------------------------- each model, and the links

def largest_change(scores):
    """Change against the baseline prompt that is largest in size, with its sign."""
    change = scores[:, 1:] - scores[:, [0]]
    where = np.abs(np.round(change, 9)).argmax(axis=1)  # a tie goes to the first prompt
    return change[np.arange(len(change)), where]


def model_table(strict, lenient, names):
    u, _ = shares_changed(strict, lenient)
    alone_strict, alone_lenient = own_movement(strict), own_movement(lenient)
    left = (alone_lenient ** 2).sum()
    return pd.DataFrame({
        "model": names,
        "strict": movement(strict), "lenient": movement(lenient),
        "random": movement(credit_at_random(strict, lenient)),
        "strict_alone": alone_strict, "lenient_alone": alone_lenient,
        "change_strict": largest_change(strict.mean(axis=2)),
        "change_lenient": largest_change(lenient.mean(axis=2)),
        "share_left": alone_lenient ** 2 / left if left > 0 else np.nan,
        "wrong_made_right": u})


def link_errors(scores, makers):
    """Root mean square error over all ordered pairs of prompts and all models."""
    M, C = scores.shape
    same, line = [], []
    for a in range(C):
        for b in range(C):
            if a == b:
                continue
            old, new = scores[:, a], scores[:, b]
            for m in range(M):
                same.append(old[m] - new[m])
                others = makers != makers[m]
                centre_old, centre_new = old[others].mean(), new[others].mean()
                spread = old[others] - centre_old
                slope = (spread * (new[others] - centre_new)).sum() / (spread ** 2).sum()
                line.append(centre_new + slope * (old[m] - centre_old) - new[m])
    return (math.sqrt(np.mean(np.square(same))), math.sqrt(np.mean(np.square(line))))


# ------------------------------------------------------------------- the data

def read_tables():
    with open(ZIP, "rb") as f:
        raw = f.read()
    if not hashlib.sha256(raw).hexdigest().startswith(ZIP_SHA256_START):
        sys.exit("The zip is not the one named in the description.")
    package = zipfile.ZipFile(io.BytesIO(raw))

    def table(name):
        return pd.read_csv(io.BytesIO(package.read(name)), keep_default_na=False)

    return (table("ESWA/data/P2_scored_grid.csv"), table("ESWA/data/P2_REGISTRY.csv"),
            table("ESWA/data/P2_L0_lenient_cells.csv"),
            table("ESWA/tables/L3_paired_strict_vs_lenient.csv"))


def maker_of(model_id):
    # the Google route gives "gemini-..." without a maker in front
    return "google" if model_id.startswith("gemini") else model_id.split("/")[0]


def build(grid, registry, reread):
    """Both sets of grades as models x prompts x questions, in points."""
    slots = list(registry["slot"])
    cells = grid.set_index("cell_id")
    if not (cells.index.is_unique and reread["cell_id"].is_unique):
        sys.exit("A cell appears twice.")
    if set(cells["condition"]) != set(CONDITIONS) or set(cells["slot"]) != set(slots):
        sys.exit("The prompts or the models are not the expected ones.")

    # the reread cells must be exactly the finished replies without a strict answer
    unread = cells.index[(cells["state"] == "COMPLETE") & (cells["parsed"] == 0)]
    if set(unread) != set(reread["cell_id"]):
        sys.exit("The reread cells are not the finished replies that were left unread.")

    strict = cells["success"].astype(float)
    lenient = strict.copy()
    used = reread[reread["rule"] != "none"]
    lenient.loc[used["cell_id"]] = used["lenient_correct"].astype(float).to_numpy()
    if not (strict.isin([0, 1]).all() and lenient.isin([0, 1]).all()):
        sys.exit("A grade is neither 0 nor 1.")

    questions = cells.drop_duplicates("question_id").set_index("question_id")["benchmark"]
    questions = questions.sort_index()
    place_m = {s: k for k, s in enumerate(slots)}
    place_c = {c: k for k, c in enumerate(CONDITIONS)}
    place_q = {q: k for k, q in enumerate(questions.index)}
    at = (cells["slot"].map(place_m).to_numpy(), cells["condition"].map(place_c).to_numpy(),
          cells["question_id"].map(place_q).to_numpy())
    grades = []
    for values in (strict, lenient):
        x = np.full((len(slots), len(CONDITIONS), len(questions)), np.nan)
        x[at] = 100 * values.to_numpy()
        if len(cells) != x.size or np.isnan(x).any():
            sys.exit("Cells are missing or double.")
        grades.append(x)
    return grades[0], grades[1], questions.to_numpy()


def compare_with_author(strict, lenient, slots, table):
    """Largest difference in points from the author's 48 pairs, for each reading."""
    pairs = table.set_index(["slot", "condition"])
    if len(pairs) != len(slots) * (len(CONDITIONS) - 1) or not pairs.index.is_unique:
        sys.exit("The author's table does not have the expected pairs.")
    result = {}
    for name, x in (("strict", strict), ("lenient", lenient)):
        scores = x.mean(axis=2)
        result[name] = max(
            abs(scores[m, c] - scores[m, 0]
                - 100 * float(pairs.loc[(slot, CONDITIONS[c]), "delta_" + name]))
            for m, slot in enumerate(slots) for c in range(1, len(CONDITIONS)))
    return result


def main():
    start = time.time()
    grid, registry, reread, author = read_tables()
    strict, lenient, benchmark = build(grid, registry, reread)
    makers = np.array([maker_of(i) for i in registry["model_id"]])
    print("%d models from %d makers, %d prompts, %d questions"
          % (strict.shape[0], len(set(makers)), strict.shape[1], strict.shape[2]))

    difference = compare_with_author(strict, lenient, list(registry["slot"]), author)
    print("Largest difference from the author's 48 pairs, in points: strict %.6f, lenient %.6f"
          % (difference["strict"], difference["lenient"]))
    if not max(difference.values()) <= LARGEST_DIFFERENCE_ALLOWED:
        sys.exit("More than 0.05 points: no table is written.")

    numbers, models, links = [], [], []
    for name in SETS:
        keep = np.ones(len(benchmark), bool) if name == "all" else benchmark == name
        a, b = strict[:, :, keep], lenient[:, :, keep]
        part = numbers_with_intervals(a, b, makers)
        part.insert(0, "questions", name)
        numbers.append(part)
        part = model_table(a, b, list(registry["family"]))
        part.insert(0, "questions", name)
        models.append(part)
        for reader, x in (("official", a), ("lenient", b)):
            same, line = link_errors(x.mean(axis=2), makers)
            links.append({"questions": name, "reader": reader,
                          "error_same_score": same, "error_line": line})

    for table, name in ((pd.concat(numbers), "numbers"), (pd.concat(models), "models"),
                        (pd.DataFrame(links), "links")):
        table.to_csv("results/second_dash_%s.csv" % name, index=False, float_format="%.10g")
    print("Three tables written, %.1f seconds" % (time.time() - start))


if __name__ == "__main__":
    main()
