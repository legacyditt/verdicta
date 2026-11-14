import json
import subprocess
import os

def build_all_22_lowfi_wireframes():
    commands = []

    def add_cmd(cmd, params, as_id=None):
        entry = {"command": cmd, "params": params}
        if as_id:
            entry["as"] = as_id
        commands.append(entry)

    def add_rect(parent_ref, x, y, w, h, fill="#FFFFFF", stroke=None, stroke_w=1, radius=0):
        props = {"fill": fill}
        if stroke:
            props["stroke"] = stroke
            props["strokeWeight"] = stroke_w
        if radius:
            props["cornerRadius"] = radius
        add_cmd("node.create", {
            "type": "rectangle",
            "parent": {"$ref": parent_ref},
            "x": x, "y": y, "width": w, "height": h,
            "props": props
        })

    def add_text(parent_ref, x, y, text, size=14, bold=False, fill="#000000", w=None, align="left", underline=False):
        props = {"fontSize": size, "fill": fill, "textAlign": align}
        if bold:
            props["fontStyle"] = "Bold"
        if underline:
            props["textDecoration"] = "underline"
        params = {
            "type": "text",
            "parent": {"$ref": parent_ref},
            "x": x, "y": y,
            "text": text,
            "props": props
        }
        if w:
            params["width"] = w
        add_cmd("node.create", params)

    def add_button(parent_ref, x, y, w, h, text, primary=True, text_size=12):
        fill = "#374151" if primary else "#FFFFFF"
        text_fill = "#FFFFFF" if primary else "#000000"
        stroke = "#000000"
        add_rect(parent_ref, x, y, w, h, fill=fill, stroke=stroke, stroke_w=1.5, radius=4)
        add_text(parent_ref, x, y + (h - text_size)//2 - 1, text, size=text_size, bold=True, fill=text_fill, w=w, align="center")

    def add_badge(parent_ref, x, y, w, h, text, status="default"):
        fill = "#D1D5DB" if status == "selesai" else "#FFFFFF"
        stroke = "#000000"
        add_rect(parent_ref, x, y, w, h, fill=fill, stroke=stroke, stroke_w=1.5, radius=4)
        add_text(parent_ref, x, y + (h - 11)//2 - 1, text, size=11, bold=True, fill="#000000", w=w, align="center")

    def add_browser_bar(parent_ref, url):
        # Top browser window frame (44px) matching reference
        add_rect(parent_ref, 0, 0, 1440, 44, fill="#D1D5DB", stroke="#000000", stroke_w=1.5)
        # Browser controls: < > × ↻
        add_text(parent_ref, 24, 12, "<  >  ×  ↻", size=15, bold=True, fill="#000000")
        # Address bar with rounded corners
        add_rect(parent_ref, 140, 7, 900, 30, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=15)
        add_text(parent_ref, 160, 14, url, size=12, fill="#374151")

    def add_navbar(parent_ref, brand, nav_items, active_nav, right_type="user"):
        # Navbar (56px) from y=44 to 100
        add_rect(parent_ref, 0, 44, 1440, 56, fill="#FFFFFF", stroke="#000000", stroke_w=1.5)
        # Brand
        add_text(parent_ref, 60, 62, brand, size=18, bold=True, fill="#000000")
        
        curr_x = 240
        for name, w in nav_items:
            is_active = (name == active_nav)
            if is_active:
                # Active pill highlight matching reference Image 1 & 2
                add_rect(parent_ref, curr_x - 10, 54, w + 20, 36, fill="#D1D5DB", stroke="#000000", stroke_w=1.5, radius=6)
                add_text(parent_ref, curr_x - 10, 63, name, size=13, bold=True, fill="#000000", w=w+20, align="center")
            else:
                add_text(parent_ref, curr_x, 63, name, size=13, bold=True, fill="#000000", underline=True)
            curr_x += w + 30

        # Right side avatar / button
        if right_type == "user":
            add_cmd("node.create", {
                "type": "ellipse",
                "parent": {"$ref": parent_ref},
                "x": 1340, "y": 56, "width": 32, "height": 32,
                "props": {"fill": "#FFFFFF", "stroke": "#000000", "strokeWeight": 1.5, "cornerRadius": 16}
            })
            add_text(parent_ref, 1340, 64, "👤", size=14, w=32, align="center")
        elif right_type == "admin":
            add_badge(parent_ref, 1260, 58, 65, 26, "ADMIN", status="selesai")
            add_cmd("node.create", {
                "type": "ellipse",
                "parent": {"$ref": parent_ref},
                "x": 1340, "y": 56, "width": 32, "height": 32,
                "props": {"fill": "#FFFFFF", "stroke": "#000000", "strokeWeight": 1.5, "cornerRadius": 16}
            })
            add_text(parent_ref, 1340, 64, "👤", size=14, w=32, align="center")
        elif right_type == "public":
            add_button(parent_ref, 1260, 54, 110, 34, "Masuk", primary=False)

    def add_footer(parent_ref):
        # Footer solid gray bar matching reference
        add_rect(parent_ref, 0, 900, 1440, 60, fill="#D1D5DB", stroke="#000000", stroke_w=1.5)
        add_text(parent_ref, 60, 922, "Verdicta • © 2026 Verdicta • Sistem Pakar Analisis Pertimbangan Pemidanaan (UU No. 1/2023)", size=12, fill="#000000")

    def add_placeholder_lines(parent_ref, x, y, count=3, w=600, gap=16):
        for i in range(count):
            line_w = w if i < count - 1 else int(w * 0.65)
            add_rect(parent_ref, x, y + i * gap, line_w, 8, fill="#D1D5DB", radius=4)

    def add_wireframe_table(parent_ref, x, y, w, h, col_defs, sample_cells, skeleton_rows=5):
        # Outer border
        add_rect(parent_ref, x, y, w, h, fill="#FFFFFF", stroke="#000000", stroke_w=1.5)
        # Header row
        header_h = 42
        add_rect(parent_ref, x, y, w, header_h, fill="#D1D5DB", stroke="#000000", stroke_w=1.5)
        
        # Vertical dividers & column headers
        col_x = x
        for cname, cw in col_defs:
            add_text(parent_ref, col_x, y + 14, cname, size=12, bold=True, fill="#000000", w=cw, align="center")
            col_x += cw
            if col_x < x + w:
                add_rect(parent_ref, col_x, y, 1, h, fill="#000000")

        # Row 1: 1 realistic example row
        row_h = 52
        row_y = y + header_h
        add_rect(parent_ref, x, row_y + row_h, w, 1, fill="#000000")
        
        # Populate sample cells
        col_x = x
        for i, val in enumerate(sample_cells):
            cw = col_defs[i][1]
            if isinstance(val, tuple) and val[0] == "badge":
                bw = max(85, len(val[1]) * 8 + 20)
                add_badge(parent_ref, col_x + (cw - bw)//2, row_y + 12, bw, 26, val[1], status=val[2])
            elif isinstance(val, tuple) and val[0] == "button":
                add_button(parent_ref, col_x + (cw - 90)//2, row_y + 11, 90, 28, val[1], primary=val[2], text_size=11)
            else:
                add_text(parent_ref, col_x + 10, row_y + 18, str(val), size=12, bold=False, fill="#000000", w=cw-20)
            col_x += cw

        # Rows 2..N: alternating gray and white skeleton rows matching reference Image 1
        for r in range(skeleton_rows):
            s_y = row_y + (r + 1) * row_h
            if s_y + row_h > y + h:
                break
            add_rect(parent_ref, x, s_y + row_h, w, 1, fill="#000000")
            # Alternating fill: odd = #E5E7EB, even = #FFFFFF
            fill_col = "#E5E7EB" if r % 2 == 0 else "#FFFFFF"
            add_rect(parent_ref, x + 1, s_y + 1, w - 2, row_h - 2, fill=fill_col)
            # Re-draw vertical column lines
            cx = x
            for _, cw in col_defs[:-1]:
                cx += cw
                add_rect(parent_ref, cx, s_y, 1, row_h, fill="#000000")

    # =========================================================================
    # ROW 1: USER INTERFACE 1 - 4 (y = 0)
    # =========================================================================

    # Screen 1 — Dashboard
    add_cmd("node.create", {
        "type": "frame", "name": "Screen 1 — Dashboard",
        "x": 0, "y": 0, "width": 1440, "height": 960,
        "props": {"fill": "#FFFFFF", "stroke": "#000000", "strokeWeight": 1.5, "clip": True}
    }, as_id="s1_root")
    add_browser_bar("s1_root", "https://www.verdicta.id/dashboard")
    user_nav = [("Dashboard", 70), ("Unggah Dokumen", 120), ("Riwayat Analisis", 120), ("Profil", 60)]
    add_navbar("s1_root", "Verdicta", user_nav, "Dashboard", "user")

    add_text("s1_root", 60, 130, "Selamat Datang, Delano Manafe", size=26, bold=True)
    add_text("s1_root", 60, 168, "Kelola dan pantau analisis dokumen putusan Anda.", size=13, fill="#4B5563")
    add_button("s1_root", 1200, 135, 180, 42, "Mulai Analisis  →", primary=True)

    # 3 Summary Cards (Low-Fi)
    cards_s1 = [
        (60, "Total Dokumen Putusan", "24"),
        (513, "Total Analisis", "18"),
        (966, "Analisis Terakhir", "No. 78/Pid.Sus/2024")
    ]
    for cx, ctitle, cval in cards_s1:
        add_rect("s1_root", cx, 215, 413, 105, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
        add_text("s1_root", cx + 24, 235, ctitle, size=13, bold=True)
        if len(cval) <= 4:
            add_text("s1_root", cx + 24, 260, cval, size=24, bold=True)
            add_rect("s1_root", cx + 180, 268, 200, 8, fill="#D1D5DB", radius=4)
        else:
            add_text("s1_root", cx + 24, 264, cval, size=18, bold=True)

    # Table: Aktivitas Analisis Terbaru (1 sample row + skeleton rows)
    add_text("s1_root", 60, 350, "Aktivitas Analisis Terbaru", size=18, bold=True)
    table_s1_cols = [
        ("No.", 60),
        ("Nomor Putusan", 380),
        ("Tanggal Analisis", 300),
        ("Status", 280),
        ("Aksi", 300)
    ]
    sample_s1 = ["1", "Putusan No. 78/Pid.Sus/2024/PN Jkt.Pst", "14 Nov 2026", ("badge", "Selesai", "selesai"), ("button", "Lihat Hasil", True)]
    add_wireframe_table("s1_root", 60, 390, 1320, 470, table_s1_cols, sample_s1, skeleton_rows=7)
    add_footer("s1_root")

    # Screen 2 — Unggah Dokumen Putusan
    add_cmd("node.create", {
        "type": "frame", "name": "Screen 2 — Unggah Dokumen Putusan",
        "x": 1600, "y": 0, "width": 1440, "height": 960,
        "props": {"fill": "#FFFFFF", "stroke": "#000000", "strokeWeight": 1.5, "clip": True}
    }, as_id="s2_root")
    add_browser_bar("s2_root", "https://www.verdicta.id/unggah")
    add_navbar("s2_root", "Verdicta", user_nav, "Unggah Dokumen", "user")

    add_text("s2_root", 60, 130, "Unggah Dokumen Putusan", size=26, bold=True)
    add_text("s2_root", 60, 168, "Petunjuk: Unggah berkas salinan putusan pengadilan dalam format PDF atau DOCX.", size=13, fill="#4B5563")

    # Large Dropzone Box
    add_rect("s2_root", 60, 215, 840, 280, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_cmd("node.create", {
        "type": "ellipse", "parent": {"$ref": "s2_root"},
        "x": 450, "y": 255, "width": 60, "height": 60,
        "props": {"fill": "#E5E7EB", "stroke": "#000000", "strokeWeight": 1.5, "cornerRadius": 30}
    })
    add_text("s2_root", 450, 272, "⬆", size=22, bold=True, w=60, align="center")
    add_text("s2_root", 60, 335, "Pilih atau seret dokumen ke area ini", size=16, bold=True, w=840, align="center")
    add_text("s2_root", 60, 365, "Format: PDF dan DOCX", size=12, fill="#4B5563", w=840, align="center")
    add_button("s2_root", 410, 405, 140, 38, "Pilih Berkas", primary=False)

    # Example Uploaded File Info
    add_text("s2_root", 60, 525, "Informasi Berkas Terunggah", size=16, bold=True)
    add_rect("s2_root", 60, 555, 840, 75, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_rect("s2_root", 84, 572, 40, 42, fill="#D1D5DB", stroke="#000000", stroke_w=1.5, radius=2)
    add_text("s2_root", 84, 585, "DOC", size=10, bold=True, w=40, align="center")
    add_text("s2_root", 145, 575, "Putusan_No_78_Pid_Sus_2024_PN_Jkt_Pst.pdf", size=13, bold=True)
    add_rect("s2_root", 145, 600, 350, 8, fill="#D1D5DB", radius=4)
    add_button("s2_root", 750, 575, 120, 34, "Ganti Berkas", primary=False)

    # Right Column: Petunjuk (Skeleton lines)
    add_rect("s2_root", 930, 215, 450, 415, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("s2_root", 960, 245, "Petunjuk Pengunggahan", size=16, bold=True)
    add_placeholder_lines("s2_root", 960, 285, count=4, w=380, gap=18)
    add_text("s2_root", 960, 385, "Ketentuan Dokumen", size=14, bold=True)
    add_placeholder_lines("s2_root", 960, 420, count=4, w=380, gap=18)
    add_text("s2_root", 960, 520, "Keamanan Data", size=14, bold=True)
    add_placeholder_lines("s2_root", 960, 555, count=3, w=380, gap=18)

    add_button("s2_root", 60, 665, 260, 44, "Unggah dan Proses Dokumen  →", primary=True)
    add_footer("s2_root")

    # Screen 3 — Validasi Fakta Putusan
    add_cmd("node.create", {
        "type": "frame", "name": "Screen 3 — Validasi Fakta Putusan",
        "x": 3200, "y": 0, "width": 1440, "height": 960,
        "props": {"fill": "#FFFFFF", "stroke": "#000000", "strokeWeight": 1.5, "clip": True}
    }, as_id="s3_root")
    add_browser_bar("s3_root", "https://www.verdicta.id/validasi")
    add_navbar("s3_root", "Verdicta", user_nav, "Unggah Dokumen", "user")

    add_text("s3_root", 60, 130, "Validasi Fakta Putusan", size=26, bold=True)
    add_text("s3_root", 60, 168, "Pengguna memeriksa dan memvalidasi fakta hasil ekstraksi.", size=13, fill="#4B5563")

    # Info Bar Putusan
    add_rect("s3_root", 60, 205, 1320, 40, fill="#E5E7EB", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("s3_root", 84, 218, "Dokumen: Putusan No. 78/Pid.Sus/2024/PN Jkt.Pst", size=12, bold=True)
    add_text("s3_root", 600, 218, "Terdakwa: Inisial R.A.", size=12)
    add_text("s3_root", 1150, 218, "Total: 5 Fakta Kandidat", size=12, bold=True)

    table_s3_cols = [
        ("No.", 60),
        ("Fakta Hasil Ekstraksi", 580),
        ("Halaman", 120),
        ("Bagian Dokumen", 220),
        ("Status", 160),
        ("Aksi", 180)
    ]
    sample_s3 = ["1", "Terdakwa mengakui terus terang perbuatannya di depan persidangan dan menyesali perbuatannya.", "Hlm. 14", "Keterangan Terdakwa", ("badge", "Konfirmasi", "selesai"), ("button", "Edit", False)]
    add_wireframe_table("s3_root", 60, 265, 1320, 500, table_s3_cols, sample_s3, skeleton_rows=8)

    add_button("s3_root", 60, 795, 160, 42, "Tambah Fakta", primary=False)
    add_button("s3_root", 1080, 795, 300, 44, "Simpan Validasi dan Lanjutkan  →", primary=True)
    add_footer("s3_root")

    # Screen 4 — Pemetaan Fakta ke Indikator
    add_cmd("node.create", {
        "type": "frame", "name": "Screen 4 — Pemetaan Fakta ke Indikator",
        "x": 4800, "y": 0, "width": 1440, "height": 960,
        "props": {"fill": "#FFFFFF", "stroke": "#000000", "strokeWeight": 1.5, "clip": True}
    }, as_id="s4_root")
    add_browser_bar("s4_root", "https://www.verdicta.id/pemetaan")
    add_navbar("s4_root", "Verdicta", user_nav, "Unggah Dokumen", "user")

    add_text("s4_root", 60, 130, "Pemetaan Fakta ke Indikator", size=26, bold=True)
    add_text("s4_root", 60, 168, "Fakta tervalidasi dipetakan ke indikator Pasal 54 ayat (1) KUHP.", size=13, fill="#4B5563")

    add_rect("s4_root", 60, 205, 1320, 40, fill="#E5E7EB", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("s4_root", 84, 218, "Dokumen: Putusan No. 78/Pid.Sus/2024/PN Jkt.Pst", size=12, bold=True)
    add_text("s4_root", 600, 218, "Metode: Forward Chaining", size=12)
    add_text("s4_root", 1150, 218, "5 Fakta Tervalidasi", size=12, bold=True)

    table_s4_cols = [
        ("No.", 60),
        ("Fakta Tervalidasi", 480),
        ("Kode Indikator", 160),
        ("Nama Indikator", 300),
        ("Keadaan", 160),
        ("Aksi", 160)
    ]
    sample_s4 = ["1", "Terdakwa mengakui terus terang perbuatannya di depan persidangan.", ("badge", "I-U08-01", "selesai"), "Pengakuan dan penyesalan", "U08", ("button", "Ubah", False)]
    add_wireframe_table("s4_root", 60, 265, 1320, 500, table_s4_cols, sample_s4, skeleton_rows=8)

    add_button("s4_root", 1020, 795, 360, 44, "Konfirmasi Pemetaan dan Mulai Analisis  →", primary=True)
    add_footer("s4_root")

    # =========================================================================
    # ROW 2: USER INTERFACE 5 - 8 (y = 1100)
    # =========================================================================

    # Screen 5 — Hasil Analisis Ketercerminan
    add_cmd("node.create", {
        "type": "frame", "name": "Screen 5 — Hasil Analisis Ketercerminan",
        "x": 0, "y": 1100, "width": 1440, "height": 960,
        "props": {"fill": "#FFFFFF", "stroke": "#000000", "strokeWeight": 1.5, "clip": True}
    }, as_id="s5_root")
    add_browser_bar("s5_root", "https://www.verdicta.id/hasil")
    add_navbar("s5_root", "Verdicta", user_nav, "Unggah Dokumen", "user")

    add_text("s5_root", 60, 130, "Hasil Analisis Ketercerminan", size=26, bold=True)
    add_text("s5_root", 60, 168, "Evaluasi pertimbangan pemidanaan hakim terhadap 11 Keadaan Pasal 54 ayat (1) KUHP.", size=13, fill="#4B5563")

    # 3 Summary Cards
    cards_s5 = [
        (60, "Jumlah Tercermin", "5"),
        (513, "Jumlah Tidak Tercermin", "6"),
        (966, "Total Keadaan yang Dianalisis", "11")
    ]
    for cx, ctitle, cval in cards_s5:
        add_rect("s5_root", cx, 205, 413, 85, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
        add_text("s5_root", cx + 24, 222, ctitle, size=13, bold=True)
        add_text("s5_root", cx + 24, 248, cval, size=24, bold=True)
        add_rect("s5_root", cx + 140, 256, 240, 8, fill="#D1D5DB", radius=4)

    # Important note
    add_rect("s5_root", 60, 310, 1320, 36, fill="#E5E7EB", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("s5_root", 80, 322, "Catatan: 'Tidak Tercermin' berarti tidak ditemukan informasi dalam putusan, bukan berarti keadaan tidak ada.", size=11, bold=True)

    # Table of 11 circumstances (1 sample row + skeleton rows)
    table_s5_cols = [
        ("Kode", 100),
        ("Nama Keadaan", 620),
        ("Hasil Analisis", 300),
        ("Aksi", 300)
    ]
    sample_s5 = ["U01", "Kesalahan pembuat tindak pidana", ("badge", "Tidak Tercermin", "default"), ("button", "Lihat Detail", False)]
    add_wireframe_table("s5_root", 60, 365, 1320, 455, table_s5_cols, sample_s5, skeleton_rows=7)

    add_button("s5_root", 60, 840, 180, 40, "Lihat Detail Analisis", primary=False)
    add_button("s5_root", 1220, 840, 160, 40, "Cetak Laporan", primary=True)
    add_footer("s5_root")

    # Screen 6 — Detail Analisis
    add_cmd("node.create", {
        "type": "frame", "name": "Screen 6 — Detail Analisis",
        "x": 1600, "y": 1100, "width": 1440, "height": 960,
        "props": {"fill": "#FFFFFF", "stroke": "#000000", "strokeWeight": 1.5, "clip": True}
    }, as_id="s6_root")
    add_browser_bar("s6_root", "https://www.verdicta.id/detail")
    add_navbar("s6_root", "Verdicta", user_nav, "Unggah Dokumen", "user")

    add_text("s6_root", 60, 125, "Detail Analisis", size=26, bold=True)
    add_button("s6_root", 1180, 125, 200, 36, "Kembali ke Hasil", primary=False)

    # Info Bar
    add_rect("s6_root", 60, 175, 1320, 40, fill="#E5E7EB", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("s6_root", 84, 188, "Putusan No. 78/Pid.Sus/2024/PN Jkt.Pst | Keadaan: U09 (Perilaku Sesudah Perbuatan)", size=12, bold=True)
    add_badge("s6_root", 1240, 182, 120, 26, "Tercermin", status="selesai")

    # 3 Detail Cards with Skeletons
    # Card 1: Fakta Tervalidasi
    add_rect("s6_root", 60, 235, 1320, 160, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("s6_root", 84, 255, "Fakta Tervalidasi Terkait", size=15, bold=True)
    add_text("s6_root", 84, 285, "Contoh: Terdakwa telah menyerahkan uang ganti rugi restitusi Rp 25.000.000 via LPSK.", size=13)
    add_placeholder_lines("s6_root", 84, 320, count=3, w=1200, gap=16)

    # Card 2: Kutipan Putusan & Sumber
    add_rect("s6_root", 60, 415, 1320, 190, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("s6_root", 84, 435, "Kutipan Dokumen Putusan (Halaman 18, Bagian Pertimbangan Hukum)", size=15, bold=True)
    add_rect("s6_root", 84, 465, 1270, 60, fill="#F3F4F6", stroke="#000000", stroke_w=1, radius=4)
    add_text("s6_root", 104, 480, "\"Menimbang, bahwa Terdakwa telah menitipkan uang ganti kerugian...\"", size=12, fill="#374151")
    add_placeholder_lines("s6_root", 84, 545, count=2, w=1200, gap=16)

    # Card 3: Aturan Forward Chaining & Penjelasan
    add_rect("s6_root", 60, 625, 1320, 190, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("s6_root", 84, 645, "Aturan Forward Chaining & Indikator Terpicu (I-U09-02)", size=15, bold=True)
    add_text("s6_root", 84, 675, "Rule R009: IF Fakta F02 == TRUE THEN Indikator I-U09-02 == TRUE THEN U09 == TERCERMIN", size=13, bold=True)
    add_placeholder_lines("s6_root", 84, 715, count=3, w=1200, gap=16)

    add_footer("s6_root")

    # Screen 7 — Riwayat Analisis
    add_cmd("node.create", {
        "type": "frame", "name": "Screen 7 — Riwayat Analisis",
        "x": 3200, "y": 1100, "width": 1440, "height": 960,
        "props": {"fill": "#FFFFFF", "stroke": "#000000", "strokeWeight": 1.5, "clip": True}
    }, as_id="s7_root")
    add_browser_bar("s7_root", "https://www.verdicta.id/riwayat")
    add_navbar("s7_root", "Verdicta", user_nav, "Riwayat Analisis", "user")

    add_text("s7_root", 60, 130, "Riwayat Analisis", size=26, bold=True)
    add_text("s7_root", 60, 168, "Daftar riwayat analisis dokumen putusan.", size=13, fill="#4B5563")

    # Search & Filter
    add_rect("s7_root", 60, 205, 450, 38, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("s7_root", 80, 217, "🔍 Cari Nomor Putusan...", size=12, fill="#9CA3AF")
    add_rect("s7_root", 530, 205, 160, 38, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("s7_root", 550, 217, "Status ▼", size=12, bold=True)

    table_s7_cols = [
        ("No.", 60),
        ("Nomor Putusan", 280),
        ("Nama Dokumen", 280),
        ("Tanggal Putusan", 180),
        ("Tanggal Analisis", 180),
        ("Status", 160),
        ("Aksi", 180)
    ]
    sample_s7 = ["1", "No. 78/Pid.Sus/2024", "Putusan_78.pdf", "12 Okt 2024", "14 Nov 2026", ("badge", "Selesai", "selesai"), ("button", "Lihat Hasil", True)]
    add_wireframe_table("s7_root", 60, 265, 1320, 520, table_s7_cols, sample_s7, skeleton_rows=8)
    add_footer("s7_root")

    # Screen 8 — Profil Pengguna
    add_cmd("node.create", {
        "type": "frame", "name": "Screen 8 — Profil Pengguna",
        "x": 4800, "y": 1100, "width": 1440, "height": 960,
        "props": {"fill": "#FFFFFF", "stroke": "#000000", "strokeWeight": 1.5, "clip": True}
    }, as_id="s8_root")
    add_browser_bar("s8_root", "https://www.verdicta.id/profil")
    add_navbar("s8_root", "Verdicta", user_nav, "Profil", "user")

    add_text("s8_root", 60, 130, "Profil Pengguna", size=26, bold=True)

    # 2 Columns Form: Left Profile Info, Right Change Password
    # Left Card
    add_rect("s8_root", 60, 185, 640, 620, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("s8_root", 90, 215, "Informasi Akun", size=16, bold=True)

    fields_s8 = [
        ("Nama Lengkap", "Delano Manafe"),
        ("Username", "delano_manafe"),
        ("Email", "delano_manafe@email.com")
    ]
    for fi, (flabel, fval) in enumerate(fields_s8):
        fy = 265 + fi * 90
        add_text("s8_root", 90, fy, flabel, size=12, bold=True)
        add_rect("s8_root", 90, fy + 22, 580, 42, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
        add_text("s8_root", 106, fy + 35, fval, size=13)

    # Right Card: Password
    add_rect("s8_root", 740, 185, 640, 620, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("s8_root", 770, 215, "Ubah Kata Sandi", size=16, bold=True)

    pw_s8 = ["Password Lama", "Password Baru", "Konfirmasi Password Baru"]
    for pi, plabel in enumerate(pw_s8):
        py = 265 + pi * 90
        add_text("s8_root", 770, py, plabel, size=12, bold=True)
        add_rect("s8_root", 770, py + 22, 580, 42, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)

    add_button("s8_root", 770, 560, 200, 44, "Simpan Perubahan", primary=True)
    add_footer("s8_root")

    # =========================================================================
    # ROW 3: PUBLIC INTERFACE 1 - 4 (y = 2200)
    # =========================================================================

    public_nav = [("Beranda", 60), ("Tentang", 60), ("Alur Analisis", 90), ("Dasar Hukum", 90)]

    # Public — Home
    add_cmd("node.create", {
        "type": "frame", "name": "Public — Home",
        "x": 0, "y": 2200, "width": 1440, "height": 960,
        "props": {"fill": "#FFFFFF", "stroke": "#000000", "strokeWeight": 1.5, "clip": True}
    }, as_id="p1_root")
    add_browser_bar("p1_root", "https://www.verdicta.id")
    add_navbar("p1_root", "Verdicta", public_nav, "Beranda", "public")

    add_text("p1_root", 240, 310, "Verdicta — Sistem Pakar Analisis\nPertimbangan Pemidanaan", size=36, bold=True, align="center", w=960)
    add_placeholder_lines("p1_root", 370, 420, count=3, w=700, gap=18)
    add_button("p1_root", 630, 510, 180, 46, "Mulai Analisis", primary=True)
    add_footer("p1_root")

    # Public — Tentang
    add_cmd("node.create", {
        "type": "frame", "name": "Public — Tentang",
        "x": 1600, "y": 2200, "width": 1440, "height": 960,
        "props": {"fill": "#FFFFFF", "stroke": "#000000", "strokeWeight": 1.5, "clip": True}
    }, as_id="p2_root")
    add_browser_bar("p2_root", "https://www.verdicta.id/tentang")
    add_navbar("p2_root", "Verdicta", public_nav, "Tentang", "public")

    add_text("p2_root", 60, 130, "Tentang Verdicta", size=26, bold=True)
    # 3 Outline Cards with Skeletons
    add_rect("p2_root", 60, 185, 1320, 180, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("p2_root", 90, 215, "Tujuan Sistem", size=16, bold=True)
    add_placeholder_lines("p2_root", 90, 255, count=4, w=1240, gap=20)

    add_rect("p2_root", 60, 395, 1320, 180, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("p2_root", 90, 425, "Analisis Pertimbangan Pemidanaan", size=16, bold=True)
    add_placeholder_lines("p2_root", 90, 465, count=4, w=1240, gap=20)

    add_rect("p2_root", 60, 605, 1320, 140, fill="#E5E7EB", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("p2_root", 90, 630, "Catatan: Alat Bantu Analisis (Bukan Pengganti Hakim)", size=14, bold=True)
    add_placeholder_lines("p2_root", 90, 665, count=2, w=1240, gap=18)
    add_footer("p2_root")

    # Public — Alur Analisis
    add_cmd("node.create", {
        "type": "frame", "name": "Public — Alur Analisis",
        "x": 3200, "y": 2200, "width": 1440, "height": 960,
        "props": {"fill": "#FFFFFF", "stroke": "#000000", "strokeWeight": 1.5, "clip": True}
    }, as_id="p3_root")
    add_browser_bar("p3_root", "https://www.verdicta.id/alur")
    add_navbar("p3_root", "Verdicta", public_nav, "Alur Analisis", "public")

    add_text("p3_root", 60, 130, "Alur Analisis", size=26, bold=True)
    add_text("p3_root", 60, 168, "Tahapan alur proses inferensi sistem pakar.", size=13, fill="#4B5563")

    steps_p3 = [
        ("1", "Unggah Dokumen\nPutusan"),
        ("2", "Ekstraksi\nInformasi"),
        ("3", "Validasi\nFakta"),
        ("4", "Pemetaan Fakta\nke Indikator"),
        ("5", "Analisis\nForward Chaining"),
        ("6", "Hasil Analisis\nKetercerminan")
    ]
    card_w = 195
    card_h = 280
    gap = 28
    start_x = 60
    card_y = 230

    for i, (s_num, s_title) in enumerate(steps_p3):
        cx = start_x + i * (card_w + gap)
        add_rect("p3_root", cx, card_y, card_w, card_h, fill="#FFFFFF", stroke="#000000", stroke_w=1.5)
        # Number box
        nbg = "#374151" if i == 5 else "#D1D5DB"
        nfg = "#FFFFFF" if i == 5 else "#000000"
        add_rect("p3_root", cx + 20, card_y + 20, 32, 32, fill=nbg, stroke="#000000", stroke_w=1.5)
        add_text("p3_root", cx + 20, card_y + 28, s_num, size=13, bold=True, fill=nfg, w=32, align="center")
        add_text("p3_root", cx + 20, card_y + 70, s_title, size=14, bold=True, w=155)
        # Skeleton lines instead of long text
        add_placeholder_lines("p3_root", cx + 20, card_y + 130, count=4, w=155, gap=16)

        if i < 5:
            add_text("p3_root", cx + card_w + 8, card_y + 140, "→", size=18, bold=True)
    add_footer("p3_root")

    # Public — Dasar Hukum
    add_cmd("node.create", {
        "type": "frame", "name": "Public — Dasar Hukum",
        "x": 4800, "y": 2200, "width": 1440, "height": 960,
        "props": {"fill": "#FFFFFF", "stroke": "#000000", "strokeWeight": 1.5, "clip": True}
    }, as_id="p4_root")
    add_browser_bar("p4_root", "https://www.verdicta.id/dasar-hukum")
    add_navbar("p4_root", "Verdicta", public_nav, "Dasar Hukum", "public")

    add_text("p4_root", 60, 130, "Dasar Hukum: Pasal 54 Ayat (1) UU No. 1 Tahun 2023", size=26, bold=True)
    add_text("p4_root", 60, 168, "11 Keadaan yang dipertimbangkan dalam penjatuhan pidana.", size=13, fill="#4B5563")

    circs_p4 = [
        ("U01", "Huruf a: Kesalahan pembuat"),
        ("U02", "Huruf b: Motif & tujuan"),
        ("U03", "Huruf c: Sikap batin saat perbuatan"),
        ("U04", "Huruf d: Riwayat hidup & sosial"),
        ("U05", "Huruf e: Sikap & tindakan sesudah"),
        ("U06", "Huruf f: Pengaruh pidana"),
        ("U07", "Huruf g: Pandangan masyarakat"),
        ("U08", "Huruf h: Riwayat kelakuan"),
        ("U09", "Huruf i: Perilaku sesudah & restitusi"),
        ("U10", "Huruf j: Dampak terhadap korban"),
        ("U11", "Huruf k: Pemaafan korban/keluarga")
    ]
    for idx, (ckode, ctitle) in enumerate(circs_p4):
        col = 0 if idx < 6 else 1
        row = idx if col == 0 else (idx - 6)
        bx = 60 if col == 0 else 740
        by = 205 + row * 105
        add_rect("p4_root", bx, by, 640, 92, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
        add_badge("p4_root", bx + 18, by + 16, 52, 24, ckode, status="selesai")
        add_text("p4_root", bx + 80, by + 18, ctitle, size=13, bold=True, w=530)
        # Skeleton description
        add_placeholder_lines("p4_root", bx + 18, by + 50, count=2, w=600, gap=14)
    add_footer("p4_root")

    # =========================================================================
    # ROW 4: PUBLIC INTERFACE 5 - 6 (y = 3300)
    # =========================================================================

    # Public — Login
    add_cmd("node.create", {
        "type": "frame", "name": "Public — Login",
        "x": 0, "y": 3300, "width": 1440, "height": 960,
        "props": {"fill": "#FFFFFF", "stroke": "#000000", "strokeWeight": 1.5, "clip": True}
    }, as_id="p5_root")
    add_browser_bar("p5_root", "https://www.verdicta.id/login")
    add_navbar("p5_root", "Verdicta", public_nav, "", "public")

    # Centered outlined form box
    add_rect("p5_root", 470, 180, 500, 500, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("p5_root", 470, 230, "Masuk ke Verdicta", size=24, bold=True, align="center", w=500)

    add_text("p5_root", 510, 290, "Email atau Username", size=12, bold=True)
    add_rect("p5_root", 510, 312, 420, 42, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("p5_root", 525, 325, "delano_manafe@email.com", size=13, fill="#9CA3AF")

    add_text("p5_root", 510, 380, "Password", size=12, bold=True)
    add_rect("p5_root", 510, 402, 420, 42, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)

    add_button("p5_root", 510, 480, 420, 44, "Masuk", primary=True)
    add_text("p5_root", 470, 550, "Belum memiliki akun? Daftar", size=13, bold=True, align="center", w=500, underline=True)
    add_footer("p5_root")

    # Public — Registrasi
    add_cmd("node.create", {
        "type": "frame", "name": "Public — Registrasi",
        "x": 1600, "y": 3300, "width": 1440, "height": 960,
        "props": {"fill": "#FFFFFF", "stroke": "#000000", "strokeWeight": 1.5, "clip": True}
    }, as_id="p6_root")
    add_browser_bar("p6_root", "https://www.verdicta.id/registrasi")
    add_navbar("p6_root", "Verdicta", public_nav, "", "public")

    add_rect("p6_root", 450, 140, 540, 650, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("p6_root", 450, 180, "Daftar Akun Verdicta", size=24, bold=True, align="center", w=540)

    reg_fields_p6 = ["Nama Lengkap", "Username", "Email", "Password", "Konfirmasi Password"]
    for rfi, rlabel in enumerate(reg_fields_p6):
        rfy = 230 + rfi * 75
        add_text("p6_root", 490, rfy, rlabel, size=12, bold=True)
        add_rect("p6_root", 490, rfy + 22, 460, 40, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)

    add_button("p6_root", 490, 625, 460, 44, "Daftar", primary=True)
    add_text("p6_root", 450, 690, "Sudah memiliki akun? Masuk", size=13, bold=True, align="center", w=540, underline=True)
    add_footer("p6_root")

    # =========================================================================
    # ROW 5: ADMIN INTERFACE 1 - 4 (y = 4400)
    # =========================================================================

    admin_nav = [
        ("Dashboard", 70),
        ("Manajemen Keadaan", 140),
        ("Manajemen Indikator", 140),
        ("Manajemen Aturan", 130),
        ("Riwayat Analisis", 110),
        ("Rekapitulasi", 85),
        ("Profil", 50)
    ]

    # Admin — Dashboard
    add_cmd("node.create", {
        "type": "frame", "name": "Admin — Dashboard",
        "x": 0, "y": 4400, "width": 1440, "height": 960,
        "props": {"fill": "#FFFFFF", "stroke": "#000000", "strokeWeight": 1.5, "clip": True}
    }, as_id="a1_root")
    add_browser_bar("a1_root", "https://www.verdicta.id/admin")
    add_navbar("a1_root", "Verdicta", admin_nav, "Dashboard", "admin")

    add_text("a1_root", 60, 130, "Selamat Datang, Admin", size=26, bold=True)
    add_text("a1_root", 60, 168, "Kelola basis pengetahuan dan pantau aktivitas analisis Verdicta.", size=13, fill="#4B5563")

    # 4 Summary Cards (Low-Fi)
    admin_cards = [
        (60, "Total Pengguna", "142"),
        (400, "Total Dokumen Putusan", "320"),
        (740, "Total Analisis", "285"),
        (1080, "Total Aturan", "48")
    ]
    for acx, actitle, acval in admin_cards:
        add_rect("a1_root", acx, 205, 300, 95, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
        add_text("a1_root", acx + 20, 222, actitle, size=12, bold=True)
        add_text("a1_root", acx + 20, 248, acval, size=24, bold=True)
        add_rect("a1_root", acx + 100, 256, 170, 8, fill="#D1D5DB", radius=4)

    # Quick Access to Knowledge Base
    add_text("a1_root", 60, 325, "Manajemen Basis Pengetahuan", size=16, bold=True)
    kb_links = [
        (60, "Manajemen Keadaan"),
        (513, "Manajemen Indikator"),
        (966, "Manajemen Aturan")
    ]
    for kbx, kbt in kb_links:
        add_rect("a1_root", kbx, 355, 413, 70, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
        add_text("a1_root", kbx + 20, 372, kbt, size=14, bold=True)
        add_placeholder_lines("a1_root", kbx + 20, 396, count=1, w=360)

    # Activity Table (1 sample row + skeleton)
    add_text("a1_root", 60, 450, "Aktivitas Analisis Terbaru", size=16, bold=True)
    table_a1_cols = [
        ("No.", 60),
        ("Pengguna", 260),
        ("Nomor Putusan", 380),
        ("Tanggal Analisis", 220),
        ("Status", 200),
        ("Aksi", 200)
    ]
    sample_a1 = ["1", "Delano Manafe", "No. 78/Pid.Sus/2024/PN Jkt.Pst", "14 Nov 2026", ("badge", "Selesai", "selesai"), ("button", "Lihat Hasil", True)]
    add_wireframe_table("a1_root", 60, 485, 1320, 385, table_a1_cols, sample_a1, skeleton_rows=6)
    add_footer("a1_root")

    # Admin — Manajemen Keadaan
    add_cmd("node.create", {
        "type": "frame", "name": "Admin — Manajemen Keadaan",
        "x": 1600, "y": 4400, "width": 1440, "height": 960,
        "props": {"fill": "#FFFFFF", "stroke": "#000000", "strokeWeight": 1.5, "clip": True}
    }, as_id="a2_root")
    add_browser_bar("a2_root", "https://www.verdicta.id/admin/keadaan")
    add_navbar("a2_root", "Verdicta", admin_nav, "Manajemen Keadaan", "admin")

    add_text("a2_root", 60, 130, "Manajemen Keadaan", size=26, bold=True)
    add_text("a2_root", 60, 168, "Pengelolaan 11 Keadaan Pasal 54 ayat (1) KUHP.", size=13, fill="#4B5563")
    add_button("a2_root", 1210, 130, 170, 40, "Tambah Keadaan", primary=True)

    # Table on Left (840px), Form on Right (440px)
    table_a2_cols = [
        ("No.", 50),
        ("Kode", 80),
        ("Nama Keadaan", 320),
        ("Deskripsi", 210),
        ("Aksi", 180)
    ]
    sample_a2 = ["1", "U01", "Kesalahan pembuat tindak pidana", "Tingkat culpability pembuat", ("button", "Edit", False)]
    add_wireframe_table("a2_root", 60, 215, 840, 650, table_a2_cols, sample_a2, skeleton_rows=11)

    # Right Form
    add_rect("a2_root", 930, 215, 450, 650, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("a2_root", 960, 245, "Form Keadaan", size=16, bold=True)
    
    add_text("a2_root", 960, 285, "Kode Keadaan", size=12, bold=True)
    add_rect("a2_root", 960, 307, 390, 40, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("a2_root", 975, 320, "U01", size=12, fill="#9CA3AF")

    add_text("a2_root", 960, 365, "Nama Keadaan", size=12, bold=True)
    add_rect("a2_root", 960, 387, 390, 40, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)

    add_text("a2_root", 960, 445, "Deskripsi", size=12, bold=True)
    add_rect("a2_root", 960, 467, 390, 100, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)

    add_button("a2_root", 960, 595, 180, 42, "Batal", primary=False)
    add_button("a2_root", 1170, 595, 180, 42, "Simpan", primary=True)
    add_footer("a2_root")

    # Admin — Manajemen Indikator
    add_cmd("node.create", {
        "type": "frame", "name": "Admin — Manajemen Indikator",
        "x": 3200, "y": 4400, "width": 1440, "height": 960,
        "props": {"fill": "#FFFFFF", "stroke": "#000000", "strokeWeight": 1.5, "clip": True}
    }, as_id="a3_root")
    add_browser_bar("a3_root", "https://www.verdicta.id/admin/indikator")
    add_navbar("a3_root", "Verdicta", admin_nav, "Manajemen Indikator", "admin")

    add_text("a3_root", 60, 130, "Manajemen Indikator", size=26, bold=True)
    add_rect("a3_root", 60, 175, 200, 36, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("a3_root", 75, 187, "Filter: Keadaan ▼", size=12, bold=True)
    add_button("a3_root", 1210, 130, 170, 40, "Tambah Indikator", primary=True)

    table_a3_cols = [
        ("No.", 50),
        ("Kode Indikator", 130),
        ("Nama Indikator", 260),
        ("Keadaan", 120),
        ("Deskripsi", 160),
        ("Aksi", 120)
    ]
    sample_a3 = ["1", "I-U01-01", "Ketiadaan alasan pembenar", "U01", "Pertanggungjawaban penuh", ("button", "Edit", False)]
    add_wireframe_table("a3_root", 60, 225, 840, 640, table_a3_cols, sample_a3, skeleton_rows=11)

    # Right Form
    add_rect("a3_root", 930, 225, 450, 640, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("a3_root", 960, 255, "Form Indikator", size=16, bold=True)

    add_text("a3_root", 960, 295, "Keadaan", size=12, bold=True)
    add_rect("a3_root", 960, 317, 390, 40, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("a3_root", 975, 330, "U01 ▼", size=12, fill="#9CA3AF")

    add_text("a3_root", 960, 375, "Kode Indikator", size=12, bold=True)
    add_rect("a3_root", 960, 397, 390, 40, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("a3_root", 975, 410, "I-U01-01", size=12, fill="#9CA3AF")

    add_text("a3_root", 960, 455, "Nama Indikator", size=12, bold=True)
    add_rect("a3_root", 960, 477, 390, 40, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)

    add_text("a3_root", 960, 535, "Deskripsi", size=12, bold=True)
    add_rect("a3_root", 960, 557, 390, 80, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)

    add_button("a3_root", 960, 660, 180, 42, "Batal", primary=False)
    add_button("a3_root", 1170, 660, 180, 42, "Simpan", primary=True)
    add_footer("a3_root")

    # Admin — Manajemen Aturan
    add_cmd("node.create", {
        "type": "frame", "name": "Admin — Manajemen Aturan",
        "x": 4800, "y": 4400, "width": 1440, "height": 960,
        "props": {"fill": "#FFFFFF", "stroke": "#000000", "strokeWeight": 1.5, "clip": True}
    }, as_id="a4_root")
    add_browser_bar("a4_root", "https://www.verdicta.id/admin/aturan")
    add_navbar("a4_root", "Verdicta", admin_nav, "Manajemen Aturan", "admin")

    add_text("a4_root", 60, 130, "Manajemen Aturan", size=26, bold=True)
    add_text("a4_root", 60, 168, "Aturan IF–THEN Forward Chaining inferensi.", size=13, fill="#4B5563")
    add_button("a4_root", 1210, 130, 170, 40, "Tambah Aturan", primary=True)

    table_a4_cols = [
        ("No.", 50),
        ("Kode", 80),
        ("Kondisi IF", 280),
        ("Kesimpulan THEN", 280),
        ("Aksi", 150)
    ]
    sample_a4 = ["1", "R001", "IF Fakta(Alasan Pemaaf) == TRUE", "THEN Keadaan U01 = TERCERMIN", ("button", "Edit", False)]
    add_wireframe_table("a4_root", 60, 215, 840, 650, table_a4_cols, sample_a4, skeleton_rows=11)

    # Right Form Rule Builder
    add_rect("a4_root", 930, 215, 450, 650, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("a4_root", 960, 245, "Form Aturan (Rule Builder)", size=16, bold=True)

    add_text("a4_root", 960, 290, "Kode Aturan", size=12, bold=True)
    add_rect("a4_root", 960, 312, 390, 40, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("a4_root", 975, 325, "R001", size=12, fill="#9CA3AF")

    add_text("a4_root", 960, 370, "Pilih Indikator (Kondisi IF)", size=12, bold=True)
    add_rect("a4_root", 960, 392, 390, 40, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("a4_root", 975, 405, "I-U01-01 ▼", size=12, fill="#9CA3AF")

    add_text("a4_root", 960, 450, "Kesimpulan THEN", size=12, bold=True)
    add_rect("a4_root", 960, 472, 390, 40, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("a4_root", 975, 485, "U01 = TERCERMIN ▼", size=12, fill="#9CA3AF")

    add_button("a4_root", 960, 560, 180, 42, "Batal", primary=False)
    add_button("a4_root", 1170, 560, 180, 42, "Simpan", primary=True)
    add_footer("a4_root")

    # =========================================================================
    # ROW 6: ADMIN INTERFACE 5 - 8 (y = 5500)
    # =========================================================================

    # Admin — Riwayat Analisis
    add_cmd("node.create", {
        "type": "frame", "name": "Admin — Riwayat Analisis",
        "x": 0, "y": 5500, "width": 1440, "height": 960,
        "props": {"fill": "#FFFFFF", "stroke": "#000000", "strokeWeight": 1.5, "clip": True}
    }, as_id="a5_root")
    add_browser_bar("a5_root", "https://www.verdicta.id/admin/riwayat")
    add_navbar("a5_root", "Verdicta", admin_nav, "Riwayat Analisis", "admin")

    add_text("a5_root", 60, 130, "Riwayat Analisis", size=26, bold=True)
    add_text("a5_root", 60, 168, "Akses riwayat analisis dari semua pengguna.", size=13, fill="#4B5563")

    add_rect("a5_root", 60, 205, 400, 38, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("a5_root", 80, 217, "🔍 Cari Nama Pengguna / Putusan...", size=12, fill="#9CA3AF")
    add_rect("a5_root", 480, 205, 160, 38, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("a5_root", 500, 217, "Status ▼", size=12, bold=True)

    table_a5_cols = [
        ("No.", 50),
        ("Nama Pengguna", 220),
        ("Nomor Putusan", 280),
        ("Nama Dokumen", 240),
        ("Tanggal Analisis", 180),
        ("Status", 170),
        ("Aksi", 180)
    ]
    sample_a5 = ["1", "Delano Manafe", "No. 78/Pid.Sus/2024", "Putusan_78.pdf", "14 Nov 2026", ("badge", "Selesai", "selesai"), ("button", "Lihat Hasil", True)]
    add_wireframe_table("a5_root", 60, 265, 1320, 520, table_a5_cols, sample_a5, skeleton_rows=8)
    add_footer("a5_root")

    # Admin — Detail Analisis
    add_cmd("node.create", {
        "type": "frame", "name": "Admin — Detail Analisis",
        "x": 1600, "y": 5500, "width": 1440, "height": 960,
        "props": {"fill": "#FFFFFF", "stroke": "#000000", "strokeWeight": 1.5, "clip": True}
    }, as_id="a6_root")
    add_browser_bar("a6_root", "https://www.verdicta.id/admin/detail")
    add_navbar("a6_root", "Verdicta", admin_nav, "Riwayat Analisis", "admin")

    add_text("a6_root", 60, 125, "Detail Analisis", size=26, bold=True)
    add_button("a6_root", 1180, 125, 200, 36, "Kembali ke Riwayat", primary=False)

    add_rect("a6_root", 60, 175, 1320, 40, fill="#E5E7EB", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("a6_root", 84, 188, "Pengguna: Delano Manafe | Putusan No. 78/Pid.Sus/2024/PN Jkt.Pst | Tanggal: 14 Nov 2026", size=12, bold=True)
    add_badge("a6_root", 1180, 182, 180, 26, "5 Tercermin • 6 Tidak", status="selesai")

    # Table of circumstances in Admin Detail (1 sample row + skeleton rows)
    table_a6_cols = [
        ("Kode", 90),
        ("Keadaan", 360),
        ("Hasil", 180),
        ("Aturan Forward Chaining", 420),
        ("Sumber Putusan", 270)
    ]
    sample_a6 = ["U01", "Kesalahan pembuat tindak pidana", ("badge", "Tidak Tercermin", "default"), "Premis tidak terpenuhi", "—"]
    add_wireframe_table("a6_root", 60, 235, 1320, 400, table_a6_cols, sample_a6, skeleton_rows=6)

    # Quotation & Evidence placeholder card
    add_rect("a6_root", 60, 655, 1320, 175, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("a6_root", 84, 675, "Fakta Pendukung & Kutipan Pertimbangan Hakim", size=15, bold=True)
    add_placeholder_lines("a6_root", 84, 710, count=4, w=1240, gap=18)
    add_footer("a6_root")

    # Admin — Rekapitulasi
    add_cmd("node.create", {
        "type": "frame", "name": "Admin — Rekapitulasi",
        "x": 3200, "y": 5500, "width": 1440, "height": 960,
        "props": {"fill": "#FFFFFF", "stroke": "#000000", "strokeWeight": 1.5, "clip": True}
    }, as_id="a7_root")
    add_browser_bar("a7_root", "https://www.verdicta.id/admin/rekapitulasi")
    add_navbar("a7_root", "Verdicta", admin_nav, "Rekapitulasi", "admin")

    add_text("a7_root", 60, 130, "Rekapitulasi Hasil Analisis", size=26, bold=True)
    add_text("a7_root", 60, 168, "Ringkasan data deskriptif analisis.", size=13, fill="#4B5563")

    # 4 Summary Cards
    cards_a7 = [
        (60, "Total Dokumen Putusan", "320"),
        (400, "Total Analisis", "285"),
        (740, "Total Tercermin", "1.472"),
        (1080, "Total Tidak Tercermin", "2.048")
    ]
    for rcx, rct, rcv in cards_a7:
        add_rect("a7_root", rcx, 205, 300, 95, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
        add_text("a7_root", rcx + 20, 222, rct, size=12, bold=True)
        add_text("a7_root", rcx + 20, 248, rcv, size=24, bold=True)
        add_rect("a7_root", rcx + 100, 256, 170, 8, fill="#D1D5DB", radius=4)

    # Simple Low-Fi Bar Chart Wireframe Box
    add_text("a7_root", 60, 325, "Diagram Distribusi Analisis", size=16, bold=True)
    add_rect("a7_root", 60, 355, 640, 430, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("a7_root", 90, 380, "[ Wireframe Chart Placeholder ]", size=13, bold=True, fill="#6B7280")
    # Low-fi outline bar shapes
    chart_bars = [180, 240, 140, 290, 210, 120]
    for b_i, b_h in enumerate(chart_bars):
        add_rect("a7_root", 120 + b_i * 85, 720 - b_h, 55, b_h, fill="#D1D5DB", stroke="#000000", stroke_w=1.5)
        add_text("a7_root", 120 + b_i * 85, 735, f"U0{b_i+1}", size=11, bold=True, w=55, align="center")

    # Table Aggregat (1 sample row + skeleton)
    add_text("a7_root", 740, 325, "Tabel Agregat Keadaan", size=16, bold=True)
    table_a7_cols = [
        ("Kode", 80),
        ("Keadaan", 320),
        ("Tercermin", 120),
        ("Tidak", 120)
    ]
    sample_a7 = ["U01", "Kesalahan pembuat tindak pidana", "134", "186"]
    add_wireframe_table("a7_root", 740, 355, 640, 430, table_a7_cols, sample_a7, skeleton_rows=6)
    add_footer("a7_root")

    # Admin — Profil Admin
    add_cmd("node.create", {
        "type": "frame", "name": "Admin — Profil",
        "x": 4800, "y": 5500, "width": 1440, "height": 960,
        "props": {"fill": "#FFFFFF", "stroke": "#000000", "strokeWeight": 1.5, "clip": True}
    }, as_id="a8_root")
    add_browser_bar("a8_root", "https://www.verdicta.id/admin/profil")
    add_navbar("a8_root", "Verdicta", admin_nav, "Profil", "admin")

    add_text("a8_root", 60, 130, "Profil Admin", size=26, bold=True)

    add_rect("a8_root", 60, 185, 640, 620, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("a8_root", 90, 215, "Data Administrator", size=16, bold=True)

    admin_fields_s8 = [
        ("Nama Lengkap", "Admin Verdicta"),
        ("Username", "admin_verdicta"),
        ("Email", "admin@verdicta.id")
    ]
    for afi, (aflabel, afval) in enumerate(admin_fields_s8):
        afy = 265 + afi * 90
        add_text("a8_root", 90, afy, aflabel, size=12, bold=True)
        add_rect("a8_root", 90, afy + 22, 580, 42, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
        add_text("a8_root", 106, afy + 35, afval, size=13)

    add_rect("a8_root", 740, 185, 640, 620, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)
    add_text("a8_root", 770, 215, "Ubah Password", size=16, bold=True)

    for api, aplabel in enumerate(pw_s8):
        apy = 265 + api * 90
        add_text("a8_root", 770, apy, aplabel, size=12, bold=True)
        add_rect("a8_root", 770, apy + 22, 580, 42, fill="#FFFFFF", stroke="#000000", stroke_w=1.5, radius=4)

    add_button("a8_root", 770, 560, 200, 44, "Simpan Perubahan", primary=True)
    add_footer("a8_root")

    return commands

if __name__ == "__main__":
    cmds = build_all_22_lowfi_wireframes()
    print(f"Total commands generated: {len(cmds)}")
    with open("verdicta_lowfi_wireframes.json", "w", encoding="utf-8") as f:
        json.dump(cmds, f)
    
    # Run figcraft-cli to generate clean into verdicta.figcraft
    res = subprocess.run([
        "C:\\Program Files\\ArtCraft\\FigCraft\\figcraft-cli.exe",
        "run",
        "verdicta_lowfi_wireframes.json",
        "--out",
        "verdicta.figcraft"
    ], capture_output=True, text=True)
    print("STDOUT lines:", len(res.stdout.splitlines()))
    print("STDERR:", res.stderr)
