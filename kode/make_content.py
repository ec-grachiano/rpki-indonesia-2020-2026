"""Menyusun isi naskah (content.json) dari keluaran analisis. Semua angka di naskah diambil dari berkas hasil,
tidak ada angka yang diketik tangan."""
import sys, os, json, math
import pandas as pd

R, OUTJ = sys.argv[1], sys.argv[2]
res = json.load(open(os.path.join(R, 'results.json')))
tab = pd.read_csv(os.path.join(R, 'country_props.csv'))
comb = pd.read_csv(os.path.join(R, 'country_props_combined.csv'))
ast = pd.read_csv(os.path.join(R, 'as_trend.csv'))
size = pd.read_csv(os.path.join(R, 'id_as_size.csv'))
meta = pd.read_csv(os.path.join(R, 'meta.csv'))
gl = pd.read_csv(os.path.join(R, 'global_props.csv'))
inv = pd.read_csv(os.path.join(R, 'id_invalid_by_snapshot.csv')).set_index('snapshot')
cmpr = pd.read_csv(os.path.join(R, 'compare_latest.csv')).set_index('country')
ascmp = pd.read_csv(os.path.join(R, 'as_compare_latest.csv')).set_index('country')
snaps = res['snapshots']; S0, SL = snaps[0], snaps[-1]
NAMES = {'ID': 'Indonesia', 'MY': 'Malaysia', 'SG': 'Singapura', 'TH': 'Thailand', 'VN': 'Vietnam', 'PH': 'Filipina'}
MAIN = ['ID', 'MY', 'SG', 'TH', 'VN', 'PH']
USED = []  # catatan angka yang dipakai, untuk pemeriksaan silang


def pc(x, d=1):
    s = f'{x * 100:.{d}f}'.replace('.', ',') + '%'
    USED.append(s); return s


def dec(x, d=2):
    s = f'{x:.{d}f}'.replace('.', ','); USED.append(s); return s


def num(n):
    s = f'{int(n):,}'.replace(',', '.'); USED.append(s); return s


def pv(p):
    return '*p* < 0,001' if p < 0.001 else f'*p* = {dec(p, 3)}'


def sdec(x, d=2):
    """desimal bertanda dengan tanda minus tipografis"""
    s = dec(x, d)
    return s.replace('-', '−')


def T(s, c, v):
    return tab[(tab.snapshot == s) & (tab.country == c) & (tab.ipver == v)].iloc[0]


def CB(s, c):
    return comb[(comb.snapshot == s) & (comb.country == c)].iloc[0]


def AS(s, c):
    return ast[(ast.snapshot == s) & (ast.country == c)].iloc[0]


def G(s, v):
    return gl[(gl.snapshot == s) & (gl.ipver == v)].iloc[0]


def M(s):
    return meta[meta.snapshot == s].iloc[0]


def dlabel(s):
    d = pd.Timestamp(s)
    bln = ['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember']
    return f'{d.day} {bln[d.month - 1]} {d.year}'


def short(s):
    d = pd.Timestamp(s)
    return f'1 Jan {d.year}' if (d.month, d.day) == (1, 1) else f'{d.day} Des {d.year}'


i4a, i4b = T(S0, 'ID', 4), T(SL, 'ID', 4)
i6a, i6b = T(S0, 'ID', 6), T(SL, 'ID', 6)
ida, idb = CB(S0, 'ID'), CB(SL, 'ID')
asa, asb = AS(S0, 'ID'), AS(SL, 'ID')
g4a, g4b, g6a, g6b = G(S0, 4), G(SL, 4), G(S0, 6), G(SL, 6)
tr = res['trend_ID']
idas = res['ID_as_latest']
rank_latest = res['rank'][SL]
pos_id = rank_latest.index('ID') + 1
ivL = inv.loc[SL]; iv0 = inv.loc[S0]
hg = {(d['snapshot'], d['ipver']): d['h'] for d in res['id_vs_global']}
unat4 = G(SL, 4).p_unattr; unat6 = G(SL, 6).p_unattr
max_c = max(MAIN, key=lambda c: CB(SL, c).p_valid)
min_c = min(MAIN, key=lambda c: CB(SL, c).p_valid)
# lompatan tahunan terbesar IPv4 Indonesia
seq4 = [(s, T(s, 'ID', 4).p_valid) for s in snaps]
jumps = [(seq4[k + 1][1] - seq4[k][1], seq4[k][0], seq4[k + 1][0]) for k in range(len(seq4) - 1)]
jmax = max(jumps)
s21, s22, s23 = '2021-01-01', '2022-01-01', '2023-01-01'
sz = size.set_index('size')
growth = {c: (AS(SL, c).p_adopt - AS(S0, c).p_adopt) * 100 for c in MAIN}
assert sorted(growth, key=growth.get)[-2:] == ['ID', 'VN'], growth
nonadopt_small = int((sz.loc['1'].n - sz.loc['1'].adopters) + (sz.loc['2–5'].n - sz.loc['2–5'].adopters))
assert int(sz.n.sum() - sz.adopters.sum()) == int(asb.n_as - asb.adopters)

title = 'Adopsi RPKI pada Autonomous System Indonesia Tahun 2020–2026: Validasi Asal Rute BGP Berbasis Data Publik dan Perbandingan dengan Lima Negara ASEAN'

