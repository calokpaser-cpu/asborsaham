from html import escape

import altair as alt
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


CSS = """
<style>
.block-container {padding-top: 2.5rem; max-width: 1100px;}
.judul {background: linear-gradient(120deg,#0f766e,#1d4ed8); color:#fff; padding:20px 24px;
        border-radius:18px; margin-bottom:14px;}
.judul h1 {color:#fff; margin:0; padding:0; font-size:1.8rem;}
.grid {display:grid; grid-template-columns:repeat(auto-fill,minmax(160px,1fr)); gap:10px; margin-bottom:8px;}
.kartu {border-radius:14px; padding:12px 14px; color:#111827; border-left:7px solid;}
.hijau {background:#dcfce7; border-color:#16a34a;}
.kuning {background:#fef9c3; border-color:#ca8a04;}
.merah {background:#fee2e2; border-color:#dc2626;}
.abu {background:#f3f4f6; border-color:#9ca3af;}
.kartu b {font-size:1.05rem;} .kartu .harga {font-size:1.5rem; font-weight:700;}
.kartu small {display:block;}
</style>
"""
WARNA = {"🟢": "hijau", "🟡": "kuning", "🔴": "merah", "⚪": "abu"}


def angka(x, saham=True):
    return f"{x:,.0f}".replace(",", ".") if saham else f"{x:.4f}"


def kartu(judul, besar, baris, label):
    isi = "".join(f"<small>{escape(t)}</small>" for t in baris)
    return (f'<div class="kartu {WARNA[label[0]]}"><b>{escape(judul)}</b>'
            f'<div class="harga">{escape(besar)}</div>{isi}</div>')


def tampil_kartu(daftar_kartu):
    st.markdown('<div class="grid">' + "".join(daftar_kartu) + "</div>", unsafe_allow_html=True)


def baca_porto(teks):
    """Format tersimpan di alamat web: KODE:harga:lot,KODE:harga:lot"""
    hasil = []
    for bagian in teks.split(","):
        try:
            kode, harga, lot = bagian.split(":")
            if float(harga) > 0 and int(lot) > 0:
                hasil.append({"Kode": kode.upper(), "Harga beli": float(harga), "Lot": int(lot)})
        except ValueError:
            pass
    return hasil


def grafik(df, saham):
    d = df[["Close", "MA20", "MA50"]].tail(130).rename(
        columns={"Close": "Harga", "MA20": "Rata-rata 20 hari", "MA50": "Rata-rata 50 hari"})
    d.index.name = "Tanggal"
    d = d.reset_index().melt("Tanggal", var_name="Garis", value_name="Nilai")
    return alt.Chart(d).mark_line(strokeWidth=2.5).encode(
        x=alt.X("Tanggal:T", title=None),
        y=alt.Y("Nilai:Q", title=None, scale=alt.Scale(zero=False)),
        color=alt.Color("Garis:N", title=None, legend=alt.Legend(orient="top"),
                        scale=alt.Scale(domain=["Harga", "Rata-rata 20 hari", "Rata-rata 50 hari"],
                                        range=["#2563eb", "#f59e0b", "#dc2626"])),
        tooltip=["Tanggal:T", "Garis:N", alt.Tooltip("Nilai:Q", format=",.0f" if saham else ".4f")],
    ).properties(height=340).interactive()


