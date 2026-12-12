"""Run from project directory: streamlit run app.py --server.address 127.0.0.1"""
import copy
import json
import threading
import uuid
from datetime import datetime
from pathlib import Path
import cv2
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from laser_scanner.common import read_json, write_json, difference
from laser_scanner.jobs import Job
from laser_scanner import __version__

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="Laser Scanner", page_icon="◉", layout="wide")


@st.cache_resource
def get_job():
    return Job()


@st.cache_resource
def get_alignment_camera_lock():
    return threading.Lock()


job = get_job()
if "operator_id" not in st.session_state:
    st.session_state["operator_id"] = uuid.uuid4().hex
operator_id = st.session_state["operator_id"]
job_info = job.snapshot()
busy = job_info["running"]
manual_active = busy and job_info.get("mode") == "manual_laser"
manual_owner = manual_active and job_info.get("owner") == operator_id


def launch(function, *args, **kwargs):
    try:
        job.start(function, *args, **kwargs)
        st.rerun()
    except Exception as e:
        st.error(str(e))


def stamped(prefix):
    return str(ROOT/"data"/(prefix+datetime.now().strftime("_%Y%m%d_%H%M%S")))


st.title(f"Laser Scanner · v{__version__}")
config_file = ROOT/"config.json"
cfg = read_json(config_file if config_file.exists() else ROOT/"config.example.json")
st.caption(f"Akuisisi lokal · {cfg['camera']['width']} × {cfg['camera']['height']} YUYV · target {cfg['camera']['fps']} fps · {cfg['capture']['views']} posisi · GGM / IGGM / ABGGM")
with st.sidebar:
    st.subheader("Perangkat")
    cfg["camera"]["device"] = st.text_input("Kamera", cfg["camera"]["device"], disabled=busy)
    cfg["controller"]["port"] = st.text_input("Port Arduino", cfg["controller"]["port"], disabled=busy)
    cfg["capture"]["camera_controls_confirmed"] = st.checkbox("Exposure, gain, WB, fokus, zoom sudah dikunci", value=cfg["capture"]["camera_controls_confirmed"], disabled=busy)
    st.caption("1/8 microstep harus diatur pada driver. Vref 1,2 V dicatat sebagai hasil pengukuran, bukan diatur Python.")
    with st.expander("Parameter lanjutan"):
        cfg["capture"]["motor_settle_s"] = st.number_input("Jeda motor (s)", 0., 10., float(cfg["capture"]["motor_settle_s"]), step=.1, disabled=busy)
        cfg["capture"]["laser_settle_s"] = st.number_input("Jeda laser (s)", 0., 10., float(cfg["capture"]["laser_settle_s"]), step=.1, disabled=busy)
        cfg["capture"]["discard_frames"] = st.number_input("Frame baru yang dibuang", 0, 100, int(cfg["capture"]["discard_frames"]), disabled=busy)
        cfg["extract"]["threshold"] = st.number_input("Threshold intensitas selisih", 0., 254., float(cfg["extract"]["threshold"]), disabled=busy)
        expert = st.text_area("JSON konfigurasi lengkap (opsional)", "", height=120, disabled=busy)
        if st.button("Gunakan JSON", disabled=busy or not expert):
            try:
                candidate = json.loads(expert)
                for section in ["camera", "controller", "capture", "extract", "reconstruction"]:
                    if section not in candidate: raise ValueError(f"Bagian {section} tidak ada")
                write_json(config_file, candidate)
                st.rerun()
            except Exception as e:
                st.error(str(e))
    if st.button("Simpan konfigurasi", disabled=busy):
        write_json(config_file, cfg)
        st.success("Konfigurasi disimpan")
    with st.expander("Lihat konfigurasi aktif"):
        st.json(cfg)