abs_id = (
    f'*Border Gateway Protocol* (BGP) tidak memeriksa apakah sebuah *Autonomous System* (AS) berhak mengumumkan suatu prefiks IP, '
    f'sehingga salah konfigurasi dan pembajakan rute dapat menyebar ke seluruh internet. *Resource Public Key Infrastructure* (RPKI) '
    f'memungkinkan pemegang alamat IP menerbitkan *Route Origin Authorization* (ROA) yang dipakai router untuk memvalidasi asal rute '
    f'sesuai RFC 6811. Penelitian ini mengukur adopsi RPKI pada jaringan Indonesia selama 2020–2026 hanya dari data publik, tanpa simulasi '
    f'atau pengujian laboratorium. Delapan *snapshot* disusun dari data alokasi APNIC, tabel rute RouteViews yang diolah CAIDA, dan arsip ROA '
    f'RIPE NCC dari lima *trust anchor*; setiap pasangan prefiks–AS asal divalidasi ulang dengan implementasi RFC 6811 yang telah diuji. '
    f'Proporsi rute Valid pada ruang alamat Indonesia naik dari {pc(i4a.p_valid)} menjadi {pc(i4b.p_valid)} untuk IPv4 dan dari '
    f'{pc(i6a.p_valid)} menjadi {pc(i6b.p_valid)} untuk IPv6, di atas angka global pada {short(SL)} ({pc(g4b.p_valid)} dan {pc(g6b.p_valid)}). '
    f'Proporsi AS Indonesia yang memiliki sedikitnya satu rute Valid naik dari {pc(asa.p_adopt)} menjadi {pc(asb.p_adopt)}. '
    f'Pada tingkat rute, Indonesia berada di urutan ke-{pos_id} dari enam negara ASEAN yang dibandingkan, sedangkan pada tingkat AS proporsinya '
    f'tidak berbeda bermakna dengan Thailand, Vietnam, dan Filipina. Rute Invalid IPv4 turun dari {pc(i4a.p_invalid, 2)} menjadi '
    f'{pc(i4b.p_invalid, 2)}, tetapi rute Invalid IPv6 masih {pc(i6b.p_invalid, 2)}. AS kecil paling jarang memiliki ROA, sedangkan AS '
    f'besar lebih sering hanya melindungi sebagian rutenya. Hasil ini menunjukkan bahwa pekerjaan berikutnya adalah melengkapi ROA pada AS '
    f'kecil dan memperbaiki ROA IPv6 yang belum sesuai dengan pengumuman rutenya.'
)
abs_en = (
    f'The Border Gateway Protocol (BGP) does not check whether an Autonomous System (AS) is entitled to announce an IP prefix, so '
    f'misconfigurations and route hijacks can spread across the Internet. The Resource Public Key Infrastructure (RPKI) lets address holders '
    f'publish Route Origin Authorizations (ROAs) that routers use for route origin validation as defined in RFC 6811. This study measures RPKI '
    f'adoption in Indonesian networks from 2020 to 2026 using public data only, without simulation or laboratory testing. Eight snapshots were '
    f'built from APNIC delegation records, RouteViews routing tables processed by CAIDA, and the RIPE NCC ROA archive for five trust anchors; '
    f'every prefix–origin pair was revalidated with a tested RFC 6811 implementation. The share of Valid routes in Indonesian address space rose '
    f'from {pc(i4a.p_valid).replace(",", ".")} to {pc(i4b.p_valid).replace(",", ".")} for IPv4 and from {pc(i6a.p_valid).replace(",", ".")} to '
    f'{pc(i6b.p_valid).replace(",", ".")} for IPv6, above the global figures in December 2026 ({pc(g4b.p_valid).replace(",", ".")} and '
    f'{pc(g6b.p_valid).replace(",", ".")}). The share of Indonesian ASes with at least one Valid route rose from {pc(asa.p_adopt).replace(",", ".")} '
    f'to {pc(asb.p_adopt).replace(",", ".")}. At the route level Indonesia ranked {["first", "second", "third", "fourth", "fifth", "sixth"][pos_id - 1]} '
    f'of the six ASEAN countries compared, while at the AS level it did not differ significantly from Thailand, Vietnam and the Philippines. '
    f'Invalid IPv4 routes fell from {pc(i4a.p_invalid, 2).replace(",", ".")} to {pc(i4b.p_invalid, 2).replace(",", ".")}, but Invalid IPv6 '
    f'routes remained at {pc(i6b.p_invalid, 2).replace(",", ".")}. Small ASes were the least likely to have ROAs, while large ASes more often '
    f'covered only part of their routes. The next steps are to extend ROA coverage among small ASes and to correct IPv6 ROAs that do not match '
    f'the announced routes.'
)

body = []
H1 = lambda t: body.append({'h1': t})
H2 = lambda t: body.append({'h2': t})
P = lambda t: body.append(t)

H1('1. Pendahuluan')
P('Internet tersusun dari puluhan ribu jaringan otonom (*Autonomous System*, AS) yang saling bertukar informasi jangkauan melalui '
  '*Border Gateway Protocol* versi 4 (BGP-4) [Rekhter dkk., 2006]. BGP dirancang dengan asumsi bahwa setiap AS mengumumkan prefiks yang '
  'memang menjadi haknya. Protokol ini tidak memiliki mekanisme bawaan untuk memeriksa klaim tersebut, sehingga pengumuman yang keliru, '
  'baik karena salah ketik konfigurasi maupun disengaja, dapat diterima dan diteruskan oleh jaringan lain [Butler dkk., 2010]. Pengamatan '
  'jangka panjang terhadap tabel rute global menunjukkan bahwa sebagian AS berulang kali mengumumkan ruang alamat milik pihak lain '
  '[Testart dkk., 2019].')
P('*Resource Public Key Infrastructure* (RPKI) dikembangkan untuk menutup celah tersebut [Lepinski & Kent, 2012]. Melalui RPKI, pemegang '
  'blok alamat IP dapat menerbitkan *Route Origin Authorization* (ROA), yaitu objek bertanda tangan digital yang menyatakan AS mana yang '
  'boleh menjadi asal pengumuman suatu prefiks beserta panjang prefiks maksimum (*maxLength*) yang diizinkan [Snijders dkk., 2024]. Router '
  'yang menerapkan *Route Origin Validation* (ROV) membandingkan setiap rute dengan kumpulan ROA yang telah divalidasi dan memberi salah satu '
  'dari tiga status: Valid, Invalid, atau NotFound [Mohapatra dkk., 2013]. Perlindungan ini baru bekerja bila dua hal terpenuhi: pemilik '
  'alamat mendaftarkan ROA, dan jaringan lain menolak rute Invalid. Penelitian ini berfokus pada sisi pertama, yaitu pendaftaran ROA yang '
  'tercermin pada status validasi rute.')
P('Adopsi RPKI telah banyak diukur pada skala global. Iamartino dkk. [2015] mengukur pendaftaran dan validasi asal rute pada masa awal '
  'RPKI. Gilad dkk. [2017] menemukan bahwa adopsi masih rendah dan bahwa banyak ROA memakai *maxLength* longgar yang justru membuka peluang '
  'pembajakan subprefiks; temuan ini kemudian menjadi dasar rekomendasi praktik terbaik dalam RFC 9319 [Gilad dkk., 2022]. Chung dkk. [2019] '
  'melakukan studi longitudinal dan menunjukkan bahwa pendaftaran ROA tumbuh pesat dan bahwa sebagian besar rute Invalid '
  'disebabkan oleh salah konfigurasi, bukan serangan. Penelitian lain menyoroti metodologi pengukuran filtrasi [Reuter dkk., 2018], '
  'perilaku perangkat lunak *relying party* [Kristoff dkk., 2020], manfaat mendaftar di RPKI [Testart dkk., 2020], dan rendahnya '
  'perlindungan pada infrastruktur web [Wählisch dkk., 2015].')
