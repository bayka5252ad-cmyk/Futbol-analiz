import streamlit as st
import requests
import time

st.set_page_config(page_title="Günün Maçları Taraf Analizi", layout="wide")
st.title("⚽ Günün Maçları - İY / MS Taraf Analizi")

try:
    API_KEY = st.secrets["FOOTYSTATS_API_KEY"]
except Exception:
    API_KEY = ""

if not API_KEY:
    API_KEY = st.sidebar.text_input("FootyStats API Anahtarın", type="password")

BASE_URL = "https://api.football-data-api.com"

def analyze_side(odds_1, odds_x, odds_2):
    if None in (odds_1, odds_x, odds_2) or -1 in (odds_1, odds_x, odds_2):
        return "Oran eksik"
    oranlar = {"1": odds_1, "X": odds_x, "2": odds_2}
    favori = min(oranlar, key=oranlar.get)
    if max(oranlar.values()) - min(oranlar.values()) < 0.5:
        return "Dengeli / Belirsiz"
    return f"Favori: {favori} ({oranlar[favori]:.2f})"

if st.sidebar.button("🚀 Verileri Çek ve Analiz Et", type="primary"):
    if not API_KEY:
        st.warning("Lütfen sol menüden API anahtarını gir.")
    else:
        with st.spinner("Maçlar ve oranlar çekiliyor..."):
            all_matches = []
            page = 1
            while True:
                url = f"{BASE_URL}/todays-matches?key={API_KEY}&page={page}"
                resp = requests.get(url, timeout=20).json()
                if not resp.get("success") or not resp.get("data"):
                    break
                all_matches.extend(resp["data"])
                pager = resp.get("pager", {})
                if pager.get("current_page", 1) >= pager.get("max_page", 1):
                    break
                page += 1
                time.sleep(0.2)

            st.success(f"Toplam {len(all_matches)} maç bulundu. Taraf oranları çekiliyor...")

            sonuclar = []
            progress_bar = st.progress(0)
            for i, mac in enumerate(all_matches):
                mid = mac.get("id")
                ev = mac.get("home_name", "Ev")
                dep = mac.get("away_name", "Dep")

                ms_1 = mac.get("odds_ft_1")
                ms_x = mac.get("odds_ft_x")
                ms_2 = mac.get("odds_ft_2")
                iy_1 = iy_x = iy_2 = None

                if None in (ms_1, ms_x, ms_2, iy_1, iy_x, iy_2):
                    detay_url = f"{BASE_URL}/match?key={API_KEY}&match_id={mid}"
                    try:
                        detay = requests.get(detay_url, timeout=15).json().get("data", {})
                        ms_1 = detay.get("odds_ft_1", ms_1)
                        ms_x = detay.get("odds_ft_x", ms_x)
                        ms_2 = detay.get("odds_ft_2", ms_2)
                        iy_1 = detay.get("odds_1st_half_result_1")
                        iy_x = detay.get("odds_1st_half_result_x")
                        iy_2 = detay.get("odds_1st_half_result_2")
                    except Exception:
                        pass

                sonuclar.append({
                    "Maç": f"{ev} - {dep}",
                    "İY 1": iy_1, "İY X": iy_x, "İY 2": iy_2,
                    "İY Taraf Analizi": analyze_side(iy_1, iy_x, iy_2),
                    "MS 1": ms_1, "MS X": ms_x, "MS 2": ms_2,
                    "MS Taraf Analizi": analyze_side(ms_1, ms_x, ms_2)
                })
                progress_bar.progress((i + 1) / max(len(all_matches), 1))

            st.dataframe(sonuclar, use_container_width=True)
