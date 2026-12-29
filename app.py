import sqlite3
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Supply Crisis Control Center", page_icon="🚢", layout="wide")
DB = Path(__file__).with_name("northwind.db")
if not DB.exists():
    st.error("northwind.db bulunamadı. app.py ile aynı klasöre koyun. / "
             "northwind.db not found. Put it next to app.py.")
    st.stop()

# key: (Türkçe, English)
TXT = {
 "title": ("Küresel Tedarik & Lojistik Kriz Kontrol Merkezi", "Global Supply & Logistics Crisis Control Center"),
 "section": ("Bölüm", "Section"), "asof": ("Rapor tarihi", "Report date"),
 "s1": ("Tedarik haritası", "Supply map"), "s2": ("Kriz simülasyonu", "Crisis simulation"),
 "s3": ("Kargo skorkartı", "Carrier scorecard"), "s4": ("Kargo önerisi", "Carrier advice"),
 "s5": ("Gönderi takibi", "Shipment tracking"), "s6": ("Sorun bildirimi", "Issue desk"),
 "open": ("Açık sipariş", "Open orders"), "overdue": ("Süresi geçmiş açık sipariş", "Overdue open orders"),
 "late30": ("Son 30 günde geç sevk", "Late dispatches, last 30 days"),
 "risk": ("Bugün risk var: {n} açık sipariş süresini aştı.", "Risk today: {n} open orders are past due."),
 "calm": ("Süresi geçmiş açık sipariş yok.", "No open orders are past due."),
 "note": ("Northwind'de teslim tarihi yoktur: gerçekleşen = sevk tarihi (ShippedDate), tahmini = istenen tarih (RequiredDate).",
          "Northwind has no delivery date: actual = ShippedDate, estimated = RequiredDate."),
 "country": ("Ülke", "Country"), "city": ("Şehir", "City"), "supplier": ("Tedarikçi", "Supplier"),
 "product": ("Ürün", "Product"), "category": ("Kategori", "Category"), "phone": ("Telefon", "Phone"),
 "suppliers": ("Tedarikçi sayısı", "Supplier count"), "incountry": ("Bu ülkedeki", "In this country"),
 "total": ("Toplam", "Total"), "share": ("Ülke payı %", "Country share %"), "level": ("Risk", "Risk"),
 "single": ("Tek tedarikçi", "Single supplier"), "high": ("Yüksek yoğunlaşma", "High concentration"), "ok": ("Dağıtık", "Diversified"),
 "dep": ("Kategori bağımlılığı", "Category dependency"),
 "depnote": ("Yüksek yoğunlaşma: kategorideki tedarikçilerin en az yarısı bu ülkede.", "High concentration: at least half of the category's suppliers are in this country."),
 "clickmap": ("Haritada bir ülkeye tıklayın veya listeden seçin.", "Click a country on the map or pick one from the list."),
 "affected": ("Tehlikedeki ürün", "Products at risk"), "pct": ("Portföy etkisi", "Portfolio impact"),
 "backup": ("Aynı kategorideki yedek tedarikçiler", "Backup suppliers in the same category"),
 "backnote": ("Adaylardır; aynı ürünü sağlayabildikleri teyit edilmelidir. Satışı durdurulan ürünler hariçtir.", "These are candidates; confirm they can supply the item. Discontinued products are excluded."),
 "nobackup": ("Yedeği olmayan kategoriler", "Categories with no backup"),
 "carrier": ("Kargo firması", "Carrier"), "days": ("Ort. sevk süresi (gün)", "Avg. dispatch time (days)"),
 "ontime_pct": ("Zamanında %", "On-time %"), "freight": ("Ort. navlun", "Avg. freight"),
 "score": ("Güvenilirlik (5 üzerinden)", "Reliability (out of 5)"), "orders": ("Sipariş sayısı", "Orders"),
 "stars": ("Yıldız", "Stars"),
 "formula": ("Puan = üç notun ortalaması. Hız: en kısa süre ÷ firma süresi × 5. Zamanında: oran × 5. Navlun: en düşük ortalama ÷ firma ortalaması × 5.",
             "Score = mean of three marks. Speed: best time ÷ carrier time × 5. On-time: rate × 5. Freight: lowest average ÷ carrier average × 5."),
 "dest": ("Hedef ülke", "Destination country"),
 "why": ("**Öneri: {c}** ({s}/5). {d} ülkesine {n} gönderide zamanında oranı %{o:.0f}, ortalama sevk {t:.1f} gün, ortalama navlun {f:.2f}.",
         "**Recommended: {c}** ({s}/5). Over {n} shipments to {d}: {o:.0f}% on time, {t:.1f} days average dispatch, {f:.2f} average freight."),
 "few": ("Az veri (5 gönderiden az): öneriyi temkinli değerlendirin.", "Fewer than 5 shipments: treat this advice with caution."),
 "order": ("Sipariş no", "Order no."), "odate": ("Sipariş tarihi", "Order date"), "cost": ("Navlun", "Freight"),
 "est": ("Tahmini süre (gün)", "Estimated days"), "due": ("Tahmini teslimat", "Estimated delivery"),
 "actual": ("Gerçekleşen", "Actual date"), "status": ("Durum", "Status"), "delay": ("Sapma (gün)", "Delay (days)"),
 "ontime": ("Zamanında", "On time"), "transit": ("Yolda", "In transit"),
 "late": ("Gecikmiş: tahmini süreyi {d} gün aksattı", "Delayed: {d} days past estimate"),
 "filter": ("Duruma göre filtrele", "Filter by status"), "lategrp": ("Gecikmiş", "Delayed"),
 "search": ("Sipariş no ara", "Search order no."), "pick": ("Geciken gönderi", "Delayed shipment"),
 "nolate": ("Geciken gönderi yok.", "There are no delayed shipments."),
 "email": ("Destek e-postası", "Support email"),
 "emailnote": ("Veritabanında e-posta yoktur; örnek adresi gerçeğiyle değiştirin.", "The database has no email; replace the sample address with the real one."),
 "subject": ("Geciken gönderi: sipariş {o}, {d} gün", "Delayed shipment: order {o}, {d} days"),
 "body": ("Sayın {c} Destek Ekibi,\n\n{o} numaralı siparişimizde gecikme tespit ettik.\n\nHedef: {city}, {country}\nSipariş tarihi: {od}\nTahmini teslimat: {due}\nGerçekleşen: {act}\nGecikme: {d} gün\n\nGönderinin güncel durumunu, gecikme nedenini ve yeni teslim tarihini bildirmenizi rica ederiz.\n\nSaygılarımızla,\nLojistik / Operasyon",
          "Dear {c} Support Team,\n\nWe have identified a delay on order {o}.\n\nDestination: {city}, {country}\nOrder date: {od}\nEstimated delivery: {due}\nActual date: {act}\nDelay: {d} days\n\nPlease send us the current status, the cause of the delay and a new delivery date.\n\nKind regards,\nLogistics / Operations"),
 "draft": ("E-posta taslağı", "Email draft"), "send": ("E-posta uygulamasında aç", "Open in email app"),
 "pending": ("Henüz sevk edilmedi", "Not yet dispatched"),
 "light": ("Açık", "Light"), "dark": ("Koyu", "Dark"),
 "showarch": ("Anomali / Arşiv kayıtlarını göster", "Show anomaly / archive records"),
 "arch": ("Arşiv: doğrulama gerekli", "Archive: needs verification"),
 "verify": ("Bu kayıt 90 günlük sınırı aşıyor. E-posta göndermeden önce siparişin iptal, teslim veya veri hatası olup olmadığını ERP ve kargo firmasından doğrulayın.",
            "This record exceeds the 90-day limit. Before emailing, verify with the ERP and the carrier whether the order was cancelled, delivered or recorded in error."),
 "all": ("Tümü", "All"),
 "opencount": ("Sevk bekleyen gecikme", "Overdue, not dispatched"),
 "latecount": ("Son 90 günde geç sevk", "Dispatched late, last 90 days"),
 "rows": ("İlk {n} / {m} kayıt gösteriliyor.", "Showing the first {n} of {m} records."),
}