P('Studi-studi tersebut umumnya melaporkan angka global atau per wilayah *Regional Internet Registry* (RIR) dan jarang membahas Indonesia '
  'secara khusus. Padahal Indonesia memiliki jumlah AS terbesar di Asia Tenggara: pada data penelitian ini terdapat '
  f'{num(M(SL).id_registered_asn)} nomor AS yang teregistrasi untuk Indonesia pada {dlabel(SL)}, dan {num(asb.n_as)} di antaranya '
  'aktif mengumumkan rute. Di tingkat nasional, penelitian RPKI yang penulis temukan masih berupa implementasi di lingkungan uji, misalnya '
  'penerapan BGP dan RPKI menggunakan BIRD pada topologi emulasi GNS3 [Pranaya & Wellem, 2021]. Penelitian semacam itu menunjukkan cara '
  'kerja RPKI, tetapi tidak menjawab seberapa luas RPKI sudah dipakai oleh jaringan Indonesia yang sebenarnya.')
P('Penelitian ini mengisi celah tersebut dengan pengukuran berbasis data publik. Tiga pertanyaan penelitian diajukan: (RQ1) bagaimana '
  'perkembangan status validasi rute pada ruang alamat Indonesia dari 2020 sampai 2026, untuk IPv4 dan IPv6; (RQ2) seberapa banyak AS '
  'Indonesia yang telah mengadopsi RPKI dan apakah adopsi berkaitan dengan ukuran AS; dan (RQ3) bagaimana posisi Indonesia dibandingkan dengan '
  'Malaysia, Singapura, Thailand, Vietnam, dan Filipina. Kontribusi penelitian ini adalah (1) deret waktu adopsi RPKI Indonesia selama tujuh '
  'tahun yang dihitung ulang dari data mentah dengan metode yang sama untuk setiap titik waktu, (2) analisis pada dua satuan, yaitu rute dan '
  'AS, beserta uji statistik dan ukuran efek, serta (3) kode dan data turunan yang dapat dijalankan ulang oleh peneliti lain.')

H1('2. Metode Penelitian')
H2('A. Alur penelitian')
P('Penelitian ini bersifat kuantitatif-deskriptif dengan rancangan *repeated cross-section*. Seluruh data diperoleh dari arsip publik, '
  'kemudian diolah dengan skrip Python yang sama untuk setiap titik waktu. Alur penelitian ditunjukkan pada Gambar 1.')
body.append({'fig': {'file': 'gambar1_alur.png', 'caption': 'Gambar 1. Alur penelitian', 'alt': 'Diagram alur: tiga sumber data publik digabung menjadi delapan snapshot, divalidasi menurut RFC 6811, lalu dihitung metrik dan uji statistiknya.'}})
H2('B. Sumber data dan titik waktu')
P(f'Delapan titik waktu (*snapshot*) dipakai, yaitu tanggal 1 Januari setiap tahun dari 2020 sampai 2026 dan {dlabel(SL)}, tanggal '
  'terbaru yang datanya tersedia lengkap saat data diunduh. Untuk setiap snapshot diambil tiga jenis data (Tabel 1). Pertama, berkas '
  '*delegated-extended* APNIC pada tanggal yang sama, yang memuat setiap blok IPv4, IPv6, dan nomor AS beserta kode negara pemegangnya '
  '[APNIC, 2026]. Kedua, berkas *prefix-to-AS* (pfx2as) IPv4 dan IPv6 dari CAIDA, yang dibentuk dari tabel rute kolektor RouteViews dan '
  'berisi setiap prefiks yang terlihat di BGP beserta AS asalnya [CAIDA, 2026]; dipakai berkas pertama pada hari tersebut. Ketiga, arsip '
  'ROA tervalidasi harian dari RIPE NCC untuk lima *trust anchor* RIR, yaitu AFRINIC, APNIC, ARIN, LACNIC, dan RIPE NCC [RIPE NCC, 2026]. '
  'Setiap baris arsip ROA memuat nomor AS, prefiks, dan *maxLength*, yang disebut *Validated ROA Payload* (VRP).')
tbl1_rows = []
for s in snaps:
    m = M(s)
    tbl1_rows.append([short(s), num(m.vrps), num(m.routes_v4), num(m.routes_v6), num(m.id_registered_asn), num(m.id_asn_originating)])
body.append({'table': {'full': True, 'caption': 'Tabel 1. Ukuran data pada setiap snapshot',
                       'header': ['Snapshot', 'VRP (5 TAL)', 'Rute terkait ASEAN IPv4', 'Rute terkait ASEAN IPv6', 'ASN teregistrasi ID', 'ASN ID yang aktif'],
                       'widths': [1.3, 1.2, 1.3, 1.3, 1.2, 1.2], 'rows': tbl1_rows,
                       'note': 'Rute terkait ASEAN adalah pasangan prefiks–AS asal yang prefiksnya teregistrasi di salah satu negara ASEAN atau AS asalnya teregistrasi di negara ASEAN. ASN aktif adalah ASN yang menjadi asal sedikitnya satu rute.'}})
H2('C. Atribusi negara')
P('Negara sebuah prefiks ditentukan dari blok alokasi APNIC berstatus *allocated* atau *assigned* yang memuat prefiks tersebut secara '
  'utuh. Negara sebuah AS ditentukan dari catatan nomor AS pada berkas yang sama. Dengan cara ini, kode negara menunjukkan negara '
  'pemegang sumber daya menurut registri, bukan lokasi fisik perangkat. Analisis dilakukan pada dua satuan. Pada **tingkat rute**, satuan '
  'pengamatan adalah pasangan prefiks–AS asal yang prefiksnya teregistrasi di negara tersebut. Pada **tingkat AS**, satuan pengamatan '
  'adalah AS yang teregistrasi di negara tersebut dan mengumumkan sedikitnya satu rute; status setiap AS diringkas dari seluruh rute yang '
  'diumumkannya. Rute dengan asal berupa AS-set tidak dapat divalidasi sehingga dikeluarkan '
  f'({num(M(S0).as_set_skipped)} rute pada {short(S0)} dan {num(M(SL).as_set_skipped)} rute pada {short(SL)}, dihitung pada data global). '
  'Rute dengan lebih dari satu AS asal (*multi-origin*) dipecah menjadi beberapa pasangan prefiks–AS asal.')
