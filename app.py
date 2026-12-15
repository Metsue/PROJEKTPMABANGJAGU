"""Antarmuka Video Processing Studio untuk proyek UAS TPM."""
from pathlib import Path
import hashlib
import tempfile
import uuid
import cv2
import streamlit as st
from processing import informasi, ambil_frame, ekstraksi, beda_frame, proses_frame, proses_video

st.set_page_config(page_title='AbangJagu – Video Processing Studio', page_icon='🎬', layout='wide')
st.markdown('''<style>
.block-container {max-width: 1240px; padding-top: 2.3rem;}
[data-testid="stMetric"] {background: #1F2937; border: 1px solid #374151; border-top: 3px solid #F59E0B; border-radius: 8px; padding: 15px;}
.aj-hero {background: #1F2937; border: 1px solid #374151; border-left: 5px solid #F59E0B; border-radius: 10px; padding: 22px 26px; margin-bottom: 1.4rem;}
.aj-hero .eyebrow {font-size: .76rem; font-weight: 700; letter-spacing: .12em; color: #FBBF24;}
.aj-hero h1 {margin: 0; padding: .35rem 0 .1rem; color: #F8FAFC; font-size: 2.6rem; letter-spacing: -.035em;}
.aj-hero p {margin: .25rem 0 0; color: #CBD5E1;}
.aj-hero .subtitle {font-size: 1.1rem; color: #FBBF24; font-weight: 600;}
[data-testid="stSidebar"] {border-right: 1px solid #374151;}
[data-testid="stSidebar"] h2 {color: #FBBF24;}
</style>''', unsafe_allow_html=True)
st.markdown('''<div class="aj-hero">
<div class="eyebrow">STUDIO MULTIMEDIA &nbsp; / &nbsp; UAS TPM A2</div>
<h1>AbangJagu</h1>
<div class="subtitle">Video Processing Studio</div>
<p>Pilih video, eksplorasi teknik pengolahan, lalu simpan hasilnya.</p>
</div>''', unsafe_allow_html=True)
if 'folder' not in st.session_state:
    st.session_state.folder = tempfile.TemporaryDirectory(prefix='tpm_')
folder = Path(st.session_state.folder.name)
# Simpan hasil per sesi agar tidak memenuhi penyimpanan server bersama.
folder_hasil = folder / 'hasil_pengolahan'
folder_hasil.mkdir(exist_ok=True)

with st.sidebar:
    st.header('Studio AbangJagu')
    st.caption('01 / SUMBER VIDEO')
    uploaded = st.file_uploader('Pilih video MP4', type=['mp4'])
    contoh = st.checkbox('Gunakan video contoh pengujian', value=False)
    st.divider()
    st.caption('02 / TEKNIK PENGOLAHAN')
    menu = st.radio('Pilih fitur', ['Informasi Video', 'Ekstraksi Frame', 'Grayscale', 'Brightness & Contrast', 'Frame Difference', 'Resize', 'Rotasi', 'Flip', 'Slicing', 'Watermark'])
    st.caption('File asli tidak ditimpa. Unduh hasil MP4 sebelum menutup sesi; hasil tidak menyertakan audio.')

if uploaded is None and not contoh:
    st.info('Pilih video MP4 pada menu di sebelah kiri atau aktifkan video contoh.')
    st.stop()

try:
    if uploaded is not None:
        raw = uploaded.getvalue()
        key = hashlib.sha256(raw).hexdigest()
        src = folder / f'{key}.mp4'
        if not src.exists():
            src.write_bytes(raw)
        nama = uploaded.name
    else:
        src = Path(__file__).parent / 'pengujian' / 'video_asli.mp4'
        key, nama = 'contoh', src.name
    m = informasi(src)
except Exception as e:
    st.error(f'Gagal membuka video: {e}')
    st.stop()

st.caption(f'Video aktif: {nama}')
cols = st.columns(4)
for col, label, value in zip(cols, ['Resolusi', 'FPS', 'Jumlah frame', 'Durasi'], [f"{m['lebar']} × {m['tinggi']}", f"{m['fps']:.2f}", m['frame'], f"{m['durasi']:.2f} detik"]):
    col.metric(label, value)
st.divider()


def tampil(frame, label):
    st.image(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), caption=label, use_container_width=True)


def unduh_frame(frame, nama, label):
    ok, encoded = cv2.imencode('.png', frame)
    if ok:
        st.download_button(label, encoded.tobytes(), file_name=nama, mime='image/png', key=f'unduh_{nama}')


