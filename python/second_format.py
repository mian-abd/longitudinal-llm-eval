"""Second program for the test on reading replies, written from the text of the rules alone.

    .venv/bin/python python/second_format.py NAME

Reads  data/store/fmt_NAME.csv: one row per model, prompt and question, with a 0/1 verdict
       for each reading (official, unread, A, B), and `read`, which is 0 where the
       official reader finds no call in a reply that is there.
Writes data/derived/fmt/second/NAME.csv          estimates with 90% intervals, for all models
                                                 and for those that can write every form
       data/derived/fmt/second/NAME_verdicts.csv F1, F2 and F3, each judged by itself
       data/derived/fmt/second/NAME_models.csv   movement of every model, in points
Section numbers in the comments are those of the rules.
"""
import math
import sys

import numpy as np
import pandas as pd

READERS = ["unread", "A", "B"]
TESTS = [("F1", "all", "B"), ("F2", "within", "B"), ("F3", "within", "A")]
SHORT_XML = "concise_xml"                                   # the form that "three forms" leaves out
WHATS = ["official", "left", "control", "halved", "better"]


def load(path):
    """The table as one block (model x prompt x question) per reading, right = 100, wrong = 0."""
    d = pd.read_csv(path)
    # Questions are put in the order of their groups, so that the sum of a group is one slice.
    questions = d[["question", "tools"]].drop_duplicates().sort_values(["tools", "question"])
    models = d[["model", "family"]].drop_duplicates().sort_values("model")
    prompts = d[["prompt", "form"]].drop_duplicates().sort_values("prompt")
    for part, key in ((questions, "question"), (models, "model"), (prompts, "prompt")):
        assert part[key].is_unique, f"a {key} has two groups, families or forms"
    shape = len(models), len(prompts), len(questions)
    assert len(d) == np.prod(shape), "the table is not complete"
    assert not d.duplicated(["model", "prompt", "question"]).any(), "a cell appears twice"
    at = tuple(pd.Index(part[key]).get_indexer(d[key]) for part, key in
               ((models, "model"), (prompts, "prompt"), (questions, "question")))
    blocks = {}
    for column in ["official", "read"] + READERS:
        assert d[column].isin([0, 1]).all(), f"a value of {column} is not 0 or 1"
        blocks[column] = np.empty(shape)
        blocks[column][at] = 100.0 * d[column]
    read = blocks.pop("read") == 100
    return (blocks, read, models["model"].to_numpy(), models["family"].to_numpy(),
            prompts["form"].to_numpy(), questions["tools"].to_numpy())


def can_write_every_form(read, form):
    """Section 7: in each form the official reader finds no call in at most a quarter."""
    return np.all([(~read[:, form == f]).mean(axis=(1, 2)) <= 0.25 for f in set(form)], axis=0)


def v_of_models(y, tools):
    """Section 4: v(m) for one set of prompts, in squared points. `tools` must be sorted."""
    M, C, N = y.shape
    rest = (y - y.mean(axis=1, keepdims=True) - y.mean(axis=0, keepdims=True)
            + y.mean(axis=(0, 1), keepdims=True))          # question by question
    starts = np.flatnonzero(np.r_[True, tools[1:] != tools[:-1]])
    size = np.diff(np.r_[starts, N])                        # n_g
    T_g = np.add.reduceat(rest, starts, axis=2)
    T = rest.sum(axis=2)
    between = (T ** 2 - (T_g ** 2).sum(axis=2)).sum(axis=1) / (N ** 2 - (size ** 2).sum())
    return between * M / ((M - 1) * (C - 1))


def credit_at_random(official, reread):
    """The control: official verdicts of each model, changed as often as the reader does, evenly.

    Every x becomes 100 u + (1 - u - d) x; u = 0 without wrong answers, d = 0 without right ones.
    """
    right = official == 100
    up = (~right & (reread == 100)).sum(axis=(1, 2)) / np.maximum((~right).sum(axis=(1, 2)), 1)
    down = (right & (reread == 0)).sum(axis=(1, 2)) / np.maximum(right.sum(axis=(1, 2)), 1)
    return (100 * up)[:, None, None] + (1 - up - down)[:, None, None] * official


def s_of_models(blocks, form, tools):
    """s(m) for every scope and reading; the control of reader X is stored as ("control", X)."""
    def v(chosen):
        part = {k: b[:, chosen] for k, b in blocks.items()}
        for x in READERS:
            part["control", x] = credit_at_random(part["official"], part[x])
        return {k: v_of_models(b, tools) for k, b in part.items()}

    forms = sorted(set(form))
    by_scope = {f: v(form == f) for f in forms}
    for scope, some in (("within", forms), ("three forms", [f for f in forms if f != SHORT_XML])):
        weight = [(form == f).sum() - 1 for f in some]      # negative values are kept here
        by_scope[scope] = {k: np.average([by_scope[f][k] for f in some], axis=0, weights=weight)
                           for k in by_scope[forms[0]]}
    by_scope["all"] = v(np.ones(len(form), bool))
    return {scope: {k: np.sqrt(np.maximum(x, 0)) for k, x in vs.items()}
            for scope, vs in by_scope.items()}


