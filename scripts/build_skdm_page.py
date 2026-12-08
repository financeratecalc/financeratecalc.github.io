#!/usr/bin/env python3
"""skdm/index.html: the three dated figures of the EU Carbon Border Adjustment Mechanism (SKDM in Turkish), in Turkish,
generated from rules/eu-cbam/. No figure on the page is typed here except the two marked as assumptions in the example.

  python3 scripts/build_skdm_page.py [--check]
"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R = os.path.join(ROOT, "rules", "eu-cbam")
ASSUMED_DEFAULT, ASSUMED_BENCHMARK = 2.00, 1.30        # assumptions for the example only; not official values of any good
AY = ["", "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
def tr(x, n=2): return f"{x:,.{n}f}".replace(",", "X").replace(".", ",").replace("X", ".")
def pct(x): return ("%" + (f"{x:g}".replace(".", ",")))
def gun(d): y, m, g = d.split("-"); return f"{int(g)} {AY[int(m)]} {y}"
def load(n): return json.load(open(os.path.join(R, n), encoding="utf-8"))

def build():
    src = open(os.path.join(ROOT, "claim-audit.html"), encoding="utf-8").read()
    style = src[src.index("<style>"):src.index("</style>") + 8].replace("</style>", ".small{font-size:13px;color:#a5a094}h3{font-size:17px;margin:26px 0 8px}td{vertical-align:top}</style>")
    nav = src[src.index("<nav data-frc-nav"):src.index("</nav>") + 6]
    P, M, F = load("cbam-certificate-price-2026.json"), load("cbam-default-value-mark-up.json"), load("cbam-factor.json")
    printed = [c for c in P["cells"] if c["printed"]]; waiting = [c for c in P["cells"] if not c["printed"]]
    last = printed[-1]
    prow = "".join(f"<tr><td>{c['quarter_of_import'].replace('-Q', ' yılı ')}. çeyrek</td><td>{gun(c['from'])} &ndash; {gun(c['to'])}</td><td>{gun(c['publication_date_on_page'])}</td>"
                   f"<td>{(tr(c['price_eur']) + ' avro') if c['printed'] else 'henüz yayımlanmadı'}</td></tr>" for c in P["cells"])
    gen = [c for c in M["cells"] if c["sector"] != "fertilisers"]; fert = [c for c in M["cells"] if c["sector"] == "fertilisers"][0]
    fac = {c["year"]: c["cbam_factor_percent"] for c in F["cells"]}
    def mk(y): return [c for c in gen if c["year_from"] <= y and (c["year_to"] is None or y <= c["year_to"])][0]["mark_up_percent"]
    years = sorted(fac)
    yrow = "".join(f"<tr><td>{y}</td><td>{pct(mk(y))}</td><td>{pct(fert['mark_up_percent'])}</td><td>{pct(fac[y])}</td></tr>" for y in years)
    def cert(y): return ASSUMED_DEFAULT * (1 + mk(y) / 100) - ASSUMED_BENCHMARK * fac[y] / 100
    price = last["price_eur"]; y0, y1 = years[0], years[1]
    naive = ASSUMED_DEFAULT * price; a, b = cert(y0) * price, cert(y1) * price
    wrong25 = ASSUMED_DEFAULT * (1 + mk(y0) / 100) * (1 - fac[y0] / 100) * price
    title = "SKDM (CBAM) rakamları: sertifika fiyatı, varsayılan değer zammı ve CBAM katsayısı"
    desc = (f"Avrupa Komisyonu'nun yayımladığı son SKDM sertifika fiyatı {tr(price)} avro ({last['quarter_of_import'].replace('-Q', ' yılı ')}. çeyrek). "
            f"Varsayılan değer zammı {y0}'da {pct(mk(y0))}, {y1}'de {pct(mk(y1))}; CBAM katsayısı {y0}'da {pct(fac[y0])}, {y1}'de {pct(fac[y1])}. Her rakam okunduğu resmî metinle birlikte.")
    return f'''<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | FinanceRateCalc</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="https://financeratecalc.com/skdm/">
<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,wght@0,900&family=DM+Sans:wght@300;400;600;700&family=DM+Mono&display=swap" rel="stylesheet">
{style}</head><body>
{nav}
<div class="wrap">
<div class="kicker">Sınırda Karbon Düzenleme Mekanizması · resmî metinden okunan tarihli rakamlar</div>
<h1>SKDM&rsquo;nin tarihli üç rakamı</h1>
<p class="sub">AB&rsquo;nin Sınırda Karbon Düzenleme Mekanizması&rsquo;nda (SKDM, İngilizce CBAM) bir ithalatın maliyeti birkaç resmî rakamdan hesaplanır. Bunların üçü takvime bağlıdır ve değişir: sertifika fiyatı, varsayılan değere eklenen zam ve CBAM katsayısı. Bu sayfa üçünü, okunduğu metinle ve geçerli olduğu tarihle verir. Sayfadaki rakamlar elle yazılmaz; <a href="/rules/eu-cbam/index.json">kural dosyalarından</a> üretilir.</p>
<div class="limit"><b>Bu sayfa neyi vermez.</b> Ürün ve menşe ülkeye göre varsayılan değerleri ve kıyas değerlerini vermez; bunlar Resmî Gazete metniyle hücre hücre karşılaştırılmadan yayımlanmayacak. Bir ithalatın maliyetini, bir firmanın yükümlülüğünü veya bir tahmini de vermez. Vergi, gümrük ya da hukuk danışmanlığı değildir.</div>
<h2>Sertifika fiyatı: {P["effective_from"][:4]}</h2>
<p class="sub" style="font-size:14.5px">Yayımlanan son fiyat <b>{tr(price)} avro</b>; {gun(last["from"])} ile {gun(last["to"])} arasında ithal edilen mallar için geçerlidir. Her çeyreğin fiyatı, o çeyrekte ithal edilen mallara uygulanır.</p>
<table><tr><th>İthalat dönemi</th><th>Tarih aralığı</th><th>Sayfadaki yayın tarihi</th><th>Sertifika fiyatı</th></tr>{prow}</table>
<p class="small">Kaynak: <a href="{P["source_url"]}">Avrupa Komisyonu, SKDM sertifika fiyatı sayfası</a>; dayanak <a href="{P["legal_basis_url"]}">(AB) 2025/2548 sayılı Uygulama Tüzüğü</a>. Fiyat, o çeyrekteki AB ETS açık artırma fiyatlarının hacim ağırlıklı ortalamasıdır ve sente yuvarlanır. Okunma tarihi {gun(P["read_on"])}. {"Dördüncü çeyrek için Komisyon sayfasında " + gun(waiting[0]["publication_date_on_page"]) + " tarihi yazıyor." if waiting else ""} {gun(P["next_change"]["from"])} tarihinden itibaren fiyat her takvim haftası için ayrı hesaplanır.</p>
<h2>Zam ve katsayı: yıl yıl</h2>
<table><tr><th>İthalat yılı</th><th>Varsayılan değere zam (çimento, hidrojen, alüminyum, demir-çelik)</th><th>Varsayılan değere zam (gübre)</th><th>CBAM katsayısı</th></tr>{yrow}</table>
<p class="small">Zam: <a href="{M["source_url"]}">(AB) 2026/1740 sayılı Uygulama Tüzüğü</a> ile değiştirilen (AB) 2025/2621 sayılı Uygulama Tüzüğü, Ek I giriş bölümü; okunma tarihi {gun(M["read_on"])}. Katsayı: <a href="{F["source_url"]}">2003/87/AT sayılı Direktif, madde 10a(1a)</a>, 1 Mart 2024 tarihli birleştirilmiş metin; okunma tarihi {gun(F["read_on"])}; bu tarihten sonraki direktif değişiklikleri okunmadı. Direktife göre 2034&rsquo;ten itibaren katsayı uygulanmaz.</p>
<h2>{gun(M["next_change"]["from"])} günü ne değişiyor</h2>
<div class="card">Zam {pct(mk(y0))}&rsquo;dan {pct(mk(y1))}&rsquo;ye çıkar (gübrede {pct(fert["mark_up_percent"])} kalır). CBAM katsayısı {pct(fac[y0])}&rsquo;ten {pct(fac[y1])}&rsquo;e iner. Sertifika fiyatı üç ayda bir yerine her hafta hesaplanır. Bu üçü aynı gün olur; {y0} rakamlarıyla hazırlanmış bir hesap o günden sonraki ithalat için geçerli değildir.</div>
<h2>Bir sayfanın eski eki kullandığı nasıl anlaşılır</h2>
<p class="sub" style="font-size:14.5px">Varsayılan değerlerin eki 31 Temmuz 2026&rsquo;da tümüyle değiştirildi ve değişiklik 1 Ocak 2026&rsquo;dan itibaren uygulanıyor. İlk ekte her varsayılan değerin yanında zam eklenmiş üç hazır sütun vardı; yeni ekte bu sütunlar yok, yüzde ekin girişinde yazıyor ve son değer SKDM Kayıt Sistemi&rsquo;nde hesaplanıyor. Bu yüzden &ldquo;2026 (zamlı)&rdquo; sütunu basan bir tablo ya da yalnız 2025/2621&rsquo;i anıp 2026/1740&rsquo;ı anmayan bir sayfa, düzeltmeden önceki eke dayanıyor olabilir.</p>
<h2>Üç rakam hesaba nasıl girer</h2>
<p class="sub" style="font-size:14.5px">Varsayılan değerle beyan edilen bir ton mal için teslim edilecek sertifika sayısı kabaca şudur: varsayılan değer &times; (1 + zam) eksi kıyas değeri &times; CBAM katsayısı. Maliyet, bu sayının sertifika fiyatıyla çarpımıdır. Tam hesapta çapraz sektör düzeltme katsayısı ve menşe ülkede ödenmiş karbon fiyatı da yer alır; bu sayfa onları vermez.</p>
<div class="card"><b>Varsayımla örnek.</b> Bir malın varsayılan değeri ton başına {tr(ASSUMED_DEFAULT)} tCO2e, kıyas değeri {tr(ASSUMED_BENCHMARK)} olsun. Bu iki sayı varsayımdır, hiçbir malın resmî değeri değildir. Yayımlanan son fiyatla ({tr(price)} avro):
<br>&bull; {y0} kurallarıyla: {tr(ASSUMED_DEFAULT)} &times; {tr(1 + mk(y0) / 100)} &minus; {tr(ASSUMED_BENCHMARK)} &times; {tr(fac[y0] / 100, 3)} = {tr(cert(y0), 4)} sertifika, ton başına {tr(a)} avro.
<br>&bull; {y1} kurallarıyla, aynı fiyatla: {tr(cert(y1), 4)} sertifika, ton başına {tr(b)} avro. Fiyat değişmeden artış {pct(round(100 * (b / a - 1)))}.
<br>&bull; Sık görülen iki yanlış okuma aynı varsayımla şunu verir: &ldquo;emisyon &times; fiyat&rdquo; (kıyas değeri düşülmeden) {tr(naive)} avro; &ldquo;{y0}&rsquo;da yalnız {pct(round(100 - fac[y0], 1))} ödenir&rdquo; {tr(wrong25)} avro. Katsayı ödenecek emisyonu değil, düşülecek kıyas değerini çarpar.</div>
<p class="sub" style="font-size:14.5px">Kural dosyaları: <a href="/rules/eu-cbam/cbam-certificate-price-2026.json">sertifika fiyatı</a> &middot; <a href="/rules/eu-cbam/cbam-default-value-mark-up.json">zam</a> &middot; <a href="/rules/eu-cbam/cbam-factor.json">katsayı</a>. Her dosya içeriğinin sha256 özetini taşır. Yanlış bulduğunuz bir rakamı <a href="/corrections.html">düzeltmeler</a> sayfasındaki adrese yazın; düzeltme tarihiyle yayımlanır. Bu sayfayı <span style="font-family:'DM Mono',monospace">scripts/build_skdm_page.py</span> üretir.</p>
<div style="margin-top:40px;border-top:1px solid #23262e;padding-top:14px;font-size:13px;color:#a5a094">FinanceRateCalc &middot; Measured, not assumed.</div>
</div></body></html>
'''

if __name__ == "__main__":
    page = build(); p = os.path.join(ROOT, "skdm", "index.html")
    if "--check" in sys.argv:
        if not os.path.exists(p) or open(p, encoding="utf-8").read() != page: print("skdm/index.html is STALE; run scripts/build_skdm_page.py"); sys.exit(1)
        print("skdm/index.html is current")
    else: os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w", encoding="utf-8").write(page); print("wrote", p, len(page), "bytes")