lang = st.sidebar.radio("Dil / Language", ["Türkçe", "English"])
L = 0 if lang == "Türkçe" else 1


def t(key, **kw):
    return TXT[key][L].format(**kw) if kw else TXT[key][L]


for k in ["theme", "showarch"]:  # dil değişince seçimler korunsun
    if k in st.session_state:
        st.session_state[k] = st.session_state[k]
theme = st.sidebar.radio("Tema / Theme", ["light", "dark"], format_func=t, key="theme", horizontal=True)
show_arch = st.sidebar.toggle(t("showarch"), key="showarch")

dark = theme == "dark"
BG, CARD, BORDER, INK, MUTED, ACCENT, LAND, SEA = (
    ("#0B1120", "#151E32", "#243047", "#E2E8F0", "#94A3B8", "#2DD4BF", "#1E293B", "#091326") if dark else
    ("#F8FAFC", "#FFFFFF", "#E2E8F0", "#0F172A", "#475569", "#0F766E", "#CBD5E1", "#EAF4FB"))
st.markdown(f"""<style>
.stApp, header[data-testid="stHeader"] {{background:{BG}; color:{INK};}}
section[data-testid="stSidebar"] {{background:{CARD}; border-right:1px solid {BORDER};}}
.stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp label, .stApp label span,
[data-testid="stMetricValue"], [data-testid="stWidgetLabel"] * {{color:{INK};}}
.stApp h1 {{font-size:1.9rem; border-bottom:3px solid {ACCENT};}}
[data-testid="stCaptionContainer"] p {{color:{MUTED};}}
[data-testid="stMetric"] {{background:{CARD}; border:1px solid {BORDER}; border-radius:10px; padding:14px 18px;}}
[data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="base-input"], input, textarea,
[data-baseweb="popover"] ul, [data-baseweb="popover"] li, [data-baseweb="calendar"], [data-baseweb="calendar"] *,
[data-testid="stCode"] pre, [data-testid="stCode"] code, .stApp a[data-testid^="stBaseLinkButton"]
{{background-color:{CARD} !important; color:{INK} !important; border-color:{BORDER} !important;}}
.tbl {{max-height:420px; overflow:auto; background:{CARD}; border:1px solid {BORDER}; border-radius:10px; margin-bottom:1rem;}}
.tbl table {{width:100%; border-collapse:collapse; font-size:.88rem; color:{INK};}}
.tbl th, .tbl td {{padding:7px 12px; border:0; border-bottom:1px solid {BORDER}; text-align:left;}}
.tbl th {{position:sticky; top:0; background:{CARD}; color:{ACCENT};}}
</style>""", unsafe_allow_html=True)


