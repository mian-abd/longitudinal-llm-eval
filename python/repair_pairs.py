"""For pairs of model versions: how much can be compared inside the same repository?
Counts only; never reads the repair columns. Run: .venv/bin/python python/repair_pairs.py
'equal' = size of each side of an equally large balanced comparison: 2 * sum over strata of a*b/(a+b).
'smallest' = difference in points found 8 times in 10 if 2 in 100 are repaired (published overall rate), without clustering;
'smallest3' = the same if clustering makes the variance 3 times as large (an assumption)."""
import math, pandas as pd
from repair_count import d
e = d[(d.eligible_30.str.lower() == 'true') & (d.model != '')].copy()
e['week'] = pd.to_datetime(e.merged_date).dt.strftime('%G-%V')
S = {'opus46': 'claude-opus-4-6', 'opus47': 'claude-opus-4-7', 'opus48': 'claude-opus-4-8', 'opus5': 'claude-opus-5',
     'fable5': 'claude-fable-5', 'sonnet46': 'claude-sonnet-4-6', 'sonnet5': 'claude-sonnet-5'}
P = [('opus46', 'opus47'), ('opus47', 'opus48'), ('opus46', 'opus48'), ('opus48', 'opus5'), ('opus48', 'fable5'),
     ('sonnet46', 'sonnet5'), ('sonnet46', 'opus46'), ('sonnet46', 'opus47'), ('sonnet46', 'opus48')]
def equal(x, a, b, by):
    t = x[x.model.isin([S[a], S[b]])].groupby(by + ['model']).size().unstack(fill_value=0)
    if t.shape[1] < 2: return pd.Series(dtype=float)
    w = 2 * t[S[a]] * t[S[b]] / (t[S[a]] + t[S[b]])
    return w.groupby(level='repo').sum()
rows = []
for a, b in P:
    r = {'old': a, 'new': b}
    for name, by in (('repo', ['repo']), ('repo_size', ['repo', 'size_bucket']), ('repo_size_week', ['repo', 'size_bucket', 'week'])):
        w = equal(e, a, b, by); w = w[w > 0].sort_values(ascending=False)
        r['repos_' + name] = len(w); r['equal_' + name] = round(w.sum())
        if name != 'repo':
            r['top_' + name] = round(w.iloc[0] / w.sum(), 2); r['effrepos_' + name] = round(w.sum() ** 2 / (w ** 2).sum(), 1)
            r['smallest_' + name] = round(280 * math.sqrt(2 * .02 * .98 / w.sum()), 2)
            r['smallest3_' + name] = round(280 * math.sqrt(3 * 2 * .02 * .98 / w.sum()), 2)
    rows.append(r)
o = pd.DataFrame(rows)
o.to_csv('results/repair_pairs.csv', index=False)
for k in ('repo_size', 'repo_size_week'):
    print(k); print(o[['old', 'new'] + [c for c in o if c.endswith('_' + k)]].to_string(index=False))
n = e.groupby('repo').size().sort_values(ascending=False)
print('largest repositories hold', (n.cumsum() / n.sum()).iloc[[0, 4, 9, 19]].round(2).tolist(), '(1, 5, 10, 20)')
print('opened by a bot:', (e.author_is_bot.str.lower() == 'true').mean().round(3))
