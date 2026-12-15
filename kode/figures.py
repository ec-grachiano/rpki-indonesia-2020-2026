"""Gambar untuk naskah (PNG 300 dpi, latar putih, siap cetak)."""
import sys, os
import pandas as pd, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

R, FIG = sys.argv[1], sys.argv[2]
os.makedirs(FIG, exist_ok=True)
INK, INK2, GRID, AXIS = '#191919', '#666666', '#e7e7e7', '#c2c2c2'
BLUE, ORANGE, GRAY = '#257de0', '#f47230', '#d9d9d9'
CAT = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17']
MAIN = ['ID', 'MY', 'SG', 'TH', 'VN', 'PH']
NAMES = {'ID': 'Indonesia', 'MY': 'Malaysia', 'SG': 'Singapura', 'TH': 'Thailand', 'VN': 'Vietnam', 'PH': 'Filipina'}
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.edgecolor': AXIS, 'axes.labelcolor': INK2,
                     'xtick.color': INK2, 'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.6, 'axes.axisbelow': True})


def label_date(s):
    d = pd.Timestamp(s)
    return f'{d.year}' if d.month == 1 and d.day == 1 else d.strftime('%d %b %Y').replace('Dec', 'Des')


def x_of(s):
    d = pd.Timestamp(s)
    return d.year + (d.dayofyear - 1) / 365.25


tab = pd.read_csv(os.path.join(R, 'country_props.csv'))
comb = pd.read_csv(os.path.join(R, 'country_props_combined.csv'))
ast = pd.read_csv(os.path.join(R, 'as_trend.csv'))
size = pd.read_csv(os.path.join(R, 'id_as_size.csv'))
snaps = sorted(tab.snapshot.unique())
latest = snaps[-1]
xt = [x_of(s) for s in snaps]
xl = [label_date(s) for s in snaps]

# Gambar 1: tren proporsi rute Valid & Invalid Indonesia (dua panel, satu sumbu y per panel)
fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.8), sharex=True)
def pct(v, d=1):
    return f'{v:.{d}f}'.replace('.', ',') + '%'


for ax, metric, title in [(axes[0], 'valid', '(a) Rute Valid'), (axes[1], 'invalid', '(b) Rute Invalid')]:
    ends = []
    for v, col, nm in [(4, BLUE, 'IPv4'), (6, ORANGE, 'IPv6')]:
        g = tab[(tab.country == 'ID') & (tab.ipver == v)].sort_values('snapshot')
        x = [x_of(s) for s in g.snapshot]
        y = g[f'p_{metric}'] * 100
        ax.fill_between(x, g[f'lo_{metric}'] * 100, g[f'hi_{metric}'] * 100, color=col, alpha=0.15, linewidth=0)
        ax.plot(x, y, color=col, linewidth=2, marker='o', markersize=4, markeredgecolor='white', markeredgewidth=1)
        ends.append([y.iloc[-1], f'{nm} {pct(y.iloc[-1])}'])
    ends.sort()
    span = ax.get_ylim()[1] if metric == 'invalid' else 100
    gap = 0.07 * span
    if ends[1][0] - ends[0][0] < gap:
        mid = (ends[0][0] + ends[1][0]) / 2
        ends[0][0], ends[1][0] = mid - gap / 2, mid + gap / 2
    for yv, t in ends:
        ax.annotate(t, (x[-1], yv), xytext=(6, 0), textcoords='offset points', va='center', fontsize=8, color=INK)
    ax.set_title(title, loc='left', fontsize=9, color=INK)
    ax.set_ylabel('% rute (prefiks–AS asal)')
    ax.set_ylim(bottom=0)
    ax.set_xticks(xt)
    ax.set_xticklabels([('Des\n' + str(pd.Timestamp(s).year)) if i == len(xt) - 1 else str(pd.Timestamp(s).year)[2:].join(["'", ""])
                        for i, s in enumerate(snaps)], fontsize=7.5)
    ax.set_xlim(xt[0] - 0.2, xt[-1] + 1.6)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'gambar2_tren_indonesia.png'), dpi=300, facecolor='white')
plt.close(fig)

# Gambar 2: perbandingan ASEAN (snapshot terakhir, IPv4+IPv6), batang bertumpuk horizontal
L = comb[(comb.snapshot == latest) & (comb.country.isin(MAIN))].copy()
L['p_nf'] = 1 - L.p_valid - L.p_invalid
L = L.sort_values('p_valid')
fig, ax = plt.subplots(figsize=(7.0, 2.9))
y = np.arange(len(L))
left = np.zeros(len(L))
for col, key, nm in [(BLUE, 'p_valid', 'Valid'), (ORANGE, 'p_invalid', 'Invalid'), (GRAY, 'p_nf', 'NotFound')]:
    w = L[key].values * 100
    ax.barh(y, w, left=left, color=col, edgecolor='white', linewidth=1.5, height=0.62, label=nm)
    for i, (l0, wi) in enumerate(zip(left, w)):
        if key == 'p_valid' or (key == 'p_nf' and wi > 8):
            ax.text(l0 + wi / 2, i, pct(wi), ha='center', va='center', fontsize=7.5,
                    color='white' if key == 'p_valid' and wi > 6 else INK)
    left += w