@st.fragment(run_every=.7)
def job_status():
    info = job.snapshot()
    st.progress(float(info["fraction"]), text=info["message"])
    if info["running"]:
        st.session_state["was_running"] = True
        if info.get("mode") == "manual_laser":
            job.touch(operator_id)
            ready = info["fraction"] >= 1 and not job.cancel.is_set()
            if st.session_state.get("manual_ready", False) != ready:
                st.session_state["manual_ready"] = ready
                st.rerun()
            st.info("Mode laser manual aktif. Motor, scan, dan kalibrasi dikunci. Gunakan preview pengaturan di Uji perangkat.")
            if st.button("Laser OFF / Akhiri mode manual", key="stop_manual_laser"):
                job.cancel.set()
        elif st.button("Hentikan setelah langkah/pasangan aktif", key="stop_job"):
            job.cancel.set()
    else:
        if st.session_state.get("was_running"):
            st.session_state["was_running"] = False
            st.rerun()
        if info["error"]:
            st.error(info["error"])
            with st.expander("Detail kesalahan"):
                st.code(info.get("traceback", ""))
        elif info["result"] is not None:
            if isinstance(info["result"], (str, int, float)):
                st.success(str(info["result"]))
            else:
                with st.expander("Hasil pekerjaan terakhir"):
                    st.json(info["result"])


job_status()
page = st.radio("Halaman", ["Perangkat & Kalibrasi", "Scan", "Proses & Hasil", "Perbandingan"], horizontal=True)


# Scanner3D mouse ROI update v1
if page in ("Scan", "Proses & Hasil"):
    from laser_scanner.roi_editor import render_roi_editor
    render_roi_editor(ROOT, cfg, config_file, busy, launch)