def chart(fig, **kw):
    fig.update_layout(paper_bgcolor=CARD, plot_bgcolor=CARD, font_color=INK, title_font_color=INK)
    fig.update_xaxes(gridcolor=BORDER)
    fig.update_yaxes(gridcolor=BORDER)
    return kw.pop("where", st).plotly_chart(fig, use_container_width=True, theme=None, **kw)


def query(sql):
    conn = sqlite3.connect(DB)
    try:
        return pd.read_sql_query(sql, conn)
    finally:
        conn.close()


@st.cache_data(ttl=300)
def load():
    sup = query("SELECT SupplierID, CompanyName AS supplier, Country AS country, Phone AS phone FROM Suppliers")
    prod = query("""SELECT p.ProductName AS product, p.SupplierID, p.Discontinued, c.CategoryName AS category
                    FROM Products p JOIN Categories c ON c.CategoryID = p.CategoryID""")
    orders = query("""SELECT o.OrderID AS "order", o.OrderDate AS odate, o.RequiredDate AS due,
                      o.ShippedDate AS actual, o.Freight AS cost, o.ShipCity AS city, o.ShipCountry AS country,
                      s.CompanyName AS carrier, s.Phone AS phone
                      FROM Orders o JOIN Shippers s ON s.ShipperID = o.ShipVia""")
    for col in ["odate", "due", "actual"]:
        orders[col] = pd.to_datetime(orders[col], errors="coerce", format="mixed").dt.normalize()
    return sup, prod.merge(sup, on="SupplierID"), orders