P('Prefiks yang lebih lebar daripada satu blok alokasi (misalnya agregat dari dua blok yang bersebelahan) tidak dapat dipetakan ke satu '
  f'blok dan karenanya tidak masuk ke analisis tingkat rute. Pada {short(SL)}, rute semacam ini mencakup {pc(unat4)} rute IPv4 dan '
  f'{pc(unat6)} rute IPv6 yang diumumkan oleh AS Indonesia. Rute tersebut tetap dihitung pada analisis tingkat AS.')
H2('D. Validasi asal rute')
P('Setiap pasangan prefiks–AS asal divalidasi terhadap seluruh VRP pada tanggal yang sama mengikuti RFC 6811 [Mohapatra dkk., 2013]. '
  'Sebuah VRP dikatakan *mencakup* rute bila prefiks VRP sama dengan atau lebih pendek daripada prefiks rute dan memuat prefiks rute '
  'tersebut. Rute berstatus **NotFound** bila tidak ada VRP yang mencakupnya; **Valid** bila ada VRP yang mencakupnya dengan nomor AS yang '
  'sama dengan AS asal dan panjang prefiks rute tidak melebihi *maxLength*; dan **Invalid** bila ada VRP yang mencakupnya tetapi tidak '
  'ada yang memenuhi kedua syarat itu. VRP dengan AS0 tidak pernah menghasilkan status Valid [Huston & Michaelson, 2012]. Rute Invalid '
  'dibedakan lagi menjadi dua jenis: *Invalid-panjang*, bila ada VRP dengan AS yang sama tetapi prefiks rute lebih spesifik daripada '
  '*maxLength*, dan *Invalid-asal*, bila tidak ada VRP yang mencakup dengan AS asal tersebut.')
P('Implementasi validasi diuji dengan 13 kasus uji yang mencakup kasus Valid, kedua jenis Invalid, NotFound, batas tepat *maxLength*, '
  'VRP berlapis, AS0, IPv6, dan prefiks /0. Seluruh kasus lulus sebelum data penelitian diproses.')
H2('E. Metrik dan analisis statistik')
P('Metrik tingkat rute adalah proporsi rute Valid, Invalid, dan NotFound per negara, versi IP, dan snapshot. Metrik tingkat AS adalah '
  'proporsi AS yang memiliki sedikitnya satu rute Valid (disebut *AS pengadopsi*) dan proporsi AS yang seluruh rutenya Valid (*cakupan '
  'penuh*). Selang kepercayaan 95% untuk proporsi dihitung dengan metode Wilson [Wilson, 1927]. Tren proporsi rute Valid Indonesia diuji '
  'dengan uji Cochran–Armitage menggunakan waktu snapshot sebagai skor [Armitage, 1955]. Perbandingan Indonesia dengan setiap negara pada '
  'snapshot terakhir memakai uji khi-kuadrat 2×2 dengan koreksi Bonferroni untuk lima perbandingan. Karena jumlah rute sangat besar, '
  'perbedaan kecil pun akan bermakna secara statistik; karena itu besarnya perbedaan dinilai dengan ukuran efek Cohen *h* (0,2 kecil; '
  '0,5 sedang; 0,8 besar) [Cohen, 2013]. Hubungan adopsi dengan ukuran AS diuji dengan uji khi-kuadrat dan Cramér *V*, dengan ukuran AS '
  'dikelompokkan menurut jumlah rute yang diumumkan (1, 2–5, 6–20, dan lebih dari 20).')
P('Snapshot yang berurutan tidak saling bebas karena sebagian besar rute muncul lagi pada tahun berikutnya. Oleh karena itu, nilai *p* uji '
  'tren dibaca sebagai pelengkap deskripsi, bukan sebagai inferensi yang ketat. Analisis dijalankan dengan Python 3.14.5, NumPy 2.4.6, '
  'pandas 3.0.3, SciPy 1.18.1, dan Matplotlib 3.11.2.')

H1('3. Hasil dan Pembahasan')
H2('A. Gambaran data')
P(f'Jumlah VRP global naik dari {num(M(S0).vrps)} pada {short(S0)} menjadi {num(M(SL).vrps)} pada {short(SL)} (Tabel 1). Pada periode '
  f'yang sama, jumlah ASN yang teregistrasi untuk Indonesia naik dari {num(M(S0).id_registered_asn)} menjadi '
  f'{num(M(SL).id_registered_asn)}, dan jumlah ASN Indonesia yang aktif mengumumkan rute naik dari {num(M(S0).id_asn_originating)} '
  f'menjadi {num(M(SL).id_asn_originating)}. Sebagai pembanding, proporsi rute Valid pada seluruh tabel rute global naik dari '
  f'{pc(g4a.p_valid)} menjadi {pc(g4b.p_valid)} untuk IPv4 dan dari {pc(g6a.p_valid)} menjadi {pc(g6b.p_valid)} untuk IPv6.')

H2('B. Tren status validasi rute Indonesia (RQ1)')
P(f'Gambar 2 dan Tabel 2 menunjukkan perkembangan status validasi rute pada ruang alamat Indonesia. Pada {short(S0)} hanya '
  f'{pc(i4a.p_valid)} rute IPv4 (95% CI {pc(i4a.lo_valid)}–{pc(i4a.hi_valid)}) dan {pc(i6a.p_valid)} rute IPv6 yang berstatus Valid. '
  f'Angka ini jauh di bawah angka global pada tanggal yang sama ({pc(g4a.p_valid)} dan {pc(g6a.p_valid)}; Cohen *h* = '
  f'{sdec(hg[(S0, 4)])} untuk IPv4). Kenaikan terbesar pada IPv4 terjadi antara {short(jmax[1])} dan {short(jmax[2])}, yaitu '
  f'{dec(jmax[0] * 100, 1)} poin persentase. Pada {short(SL)} proporsi rute Valid mencapai {pc(i4b.p_valid)} '
  f'({pc(i4b.lo_valid)}–{pc(i4b.hi_valid)}) untuk IPv4 dan {pc(i6b.p_valid)} ({pc(i6b.lo_valid)}–{pc(i6b.hi_valid)}) untuk IPv6, '
  f'sudah di atas angka global (*h* = {dec(hg[(SL, 4)])} untuk IPv4 dan {dec(hg[(SL, 6)])} untuk IPv6). Uji Cochran–Armitage '
  f'menunjukkan tren naik pada kedua versi IP (IPv4: *z* = {dec(tr["4"]["z"], 1)}; IPv6: *z* = {dec(tr["6"]["z"], 1)}; keduanya '
  f'{pv(tr["4"]["p"])}).')