def main():
    st.set_page_config(page_title="Dasbor Pemula", page_icon="📈", layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown('<div class="judul"><h1>📈 Dasbor Saham Pemula</h1>'
                '🟢 boleh beli &nbsp; 🟡 tunggu &nbsp; 🔴 jual / hindari</div>', unsafe_allow_html=True)
    st.caption("Alat belajar, bukan jaminan untung. Data Yahoo Finance bisa telat atau salah, "
               "dan sinyal hari ini bisa berubah sampai bursa tutup.")

    pasar = st.radio("Pilih pasar", ["Saham Indonesia", "Forex (latihan)"], horizontal=True)
    saham = pasar == "Saham Indonesia"
    daftar = dict(SAHAM if saham else FOREX)
    porto = baca_porto(st.query_params.get("porto", "")) if saham else []

    if saham:
        tambahan = st.text_input("Tambah kode saham lain (pisahkan dengan koma)",
                                 st.query_params.get("pantau", ""))
        st.query_params["pantau"] = tambahan
        for k in tambahan.upper().split(",") + [p["Kode"] for p in porto]:
            k = k.strip().removesuffix(".JK")
            if k:
                daftar.setdefault(k + ".JK", k)
    else:
        st.error("Forex sangat berisiko, apalagi pakai leverage (modal pinjaman). "
                 "Latihan di akun demo dulu dan hanya pakai broker berizin resmi.")

    if st.button("🔄 Perbarui data"):
        st.cache_data.clear()

    data = {}
    with st.spinner("Mengambil data..."):
        for kode, nama in daftar.items():
            mentah = ambil(kode)
            df = hitung(mentah) if not mentah.empty else mentah
            if df.empty:
                st.caption(f"Data {nama} tidak bisa diambil.")
                continue
            data[kode] = df
    if not data:
        st.error("Belum ada data. Coba tekan Perbarui beberapa menit lagi.")
        return

    urut = {"🟢": 0, "🟡": 1, "🔴": 2, "⚪": 3}
    kodes = sorted(data, key=lambda k: urut[sinyal(data[k].iloc[-1])[0][0]])
    tab1, tab2, tab3 = st.tabs(["🔎 Pantauan", "💼 Sahamku", "📊 Detail"])

    with tab1:
        semua = []
        for kode in kodes:
            df = data[kode]
            h = df["Close"].iloc[-1]
            beda = (h / df["Close"].iloc[-2] - 1) * 100 if len(df) > 1 else 0
            label = sinyal(df.iloc[-1])[0]
            semua.append(kartu(daftar[kode], angka(h, saham),
                               [f"{'▲' if beda > 0 else '▼' if beda < 0 else '■'} {beda:+.2f}%", label,
                                f"Data {df.index[-1]:%d-%m-%Y}"], label))
        tampil_kartu(semua)

    with tab2:
        if not saham:
            st.info("Bagian ini khusus saham Indonesia.")
        else:
            st.write("Isi saham yang kamu punya, lalu tekan **Simpan**. Setelah itu "
                     "**bookmark halaman ini** supaya isinya tidak hilang.")
            st.caption("Isian tersimpan di alamat web, jadi jangan bagikan alamatnya ke orang lain.")
            awal = pd.DataFrame(porto, columns=["Kode", "Harga beli", "Lot"])
            awal = awal.astype({"Kode": "str", "Harga beli": "float", "Lot": "float"})
            isian = st.data_editor(awal, num_rows="dynamic", hide_index=True)
            if st.button("💾 Simpan"):
                baris = []
                for _, r in isian.dropna().iterrows():
                    kode = str(r["Kode"]).strip().upper().removesuffix(".JK")
                    if kode.isalnum() and r["Harga beli"] > 0 and r["Lot"] >= 1:
                        baris.append(f"{kode}:{r['Harga beli']}:{int(r['Lot'])}")
                st.query_params["porto"] = ",".join(baris)
                st.rerun()
            batas = st.slider("Batas rugiku (%)", 2, 15, 5, key="batas_porto") / 100
            punya, total = [], 0.0
            for p in porto:
                df = data.get(p["Kode"].removesuffix(".JK") + ".JK")
                if df is None:
                    continue
                h, beli = df["Close"].iloc[-1], p["Harga beli"]
                rp = (h - beli) * p["Lot"] * 100
                total += rp
                stop = beli * (1 - batas)
                label = sinyal(df.iloc[-1])[0]
                if h <= stop:
                    label = "🔴 KENA BATAS RUGI"
                punya.append(kartu(f"{p['Kode']} · {p['Lot']} lot", f"{(h / beli - 1) * 100:+.1f}%",
                                   [f"Rp{angka(rp)}", f"Beli {angka(beli)} → kini {angka(h)}",
                                    f"Batas rugi {angka(stop)}", label], label))
            if punya:
                st.metric("Total untung / rugi (belum dijual, tanpa biaya)", f"Rp{angka(total)}")
                tampil_kartu(punya)

    with tab3:
        kode = st.selectbox("Pilih", kodes, format_func=lambda k: daftar[k])
        df = data[kode]
        b = df.iloc[-1]
        label, alasan = sinyal(b)
        tampil_kartu([kartu(daftar[kode], label, [alasan], label)])
        st.altair_chart(grafik(df, saham), use_container_width=True)

        rugi = st.slider("Batas rugi (%)", 2, 15, 5) / 100
        untung = st.slider("Target untung (%)", 3, 30, 10) / 100
        c1, c2, c3 = st.columns(3)
        c1.metric("Harga sekarang", angka(b["Close"], saham))
        c2.metric("Jual rugi kalau turun ke", angka(b["Close"] * (1 - rugi), saham))
        c3.metric("Ambil untung kalau naik ke", angka(b["Close"] * (1 + untung), saham))

        if saham:
            st.subheader("Berapa lot yang bisa dibeli?")
            modal = st.number_input("Uang yang mau dipakai (Rp)", min_value=0,
                                    value=1_000_000, step=100_000)
            per_lot = b["Close"] * 100
            st.write(f"1 lot ≈ Rp{angka(per_lot)}. Kamu bisa beli sekitar "
                     f"**{int(modal // (per_lot * 1.002))} lot**.")

            st.subheader("Apakah aturan ini dulu berhasil?")
            lama = df.dropna(subset=["MA50", "RSI"])["Close"]
            if len(lama) > 1:
                hasil, jumlah = uji_masa_lalu(df, rugi, 0.003)
                diam = (lama.iloc[-1] / lama.iloc[0] - 1) * 100
                c1, c2 = st.columns(2)
                c1.metric("Ikut sinyal", f"{hasil:.1f}%", f"{jumlah} kali beli", delta_color="off")
                c2.metric("Beli lalu didiamkan", f"{diam:.1f}%")
                st.caption("Perkiraan kasar, biaya 0,3% per transaksi, tanpa dividen. "
                           "Hasil dulu tidak menjamin hasil nanti.")

    with st.expander("Kamus singkat"):
        st.markdown("- **Batas rugi (stop loss)**: harga untuk menyerah supaya rugi tidak membesar\n"
                    "- **Target untung (take profit)**: harga untuk mengambil keuntungan\n"
                    "- **1 lot**: 100 lembar saham\n"
                    "- **Uang dingin**: uang yang tidak dibutuhkan untuk hidup sehari-hari")


if __name__ == "__main__":
    main()
