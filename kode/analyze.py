"""Analisis adopsi RPKI (Route Origin Validation, RFC 6811) per negara ASEAN per snapshot.

Masukan per snapshot (DATA/<tanggal>/):
  delegated-apnic-extended.gz, pfx2as-v4.gz, pfx2as-v6.gz, roas-<tal>.csv.xz
Keluaran (OUT/):
  country_summary.csv  : jumlah rute Valid/Invalid/NotFound per negara, versi IP, snapshot
  as_summary.csv       : status per AS (negara registrasi ID dan ASEAN lain), snapshot
  invalid_detail.csv   : rincian rute Invalid (jenis: asal salah / terlalu spesifik)
  meta.csv             : ukuran data per snapshot (jumlah VRP, rute, dsb.)
"""
import os, sys, gzip, lzma, csv, bisect, ipaddress, datetime, collections

DATA, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
ASEAN = ['ID', 'MY', 'SG', 'TH', 'VN', 'PH', 'BN', 'KH', 'LA', 'MM', 'TL']


def ipv4_blocks(start, count):
    s = int(ipaddress.IPv4Address(start))
    return [(s, s + int(count) - 1)]


def load_delegated(path):
    asn = collections.defaultdict(set)
    blocks = {4: collections.defaultdict(list), 6: collections.defaultdict(list)}
    with gzip.open(path, 'rt', encoding='utf-8', errors='replace') as f:
        for line in f:
            if line.startswith('#') or '|' not in line:
                continue
            p = line.strip().split('|')
            if len(p) < 7 or p[1] in ('*', '') or p[6] not in ('allocated', 'assigned'):
                continue
            cc, typ, start, value = p[1], p[2], p[3], p[4]
            if typ == 'asn':
                a = int(start)
                for k in range(int(value)):
                    asn[cc].add(a + k)
            elif typ == 'ipv4':
                blocks[4][cc].extend(ipv4_blocks(start, value))
            elif typ == 'ipv6':
                n = ipaddress.IPv6Network(f'{start}/{value}')
                blocks[6][cc].append((int(n.network_address), int(n.broadcast_address)))
    idx = {}
    for v in (4, 6):
        allb = sorted((s, e, cc) for cc, lst in blocks[v].items() for s, e in lst)
        idx[v] = ([b[0] for b in allb], allb)
    return asn, idx


def country_of(idx, v, s, e):
    starts, allb = idx[v]
    i = bisect.bisect_right(starts, s) - 1
    if i >= 0:
        bs, be, cc = allb[i]
        if bs <= s and e <= be:
            return cc
    return None


def load_vrps(snapdir, when):
    vrp = collections.defaultdict(list)  # (v, net_int, plen) -> [(asn, maxlen)]
    n = 0
    tals = []
    for fn in sorted(os.listdir(snapdir)):
        if not (fn.startswith('roas-') and fn.endswith('.csv.xz')):
            continue
        tals.append(fn[5:-7])
        with lzma.open(os.path.join(snapdir, fn), 'rt', encoding='utf-8', errors='replace') as f:
            rd = csv.reader(f)
            header = next(rd)
            h = [x.strip().lower() for x in header]
            ia, ip, im = h.index('asn'), h.index('ip prefix'), h.index('max length')
            inb = h.index('not before') if 'not before' in h else None
            ina = h.index('not after') if 'not after' in h else None
            for row in rd:
                if not row:
                    continue
                try:
                    if inb is not None and row[inb] and row[inb][:10] > when:
                        continue
                    if ina is not None and row[ina] and row[ina][:10] < when:
                        continue
                    a = int(row[ia].upper().replace('AS', ''))
                    net = ipaddress.ip_network(row[ip].strip(), strict=False)
                    ml = int(row[im]) if row[im].strip() else net.prefixlen
                except (ValueError, IndexError):
                    continue
                vrp[(net.version, int(net.network_address), net.prefixlen)].append((a, ml))
                n += 1
    return vrp, n, tals


def validate(vrp, v, net_int, plen, origin):
    bits = 32 if v == 4 else 128
    covered = False
    asn_match = False
    for l in range(plen, -1, -1):
        shift = bits - l
        key = (v, (net_int >> shift) << shift if shift < bits else 0, l)
        lst = vrp.get(key)
        if not lst:
            continue
        covered = True
        for a, ml in lst:
            if a == origin and a != 0:
                asn_match = True
                if plen <= ml:
                    return 'valid', None
    if not covered:
        return 'notfound', None
    return 'invalid', ('length' if asn_match else 'origin')