try:
    st.subheader(menu)
    if menu == 'Informasi Video':
        st.video(str(src))
        st.caption('Jika codec video sumber tidak didukung browser, preview frame tetap dapat digunakan melalui menu pengolahan.')
        tampil(ambil_frame(src, 0), 'Frame pertama video')
        st.stop()
    if menu == 'Ekstraksi Frame':
        st.write('Tiga frame diambil pada awal, tengah, dan akhir video.')
        for col, (i, frame) in zip(st.columns(3), ekstraksi(src)):
            with col:
                tampil(frame, f"Frame {i + 1} • {i / m['fps']:.2f} detik")
                unduh_frame(frame, f'frame_{i + 1}.png', 'Unduh frame')
        st.stop()

    p = {}
    st.markdown('**Pengaturan fitur**')
    if menu == 'Brightness & Contrast':
        c1, c2 = st.columns(2)
        p['brightness'] = c1.slider('Brightness (kecerahan)', -100, 100, 0)
        p['contrast'] = c2.slider('Contrast (kontras)', 0.5, 2.0, 1.0, 0.1)
    elif menu == 'Resize':
        ukuran = st.selectbox('Ukuran baru', ['50% dari asli', '75% dari asli', '100% dari asli', '640 × 360', '1280 × 720'])
        if '%' in ukuran:
            skala = int(ukuran.split('%')[0]) / 100
            p['lebar'] = max(2, round(m['lebar'] * skala / 2) * 2)
            p['tinggi'] = max(2, round(m['tinggi'] * skala / 2) * 2)
        else:
            p['lebar'], p['tinggi'] = map(int, ukuran.split(' × '))
        st.caption(f"Resolusi output: {p['lebar']} × {p['tinggi']}")
    elif menu == 'Rotasi':
        p['sudut'] = st.radio('Sudut rotasi searah jarum jam', [90, 180, 270], horizontal=True)
    elif menu == 'Flip':
        p['arah'] = st.radio('Arah pembalikan', ['Horizontal', 'Vertikal'], horizontal=True)
    elif menu == 'Slicing':
        c1, c2 = st.columns(2)
        p['mulai'] = c1.number_input('Waktu mulai (detik)', min_value=0.0, max_value=m['durasi'], value=0.0, step=0.1, format='%.3f', key=f'mulai_{key}')
        p['selesai'] = c2.number_input('Waktu selesai (detik)', min_value=0.0, max_value=m['durasi'], value=m['durasi'], step=0.1, format='%.3f', key=f'selesai_{key}')
        if p['mulai'] >= p['selesai']:
            st.error('Waktu selesai harus lebih besar dari waktu mulai.')
            st.stop()
        st.caption(f"Durasi target: {p['selesai'] - p['mulai']:.2f} detik (dibulatkan ke frame terdekat).")
    elif menu == 'Watermark':
        p['teks'] = st.text_input('Teks watermark', 'AbangJagu - TPM A2', max_chars=80)
        p['posisi'] = st.selectbox('Posisi teks', ['Atas kiri', 'Atas kanan', 'Tengah', 'Bawah kiri', 'Bawah kanan'])
        p['ukuran'] = st.slider('Ukuran teks', 0.4, 3.0, 0.8, 0.1)
    elif menu == 'Frame Difference':
        st.caption('Perbedaan absolut antara dua frame yang berurutan.')
    else:
        st.caption('Tidak ada parameter tambahan untuk fitur ini.')

    st.markdown('**Preview sebelum dan sesudah**')
    if menu == 'Frame Difference':
        if m['frame'] < 2:
            st.error('Dibutuhkan minimal dua frame.')
            st.stop()
        i = int(st.number_input('Nomor frame pertama', min_value=1, max_value=m['frame'] - 1, value=1, key=f'diff_{key}')) - 1
        a, b = ambil_frame(src, i), ambil_frame(src, i + 1)
        diff = beda_frame(a, b)
        for col, frame, label in zip(st.columns(3), [a, b, diff], [f'Frame {i+1}', f'Frame {i+2}', 'Hasil perbedaan']):
            with col:
                tampil(frame, label)
        unduh_frame(diff, 'frame_difference.png', 'Unduh gambar perbedaan')
    else:
        i = int(st.number_input('Nomor frame preview', min_value=1, max_value=m['frame'], value=max(1, m['frame'] // 2), key=f'preview_{key}_{menu}')) - 1
        a = ambil_frame(src, i)
        if menu == 'Slicing':
            b = ambil_frame(src, min(m['frame'] - 1, round(p['mulai'] * m['fps'])))
            labels = ['Video asli • frame pilihan', 'Frame awal potongan']
        else:
            b = proses_frame(a, menu, p)
            labels = ['Sebelum', 'Sesudah']
        for col, frame, label in zip(st.columns(2), [a, b], labels):
            with col:
                tampil(frame, label)
        if menu in ('Grayscale', 'Brightness & Contrast'):
            unduh_frame(b, f"frame_{menu.lower().split()[0]}.png", 'Unduh hasil frame')

    st.divider()
    sig = (key, menu, tuple(sorted(p.items())))
    slug = {'Brightness & Contrast':'brightness_contrast', 'Frame Difference':'frame_difference', 'Salin video':'salinan'}.get(menu, menu.lower())
    if st.button('Proses & Simpan Video', type='primary'):
        bar = st.progress(0.0, text='Mengolah video...')
        dst = folder_hasil / f'abangjagu_{slug}_{uuid.uuid4().hex[:10]}.mp4'
        proses_video(src, dst, menu, p, lambda x: bar.progress(min(1.0, x), text='Mengolah video...'))
        bar.empty()
        st.session_state.hasil = (sig, str(dst))
    hasil = st.session_state.get('hasil')
    if hasil and hasil[0] == sig and Path(hasil[1]).exists():
        dst = Path(hasil[1])
        st.success('Video berhasil diproses dan disimpan sebagai file baru.')
        st.caption('Hasil tersimpan sementara selama sesi ini. Unduh MP4 untuk menyimpannya di perangkat Anda.')
        left, right = st.columns(2)
        with left:
            st.markdown('**Video asli**')
            st.video(str(src))
        with right:
            st.markdown('**Video hasil**')
            st.video(str(dst))
        out = informasi(dst)
        st.caption(f"Output: {out['lebar']} × {out['tinggi']} | {out['frame']} frame | {out['durasi']:.2f} detik")
        st.download_button('Unduh hasil MP4', dst.read_bytes(), file_name=f'{Path(nama).stem}_{slug}_{dst.stem[-10:]}.mp4', mime='video/mp4', type='primary')
except Exception as e:
    st.error(f'Proses gagal: {e}')
