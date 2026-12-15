"""Uji unit logika validasi RFC 6811 pada analyze.validate (contoh dari RFC 6811 bagian 2 dan kasus tepi)."""
import ipaddress, collections, importlib.util, sys, types

src = open(sys.argv[1], encoding='utf-8').read()
src = src.split('def load_routes')[0]           # hanya definisi fungsi
src = src.replace('DATA, OUT = sys.argv[1], sys.argv[2]\nos.makedirs(OUT, exist_ok=True)', '')
m = types.ModuleType('a'); exec(src, m.__dict__)


def vrps(entries):
    d = collections.defaultdict(list)
    for pfx, asn, ml in entries:
        n = ipaddress.ip_network(pfx)
        d[(n.version, int(n.network_address), n.prefixlen)].append((asn, ml))
    return d


def check(entries, route, origin, expect):
    n = ipaddress.ip_network(route)
    got = m.validate(vrps(entries), n.version, int(n.network_address), n.prefixlen, origin)
    ok = got == expect
    print('OK ' if ok else 'FAIL', route, 'AS%d' % origin, got, '(expected', expect, ')')
    return ok

V = [('10.0.0.0/16', 64500, 20)]
res = [
    check(V, '10.0.0.0/16', 64500, ('valid', None)),
    check(V, '10.0.1.0/24', 64500, ('invalid', 'length')),       # lebih spesifik dari maxLength
    check(V, '10.0.16.0/20', 64500, ('valid', None)),             # tepat di maxLength
    check(V, '10.0.0.0/16', 64501, ('invalid', 'origin')),        # AS asal salah
    check(V, '10.0.0.0/8', 64500, ('notfound', None)),            # lebih pendek dari VRP -> tidak tercakup
    check(V, '192.0.2.0/24', 64500, ('notfound', None)),
    check([('10.0.0.0/16', 0, 24)], '10.0.0.0/24', 0, ('invalid', 'origin')),  # AS0 tak pernah Valid
    check([('10.0.0.0/16', 0, 16), ('10.0.0.0/24', 64500, 24)], '10.0.0.0/24', 64500, ('valid', None)),
    check([('10.0.0.0/16', 64501, 16), ('10.0.0.0/22', 64500, 24)], '10.0.1.0/24', 64500, ('valid', None)),
    check([('2001:db8::/32', 64500, 48)], '2001:db8:1::/48', 64500, ('valid', None)),
    check([('2001:db8::/32', 64500, 48)], '2001:db8:1:1::/64', 64500, ('invalid', 'length')),
    check([('2001:db8::/32', 64500, 48)], '2001:db9::/48', 64500, ('notfound', None)),
    check([('0.0.0.0/0', 64500, 32)], '203.0.113.0/24', 64500, ('valid', None)),
]
print('ALL PASS' if all(res) else 'SOME FAILED')
sys.exit(0 if all(res) else 1)