try:
    sup, prod, orders = load()
except Exception as exc:
    st.error(f"Database error / Veritabanı hatası: {exc}")
    st.stop()

last = orders[["odate", "actual"]].max().max()
asof = pd.Timestamp(st.sidebar.date_input(t("asof"), last.date()))
page = st.sidebar.radio(t("section"), [f"s{i}" for i in range(1, 7)], format_func=t)

# Rapor tarihindeki görünüm / snapshot as of the report date
df = orders[orders.odate <= asof].copy()
df.loc[df.actual > asof, "actual"] = pd.NaT
is_open = df.actual.isna()
df["delay"] = (df.actual.fillna(asof) - df.due).dt.days.clip(lower=0).fillna(0).astype(int)
df["est"] = (df.due - df.odate).dt.days
df["status"] = [t("late", d=d) if d > 0 else t("transit") if o else t("ontime")
                for d, o in zip(df.delay, is_open)]
df["anomaly"] = (is_open & ((asof - df.odate).dt.days > 90)) | (df.delay > 90)
df.loc[df.anomaly, "status"] = t("arch")
live = df[~df.anomaly]  # sayaçlar ve puanlar / counters and scores
shown = df if show_arch else live
carriers = ["all"] + sorted(orders.carrier.unique())


def carrier_filter(key):
    return st.selectbox(t("carrier"), carriers, key=key,
                        format_func=lambda c: t("all") if c == "all" else c)


def scorecard(data):
    # Sonucu belli olanlar: sevk edilen veya süresi geçen
    d = data[data.actual.notna() | (data.delay > 0)]
    if d.empty:
        return pd.DataFrame()
    d = d.assign(days=(d.actual - d.odate).dt.days, good=d.delay.eq(0))
    g = d.groupby("carrier").agg(days=("days", "mean"), ontime_pct=("good", "mean"),
                                 freight=("cost", "mean"), orders=("order", "count"))
    speed = (5 * g.days.min() / g.days.clip(lower=0.1)).clip(upper=5).fillna(0)
    price = (5 * g.freight.min() / g.freight.clip(lower=0.01)).clip(upper=5).fillna(0)
    g["score"] = ((speed + g.ontime_pct * 5 + price) / 3).round(2)
    g["ontime_pct"] = (g.ontime_pct * 100).round(1)
    g["stars"] = g.score.map(lambda s: "★" * int(s + 0.5) + "☆" * (5 - int(s + 0.5)))
    return g.round(2).sort_values(["score", "ontime_pct"], ascending=False).reset_index()


def table(data, cols):
    view = data[cols].copy()
    for c in view.select_dtypes("datetime").columns:
        view[c] = view[c].dt.strftime("%Y-%m-%d").fillna("-")
    html = view.head(300).rename(columns={c: t(c) for c in cols}).to_html(index=False, border=0)
    st.markdown(f'<div class="tbl">{html}</div>', unsafe_allow_html=True)
    if len(view) > 300:
        st.caption(t("rows", n=300, m=len(view)))


# ---- Sabah özeti / Morning summary ----
st.title(t("title"))
overdue = int((live.actual.isna() & (live.delay > 0)).sum())
if overdue:
    st.error(t("risk", n=overdue), icon="🚨")
else:
    st.success(t("calm"), icon="✅")
recent = live[live.actual >= asof - pd.Timedelta(days=30)]
for col, key, val in zip(st.columns(3), ["open", "overdue", "late30"],
                         [int(live.actual.isna().sum()), overdue, int((recent.delay > 0).sum())]):
    col.metric(t(key), val)
st.header(t(page))

ISO = {"Australia": "AUS", "Brazil": "BRA", "Canada": "CAN", "Denmark": "DNK", "Finland": "FIN",
       "France": "FRA", "Germany": "DEU", "Italy": "ITA", "Japan": "JPN", "Netherlands": "NLD",
       "Norway": "NOR", "Singapore": "SGP", "Spain": "ESP", "Sweden": "SWE", "UK": "GBR", "USA": "USA",
       "China": "CHN", "India": "IND"}
