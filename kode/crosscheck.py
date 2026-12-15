"""Pemeriksaan silang independen: hitung ulang angka utama dari CSV hitungan mentah (bukan dari berkas proporsi
yang dipakai generator naskah), lalu pastikan setiap angka muncul di teks .docx. Juga mendaftar semua angka di
naskah yang tidak berasal dari daftar angka generator maupun daftar konstanta yang disengaja."""
import sys, re, json, zipfile, math
import pandas as pd

R, DOCX, USEDJ = sys.argv[1], sys.argv[2], sys.argv[3]
xml = zipfile.ZipFile(DOCX).read('word/document.xml').decode('utf8')
paras = re.findall(r'<w:p[ >].*?</w:p>', xml, re.S)
text = '\n'.join(''.join(re.findall(r'<w:t[^>]*>([^<]*)', p)) for p in paras)
text = text.replace('&amp;', '&')

pc = lambda x, d=1: f'{x * 100:.{d}f}'.replace('.', ',') + '%'
num = lambda n: f'{int(n):,}'.replace(',', '.')
cs = pd.read_csv(f'{R}/country_summary.csv')
asd = pd.read_csv(f'{R}/as_summary.csv')
gs = pd.read_csv(f'{R}/global_summary.csv')
iv = pd.read_csv(f'{R}/invalid_detail.csv')
meta = pd.read_csv(f'{R}/meta.csv')
S0, SL = '2020-01-01', '2026-12-13'
checks = []


def route(s, c, v):
    r = cs[(cs.snapshot == s) & (cs.country == c) & (cs.ipver == v)].iloc[0]
    n = r.valid + r.invalid + r.notfound
    return r.valid / n, r.invalid / n, n


def asl(s, c):
    g = asd[(asd.snapshot == s) & (asd.country == c)]
    tot = g.valid + g.invalid + g.notfound
    return (g.valid > 0).mean(), (g.valid == tot).mean(), len(g), int((g.valid > 0).sum())


for s in (S0, SL):
    for v in (4, 6):
        pv_, pi_, n = route(s, 'ID', v)
        checks += [(f'ID v{v} valid {s}', pc(pv_)), (f'ID v{v} invalid {s}', pc(pi_, 2)), (f'ID v{v} n {s}', num(n))]
        g = gs[(gs.snapshot == s) & (gs.ipver == v)].iloc[0]
        checks.append((f'global v{v} valid {s}', pc(g.valid / (g.valid + g.invalid + g.notfound))))
    a, f, n, k = asl(s, 'ID')
    checks += [(f'ID AS adopt {s}', pc(a)), (f'ID AS full {s}', pc(f)), (f'ID AS n {s}', num(n)), (f'ID AS adopters {s}', num(k))]
for c, nm in [('MY', 'Malaysia'), ('SG', 'Singapura'), ('TH', 'Thailand'), ('VN', 'Vietnam'), ('PH', 'Filipina'), ('ID', 'Indonesia')]:
    r = cs[(cs.snapshot == SL) & (cs.country == c)]
    v, n = r.valid.sum(), (r.valid + r.invalid + r.notfound).sum()
    checks.append((f'{c} combined valid', pc(v / n)))
    checks.append((f'{c} AS adopt', pc(asl(SL, c)[0])))
for s in (S0, SL):
    m = meta[meta.snapshot == s].iloc[0]
    checks += [(f'VRP {s}', num(m.vrps)), (f'ID reg ASN {s}', num(m.id_registered_asn))]
    x = iv[(iv.snapshot == s) & (iv.country == 'ID')]
    checks += [(f'invalid length {s}', num((x.reason == 'length').sum())), (f'invalid origin {s}', num((x.reason == 'origin').sum()))]
g = gs[(gs.snapshot == SL) & (gs.ipver == 4)].iloc[0]
checks.append(('unattributed v4', pc(g.id_as_routes_unattributed / g.id_as_routes)))

fail = 0
for name, val in checks:
    ok = val in text
    fail += not ok
    print('OK  ' if ok else 'MISS', name, val)
print(f'{len(checks) - fail}/{len(checks)} angka hasil hitung ulang ditemukan di naskah')

# angka di naskah yang tidak berasal dari generator
used = set(json.load(open(USEDJ, encoding='utf-8')))
body = text.split('Daftar Pustaka')[0]
tokens = set(re.findall(r'(?<![\w/.])\d[\d.]*(?:,\d+)?%?', body))
allowed_re = re.compile(r'^(19|20)\d\d$|^(4271|6480|6483|6811|9319|9582)$|^[0-9]$|^(10|13|15|20|95|95%|2026|3\.14\.5|2\.4\.6|3\.0\.3|1\.18\.1|3\.11\.2|0,1|0,2|0,5|0,8|0,5%)$')
unexpected = sorted(t for t in tokens if t not in used and not allowed_re.match(t) and t.rstrip('.') not in used)
print('angka tak terlacak (periksa manual):', unexpected)
sys.exit(1 if fail else 0)
