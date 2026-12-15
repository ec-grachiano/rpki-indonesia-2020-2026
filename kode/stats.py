"""Statistik dan tabel untuk naskah dari keluaran analyze.py."""
import sys, os, json, math
import numpy as np, pandas as pd
from scipy import stats

R = sys.argv[1]
cs = pd.read_csv(os.path.join(R, 'country_summary.csv'))
asd = pd.read_csv(os.path.join(R, 'as_summary.csv'))
inv = pd.read_csv(os.path.join(R, 'invalid_detail.csv'))
meta = pd.read_csv(os.path.join(R, 'meta.csv'))
MAIN = ['ID', 'MY', 'SG', 'TH', 'VN', 'PH']
snaps = sorted(cs.snapshot.unique())
latest = snaps[-1]
res = {'snapshots': snaps, 'latest': latest}


def wilson(k, n, z=1.96):
    if n == 0:
        return (float('nan'),) * 3
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return p, c - h, c + h


rows = []
for (s, c, v), g in cs.groupby(['snapshot', 'country', 'ipver']):
    k = g.iloc[0]
    n = int(k.valid + k.invalid + k.notfound)
    pv = wilson(k.valid, n); pi = wilson(k.invalid, n); pn = wilson(k.notfound, n)
    rows.append(dict(snapshot=s, country=c, ipver=v, n=n, valid=int(k.valid), invalid=int(k.invalid),
                     notfound=int(k.notfound), p_valid=pv[0], lo_valid=pv[1], hi_valid=pv[2],
                     p_invalid=pi[0], lo_invalid=pi[1], hi_invalid=pi[2], p_notfound=pn[0]))
tab = pd.DataFrame(rows)
tab.to_csv(os.path.join(R, 'country_props.csv'), index=False)

# gabungan v4+v6
comb = cs.groupby(['snapshot', 'country'])[['valid', 'invalid', 'notfound']].sum().reset_index()
comb['n'] = comb.valid + comb.invalid + comb.notfound
comb['p_valid'] = comb.valid / comb.n
comb['p_invalid'] = comb.invalid / comb.n
comb.to_csv(os.path.join(R, 'country_props_combined.csv'), index=False)


def years(s):
    d = pd.Timestamp(s)
    return d.year + (d.dayofyear - 1) / 365.25


# Tren Cochran-Armitage untuk Indonesia per versi IP
def cochran_armitage(ks, ns, xs):
    ks, ns, xs = map(np.asarray, (ks, ns, xs))
    N = ns.sum(); p = ks.sum() / N
    T = np.sum(xs * (ks - ns * p))
    var = p * (1 - p) * (np.sum(ns * xs ** 2) - np.sum(ns * xs) ** 2 / N)
    z = T / math.sqrt(var)
    return z, 2 * stats.norm.sf(abs(z))


trend = {}
for v in (4, 6):
    g = tab[(tab.country == 'ID') & (tab.ipver == v)].sort_values('snapshot')
    z, p = cochran_armitage(g.valid.values, g.n.values, [years(s) for s in g.snapshot])
    trend[v] = dict(z=z, p=p, first=g.iloc[0].p_valid, last=g.iloc[-1].p_valid,
                    first_n=int(g.iloc[0].n), last_n=int(g.iloc[-1].n))
res['trend_ID'] = trend

# Perbandingan Indonesia vs negara lain (snapshot terakhir, gabungan v4+v6 dan per versi)
cmp = []
L = comb[comb.snapshot == latest].set_index('country')
for c in MAIN[1:]:
    a = L.loc['ID']; b = L.loc[c]
    table = [[a.valid, a.n - a.valid], [b.valid, b.n - b.valid]]
    chi2, p, _, _ = stats.chi2_contingency(table, correction=False)
    h = 2 * math.asin(math.sqrt(a.p_valid)) - 2 * math.asin(math.sqrt(b.p_valid))
    cmp.append(dict(country=c, p_valid_ID=a.p_valid, p_valid_other=b.p_valid, chi2=chi2,
                    p=p, p_bonf=min(1, p * (len(MAIN) - 1)), cohen_h=h, n_other=int(b.n)))
res['compare_latest'] = cmp
pd.DataFrame(cmp).to_csv(os.path.join(R, 'compare_latest.csv'), index=False)

# Tingkat AS (Indonesia)
asd['total'] = asd.valid + asd.invalid + asd.notfound
asd['adopter'] = asd.valid > 0
asd['full'] = asd.valid == asd.total
asd['any_invalid'] = asd.invalid > 0
as_tr = []
for s in snaps:
    for c in MAIN:
        g = asd[(asd.snapshot == s) & (asd.country == c)]
        n = len(g)
        as_tr.append(dict(snapshot=s, country=c, n_as=n, adopters=int(g.adopter.sum()),
                          full=int(g.full.sum()), with_invalid=int(g.any_invalid.sum()),
                          p_adopt=g.adopter.mean() if n else float('nan'),
                          p_full=g.full.mean() if n else float('nan')))