countries = sorted(sup.country.dropna().unique())
for k in ["map_country", "sim_country"]:
    if st.session_state.get(k) not in (None, *countries):
        del st.session_state[k]

if page == "s1":
    st.caption(t("clickmap"))
    counts = sup.groupby("country").size().reset_index(name="suppliers")
    counts["iso"] = counts.country.map(ISO)
    fig = px.choropleth(counts, locations="iso", color="suppliers", hover_name="country",
                        color_continuous_scale=["#2DD4BF", "#3B82F6", "#F59E0B"] if dark else ["#14B8A6", "#134E4A"], labels={"suppliers": t("suppliers"), "iso": "ISO"})
    fig.update_geos(projection_type="natural earth", bgcolor=CARD, showland=True, landcolor=LAND,
                    showocean=True, oceancolor=SEA, showlakes=True, lakecolor=SEA,
                    showcountries=True, countrycolor="#475569" if dark else MUTED,
                    coastlinecolor="#64748B" if dark else MUTED, countrywidth=0.5, coastlinewidth=0.5,
                    showframe=not dark)
    if dark:
        fig.update_traces(marker_line_color="#C7D2FE", marker_line_width=0.6)
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=430)
    event = chart(fig, on_select="rerun", selection_mode="points", key="map")
    points = event.selection.points
    clicked = points[0].get("location") if points else None
    if clicked and clicked != st.session_state.get("last_click"):
        match = counts.loc[counts.iso == clicked, "country"]
        if not match.empty:
            st.session_state["map_country"] = match.iloc[0]
    st.session_state["last_click"] = clicked
    country = st.selectbox(t("country"), countries, key="map_country")
    local = prod[prod.country == country]
    table(sup[sup.country == country], ["supplier", "phone"])
    table(local, ["product", "category", "supplier"])
    st.subheader(t("dep"))
    active = prod[prod.Discontinued.astype(int) == 0]
    dep = pd.DataFrame({"total": active.groupby("category").SupplierID.nunique(),
                        "incountry": active[active.country == country].groupby("category").SupplierID.nunique()}
                       ).dropna().astype(int).reset_index()
    dep["share"] = (100 * dep.incountry / dep.total).round(1)
    dep["level"] = [t("single") if n == 1 else t("high") if s >= 50 else t("ok")
                    for n, s in zip(dep.total, dep.share)]
    table(dep, ["category", "incountry", "total", "share", "level"])
    st.caption(t("depnote"))

elif page == "s2":
    country = st.selectbox(t("country"), countries, key="sim_country")
    active = prod[prod.Discontinued.astype(int) == 0]
    hit = active[active.country == country]
    a, b = st.columns(2)
    a.metric(t("affected"), len(hit))
    b.metric(t("pct"), f"{100 * len(hit) / max(len(active), 1):.1f}%")
    table(hit, ["product", "category", "supplier"])
    st.subheader(t("backup"))
    alt = active[(active.country != country) & active.category.isin(hit.category)]
    alt = alt.groupby(["category", "supplier", "country", "phone"], as_index=False).agg(
        product=("product", ", ".join))
    table(alt, ["category", "supplier", "country", "phone", "product"])
    st.caption(t("backnote"))
    missing = sorted(set(hit.category) - set(alt.category))
    if missing:
        st.error(f"{t('nobackup')}: {', '.join(missing)}")

elif page == "s3":
    cards = scorecard(live)
    if not cards.empty:
        for col, row in zip(st.columns(len(cards)), cards.itertuples()):
            col.metric(row.carrier, f"{row.score:.2f} / 5")
            col.markdown(f"### {row.stars}")
        table(cards, ["carrier", "days", "ontime_pct", "freight", "orders", "score"])
        for col, key in zip(st.columns(3), ["days", "ontime_pct", "freight"]):
            chart(px.bar(cards, x="carrier", y=key, title=t(key), color_discrete_sequence=[ACCENT],
                         labels={"carrier": t("carrier"), key: t(key)}), where=col)
        st.caption(t("formula"))