if page == "Perangkat & Kalibrasi":
    st.subheader("Uji perangkat")
    st.caption("Tutup guvcview sebelum kamera digunakan aplikasi ini. Pembukaan serial biasanya mereset Uno; tidak ada gerakan otomatis saat boot.")
    def device_test(config):
        from laser_scanner.controller import Controller
        with Controller(config["controller"]) as ctl:
            return ctl.status()
    def motor_test(config):
        from laser_scanner.controller import Controller
        with Controller(config["controller"]) as ctl:
            return {"pulse_position": ctl.move(8), "note": "8 pulsa = 1,8 derajat hanya jika driver benar-benar 1/8"}
    cols = st.columns(2)
    if cols[0].button("Baca status Arduino", disabled=busy): launch(device_test, copy.deepcopy(cfg))
    if cols[1].button("Uji gerak +1,8° / 8 pulsa", disabled=busy): launch(motor_test, copy.deepcopy(cfg))

    from laser_scanner.manual_laser import hold_laser, turn_laser_off, capture_alignment_preview
    st.subheader("Laser manual · pengaturan posisi")
    st.caption("Laser tetap ON selama mode manual dan halaman pengendali terhubung. OFF menghentikan mode dan melepas port Arduino. Firmware tetap memakai watchdog 15 detik.")
    laser_cols = st.columns(2)
    if laser_cols[0].button("Laser ON · atur posisi", disabled=busy):
        launch(hold_laser, copy.deepcopy(cfg), lambda owner=operator_id, manager=job: manager.ui_alive(owner),
               cancellable=True, mode="manual_laser", owner=operator_id)
    if laser_cols[1].button("Laser OFF", disabled=busy and not manual_active):
        if manual_active:
            job.cancel.set()
            st.rerun()
        else:
            launch(turn_laser_off, copy.deepcopy(cfg))
    if manual_active:
        st.write("Arahkan garis ke objek atau papan matte; hindari mata dan pantulan mengilap. Setelah posisi siap, matikan mode manual sebelum kalibrasi atau scan.")
    if st.button("Ambil preview saat laser ON", disabled=not manual_owner or job_info["fraction"] < 1):
        camera_lock = get_alignment_camera_lock()
        if not camera_lock.acquire(blocking=False):
            st.error("Preview kamera masih digunakan. Tunggu foto sebelumnya selesai.")
        else:
            try:
                with st.spinner("Mengambil satu foto pengaturan; laser tetap ON..."):
                    st.session_state["alignment_preview"] = capture_alignment_preview(copy.deepcopy(cfg), ROOT/"data/alignment_preview")
            except Exception as e:
                st.error(str(e))
            finally:
                camera_lock.release()
    if st.session_state.get("alignment_preview"):
        preview = Path(st.session_state["alignment_preview"])
        if preview.is_file():
            st.image(str(preview), caption="Preview pengaturan terakhir · bukan data kalibrasi", width=700)
    st.caption("Preview mengambil satu foto, bukan video langsung. Tutup guvcview untuk preview ini; guvcview boleh dipakai saat laser manual ON jika tidak mengambil preview di sini.")

    st.subheader("Kalibrasi bertahap")
    a, b, c = st.columns(3)
    board = {"cols": a.number_input("Sudut internal horizontal", 3, 30, 9, disabled=busy),
             "rows": b.number_input("Sudut internal vertikal", 3, 30, 6, disabled=busy),
             "square_mm": c.number_input("Sisi kotak aktual (mm)", .1, 100., 20., disabled=busy)}
    st.caption("Nilai checkerboard di atas hanya contoh. Ukur target yang benar-benar digunakan; tempelkan rata pada papan kaku.")
    camera_file = st.text_input("Hasil kalibrasi kamera", str(ROOT/"data/camera.json"), disabled=busy)
    step = st.selectbox("Tahap", ["1 · Kamera / Zhang", "2 · Bidang laser", "3 · Sumbu putar", "4 · Gabungkan kalibrasi"], disabled=busy)
    if step.startswith("1"):
        folder = st.text_input("Folder foto checkerboard", str(ROOT/"data/camera_poses"), disabled=busy)
        st.write("Laser padam. Ambil 15–25 foto dari pose, posisi, dan kemiringan berbeda; kamera dan lensanya tetap.")
        from laser_scanner.setup_capture import camera_snapshot
        from laser_scanner.calibration import calibrate_camera
        if st.button("Ambil preview / foto checkerboard", disabled=busy): launch(camera_snapshot, copy.deepcopy(cfg), folder)
        if st.button("Hitung kalibrasi kamera", disabled=busy): launch(calibrate_camera, sorted(Path(folder).glob("*.png")), board, camera_file)
        images = sorted(Path(folder).glob("*.png"))
        st.caption(f"Foto tersedia: {len(images)}")
        if images: st.image(str(images[-1]), caption="Foto terakhir", width=700)
    elif step.startswith("2"):
        from laser_scanner.setup_capture import laser_sample
        from laser_scanner.calibration import calibrate_laser
        folder = st.text_input("Folder pose bidang laser", str(ROOT/"data/laser_poses"), disabled=busy)
        output = st.text_input("Hasil bidang laser", str(ROOT/"data/laser.json"), disabled=busy)
        st.write("Pegang/letakkan papan pada pose baru, lalu diamkan. Laser harus mengenai bagian berpola. Ambil minimal 3 pose berbeda; disarankan 8–15 dengan cakupan kedalaman bervariasi.")
        if st.button("Ambil satu pasangan ON/OFF", disabled=busy): launch(laser_sample, copy.deepcopy(cfg), folder)
        # Kalibrasi laser menggunakan seluruh frame, terpisah dari ROI objek.
        laser_threshold = st.number_input("Threshold kalibrasi laser (terpisah dari objek)", 0., 254., 50., disabled=busy)
        st.caption("ROI objek tidak dipakai untuk kalibrasi laser; area checkerboard tetap ditentukan dari sudut papan.")
        if st.button("Hitung bidang laser", disabled=busy): launch(calibrate_laser, folder, camera_file, board, output, dict(cfg["extract"], roi=None, threshold=laser_threshold))
    elif step.startswith("3"):
        from laser_scanner.setup_capture import axis_sequence
        from laser_scanner.calibration import calibrate_axis
        folder = st.text_input("Folder pose sumbu (harus baru saat capture)", str(ROOT/"data/axis_poses"), disabled=busy)
        output = st.text_input("Hasil sumbu putar", str(ROOT/"data/axis.json"), disabled=busy)
        st.write("Pasang checkerboard secara kaku pada turntable. Urutan mengambil 9 pose berjarak 9°, total rentang 72°. Atur orientasi awal agar seluruh pola terlihat di semua pose; jangan memindahkan papan terhadap platter.")
        if st.button("Ambil urutan pose sumbu", disabled=busy): launch(axis_sequence, copy.deepcopy(cfg), folder, cancellable=True)
        if st.button("Hitung sumbu putar", disabled=busy): launch(calibrate_axis, folder, camera_file, board, output)
    else:
        from laser_scanner.calibration import combine
        laser = st.text_input("Berkas bidang laser", str(ROOT/"data/laser.json"), disabled=busy)
        axis = st.text_input("Berkas sumbu", str(ROOT/"data/axis.json"), disabled=busy)
        output = st.text_input("Berkas kalibrasi gabungan", str(ROOT/"data/calibration.json"), disabled=busy)
        sign = st.selectbox("Arah +Z tabel terhadap arah sumbu motor", [1, -1], disabled=busy)
        shift = st.number_input("Pergeseran origin sepanjang +Z tabel (mm)", value=0., disabled=busy)
        st.caption("Sumbu putar belum menentukan tinggi permukaan platter. Batas tinggi dinonaktifkan sampai origin ditetapkan dari referensi terukur. Lihat README untuk arah sumbu/origin.")
        if st.button("Gabungkan", disabled=busy): launch(combine, camera_file, laser, axis, output, shift, sign)