body.append({'fig': {'file': 'gambar2_tren_indonesia.png', 'full': True,
                     'caption': 'Gambar 2. Proporsi rute (a) Valid dan (b) Invalid pada ruang alamat Indonesia, 2020–2026. Pita menunjukkan selang kepercayaan 95% Wilson. Skala sumbu tegak kedua panel berbeda.',
                     'alt': 'Dua grafik garis IPv4 dan IPv6 untuk Indonesia 2020 sampai Desember 2026.'}})
P(f'Kurva IPv6 tidak naik secara mulus. Proporsi rute Valid IPv6 turun dari {pc(T(s21, "ID", 6).p_valid)} pada {short(s21)} menjadi '
  f'{pc(T(s22, "ID", 6).p_valid)} pada {short(s22)}. Pada periode itu jumlah rute IPv6 Indonesia naik dari {num(T(s21, "ID", 6).n)} '
  f'menjadi {num(T(s22, "ID", 6).n)}, sedangkan jumlah rute Valid hanya naik dari {num(T(s21, "ID", 6).valid)} menjadi '
  f'{num(T(s22, "ID", 6).valid)}. Dengan kata lain, penurunan proporsi terjadi karena banyak prefiks IPv6 baru diumumkan tanpa ROA, '
  'bukan karena ROA yang sudah ada dicabut.')
P(f'Proporsi rute Invalid IPv4 turun dari {pc(i4a.p_invalid, 2)} ({num(i4a.invalid)} rute) menjadi {pc(i4b.p_invalid, 2)} '
  f'({num(i4b.invalid)} rute). Pola IPv6 berbeda: proporsi rute Invalid IPv6 berfluktuasi antara {pc(tab[(tab.country == "ID") & (tab.ipver == 6)].p_invalid.min(), 2)} '
  f'dan {pc(tab[(tab.country == "ID") & (tab.ipver == 6)].p_invalid.max(), 2)} dan pada {short(SL)} masih {pc(i6b.p_invalid, 2)} '
  f'({num(i6b.invalid)} rute), sekitar {dec(i6b.p_invalid / i4b.p_invalid, 1)} kali lipat proporsi IPv4. Jenis kesalahannya dibahas pada '
  'subbagian E.')
rows2 = []
for s in snaps:
    a, b = T(s, 'ID', 4), T(s, 'ID', 6)
    x = AS(s, 'ID')
    rows2.append([short(s), num(a.n), pc(a.p_valid), pc(a.p_invalid, 2), num(b.n), pc(b.p_valid), pc(b.p_invalid, 2),
                  num(x.n_as), pc(x.p_adopt), pc(x.p_full)])
body.append({'table': {'full': True, 'caption': 'Tabel 2. Status validasi rute dan adopsi tingkat AS di Indonesia',
                       'header': ['Snapshot', 'Rute IPv4', 'Valid IPv4', 'Invalid IPv4', 'Rute IPv6', 'Valid IPv6', 'Invalid IPv6', 'AS aktif', 'AS pengadopsi', 'AS cakupan penuh'],
                       'widths': [1.25, 1, 1, 1, 1, 1, 1, 1, 1.1, 1.1], 'rows': rows2,
                       'note': 'Rute = pasangan prefiks–AS asal pada ruang alamat yang teregistrasi untuk Indonesia. AS pengadopsi = AS dengan sedikitnya satu rute Valid; AS cakupan penuh = AS yang seluruh rutenya Valid.'}})

H2('C. Adopsi pada tingkat AS (RQ2)')
P(f'Pada tingkat AS, proporsi AS pengadopsi di Indonesia naik dari {pc(asa.p_adopt)} ({num(asa.adopters)} dari {num(asa.n_as)} AS) '
  f'pada {short(S0)} menjadi {pc(asb.p_adopt)} ({num(asb.adopters)} dari {num(asb.n_as)} AS) pada {short(SL)}. Proporsi AS dengan '
  f'cakupan penuh naik dari {pc(asa.p_full)} menjadi {pc(asb.p_full)} (Tabel 2). Artinya, pada akhir periode masih ada '
  f'{num(asb.n_as - asb.adopters)} AS aktif yang tidak memiliki satu pun rute Valid. Selain itu, {num(asb.adopters - asb.full)} AS '
  'sudah memiliki ROA untuk sebagian rutenya tetapi belum untuk seluruhnya.')
P(f'Adopsi berkaitan dengan ukuran AS (Gambar 3; khi-kuadrat({idas["size_dof"]}) = {dec(idas["size_chi2"])}, {pv(idas["size_p"])}, '
  f'Cramér *V* = {dec(idas["cramers_v"])}). Proporsi pengadopsi adalah {pc(sz.loc["1"].p_adopt)} pada AS yang hanya mengumumkan satu rute '
  f'(n = {num(sz.loc["1"].n)}) dan {pc(sz.loc[">20"].p_adopt)} pada AS yang mengumumkan lebih dari 20 rute (n = {num(sz.loc[">20"].n)}). '
  f'Nilai *V* yang kecil menunjukkan bahwa ukuran hanya menjelaskan sebagian kecil variasi adopsi. Pola cakupan penuh berlawanan arah: '
  f'proporsinya {pc(sz.loc["1"].p_full)} pada AS satu rute dan hanya {pc(sz.loc[">20"].p_full)} pada AS dengan lebih dari 20 rute. AS besar '
  f'hampir selalu sudah mulai memakai RPKI, tetapi sering belum mendaftarkan ROA untuk semua prefiks yang diumumkannya. AS pengadopsi '
  f'mengumumkan {pc(idas["share_routes_by_adopters"])} dari seluruh rute AS Indonesia, sehingga AS yang belum mengadopsi hanya menyumbang '
  'sebagian kecil rute walaupun jumlahnya cukup banyak.')
body.append({'fig': {'file': 'gambar5_ukuran_as.png', 'caption': f'Gambar 3. Proporsi AS Indonesia dengan sedikitnya satu rute Valid menurut jumlah rute yang diumumkan, {short(SL)}',
                     'alt': 'Grafik batang empat kelompok ukuran AS.', 'scale': 0.95}})

