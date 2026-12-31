"""Count which merged pull requests name a model version. Never reads the repair columns.
Run: .venv/bin/python -I python/repair_count.py"""
import hashlib, pathlib, pandas as pd
F = pathlib.Path(__file__).resolve().parent.parent / 'data/ext/hokusai/prs.csv.gz'
SHA = '2db40c985b0d35c72b5150f076855206d62fa24081ffa12c949f26ba20db5f4e'
COLS = ['repo', 'merged_date', 'agent', 'model', 'signals', 'author_is_bot', 'eligible_30', 'size_bucket']
assert not any(c.startswith('rework') for c in COLS)
assert hashlib.sha256(F.read_bytes()).hexdigest() == SHA, 'other file'
d = pd.read_csv(F, usecols=COLS, dtype=str, keep_default_na=False)
if __name__ == '__main__':
    print(len(d), 'rows,', d.repo.nunique(), 'repositories')
    e = d[d.eligible_30.str.lower() == 'true']
    print(len(e), 'eligible;', (e.agent != '').sum(), 'name an agent;', (e.model != '').sum(), 'name a model')
    print(e[e.agent != ''].assign(m=e.model != '').groupby('agent').m.agg(['size', 'sum']))
    print(e[e.model != ''].groupby('model').agg(n=('repo', 'size'), repos=('repo', 'nunique'),
          first=('merged_date', 'min'), last=('merged_date', 'max')).sort_values('n', ascending=False).head(60).to_string())