def load_routes(path):
    with gzip.open(path, 'rt', encoding='utf-8', errors='replace') as f:
        for line in f:
            p = line.split()
            if len(p) < 3:
                continue
            yield p[0], int(p[1]), p[2]


summary = collections.Counter()
glob = collections.Counter()
unattr = collections.Counter()
id_owned = collections.Counter()
as_rows = []
inv_rows = []
meta = []
for snap in sorted(os.listdir(DATA)):
    d = os.path.join(DATA, snap)
    if not os.path.isdir(d):
        continue
    need = ['delegated-apnic-extended.gz', 'pfx2as-v4.gz', 'pfx2as-v6.gz', 'roas-apnic.tal.csv.xz', 'roas-ripencc.tal.csv.xz']
    if not all(os.path.exists(os.path.join(d, x)) for x in need):
        print('SKIP incomplete', snap, flush=True)
        continue
    asn_cc, idx = load_delegated(os.path.join(d, 'delegated-apnic-extended.gz'))
    vrp, nvrp, tals = load_vrps(d, snap)
    as_of = {}
    for cc in ASEAN:
        for a in asn_cc.get(cc, ()):
            as_of[a] = cc
    as_stat = collections.defaultdict(collections.Counter)
    nroutes = collections.Counter()
    skipped_set = 0
    for v in (4, 6):
        for pfx, plen, origins in load_routes(os.path.join(d, f'pfx2as-v{v}.gz')):
            if ',' in origins:   # AS-set: asal tidak tunggal, tidak dapat divalidasi
                skipped_set += 1
                continue
            try:
                net = ipaddress.ip_network(f'{pfx}/{plen}', strict=False)
            except ValueError:
                continue
            s, e = int(net.network_address), int(net.broadcast_address)
            cc = country_of(idx, v, s, e)
            origs = [int(x) for x in origins.split('_') if x.isdigit()]
            for o in origs:
                owner = as_of.get(o)
                st, why = validate(vrp, v, s, plen, o)
                glob[(snap, v, st)] += 1
                if owner == 'ID' and cc is None:
                    unattr[(snap, v)] += 1
                if owner == 'ID':
                    id_owned[(snap, v)] += 1
                if cc not in ASEAN and owner is None:
                    continue
                nroutes[v] += 1
                if cc in ASEAN:
                    summary[(snap, cc, v, st)] += 1
                    if st == 'invalid':
                        inv_rows.append([snap, cc, v, f'{pfx}/{plen}', o, why])
                if owner is not None:
                    as_stat[(o, owner)][st] += 1
                    as_stat[(o, owner)][f'v{v}'] += 1
    for (a, cc), c in as_stat.items():
        as_rows.append([snap, cc, a, c['valid'], c['invalid'], c['notfound'], c['v4'], c['v6']])
    meta.append([snap, ';'.join(tals), nvrp, nroutes[4], nroutes[6], skipped_set,
                 len(asn_cc.get('ID', ())), sum(1 for k in as_stat if k[1] == 'ID')])
    print(snap, 'VRP', nvrp, 'TAL', tals, 'routes(ASEAN-related) v4/v6', nroutes[4], nroutes[6], flush=True)

with open(os.path.join(OUT, 'country_summary.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['snapshot', 'country', 'ipver', 'valid', 'invalid', 'notfound'])
    keys = sorted({(s, c, v) for (s, c, v, _) in summary})
    for s, c, v in keys:
        w.writerow([s, c, v, summary[(s, c, v, 'valid')], summary[(s, c, v, 'invalid')], summary[(s, c, v, 'notfound')]])
with open(os.path.join(OUT, 'as_summary.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['snapshot', 'country', 'asn', 'valid', 'invalid', 'notfound', 'routes_v4', 'routes_v6'])
    w.writerows(sorted(as_rows))
with open(os.path.join(OUT, 'invalid_detail.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['snapshot', 'country', 'ipver', 'prefix', 'origin', 'reason'])
    w.writerows(inv_rows)
with open(os.path.join(OUT, 'global_summary.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['snapshot', 'ipver', 'valid', 'invalid', 'notfound', 'id_as_routes', 'id_as_routes_unattributed'])
    for s, v in sorted({(s, v) for (s, v, _) in glob}):
        w.writerow([s, v, glob[(s, v, 'valid')], glob[(s, v, 'invalid')], glob[(s, v, 'notfound')], id_owned[(s, v)], unattr[(s, v)]])
with open(os.path.join(OUT, 'meta.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['snapshot', 'tals', 'vrps', 'routes_v4', 'routes_v6', 'as_set_skipped',
                                   'id_registered_asn', 'id_asn_originating'])
    w.writerows(meta)
print('done')