as_tr = pd.DataFrame(as_tr)
as_tr.to_csv(os.path.join(R, 'as_trend.csv'), index=False)

ascmp = []
A = as_tr[as_tr.snapshot == latest].set_index('country')
for c in MAIN[1:]:
    a, b = A.loc['ID'], A.loc[c]
    tbl = [[a.adopters, a.n_as - a.adopters], [b.adopters, b.n_as - b.adopters]]
    chi2, p, _, _ = stats.chi2_contingency(tbl, correction=False)
    h = 2 * math.asin(math.sqrt(a.p_adopt)) - 2 * math.asin(math.sqrt(b.p_adopt))
    ascmp.append(dict(country=c, p_ID=a.p_adopt, p_other=b.p_adopt, chi2=chi2, p=p, p_bonf=min(1, p * 5), cohen_h=h))
res['as_compare_latest'] = ascmp
pd.DataFrame(ascmp).to_csv(os.path.join(R, 'as_compare_latest.csv'), index=False)

g = asd[(asd.snapshot == latest) & (asd.country == 'ID')].copy()
bins = [0, 1, 5, 20, 10 ** 9]
labels = ['1', '2–5', '6–20', '>20']
g['size'] = pd.cut(g.total, bins=bins, labels=labels)
by = g.groupby('size', observed=False).agg(n=('asn', 'size'), adopters=('adopter', 'sum'), full=('full', 'sum')).reset_index()
by['p_adopt'] = by.adopters / by.n
by['p_full'] = by.full / by.n
by.to_csv(os.path.join(R, 'id_as_size.csv'), index=False)
chi2, p, dof, _ = stats.chi2_contingency([[r.adopters, r.n - r.adopters] for r in by.itertuples()])
cramer = math.sqrt(chi2 / (by.n.sum() * 1))
u = stats.mannwhitneyu(g[g.adopter].total, g[~g.adopter].total, alternative='two-sided')
res['ID_as_latest'] = dict(n_as=len(g), adopters=int(g.adopter.sum()), full=int(g.full.sum()),
                           with_invalid=int(g.any_invalid.sum()),
                           size_chi2=chi2, size_p=p, size_dof=dof, cramers_v=cramer,
                           mw_U=float(u.statistic), mw_p=float(u.pvalue),
                           median_routes_adopter=float(g[g.adopter].total.median()),
                           median_routes_non=float(g[~g.adopter].total.median()),
                           share_routes_by_adopters=float(g[g.adopter].total.sum() / g.total.sum()))

# Rute Invalid Indonesia: alasan
iv = inv[(inv.snapshot == latest) & (inv.country == 'ID')]
res['ID_invalid_latest'] = dict(total=len(iv), length=int((iv.reason == 'length').sum()),
                                origin=int((iv.reason == 'origin').sum()))
ivall = inv[inv.country == 'ID'].groupby(['snapshot', 'reason']).size().unstack(fill_value=0)
ivall.to_csv(os.path.join(R, 'id_invalid_by_snapshot.csv'))

gl = pd.read_csv(os.path.join(R, 'global_summary.csv'))
gl['n'] = gl.valid + gl.invalid + gl.notfound
gl['p_valid'] = gl.valid / gl.n
gl['p_invalid'] = gl.invalid / gl.n
gl['p_unattr'] = gl.id_as_routes_unattributed / gl.id_as_routes
gl.to_csv(os.path.join(R, 'global_props.csv'), index=False)
res['global'] = gl.to_dict(orient='records')
# Indonesia vs global per versi IP pada snapshot pertama dan terakhir
idg = []
for s in (snaps[0], latest):
    for v in (4, 6):
        a = tab[(tab.snapshot == s) & (tab.country == 'ID') & (tab.ipver == v)].iloc[0]
        g2 = gl[(gl.snapshot == s) & (gl.ipver == v)].iloc[0]
        idg.append(dict(snapshot=s, ipver=v, id=a.p_valid, glob=g2.p_valid,
                        h=2 * math.asin(math.sqrt(a.p_valid)) - 2 * math.asin(math.sqrt(g2.p_valid))))
res['id_vs_global'] = idg
# peringkat negara per snapshot (gabungan) untuk 6 negara utama
rank = {}
for s in snaps:
    q = comb[(comb.snapshot == s) & comb.country.isin(MAIN)].sort_values('p_valid', ascending=False)
    rank[s] = list(q.country)
res['rank'] = rank
res['meta'] = meta.to_dict(orient='records')
json.dump(res, open(os.path.join(R, 'results.json'), 'w'), indent=1, default=float)

pd.set_option('display.width', 200)
print(tab[tab.country.isin(MAIN)].pivot_table(index='snapshot', columns=['ipver', 'country'], values='p_valid').round(3))
print(comb[comb.snapshot == latest].round(3))
print(as_tr[as_tr.country == 'ID'])
print(by)
print(json.dumps({k: res[k] for k in ['trend_ID', 'compare_latest', 'ID_as_latest', 'ID_invalid_latest']}, indent=1, default=float))
print(meta)
