"""Unduh data publik untuk setiap snapshot:
- APNIC delegated-extended (alokasi ASN/IP per negara)
- CAIDA RouteViews prefix2as IPv4 & IPv6 (prefiks yang diumumkan di BGP + AS asal)
- Arsip ROA RIPE NCC untuk semua TAL (roas.csv.xz)
Semua berkas disimpan apa adanya di DATA/<tanggal>/ beserta log URL sumbernya.
"""
import os, re, sys, json, time, requests

DATA = sys.argv[1]
SNAPSHOTS = ['2020-01-01', '2021-01-01', '2022-01-01', '2023-01-01', '2024-01-01',
             '2025-01-01', '2026-01-01', '2026-12-13']
TALS = ['afrinic.tal', 'apnic.tal', 'apnic-ripe.tal', 'arin.tal', 'lacnic.tal', 'ripencc.tal']
H = {'User-Agent': 'academic-research-script/1.0 (non-commercial measurement study)'}
S = requests.Session(); S.headers.update(H)


def ls(url):
    r = S.get(url, timeout=120)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    return re.findall(r'href="([^"?/][^"]*)"', r.text)


def get(url, dest, log):
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        log.append({'url': url, 'file': os.path.basename(dest), 'cached': True})
        return True
    for attempt in range(4):
        try:
            r = S.get(url, timeout=600, stream=True)
            if r.status_code == 404:
                log.append({'url': url, 'status': 404})
                return False
            r.raise_for_status()
            tmp = dest + '.part'
            with open(tmp, 'wb') as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
            os.replace(tmp, dest)
            log.append({'url': url, 'file': os.path.basename(dest), 'bytes': os.path.getsize(dest)})
            return True
        except Exception as e:
            print('  retry', attempt, url, e, flush=True)
            time.sleep(5 * (attempt + 1))
    log.append({'url': url, 'error': 'failed'})
    return False


for snap in SNAPSHOTS:
    y, m, d = snap.split('-')
    ymd = y + m + d
    out = os.path.join(DATA, snap)
    os.makedirs(out, exist_ok=True)
    log = []
    print('==', snap, flush=True)
    # APNIC delegated extended
    if snap == SNAPSHOTS[-1]:
        u = f'https://ftp.apnic.net/stats/apnic/{y}/delegated-apnic-extended-{ymd}.gz'
    else:
        u = f'https://ftp.apnic.net/stats/apnic/{y}/delegated-apnic-extended-{ymd}.gz'
    get(u, os.path.join(out, 'delegated-apnic-extended.gz'), log)
    # CAIDA prefix2as v4/v6: first file of that day
    for kind, base, tag in [('v4', 'routeviews-prefix2as', 'rv2'), ('v6', 'routeviews6-prefix2as', 'rv6')]:
        dirurl = f'https://publicdata.caida.org/datasets/routing/{base}/{y}/{m}/'
        names = ls(dirurl) or []
        cand = sorted(n for n in names if f'-{ymd}-' in n and n.endswith('.pfx2as.gz'))
        if not cand and kind == 'v6':
            cand = sorted(n for n in names if f'-{ymd}-' in n)
        if cand:
            get(dirurl + cand[0], os.path.join(out, f'pfx2as-{kind}.gz'), log)
        else:
            log.append({'url': dirurl, 'error': f'no {kind} file for {ymd}'})
    # ROA archive per TAL
    for tal in TALS:
        get(f'https://ftp.ripe.net/rpki/{tal}/{y}/{m}/{d}/roas.csv.xz', os.path.join(out, f'roas-{tal}.csv.xz'), log)
    json.dump(log, open(os.path.join(out, 'sources.json'), 'w'), indent=1)
    for e in log:
        print('  ', e, flush=True)
print('done')