elif page == "Scan":
    from laser_scanner.acquisition import acquire
    st.subheader("Akuisisi objek")
    st.write("200 posisi: 0° sampai 358,2°, masing-masing ON/OFF. Tidak ada foto duplikat di 360° dan tidak ada gerak kembali otomatis.")
    folder = st.text_input("Folder sesi baru", stamped("scan"), disabled=busy)
    st.caption("Posisi sekarang menjadi 0° relatif. Motor mempertahankan posisi saat pasangan ON/OFF diambil.")
    if st.button("Mulai scan", type="primary", disabled=busy): launch(acquire, copy.deepcopy(cfg), folder, cancellable=True)
    st.info("Tombol hentikan menyelesaikan langkah/pasangan aktif dahulu; bukan tombol emergency stop perangkat keras.")

elif page == "Proses & Hasil":
    from laser_scanner.pipeline import process
    from laser_scanner.dataset import load_pair
    from laser_scanner.methods import extract
    from laser_scanner.reconstruction import make_mesh
    st.subheader("Pengolahan dataset")
    dataset = st.text_input("Folder dataset", str(ROOT/"data/scan"), disabled=busy)
    calibration_choices = {
        "Berkas sendiri / kalibrasi final": ROOT/"data/calibration.json",
        "Uji manual v3 · kompensasi empiris, belum tervalidasi": ROOT/"calibrations/calibration_v3_manual_test.json",
        "Uji v3 · hasil pengukuran awal": ROOT/"calibrations/calibration_v3_test.json",
        "POC v2 · arsip uji": ROOT/"calibrations/calibration_poc_v2.json",
    }
    calibration_choice = st.selectbox("Pilihan kalibrasi", list(calibration_choices), disabled=busy)
    calibration = st.text_input("Kalibrasi gabungan (kosongkan untuk ekstraksi 2D saja)", str(calibration_choices[calibration_choice]), key=f"calibration_path_{calibration_choice}", disabled=busy)
    if calibration.strip() and Path(calibration).is_file():
        try:
            selected_calibration = read_json(calibration)
            if selected_calibration.get("manual_adjustment") or "empirical" in str(selected_calibration.get("calibration_status", "")):
                st.warning("Kalibrasi manual ini disesuaikan terhadap satu objek acuan. Akurasi pada objek baru belum terbukti; bandingkan dengan dimensi terukur tanpa menyesuaikan ulang parameter.")
        except (OSError, ValueError) as exc:
            st.error(f"Kalibrasi tidak dapat dibaca: {exc}")
    methods = st.multiselect("Metode", ["GGM", "IGGM", "ABGGM"], default=["GGM", "IGGM", "ABGGM"], disabled=busy)
    output = st.text_input("Folder hasil baru", stamped("result"), disabled=busy)
    partial = st.checkbox("Izinkan dataset parsial untuk pengujian", disabled=busy)
    if st.button("Proses dataset", type="primary", disabled=busy or not methods):
        launch(process, dataset, output, copy.deepcopy(cfg), methods, calibration.strip() or None, partial, cancellable=True)
    with st.expander("Periksa satu pasangan gambar dan pusat laser"):
        index = st.number_input("Indeks view", min_value=0, value=0)
        method = st.selectbox("Metode preview", ["GGM", "IGGM", "ABGGM"])
        if st.button("Tampilkan pasangan", disabled=busy):
            try:
                manifest = read_json(Path(dataset)/"manifest.json")
                view = next(v for v in manifest["views"] if v["index"] == index)
                on, off = load_pair(dataset, view)
                D = difference(on, off, cfg["extract"])
                result = extract(D, method, cfg["extract"])
                panels = st.columns(3)
                for panel, img, label in zip(panels, [on, off, np.clip(D,0,255).astype(np.uint8)], ["ON", "OFF", "Selisih"]):
                    panel.image(img, caption=label, clamp=True)
                overlay = cv2.cvtColor(np.clip(D,0,255).astype(np.uint8), cv2.COLOR_GRAY2RGB)
                for p, flag in zip(result.points, result.interpolated):
                    cv2.circle(overlay, tuple(np.round(p).astype(int)), 1, (255,150,0) if flag else (0,255,0), -1)
                st.image(overlay, caption=f"{method}: {len(result.points)} pusat; hijau=ekstraksi, jingga=interpolasi")
                st.caption("Marker tampilan dibulatkan ke piksel; koordinat yang disimpan tetap subpiksel.")
            except Exception as e: st.error(str(e))
    st.subheader("Lihat point cloud / buat mesh")
    result_folder = st.text_input("Folder hasil metode", str(ROOT/"data/result/GGM"))
    if st.button("Tampilkan point cloud", disabled=busy):
        try:
            points = np.load(Path(result_folder)/"cloud_filtered.npy")
            preview = points[::max(1, int(np.ceil(len(points)/30000)))]
            fig = go.Figure(go.Scatter3d(x=preview[:,0],y=preview[:,1],z=preview[:,2],mode="markers",marker={"size":1.5,"color":preview[:,2],"colorscale":"Viridis"}))
            fig.update_layout(scene={"aspectmode":"data","xaxis_title":"X (mm)","yaxis_title":"Y (mm)","zaxis_title":"Z (mm)"},height=550,margin={"l":0,"r":0,"t":0,"b":0})
            st.plotly_chart(fig, use_container_width=True)
            st.caption(f"Preview {len(preview):,} dari {len(points):,} titik; berkas ekspor tetap penuh.")
            ply = Path(result_folder)/"cloud_filtered.ply"
            st.download_button("Unduh PLY", ply.read_bytes(), file_name=ply.name)
        except Exception as e: st.error(str(e))
    mesh_method = st.selectbox("Rekonstruksi permukaan", ["poisson", "ball_pivoting"])
    mesh_format = st.selectbox("Format mesh", ["ply", "stl", "obj"])
    radius = st.number_input("Radius dasar mesh (mm)", min_value=.1, value=1.)
    depth = st.slider("Poisson depth", 5, 10, 8)
    def mesh_job(folder, method, extension, radius, depth):
        points = np.load(Path(folder)/"cloud_filtered.npy")
        target = Path(folder)/f"mesh_{method}.{extension}"
        if target.exists(): raise FileExistsError("Mesh sudah ada; pindahkan/ubah nama hasil dahulu.")
        return make_mesh(points, target, method, depth, radius)
    if st.button("Buat mesh", disabled=busy): launch(mesh_job, result_folder, mesh_method, mesh_format, radius, depth)
    mesh_path = Path(result_folder)/f"mesh_{mesh_method}.{mesh_format}"
    if mesh_path.is_file(): st.download_button("Unduh mesh", mesh_path.read_bytes(), file_name=mesh_path.name)
