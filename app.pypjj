import pandas as pd
import streamlit as st
import yfinance as yf

# Daftar awal: perusahaan besar yang ramai diperdagangkan (BUKAN rekomendasi beli)
SAHAM = {
    "BBCA.JK": "Bank BCA", "BBRI.JK": "Bank BRI", "BMRI.JK": "Bank Mandiri",
    "TLKM.JK": "Telkom", "ASII.JK": "Astra", "ICBP.JK": "Indofood CBP",
    "INDF.JK": "Indofood", "KLBF.JK": "Kalbe Farma", "ANTM.JK": "Antam",
}
FOREX = {
    "EURUSD=X": "EUR/USD", "GBPUSD=X": "GBP/USD",
    "USDJPY=X": "USD/JPY", "AUDUSD=X": "AUD/USD",
}


def hitung(df):
    """Tambah rata-rata harga 20 & 50 hari, dan RSI (seberapa kencang naik/turun)."""
    df = df.dropna(subset=["Close"]).copy()
    df["MA20"] = df["Close"].rolling(20).mean()
    df["MA50"] = df["Close"].rolling(50).mean()
    ubah = df["Close"].diff()
    naik = ubah.clip(lower=0).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    turun = (-ubah.clip(upper=0)).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    df["RSI"] = 100 * naik / (naik + turun)
    return df


def sinyal(b):
    if pd.isna(b["MA50"]) or pd.isna(b["RSI"]):
        return "⚪ DATA KURANG", "Riwayat harga belum cukup."
    harga, ma20, ma50, rsi = b["Close"], b["MA20"], b["MA50"], b["RSI"]
    if harga < ma50:
        return "🔴 JUAL / HINDARI", "Harga di bawah rata-rata 50 hari, arahnya sedang lemah."
    if rsi > 70:
        return "🟡 TUNGGU", "Sudah naik terlalu kencang, jangan dikejar."
    if harga > ma20 > ma50 and rsi >= 45:
        return "🟢 BOLEH BELI", "Arahnya sedang naik dan belum terlalu panas."
    return "🟡 TUNGGU", "Arahnya belum jelas. Kalau sudah punya, boleh ditahan."


def uji_masa_lalu(df, batas_rugi, biaya):
    """Ikuti sinyal di data lama. Transaksi dilakukan sehari SETELAH sinyal muncul."""
    uang, lembar, modal_beli, perintah, jumlah = 1.0, 0.0, 0.0, None, 0
    for _, b in df.dropna(subset=["MA50", "RSI"]).iterrows():
        harga = b["Close"]
        if perintah == "beli" and lembar == 0:
            lembar, uang, modal_beli = uang * (1 - biaya) / harga, 0.0, harga
            jumlah += 1
        elif perintah == "jual" and lembar > 0:
            uang, lembar = lembar * harga * (1 - biaya), 0.0
        label = sinyal(b)[0]
        perintah = None
        if lembar == 0 and "BELI" in label:
            perintah = "beli"
        elif lembar > 0 and ("JUAL" in label or harga <= modal_beli * (1 - batas_rugi)):
            perintah = "jual"
    akhir = uang if lembar == 0 else lembar * df["Close"].iloc[-1]
    return (akhir - 1) * 100, jumlah


@st.cache_data(ttl=900, show_spinner=False)
def ambil(kode):
    try:
        return yf.Ticker(kode).history(period="2y", auto_adjust=False)
    except Exception:
        return pd.DataFrame()