elif page == "s4":
    dest = st.selectbox(t("dest"), sorted(live.country.dropna().unique()))
    cards = scorecard(live[live.country == dest])
    if not cards.empty:
        best = cards.iloc[0]
        st.success(t("why", c=best.carrier, s=best.score, d=dest, n=best.orders,
                     o=best.ontime_pct, t=best.days, f=best.freight))
        if best.orders < 5:
            st.warning(t("few"))
        table(cards, ["carrier", "score", "ontime_pct", "days", "freight", "orders"])

elif page == "s5":
    a, b = st.columns(2)
    choice = a.selectbox(t("filter"), ["lategrp", "transit", "ontime"], index=None, format_func=t)
    number = b.text_input(t("search"))
    view = shown.sort_values("odate", ascending=False)
    firm = carrier_filter("track_carrier")
    if firm != "all":
        view = view[view.carrier == firm]
    if choice == "lategrp":
        view = view[view.delay > 0]
    elif choice:
        view = view[view.status == t(choice)]
    if number:
        view = view[view["order"].astype(str).str.contains(number.strip(), regex=False)]
    table(view, ["order", "country", "city", "odate", "cost", "est", "due", "actual", "carrier", "status"])
    st.caption(t("note"))

else:
    since = asof - pd.Timedelta(days=90)
    active = live[(live.delay > 0) & (live.actual.isna() | (live.actual >= since))]
    summary = pd.DataFrame({"carrier": carriers[1:]})
    summary["opencount"] = [int(((active.carrier == c) & active.actual.isna()).sum()) for c in carriers[1:]]
    summary["latecount"] = [int(((active.carrier == c) & active.actual.notna()).sum()) for c in carriers[1:]]
    table(summary, ["carrier", "opencount", "latecount"])
    firm = carrier_filter("issue_carrier")
    bad = pd.concat([active, df[df.anomaly & (df.delay > 0)]]) if show_arch else active
    if firm != "all":
        bad = bad[bad.carrier == firm]
    if bad.empty:
        st.success(t("nolate"))
        st.stop()
    # Firmalar sırayla listelenir; her firmada önce açık ve yeni kayıtlar
    bad = bad.assign(waiting=bad.actual.isna()).sort_values(["anomaly", "waiting", "odate"], ascending=[True, False, False])
    bad["turn"] = bad.groupby(["anomaly", "carrier"]).cumcount()
    bad = bad.sort_values(["anomaly", "turn", "carrier"])
    table(bad, ["order", "carrier", "country", "due", "actual", "delay", "status"])
    bad = bad.set_index("order")
    no = st.selectbox(t("pick"), bad.index, format_func=lambda n:
                      f"#{n} | {bad.at[n, 'carrier']} | {bad.at[n, 'country']} | {bad.at[n, 'delay']} {t('delay')}")
    row = bad.loc[no]
    cards = scorecard(live).reindex(columns=["carrier", "score"]).set_index("carrier")
    a, b, c = st.columns(3)
    a.metric(t("carrier"), row.carrier)
    b.metric(t("score"), f"{cards.score[row.carrier]:.2f} ★" if row.carrier in cards.index else "-")
    c.metric(t("delay"), int(row.delay))
    st.write(f"**{t('phone')}:** {row.phone}")
    if row.anomaly:
        st.warning(t("verify"), icon="⚠️")
        st.stop()
    default = "support@" + row.carrier.lower().replace(" ", "") + ".example.com"
    email = st.text_input(t("email"), default, key=f"mail_{row.carrier}")
    st.caption(t("emailnote"))

    def day(x):
        return x.strftime("%Y-%m-%d") if pd.notna(x) else t("pending")

    subject = t("subject", o=no, d=row.delay)
    body = t("body", c=row.carrier, o=no, city=row.city, country=row.country,
             od=day(row.odate), due=day(row.due), act=day(row.actual), d=row.delay)
    st.subheader(t("draft"))
    st.code(subject, language=None)
    body = st.text_area(t("draft"), body, height=330, key=f"body_{no}_{L}_{asof}", label_visibility="collapsed")
    st.link_button(t("send"), f"mailto:{email}?subject={quote(subject)}&body={quote(body)}")
    st.caption(t("note"))