else:
    from laser_scanner.benchmark import benchmark
    st.subheader("Perbandingan metode")
    folder = st.text_input("Folder hasil processing", str(ROOT/"data/result"))
    if st.button("Buka ringkasan", disabled=busy):
        try:
            run = read_json(Path(folder)/"run.json")
            st.dataframe(pd.DataFrame(run["results"]), hide_index=True)
            csv_file = Path(folder)/"per_view.csv"
            if csv_file.exists():
                frame = pd.read_csv(csv_file)
                st.line_chart(frame.pivot(index="view",columns="method",values="extraction_seconds"))
                st.download_button("Unduh metrik per posisi", csv_file.read_bytes(), file_name="per_view.csv")
        except Exception as e: st.error(str(e))
    st.caption("Waktu dan jumlah titik bukan ukuran akurasi. Evaluasi mm memerlukan dimensi acuan/STL dan pengukuran objek nyata.")
    synthetic_folder = st.text_input("Folder benchmark sintetis baru", stamped("synthetic"))
    st.write("Benchmark sintetis menguji pusat garis yang diketahui. Ini bukan hasil pemindaian atau bukti akurasi fisik alat.")
    if st.button("Jalankan benchmark sintetis", disabled=busy): launch(benchmark, synthetic_folder, copy.deepcopy(cfg["extract"]))