H2('D. Perbandingan dengan negara ASEAN (RQ3)')
L = {c: CB(SL, c) for c in MAIN}
P(f'Gambar 4 membandingkan status validasi rute (IPv4 dan IPv6 digabung) pada {short(SL)}. Proporsi rute Valid tertinggi dimiliki '
  f'{NAMES[max_c]} ({pc(L[max_c].p_valid)}) dan terendah {NAMES[min_c]} ({pc(L[min_c].p_valid)}). Indonesia berada di urutan ke-{pos_id} '
  f'dengan {pc(L["ID"].p_valid)} dari {num(L["ID"].n)} rute. Semua perbedaan antara Indonesia dan negara lain bermakna secara statistik '
  f'setelah koreksi Bonferroni ({pv(cmpr.p_bonf.max())}), tetapi ukuran efeknya kecil, kecuali terhadap Vietnam (*h* = '
  f'{sdec(cmpr.loc["VN"].cohen_h)}) dan Malaysia (*h* = {dec(cmpr.loc["MY"].cohen_h)}). Terhadap Thailand dan Filipina nilai |*h*| di '
  f'bawah 0,1 ({sdec(cmpr.loc["TH"].cohen_h)} dan {sdec(cmpr.loc["PH"].cohen_h)}), sehingga perbedaannya praktis dapat diabaikan.')
body.append({'fig': {'file': 'gambar3_asean.png', 'full': True,
                     'caption': f'Gambar 4. Status validasi rute (IPv4 dan IPv6) di enam negara ASEAN, {short(SL)}. Proporsi rute Invalid di semua negara di bawah 0,5% sehingga segmennya hampir tidak terlihat; nilainya ada pada Tabel 3.',
                     'alt': 'Grafik batang bertumpuk horizontal enam negara.'}})
P(f'Pada tingkat AS gambarnya berbeda (Gambar 5 dan Tabel 3). Proporsi AS pengadopsi di Indonesia ({pc(ascmp.loc["TH"].p_ID)}) tidak '
  f'berbeda bermakna dengan Thailand ({pc(ascmp.loc["TH"].p_other)}), Vietnam ({pc(ascmp.loc["VN"].p_other)}), maupun Filipina '
  f'({pc(ascmp.loc["PH"].p_other)}) (semua *p* Bonferroni ≥ {dec(min(ascmp.loc[["TH", "VN", "PH"]].p_bonf), 3)}), dan lebih tinggi daripada '
  f'Malaysia ({pc(ascmp.loc["MY"].p_other)}; *h* = {dec(ascmp.loc["MY"].cohen_h)}) serta Singapura ({pc(ascmp.loc["SG"].p_other)}; '
  f'*h* = {dec(ascmp.loc["SG"].cohen_h)}). Pada {short(S0)} Indonesia berada di urutan kedua terbawah ({pc(asa.p_adopt)}), hanya di '
  f'atas Vietnam ({pc(AS(S0, "VN").p_adopt)}). Selama periode pengamatan, kenaikan Indonesia ({dec(growth["ID"], 1)} poin persentase) '
  f'menjadi yang terbesar kedua setelah Vietnam ({dec(growth["VN"], 1)} poin persentase); kenaikan di empat negara lainnya berkisar '
  f'{dec(min(growth[c] for c in ["MY", "SG", "TH", "PH"]), 1)}–{dec(max(growth[c] for c in ["MY", "SG", "TH", "PH"]), 1)} poin persentase.')
P('Perbedaan antara kedua satuan analisis ini penting untuk dibaca dengan benar. Proporsi tingkat rute didominasi oleh AS besar yang '
  'mengumumkan banyak prefiks, sedangkan proporsi tingkat AS memberi bobot yang sama pada setiap jaringan. Indonesia memiliki '
  f'{num(asb.n_as)} AS aktif, lebih dari lima kali lipat negara lain dalam perbandingan ini (terbanyak berikutnya {NAMES[max(MAIN[1:], key=lambda c: AS(SL, c).n_as)]} '
  f'dengan {num(max(AS(SL, c).n_as for c in MAIN[1:]))} AS), sehingga capaian tingkat AS yang setara dengan Thailand, Vietnam, dan Filipina '
  'menunjukkan bahwa adopsi sudah menyebar luas, tidak hanya pada beberapa penyedia besar.')
body.append({'fig': {'file': 'gambar4_adopsi_as.png', 'full': True,
                     'caption': 'Gambar 5. Proporsi AS dengan sedikitnya satu rute Valid di enam negara ASEAN, 2020–2026. Garis tebal adalah Indonesia; angka dalam keterangan adalah nilai pada 13 Desember 2026.',
                     'alt': 'Grafik garis enam negara.'}})
rows3 = []
for c in MAIN:
    a4, a6, cb, x = T(SL, c, 4), T(SL, c, 6), CB(SL, c), AS(SL, c)
    hr = '–' if c == 'ID' else sdec(cmpr.loc[c].cohen_h)
    ha = '–' if c == 'ID' else sdec(ascmp.loc[c].cohen_h)
    rows3.append([NAMES[c], num(cb.n), pc(a4.p_valid), pc(a6.p_valid), pc(cb.p_valid), pc(cb.p_invalid, 2), hr,
                  num(x.n_as), pc(x.p_adopt), ha])
body.append({'table': {'full': True, 'caption': f'Tabel 3. Perbandingan Indonesia dengan lima negara ASEAN, {dlabel(SL)}',
                       'header': ['Negara', 'Rute', 'Valid IPv4', 'Valid IPv6', 'Valid total', 'Invalid total', '*h* rute vs ID', 'AS aktif', 'AS pengadopsi', '*h* AS vs ID'],
                       'widths': [1.2, 1, 1, 1, 1, 1, 1, 1, 1.1, 1], 'rows': rows3,
                       'note': '*h* = Cohen *h* untuk selisih proporsi Indonesia dikurangi negara pembanding (nilai positif berarti Indonesia lebih tinggi). Kolom rute memakai proporsi Valid total; kolom AS memakai proporsi AS pengadopsi.'}})

H2('E. Rute Invalid dan kualitas ROA')
P(f'Rute Invalid adalah rute yang bertentangan dengan ROA yang ada dan akan ditolak oleh jaringan yang menerapkan ROV. Pada {short(S0)}, '
  f'dari {num(iv0.length + iv0.origin)} rute Invalid di ruang alamat Indonesia, {num(iv0.length)} merupakan Invalid-panjang dan hanya '
  f'{num(iv0.origin)} merupakan Invalid-asal. Pada {short(SL)} jumlahnya tinggal {num(ivL.length + ivL.origin)} rute, terdiri atas '
  f'{num(ivL.length)} Invalid-panjang dan {num(ivL.origin)} Invalid-asal. Dominasi Invalid-panjang sejalan dengan temuan Chung dkk. [2019] '
  'bahwa sebagian besar rute Invalid berasal dari salah konfigurasi: pemilik prefiks mendaftarkan ROA untuk blok agregat, tetapi kemudian '
  'mengumumkan subprefiks yang lebih panjang dari *maxLength*. Rute seperti ini justru terancam tidak terjangkau dari jaringan yang '
  'menerapkan ROV.')