def estimates(blocks, form, tools):
    """All numbers of section 6, as {(scope, reader, what): points}."""
    out = {}
    for scope, s in s_of_models(blocks, form, tools).items():
        S = {k: x.mean() for k, x in s.items()}
        for x in READERS:
            o, l, c = S["official"], S[x], S["control", x]
            out.update({(scope, x, w): value for w, value in
                        zip(WHATS, (o, l, c, o / 2 - l, c - l))})
    return pd.Series(out)


def t_quantile(p, df):
    """Quantile of t for p > 1/2 and any df > 0. With t = sqrt(df) tan(a) the density is
    proportional to cos(a) ** (df - 1); the area is summed by Simpson's rule, then halving."""
    whole = math.sqrt(math.pi) * math.exp(math.lgamma(df / 2) - math.lgamma((df + 1) / 2))
    simpson = np.r_[1, np.tile([4, 2], 999), 4, 1] / 3

    def area(a):
        grid = np.linspace(0, a, 2001)
        return 0.5 + (simpson * np.cos(grid) ** (df - 1)).sum() * (a / 2000) / whole

    low, high = 0.0, math.pi / 2 - 1e-9
    for _ in range(60):
        middle = (low + high) / 2
        low, high = (middle, high) if area(middle) < p else (low, middle)
    return math.sqrt(df) * math.tan(low)


def leave_out_variance(values):
    """(K - 1) / K times the squared distances from the mean of the K values."""
    values = np.array(values)
    K = len(values)
    return (K - 1) / K * ((values - values.mean(axis=0)) ** 2).sum(axis=0)


def intervals(blocks, family, form, tools):
    """Estimates with 90% intervals. Whatever is left out, everything is computed again."""
    full = estimates(blocks, form, tools)
    families, sizes = np.unique(family, return_counts=True)
    without_family = [estimates({k: b[family != f] for k, b in blocks.items()}, form, tools)
                      for f in families]
    without_group = [estimates({k: b[:, :, tools != g] for k, b in blocks.items()}, form,
                               tools[tools != g]) for g in np.unique(tools)]
    error = np.sqrt(leave_out_variance(without_family) + leave_out_variance(without_group))
    reach = t_quantile(0.95, len(family) ** 2 / (sizes ** 2).sum() - 1) * error
    return pd.DataFrame({"estimate": full, "low": full - reach, "high": full + reach})


def verdict(table, scope, reader):
    """Section 6, in the order of the text. All limits are strict."""
    official, halved, better = (table.loc[(scope, reader, w)] for w in
                                ("official", "halved", "better"))
    if not official.low > 1:
        return "not eligible"
    if halved.low > 0 and better.low > 0:
        return "pass"
    return "fail" if halved.high < 0 else "undecided"


def main(name):
    blocks, read, model, family, form, tools = load(f"data/store/fmt_{name}.csv")
    table = intervals(blocks, family, form, tools)
    keep = table.index.map(lambda i: i[0] != "three forms" or i[1] in ("A", "B"))
    shown = {"all": table[keep]}
    # The same for the models that can write every form, as if there were no others.
    able = can_write_every_form(read, form)
    if not able.all() and able.sum() >= 3 and len(set(family[able])) >= 3:
        alone = intervals({k: b[able] for k, b in blocks.items()}, family[able], form, tools)
        shown["can write every form"] = alone[alone.index.isin(["within", "all"], level=0)]
    out = f"data/derived/fmt/second/{name}"
    pd.concat(shown).rename_axis(["models", "scope", "reader", "what"]).reset_index().to_csv(
        f"{out}.csv", index=False, float_format="%.6f")
    pd.DataFrame([(t, s, r, verdict(table, s, r)) for t, s, r in TESTS],
                 columns=["test", "scope", "reader", "verdict"]).to_csv(
        f"{out}_verdicts.csv", index=False)
    s = s_of_models(blocks, form, tools)
    pd.concat([pd.DataFrame({"model": model, "scope": scope, "reader": r, "s": s[scope][r]})
               for scope in ("within", "all") for r in ["official"] + READERS]).to_csv(
        f"{out}_models.csv", index=False, float_format="%.6f")


if __name__ == "__main__":
    main(sys.argv[1])