ax.set_yticks(y)
ax.set_yticklabels([f"{NAMES[c]} (n={int(n):,})".replace(',', '.') for c, n in zip(L.country, L.n)], fontsize=8)
ax.set_xlim(0, 100)
ax.set_xlabel('% rute (prefiks–AS asal), IPv4 dan IPv6')
ax.grid(axis='y', visible=False)
ax.legend(ncol=3, loc='lower center', bbox_to_anchor=(0.5, 1.0), frameon=False, fontsize=8)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'gambar3_asean.png'), dpi=300, facecolor='white')
plt.close(fig)

# Gambar 3: proporsi AS yang memiliki >=1 rute Valid, per negara, lintas snapshot
fig, ax = plt.subplots(figsize=(7.0, 3.0))
last = {}
for c, col in zip(MAIN, CAT):
    g = ast[ast.country == c].sort_values('snapshot')
    x = [x_of(s) for s in g.snapshot]
    yv = g.p_adopt * 100
    lw = 2.6 if c == 'ID' else 1.5
    ax.plot(x, yv, color=col, linewidth=lw, marker='o', markersize=3.5 if c != 'ID' else 4.5,
            markeredgecolor='white', markeredgewidth=0.8, zorder=3 if c == 'ID' else 2,
            label=f'{NAMES[c]} ({pct(yv.iloc[-1])})')
ax.set_ylabel('% AS dengan ≥1 rute Valid')
ax.set_ylim(0, 100)
ax.set_xlim(xt[0] - 0.2, xt[-1] + 0.2)
ax.set_xticks(xt)
ax.set_xticklabels([str(pd.Timestamp(s).year) if i < len(xt) - 1 else 'Des\n2026' for i, s in enumerate(snaps)], fontsize=7.5)
ax.legend(loc='upper left', bbox_to_anchor=(1.01, 1.0), frameon=False, fontsize=8, title='Nilai Des 2026', title_fontsize=8)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'gambar4_adopsi_as.png'), dpi=300, facecolor='white')
plt.close(fig)

# Gambar 4: adopsi menurut ukuran AS (Indonesia, snapshot terakhir)
fig, ax = plt.subplots(figsize=(4.6, 2.6))
xs = np.arange(len(size))
ax.bar(xs, size.p_adopt * 100, color=BLUE, width=0.6, edgecolor='white')
for i, r in size.iterrows():
    label = pct(r.p_adopt * 100) + '\n(n=' + f'{int(r.n):,}'.replace(',', '.') + ')'
    ax.text(i, r.p_adopt * 100 + 2, label, ha='center', va='bottom', fontsize=7.5, color=INK)
ax.set_xticks(xs)
ax.set_xticklabels(size['size'])
ax.set_xlabel('Jumlah rute yang diumumkan AS')
ax.set_ylabel('% AS dengan ≥1 rute Valid')
ax.set_ylim(0, 115)
ax.set_yticks([0, 25, 50, 75, 100])
ax.grid(axis='x', visible=False)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'gambar5_ukuran_as.png'), dpi=300, facecolor='white')
plt.close(fig)
# Gambar 1: alur penelitian
from matplotlib.patches import FancyBboxPatch
fig, ax = plt.subplots(figsize=(7.0, 2.6))
ax.set_xlim(0, 100); ax.set_ylim(0, 40); ax.axis('off')


def box(x, y, w, h, text, fill='#eef5fd', edge=BLUE):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.3,rounding_size=1.0', facecolor=fill, edgecolor=edge, linewidth=1))
    ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=7, color=INK, linespacing=1.3)


def arrow(x0, y0, x1, y1):
    ax.annotate('', xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle='-|>', color=INK2, lw=1, shrinkA=0, shrinkB=0))


srcs = [(30, 'APNIC delegated-extended\n(ASN & blok IP per negara)'),
        (17, 'CAIDA RouteViews pfx2as\n(rute BGP IPv4 & IPv6)'),
        (4, 'Arsip ROA RIPE NCC\n(5 TAL, VRP harian)')]
for y0, t in srcs:
    box(0.5, y0, 25, 8, t, fill='#f4f4f4', edge=AXIS)
    arrow(26.3, y0 + 4, 30.5, 21)
box(31, 15.5, 18, 11, '8 snapshot\n(2020–2026)\nAtribusi negara\nprefiks & AS')
arrow(49.8, 21, 53.5, 21)
box(54, 15.5, 18, 11, 'Validasi asal\n(RFC 6811):\nValid, Invalid,\nNotFound')
arrow(72.8, 21, 76.8, 29)
arrow(72.8, 21, 76.8, 13)
box(77.3, 25, 22, 8, 'Metrik tingkat rute\ndan tingkat AS')
box(77.3, 9, 22, 8, 'Tren, perbandingan\nASEAN, uji statistik')
fig.savefig(os.path.join(FIG, 'gambar1_alur.png'), dpi=300, facecolor='white', bbox_inches='tight')
plt.close(fig)
print('figures ok')