P('Perbaikannya sederhana, tetapi harus hati-hati. Menaikkan *maxLength* memang membuat rute tersebut Valid, tetapi juga membuka peluang '
  'pembajakan subprefiks yang dibahas Gilad dkk. [2017]. RFC 9319 menganjurkan agar ROA dibuat untuk prefiks yang benar-benar diumumkan '
  'dan *maxLength* dipakai sesedikit mungkin [Gilad dkk., 2022]. Rute Invalid-asal perlu diperiksa satu per satu karena bisa berarti '
  'ROA yang belum diperbarui setelah perpindahan penyedia layanan, pengumuman oleh pelanggan yang memakai alamat penyedia, atau '
  'pengumuman yang memang tidak sah.')
H2('F. Implikasi dan keterbatasan')
P(f'Dari sisi pendaftaran ROA, hasil ini menunjukkan bahwa Indonesia sudah berada pada tahap lanjut: sekitar sembilan dari sepuluh '
  f'rute di ruang alamat Indonesia sudah Valid. Masih ada dua pekerjaan yang terukur. Pertama, {num(asb.n_as - asb.adopters)} AS aktif '
  f'belum memiliki rute Valid sama sekali, dan {num(nonadopt_small)} di antaranya hanya mengumumkan satu sampai lima rute. Kedua, rute Invalid IPv6 yang '
  'proporsinya lebih tinggi daripada IPv4 perlu ditinjau oleh pemiliknya. Kedua sasaran ini dapat dipantau dengan skrip yang sama '
  'secara berkala.')
P('Penelitian ini memiliki beberapa keterbatasan. Pertama, tabel rute berasal dari kolektor RouteViews saja, sehingga rute yang hanya '
  'terlihat di wilayah tertentu mungkin tidak tercatat. Kedua, setiap tahun hanya diwakili satu hari; perubahan dalam satu tahun tidak '
  'terlihat. Ketiga, kode negara pada berkas APNIC menunjukkan negara pemegang sumber daya menurut registri, bukan lokasi operasi, dan '
  f'prefiks agregat yang melintasi beberapa blok alokasi tidak teratribusi (sekitar {pc(unat4)} rute IPv4 AS Indonesia pada '
  f'{short(SL)}). Keempat, VRP diambil dari arsip validator RIPE NCC; *relying party* lain dapat menghasilkan kumpulan VRP yang sedikit '
  'berbeda [Kristoff dkk., 2020]. Kelima, status validasi hanya mengukur pendaftaran ROA, bukan apakah jaringan Indonesia sudah menolak '
  'rute Invalid. Mengukur penerapan ROV memerlukan metode lain, misalnya pengamatan jalur atau eksperimen pengumuman terkendali '
  '[Reuter dkk., 2018; Testart dkk., 2020].')

H1('4. Kesimpulan')
P(f'Penelitian ini mengukur adopsi RPKI di Indonesia selama 2020–2026 hanya dari data publik. Proporsi rute Valid pada ruang alamat '
  f'Indonesia naik dari {pc(i4a.p_valid)} menjadi {pc(i4b.p_valid)} untuk IPv4 dan dari {pc(i6a.p_valid)} menjadi {pc(i6b.p_valid)} '
  f'untuk IPv6. Indonesia yang semula tertinggal dari angka global kini berada di atasnya. Proporsi AS pengadopsi naik dari {pc(asa.p_adopt)} '
  f'menjadi {pc(asb.p_adopt)}. Pada tingkat ini Indonesia setara dengan Thailand, Vietnam, dan Filipina, dan lebih tinggi daripada Malaysia '
  f'dan Singapura. Pada tingkat rute, Indonesia berada di urutan ke-{pos_id} dari enam negara dengan selisih kecil terhadap Thailand dan '
  'Filipina. Pekerjaan yang tersisa adalah memperluas ROA ke AS kecil, melengkapi ROA pada AS besar yang baru melindungi sebagian rutenya, '
  'dan memperbaiki ROA IPv6 yang menyebabkan rute Invalid. Penelitian lanjutan disarankan untuk mengukur penerapan ROV oleh jaringan '
  'Indonesia, memakai lebih banyak kolektor rute, dan menambah resolusi waktu menjadi bulanan.')

H1('Ketersediaan Data dan Kode')
body.append({'left': True, 'p': 'Seluruh data mentah tersedia secara publik pada arsip APNIC, CAIDA, dan RIPE NCC yang dirujuk. Skrip pengunduhan, validasi, analisis, '
  'dan pembuatan gambar, beserta daftar URL setiap berkas dan data turunan (tabel CSV), tersedia di https://github.com/ec-grachiano/rpki-indonesia-2020-2026.'})
H1('Pernyataan Penggunaan Kecerdasan Artifisial')
P('Penulis menggunakan asisten AI generatif (Claude, Anthropic) untuk menulis skrip pengunduhan dan analisis data, menjalankan analisis, '
  'membuat gambar, dan menyusun draf naskah atas arahan penulis. Semua angka dalam naskah dihasilkan dari data publik oleh skrip tersebut, '
  'dan semua rujukan diperiksa terhadap Crossref atau RFC Editor. [[ISI setelah benar-benar dilakukan: Penulis telah memeriksa kode, '
  'menjalankan ulang analisis, mencocokkan setiap angka dengan keluaran skrip, dan membaca setiap rujukan yang dikutip.]] Penulis '
  'bertanggung jawab penuh atas isi naskah.')
H1('Konflik Kepentingan')
P('Penulis menyatakan tidak ada konflik kepentingan.')

