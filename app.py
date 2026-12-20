import streamlit as st
import requests
from collections import Counter
from datetime import date

st.set_page_config(page_title="Günün Maçları - İY/MS Analizi", layout="wide")
st.title("⚽ Günün Maçları - İY / MS Taraf Analizi")

# API Anahtarı (Gerekirse kenar çubuğundan da değiştirilebilir)
API_KEY = "43d483e8e4ea82a6d13b3f62f566c283"
BASE_URL = "https://v3.football.api-sports.io"
HEADERS = {"x-apisports-key": API_KEY}


def mac_sonucu(ev_gol, dep_gol):
    if ev_gol > dep_gol:
        return "1"
    elif ev_gol == dep_gol:
        return "X"
    return "2"


@st.cache_data(ttl=300)
def gunun_maclari(tarih):
    r = requests.get(f"{BASE_URL}/fixtures", headers=HEADERS, params={"date": tarih})
    if r.status_code != 200:
        return None, f"API Hatası: {r.status_code} - {r.text}"
    return r.json().get("response", []), None


@st.cache_data(ttl=600)
def takim_htft_analizi(takim_id, son_mac=20):
    """Takımın son oynadığı bitmiş maçları çeker (1 istek harcar)."""
    r = requests.get(
        f"{BASE_URL}/fixtures",
        headers=HEADERS,
        params={"team": takim_id, "last": son_mac, "status": "FT"},
    )
    if r.status_code != 200:
        return None, f"API Hatası: {r.status_code}"
    return r.json().get("response", []), None


def htft_hesapla(maclar):
    sayac = Counter()
    toplam = 0
    ht_onde_kazandi = 0
    ht_onde_kaybetti = 0
    ht_beraber_beraber = 0

    for m in maclar:
        sc = m.get("score", {})
        ht = sc.get("halftime", {})
        ft = sc.get("fulltime", {})
        he, hd = ht.get("home"), ht.get("away")
        fe, fd = ft.get("home"), ft.get("away")

        if None in (he, hd, fe, fd):
            continue

        toplam += 1
        ht_s = mac_sonucu(he, hd)
        ft_s = mac_sonucu(fe, fd)
        sayac[f"{ht_s}/{ft_s}"] += 1

        if ht_s in ("1", "2"):
            if ht_s == ft_s:
                ht_onde_kazandi += 1
            else:
                ht_onde_kaybetti += 1
        elif ht_s == "X" and ft_s == "X":
            ht_beraber_beraber += 1

    return toplam, sayac, ht_onde_kazandi, ht_onde_kaybetti, ht_beraber_beraber


# Tarih seçimi (varsayılan bugün)
tarih = st.date_input("Tarih seç", date.today())
maclar, hata = gunun_maclari(tarih.isoformat())

if hata:
    st.error(hata)
    st.stop()

if not maclar:
    st.info(f"{tarih} tarihinde maç bulunamadı.")
    st.stop()

st.success(f"{tarih} tarihinde toplam {len(maclar)} maç bulundu.")

# Lig bazında grupla
ligler = {}
for m in maclar:
    lig_id = m["league"]["id"]
    lig_adi = m["league"]["name"]
    ulke = m["league"]["country"]
    ligler.setdefault(lig_id, {"ad": lig_adi, "ulke": ulke, "maclar": []})
    ligler[lig_id]["maclar"].append(m)

# Bugün oynanacak maçları listele
for lig_id, bilgi in ligler.items():
    with st.expander(f"{bilgi['ad']} ({bilgi['ulke']}) - {len(bilgi['maclar'])} maç"):
        for m in bilgi["maclar"]:
            ev = m["teams"]["home"]["name"]
            dep = m["teams"]["away"]["name"]
            saat = m["fixture"]["date"][11:16]
            durum = m["fixture"]["status"]["short"]
            skor = m["goals"]
            skor_txt = f"{skor['home']} - {skor['away']}" if skor["home"] is not None else "-"
            st.write(f"🕒 **{saat}** | {ev} vs {dep} | Skor: {skor_txt} | Durum: {durum}")

st.divider()

# Seçilen takım için geçmiş İY/MS analizi
st.subheader("📊 Takım İY/MS (HT/FT) Geçmiş Analizi")

tum_takimlar = {}
for m in maclar:
    tum_takimlar[m["teams"]["home"]["name"]] = m["teams"]["home"]["id"]
    tum_takimlar[m["teams"]["away"]["name"]] = m["teams"]["away"]["id"]

secili_takim = st.selectbox("Bugün maçı olan bir takım seçin:", sorted(tum_takimlar.keys()))

if secili_takim:
    takim_id = tum_takimlar[secili_takim]
    if st.button("Son 20 Maç İY/MS Analizini Getir"):
        with st.spinner("Veriler çekiliyor..."):
            gecmis_maclar, hata2 = takim_htft_analizi(takim_id, 20)
            if hata2:
                st.error(hata2)
            elif not gecmis_maclar:
                st.warning("Bu takım için bitmiş maç verisi bulunamadı.")
            else:
                toplam, sayac, kazandi, kaybetti, beraber = htft_hesapla(gecmis_maclar)
                if toplam == 0:
                    st.warning("Skor verisi eksik.")
                else:
                    st.write(f"**{secili_takim}** son **{toplam}** bitmiş maçı:")
                    sira = ["1/1", "1/X", "1/2", "X/1", "X/X", "X/2", "2/1", "2/X", "2/2"]
                    for k in sira:
                        adet = sayac.get(k, 0)
                        if adet:
                            st.write(f"- **{k}**: {adet} maç (%{(adet/toplam)*100:.1f})")

                    onde = kazandi + kaybetti
                    if onde:
                        st.info(f"İY önde biten maçta önde götüren kazandı: %{(kazandi/onde)*100:.1f}")
                        st.info(f"İY önde biten maçta ters dönüş: %{(kaybetti/onde)*100:.1f}")
                    st.info(f"İY 0-0 bitip maç da 0-0 (X/X): %{(beraber/toplam)*100:.1f}")