def main():
    st.set_page_config(page_title="Dasbor Pemula", page_icon="📈", layout="wide")
    st.title("📈 Dasbor Pemantau untuk Pemula")
    st.warning("Ini alat belajar, bukan jaminan untung. Data dari Yahoo Finance bisa "
               "telat atau salah. Selalu cek harga di aplikasi sebelum transaksi.")

    pasar = st.radio("Pilih pasar", ["Saham Indonesia", "Forex (latihan)"], horizontal=True)
    saham = pasar == "Saham Indonesia"
    daftar = dict(SAHAM if saham else FOREX)

    if saham:
        tambahan = st.text_input("Tambah kode saham lain (pisahkan dengan koma)", "")
        for k in tambahan.upper().split(","):
            if k.strip():
                daftar[k.strip() + ".JK"] = k.strip()
    else:
        st.error("Forex sangat berisiko, apalagi pakai leverage (modal pinjaman). "
                 "Latihan di akun demo dulu dan hanya pakai broker berizin resmi.")

    if st.button("🔄 Perbarui data"):
        st.cache_data.clear()

    data, ringkas = {}, []
    with st.spinner("Mengambil data..."):
        for kode, nama in daftar.items():
            mentah = ambil(kode)
            if mentah.empty:
                st.caption(f"Data {nama} tidak bisa diambil.")
                continue
            df = hitung(mentah)
            if df.empty:
                continue
            data[kode] = df
            b = df.iloc[-1]
            label, alasan = sinyal(b)
            ringkas.append({"Kode": kode, "Nama": nama, "Harga": round(b["Close"], 0 if saham else 4),
                            "Sinyal": label, "Alasan": alasan,
                            "Data per": df.index[-1].strftime("%d-%m-%Y")})
    if not ringkas:
        st.error("Belum ada data. Coba tekan Perbarui beberapa menit lagi.")
        return

    st.subheader("1. Mana yang perlu dipantau?")
    urut = {"🟢": 0, "🟡": 1, "🔴": 2, "⚪": 3}
    tabel = pd.DataFrame(ringkas).sort_values("Sinyal", key=lambda s: s.str[0].map(urut))
    st.dataframe(tabel, hide_index=True)

    st.subheader("2. Lihat lebih detail")
    kode = st.selectbox("Pilih", tabel["Kode"], format_func=lambda k: daftar[k])
    df = data[kode]
    b = df.iloc[-1]
    label, alasan = sinyal(b)
    st.markdown(f"## {label}")
    st.write(alasan)
    st.line_chart(df[["Close", "MA20", "MA50"]].tail(180))
    st.caption("Close = harga. MA20 / MA50 = harga rata-rata 20 / 50 hari.")

    st.subheader("3. Kapan jual kalau sudah beli?")
    beli = st.number_input("Harga belimu (isi 0 kalau belum beli)", min_value=0.0, value=0.0,
                           format="%.0f" if saham else "%.4f", key="beli_" + kode)
    rugi = st.slider("Batas rugi (%)", 2, 15, 5) / 100
    untung = st.slider("Target untung (%)", 3, 30, 10) / 100
    acuan = beli if beli > 0 else b["Close"]
    fmt = "{:,.0f}" if saham else "{:.4f}"
    c1, c2 = st.columns(2)
    c1.metric("Jual rugi kalau turun ke", fmt.format(acuan * (1 - rugi)))
    c2.metric("Ambil untung kalau naik ke", fmt.format(acuan * (1 + untung)))
    if beli > 0:
        if b["Close"] <= beli * (1 - rugi):
            st.error("🔴 Sudah kena batas rugi. Disiplin: jual.")
        elif b["Close"] >= beli * (1 + untung):
            st.success("🟢 Target tercapai. Pertimbangkan jual.")
        elif "JUAL" in label:
            st.error("🔴 Arah harga melemah. Pertimbangkan jual.")
        else:
            st.info("🟡 Tahan dulu, cek lagi besok sore.")

    if saham:
        st.subheader("4. Berapa lot yang bisa dibeli?")
        modal = st.number_input("Uang yang mau dipakai (Rp)", min_value=0, value=1_000_000, step=100_000)
        per_lot = b["Close"] * 100
        lot = int(modal // (per_lot * 1.002))
        st.write(f"1 lot = 100 lembar ≈ Rp{per_lot:,.0f}. Kamu bisa beli sekitar **{lot} lot**.")

        st.subheader("5. Apakah aturan ini dulu berhasil?")
        hasil, jumlah = uji_masa_lalu(df, rugi, 0.003)
        lama = df.dropna(subset=["MA50"])["Close"]
        diam = (lama.iloc[-1] / lama.iloc[0] - 1) * 100
        c1, c2 = st.columns(2)
        c1.metric("Ikut sinyal", f"{hasil:.1f}%", f"{jumlah} kali beli", delta_color="off")
        c2.metric("Beli lalu didiamkan", f"{diam:.1f}%")
        st.caption("Perkiraan kasar, biaya 0,3% per transaksi, tanpa dividen. "
                   "Hasil dulu tidak menjamin hasil nanti.")

    with st.expander("Kamus singkat"):
        st.markdown("- **Beli/Jual**: beli saat mulai naik, keluar saat melemah\n"
                    "- **Batas rugi (stop loss)**: harga untuk menyerah supaya rugi tidak membesar\n"
                    "- **Target untung (take profit)**: harga untuk mengambil keuntungan\n"
                    "- **Uang dingin**: uang yang tidak dibutuhkan untuk hidup sehari-hari")


if __name__ == "__main__":
    main()