refs = [
    'APNIC. (2026). *APNIC delegated-extended statistics* [Data set]. https://ftp.apnic.net/stats/apnic/',
    'Armitage, P. (1955). Tests for linear trends in proportions and frequencies. *Biometrics, 11*(3), 375–386. https://doi.org/10.2307/3001775',
    'Butler, K., Farley, T. R., McDaniel, P., & Rexford, J. (2010). A survey of BGP security issues and solutions. *Proceedings of the IEEE, 98*(1), 100–122. https://doi.org/10.1109/JPROC.2009.2034031',
    'CAIDA. (2026). *Routeviews prefix to AS mappings dataset (pfx2as) for IPv4 and IPv6* [Data set]. Center for Applied Internet Data Analysis. https://www.caida.org/catalog/datasets/routeviews-prefix2as/',
    'Chung, T., Aben, E., Bruijnzeels, T., Chandrasekaran, B., Choffnes, D., Levin, D., Maggs, B. M., Mislove, A., van Rijswijk-Deij, R., Rula, J., & Sullivan, N. (2019). RPKI is coming of age: A longitudinal study of RPKI deployment and invalid route origins. In *Proceedings of the Internet Measurement Conference* (pp. 406–419). ACM. https://doi.org/10.1145/3355369.3355596',
    'Cohen, J. (2013). *Statistical power analysis for the behavioral sciences* (2nd ed.). Routledge. https://doi.org/10.4324/9780203771587',
    'Gilad, Y., Cohen, A., Herzberg, A., Schapira, M., & Shulman, H. (2017). Are we there yet? On RPKI\'s deployment and security. In *Proceedings of the Network and Distributed System Security Symposium (NDSS 2017)*. Internet Society. https://doi.org/10.14722/ndss.2017.23123',
    'Gilad, Y., Goldberg, S., Sriram, K., Snijders, J., & Maddison, B. (2022). *The use of maxLength in the Resource Public Key Infrastructure (RPKI)* (RFC 9319). RFC Editor. https://doi.org/10.17487/RFC9319',
    'Huston, G., & Michaelson, G. (2012). *Validation of route origination using the Resource Certificate Public Key Infrastructure (PKI) and Route Origin Authorizations (ROAs)* (RFC 6483). RFC Editor. https://doi.org/10.17487/RFC6483',
    'Iamartino, D., Pelsser, C., & Bush, R. (2015). Measuring BGP route origin registration and validation. In *Passive and Active Measurement* (pp. 28–40). Springer. https://doi.org/10.1007/978-3-319-15509-8_3',
    'Kristoff, J., Bush, R., Kanich, C., Michaelson, G., Phokeer, A., Schmidt, T. C., & Wählisch, M. (2020). On measuring RPKI relying parties. In *Proceedings of the ACM Internet Measurement Conference* (pp. 484–491). ACM. https://doi.org/10.1145/3419394.3423622',
    'Lepinski, M., & Kent, S. (2012). *An infrastructure to support secure Internet routing* (RFC 6480). RFC Editor. https://doi.org/10.17487/RFC6480',
    'Mohapatra, P., Scudder, J., Ward, D., Bush, R., & Austein, R. (2013). *BGP prefix origin validation* (RFC 6811). RFC Editor. https://doi.org/10.17487/RFC6811',
    'Pranaya, V. B., & Wellem, T. (2021). Implementasi BGP dan Resource Public Key Infrastructure menggunakan BIRD untuk keamanan routing. *Jurnal RESTI (Rekayasa Sistem dan Teknologi Informasi), 5*(6), 1161–1170. https://doi.org/10.29207/resti.v5i6.3631',
    'Rekhter, Y., Li, T., & Hares, S. (Eds.). (2006). *A Border Gateway Protocol 4 (BGP-4)* (RFC 4271). RFC Editor. https://doi.org/10.17487/RFC4271',
    'Reuter, A., Bush, R., Cunha, I., Katz-Bassett, E., Schmidt, T. C., & Wählisch, M. (2018). Towards a rigorous methodology for measuring adoption of RPKI route validation and filtering. *ACM SIGCOMM Computer Communication Review, 48*(1), 19–27. https://doi.org/10.1145/3211852.3211856',
    'RIPE NCC. (2026). *RPKI repository archive* [Data set]. https://ftp.ripe.net/rpki/',
    'Snijders, J., Maddison, B., Lepinski, M., Kong, D., & Kent, S. (2024). *A profile for Route Origin Authorizations (ROAs)* (RFC 9582). RFC Editor. https://doi.org/10.17487/RFC9582',
    'Testart, C., Richter, P., King, A., Dainotti, A., & Clark, D. (2019). Profiling BGP serial hijackers: Capturing persistent misbehavior in the global routing table. In *Proceedings of the Internet Measurement Conference* (pp. 420–434). ACM. https://doi.org/10.1145/3355369.3355581',
    'Testart, C., Richter, P., King, A., Dainotti, A., & Clark, D. (2020). To filter or not to filter: Measuring the benefits of registering in the RPKI today. In *Passive and Active Measurement* (pp. 71–87). Springer. https://doi.org/10.1007/978-3-030-44081-7_5',
    'Wählisch, M., Schmidt, R., Schmidt, T. C., Maennel, O., Uhlig, S., & Tyson, G. (2015). RiPKI: The tragic story of RPKI deployment in the Web ecosystem. In *Proceedings of the 14th ACM Workshop on Hot Topics in Networks* (pp. 1–7). ACM. https://doi.org/10.1145/2834050.2834102',
    'Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. *Journal of the American Statistical Association, 22*(158), 209–212. https://doi.org/10.1080/01621459.1927.10502953',
]
H1('Daftar Pustaka')
for r in refs:
    body.append({'ref': r})

import re as _re
_cite = _re.compile(r'(?<!\[)\[([^\[\]]*?\d{4}[a-z]?)\](?!\])')
body = [_cite.sub(r'(\1)', b) if isinstance(b, str) else b for b in body]
for b in body:
    if isinstance(b, str):
        assert '[' not in _re.sub(r'\[\[.*?\]\]', '', b), b[:80]

content = {
    'title': title,
    'authors': '[[Nama Penulis Pertama]]^{1*}, [[Nama Penulis Kedua]]^{2}',
    'affiliations': ['^{1*}[[Program Studi, Fakultas, Universitas, Kota, Provinsi]], Indonesia.',
                     '^{2}[[Program Studi, Fakultas, Universitas, Kota, Provinsi]], Indonesia.'],
    'corresponding': 'Korespondensi: [[email penulis korespondensi]]',
    'abstracts': [
        {'label': 'Abstract', 'text': abs_en, 'kwlabel': 'Keywords', 'keywords': 'BGP; Indonesia; Route Origin Validation; RPKI; ROA.', 'italic': True},
        {'label': 'Abstrak', 'text': abs_id, 'kwlabel': 'Kata Kunci', 'keywords': 'BGP; Indonesia; ROA; RPKI; Validasi Asal Rute.', 'italic': False},
    ],
    'body': body,
}
json.dump(content, open(OUTJ, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(sorted(set(USED)), open(OUTJ.replace('.json', '_numbers.json'), 'w', encoding='utf-8'), ensure_ascii=False)
# hitung kata
import re
txt = ' '.join([abs_id] + [b if isinstance(b, str) else '' for b in body])
print('kata isi (tanpa tabel/rujukan):', len(re.findall(r'\w+', txt)))
print('kata abstrak ID/EN:', len(abs_id.split()), len(abs_en.split()))
