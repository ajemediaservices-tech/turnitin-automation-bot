import time
import threading
import random
from datetime import datetime
from tkinter import filedialog, messagebox
import customtkinter as ctk

from turnitin_client import TurnitinClient

# --- Konfigurasi Tema Global ---
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

PRIMARY_BLUE = "#0b4fb8"
HOVER_BLUE = "#1a65d6"
DARK_NAVY = "#0b2a5b"
BG_SOFT = "#eef5ff"
CARD_BG = "#ffffff"
DANGER_RED = "#d93025"
DANGER_HOVER = "#b3241b"


class TurnitinBotApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Turnitin Class Manager — Automation Suite")
        self.geometry("920x700")
        self.minsize(820, 620)
        self.configure(fg_color=BG_SOFT)

        self.client = None

        self.stop_flags = {
            "create": False,
            "delete": False,
            "spam": False,
            "recreate": False,
        }
        self.running_flags = {
            "create": False,
            "delete": False,
            "spam": False,
            "recreate": False,
        }

        self._build_header()
        self._build_session_bar()
        self._build_tabs()
        self._build_log_panel()

        self.log(
            "Aplikasi siap digunakan. Untuk fitur kelas (Tab 2-4), masukkan Email+Password atau Cookie lalu klik 'Cek Sesi'.",
            "INFO",
        )

    # ==========================================================
    # HEADER & SESSION BAR
    # ==========================================================
    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color=DARK_NAVY, corner_radius=0, height=64)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        title = ctk.CTkLabel(
            header,
            text="Turnitin Class Manager",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color="white",
        )
        title.pack(side="left", padx=20)

        subtitle = ctk.CTkLabel(
            header,
            text="4-in-1 Automation Tool",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color="#9ec5fe",
        )
        subtitle.pack(side="left", padx=(0, 20))

        self.status_badge = ctk.CTkLabel(
            header,
            text="● Idle",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#7dff9b",
        )
        self.status_badge.pack(side="right", padx=20)

    def _build_session_bar(self):
        session_frame = ctk.CTkFrame(self, fg_color=CARD_BG, corner_radius=12)
        session_frame.pack(fill="x", padx=16, pady=(12, 6))

        ctk.CTkLabel(
            session_frame,
            text="Akun / Session:",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=DARK_NAVY,
        ).grid(row=0, column=0, padx=(14, 8), pady=10, sticky="w")

        self.email_entry = ctk.CTkEntry(
            session_frame, placeholder_text="Email Instructor", width=190
        )
        self.email_entry.grid(row=0, column=1, padx=6, pady=10)

        self.password_entry = ctk.CTkEntry(
            session_frame, placeholder_text="Password", show="*", width=160
        )
        self.password_entry.grid(row=0, column=2, padx=6, pady=10)

        self.cookie_entry = ctk.CTkEntry(
            session_frame,
            placeholder_text="Atau paste Cookie (session-id=...)",
            width=270,
        )
        self.cookie_entry.grid(row=0, column=3, padx=6, pady=10)

        test_btn = ctk.CTkButton(
            session_frame,
            text="Cek Sesi",
            width=100,
            fg_color=PRIMARY_BLUE,
            hover_color=HOVER_BLUE,
            command=self._check_session,
        )
        test_btn.grid(row=0, column=4, padx=(8, 14), pady=10)

    def _check_session(self):
        email = self.email_entry.get().strip()
        password = self.password_entry.get().strip()
        cookie = self.cookie_entry.get().strip()

        if not (email and password) and not cookie:
            messagebox.showwarning(
                "Input Kosong",
                "Isi Email & Password Turnitin (atau paste Cookie session-id=...).",
            )
            return

        try:
            if cookie:
                self.log("Memverifikasi sesi menggunakan Cookie...", "INFO")
                client = TurnitinClient(cookie)
                ok, msg = client.check_session()
            else:
                self.log(f"Mencoba login langsung untuk {email}...", "INFO")
                client = TurnitinClient()
                ok, msg = client.login(email, password)

            if ok:
                self.client = client
                self.log(f"Berhasil! {msg}", "OK")
            else:
                self.client = None
                self.log(f"Gagal terhubung: {msg}", "ERR")
        except Exception as e:
            self.client = None
            self.log(f"Error koneksi: {e}", "ERR")

    # ==========================================================
    # TABS (4 FITUR UTAMA)
    # ==========================================================
    def _build_tabs(self):
        self.tabview = ctk.CTkTabview(
            self,
            fg_color=CARD_BG,
            segmented_button_selected_color=PRIMARY_BLUE,
            segmented_button_selected_hover_color=HOVER_BLUE,
            corner_radius=12,
        )
        self.tabview.pack(fill="both", expand=True, padx=16, pady=6)

        self.tab_create = self.tabview.add("1. Auto Create Akun")
        self.tab_delete = self.tabview.add("2. Class Autodelete")
        self.tab_spam = self.tabview.add("3. Spam Class")
        self.tab_recreate = self.tabview.add("4. Auto-Recreate")

        self._setup_tab_create()
        self._setup_tab_delete()
        self._setup_tab_spam()
        self._setup_tab_recreate()

    # --- TAB 1: AUTO CREATE ACCOUNT ---
    def _setup_tab_create(self):
        f = self.tab_create
        ctk.CTkLabel(
            f,
            text="Pendaftaran Akun Turnitin Massal Otomatis (LIVE)",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=DARK_NAVY,
        ).pack(anchor="w", padx=12, pady=(8, 4))

        row_file = ctk.CTkFrame(f, fg_color="transparent")
        row_file.pack(fill="x", padx=12, pady=4)

        self.account_file_entry = ctk.CTkEntry(
            row_file,
            placeholder_text="Pilih file .csv / .txt (format: nama,email,password) — kosongkan untuk generate otomatis",
        )
        self.account_file_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        ctk.CTkButton(
            row_file,
            text="Browse File",
            width=110,
            fg_color=PRIMARY_BLUE,
            hover_color=HOVER_BLUE,
            command=self._browse_account_file,
        ).pack(side="right")

        key_row = ctk.CTkFrame(f, fg_color="transparent")
        key_row.pack(fill="x", padx=12, pady=4)
        ctk.CTkLabel(key_row, text="Class Enrollment Key (Wajib):").pack(side="left")
        self.enrollment_key_entry = ctk.CTkEntry(
            key_row, placeholder_text="Contoh: 73GX-2879-15DP-RBGY", width=260
        )
        self.enrollment_key_entry.pack(side="left", padx=(8, 12))

        opts = ctk.CTkFrame(f, fg_color="transparent")
        opts.pack(fill="x", padx=12, pady=6)

        ctk.CTkLabel(opts, text="Jumlah Akun (jika generate otomatis):").pack(
            side="left"
        )
        self.create_count_entry = ctk.CTkEntry(opts, width=80)
        self.create_count_entry.insert(0, "5")
        self.create_count_entry.pack(side="left", padx=(6, 20))

        ctk.CTkLabel(opts, text="Jeda per akun (detik):").pack(side="left")
        self.create_delay_entry = ctk.CTkEntry(opts, width=80)
        self.create_delay_entry.insert(0, "3")
        self.create_delay_entry.pack(side="left", padx=6)

        btns = ctk.CTkFrame(f, fg_color="transparent")
        btns.pack(fill="x", padx=12, pady=12)

        ctk.CTkButton(
            btns,
            text="▶ Mulai Buat Akun",
            fg_color=PRIMARY_BLUE,
            hover_color=HOVER_BLUE,
            command=lambda: self._start_task("create", self._worker_create_account),
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btns,
            text="■ Stop",
            fg_color=DANGER_RED,
            hover_color=DANGER_HOVER,
            width=100,
            command=lambda: self._stop_task("create"),
        ).pack(side="left")

    def _browse_account_file(self):
        path = filedialog.askopenfilename(
            filetypes=[("Text / CSV Files", "*.txt *.csv"), ("All Files", "*.*")]
        )
        if path:
            self.account_file_entry.delete(0, "end")
            self.account_file_entry.insert(0, path)

    # --- TAB 2: CLASS AUTODELETE ---
    def _setup_tab_delete(self):
        f = self.tab_delete
        ctk.CTkLabel(
            f,
            text="Pemindaian & Hapus Kelas Otomatis (LIVE)",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=DARK_NAVY,
        ).pack(anchor="w", padx=12, pady=(8, 4))

        self.delete_mode = ctk.StringVar(value="prefix")
        radio_frame = ctk.CTkFrame(f, fg_color="transparent")
        radio_frame.pack(fill="x", padx=12, pady=6)

        ctk.CTkRadioButton(
            radio_frame,
            text="Hapus berdasarkan awalan/kata kunci nama kelas",
            variable=self.delete_mode,
            value="prefix",
        ).pack(side="left", padx=(0, 20))
        ctk.CTkRadioButton(
            radio_frame,
            text="Hapus SEMUA kelas aktif",
            variable=self.delete_mode,
            value="all",
        ).pack(side="left")

        opts = ctk.CTkFrame(f, fg_color="transparent")
        opts.pack(fill="x", padx=12, pady=6)

        ctk.CTkLabel(opts, text="Filter Nama Kelas:").pack(side="left")
        self.delete_filter_entry = ctk.CTkEntry(
            opts, placeholder_text="Contoh: Kelas-Spam atau Uji-Coba", width=260
        )
        self.delete_filter_entry.pack(side="left", padx=(8, 20))

        ctk.CTkLabel(opts, text="Jeda (detik):").pack(side="left")
        self.delete_delay_entry = ctk.CTkEntry(opts, width=80)
        self.delete_delay_entry.insert(0, "2")
        self.delete_delay_entry.pack(side="left", padx=6)

        btns = ctk.CTkFrame(f, fg_color="transparent")
        btns.pack(fill="x", padx=12, pady=12)

        ctk.CTkButton(
            btns,
            text="▶ Jalankan Autodelete",
            fg_color=PRIMARY_BLUE,
            hover_color=HOVER_BLUE,
            command=lambda: self._start_task("delete", self._worker_autodelete),
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btns,
            text="■ Stop",
            fg_color=DANGER_RED,
            hover_color=DANGER_HOVER,
            width=100,
            command=lambda: self._stop_task("delete"),
        ).pack(side="left")

    # --- TAB 3: SPAM CLASS ---
    def _setup_tab_spam(self):
        f = self.tab_spam
        ctk.CTkLabel(
            f,
            text="Buat Kelas Berulang & Cepat (Spam Class — LIVE)",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=DARK_NAVY,
        ).pack(anchor="w", padx=12, pady=(8, 4))

        grid = ctk.CTkFrame(f, fg_color="transparent")
        grid.pack(fill="x", padx=12, pady=6)

        ctk.CTkLabel(grid, text="Awalan Nama Kelas:").grid(
            row=0, column=0, sticky="w", pady=6
        )
        self.spam_prefix_entry = ctk.CTkEntry(grid, width=220)
        self.spam_prefix_entry.insert(0, "Kelas-Backup-")
        self.spam_prefix_entry.grid(row=0, column=1, padx=10, pady=6, sticky="w")

        ctk.CTkLabel(grid, text="Jumlah Kelas:").grid(
            row=0, column=2, sticky="w", padx=(16, 0)
        )
        self.spam_count_entry = ctk.CTkEntry(grid, width=90)
        self.spam_count_entry.insert(0, "20")
        self.spam_count_entry.grid(row=0, column=3, padx=10, pady=6)

        ctk.CTkLabel(grid, text="Jeda per kelas (detik):").grid(
            row=1, column=0, sticky="w", pady=6
        )
        self.spam_delay_entry = ctk.CTkEntry(grid, width=90)
        self.spam_delay_entry.insert(0, "1.5")
        self.spam_delay_entry.grid(row=1, column=1, padx=10, pady=6, sticky="w")

        btns = ctk.CTkFrame(f, fg_color="transparent")
        btns.pack(fill="x", padx=12, pady=12)

        ctk.CTkButton(
            btns,
            text="▶ Mulai Spam Class",
            fg_color=PRIMARY_BLUE,
            hover_color=HOVER_BLUE,
            command=lambda: self._start_task("spam", self._worker_spam_class),
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btns,
            text="■ Stop",
            fg_color=DANGER_RED,
            hover_color=DANGER_HOVER,
            width=100,
            command=lambda: self._stop_task("spam"),
        ).pack(side="left")

    # --- TAB 4: AUTO-RECREATE ---
    def _setup_tab_recreate(self):
        f = self.tab_recreate
        ctk.CTkLabel(
            f,
            text="Auto-Recreate (Monitoring & Buat Ulang Jika Terhapus — LIVE)",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=DARK_NAVY,
        ).pack(anchor="w", padx=12, pady=(8, 2))

        ctk.CTkLabel(
            f,
            text="Masukkan nama kelas yang wajib selalu ada (satu nama per baris):",
            font=ctk.CTkFont(size=12),
            text_color="#4a5568",
        ).pack(anchor="w", padx=12, pady=(0, 4))

        self.target_classes_box = ctk.CTkTextbox(f, height=110)
        self.target_classes_box.pack(fill="x", padx=12, pady=4)
        self.target_classes_box.insert("1.0", "Kelas Utama 1\nKelas Utama 2")

        opts = ctk.CTkFrame(f, fg_color="transparent")
        opts.pack(fill="x", padx=12, pady=6)

        ctk.CTkLabel(opts, text="Interval Pengecekan (detik):").pack(side="left")
        self.recreate_interval_entry = ctk.CTkEntry(opts, width=80)
        self.recreate_interval_entry.insert(0, "3")
        self.recreate_interval_entry.pack(side="left", padx=(6, 20))

        btns = ctk.CTkFrame(f, fg_color="transparent")
        btns.pack(fill="x", padx=12, pady=8)

        ctk.CTkButton(
            btns,
            text="▶ Aktifkan Auto-Recreate",
            fg_color=PRIMARY_BLUE,
            hover_color=HOVER_BLUE,
            command=lambda: self._start_task("recreate", self._worker_auto_recreate),
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btns,
            text="■ Stop",
            fg_color=DANGER_RED,
            hover_color=DANGER_HOVER,
            width=100,
            command=lambda: self._stop_task("recreate"),
        ).pack(side="left")

    # ==========================================================
    # LOG PANEL
    # ==========================================================
    def _build_log_panel(self):
        log_frame = ctk.CTkFrame(self, fg_color=CARD_BG, corner_radius=12)
        log_frame.pack(fill="both", expand=False, padx=16, pady=(6, 14))

        top = ctk.CTkFrame(log_frame, fg_color="transparent")
        top.pack(fill="x", padx=12, pady=(8, 2))

        ctk.CTkLabel(
            top,
            text="Log Aktivitas Real-Time",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=DARK_NAVY,
        ).pack(side="left")

        ctk.CTkButton(
            top,
            text="Clear Log",
            width=80,
            height=26,
            fg_color="#64748b",
            hover_color="#475569",
            command=self._clear_log,
        ).pack(side="right")

        self.log_box = ctk.CTkTextbox(
            log_frame, height=150, font=ctk.CTkFont(family="Consolas", size=12)
        )
        self.log_box.pack(fill="both", expand=True, padx=12, pady=(2, 10))
        self.log_box.configure(state="disabled")

    def log(self, message, level="INFO"):
        ts = datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] [{level}] {message}\n"

        def _append():
            self.log_box.configure(state="normal")
            self.log_box.insert("end", line)
            self.log_box.see("end")
            self.log_box.configure(state="disabled")

        self.after(0, _append)

    def _clear_log(self):
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")

    # ==========================================================
    # THREAD CONTROLLER & LIVE WORKERS
    # ==========================================================
    def _update_badge(self):
        active = [k for k, v in self.running_flags.items() if v]
        if active:
            self.status_badge.configure(
                text=f"● Running ({', '.join(active)})", text_color="#ffda6a"
            )
        else:
            self.status_badge.configure(text="● Idle", text_color="#7dff9b")

    def _start_task(self, task_name, target_fn):
        if self.running_flags[task_name]:
            self.log(f"Tugas '{task_name}' sudah berjalan.", "WARN")
            return
        self.stop_flags[task_name] = False
        self.running_flags[task_name] = True
        self.after(0, self._update_badge)
        threading.Thread(target=target_fn, daemon=True).start()

    def _stop_task(self, task_name):
        if not self.running_flags[task_name]:
            return
        self.stop_flags[task_name] = True
        self.log(f"Menghentikan '{task_name}'...", "WARN")

    def _finish_task(self, task_name):
        self.running_flags[task_name] = False
        self.after(0, self._update_badge)

    # --- Worker 1: Auto Create Account (LIVE) ---
    def _worker_create_account(self):
        enrollment_key = self.enrollment_key_entry.get().strip()
        if not enrollment_key:
            self.log("Isi 'Class Enrollment Key' terlebih dahulu!", "ERR")
            self._finish_task("create")
            return

        try:
            count = int(self.create_count_entry.get().strip() or 1)
            delay = float(self.create_delay_entry.get().strip() or 2)
        except ValueError:
            self.log("Input jumlah/jeda tidak valid.", "ERR")
            self._finish_task("create")
            return

        client = self.client if self.client else TurnitinClient()

        file_path = self.account_file_entry.get().strip()
        accounts = []

        if file_path:
            try:
                with open(file_path, "r", encoding="utf-8") as fp:
                    for line in fp:
                        line = line.strip()
                        if not line or "," not in line:
                            continue
                        parts = [p.strip() for p in line.split(",")]
                        if len(parts) >= 3:
                            full_name, email, pwd = parts[0], parts[1], parts[2]
                            name_parts = full_name.split(" ", 1)
                            first_name = name_parts[0]
                            last_name = name_parts[1] if len(name_parts) > 1 else "User"
                            accounts.append((first_name, last_name, email, pwd))
                self.log(f"Memuat {len(accounts)} akun dari file.", "INFO")
            except Exception as e:
                self.log(f"Gagal membaca file akun: {e}", "ERR")
                self._finish_task("create")
                return
        else:
            for i in range(1, count + 1):
                rand_num = random.randint(1000, 9999)
                first_name = f"User{i}"
                last_name = f"Auto{rand_num}"
                email = f"auto{rand_num}_{i}@mailsac.com"
                pwd = email
                accounts.append((first_name, last_name, email, pwd))

        if not accounts:
            self.log("Tidak ada data akun untuk diproses.", "WARN")
            self._finish_task("create")
            return

        self.log(
            f"Memulai Auto Create LIVE sebanyak {len(accounts)} akun (jeda {delay}s)...",
            "INFO",
        )
        for idx, (fname, lname, email, pwd) in enumerate(accounts, start=1):
            if self.stop_flags["create"]:
                self.log("Auto Create dihentikan pengguna.", "WARN")
                break
            ok, msg = client.create_account(
                email=email,
                password=pwd,
                enrollment_key=enrollment_key,
                first_name=fname,
                last_name=lname,
            )
            self.log(f"[{idx}/{len(accounts)}] {msg}", "OK" if ok else "ERR")
            time.sleep(delay)

        self.log("Proses Auto Create selesai.", "INFO")
        self._finish_task("create")

    # --- Worker 2: Class Autodelete (LIVE) ---
    def _worker_autodelete(self):
        if not self.client:
            self.log("Klik 'Cek Sesi' dengan sesi valid terlebih dahulu.", "ERR")
            self._finish_task("delete")
            return
        try:
            delay = float(self.delete_delay_entry.get().strip() or 2)
        except ValueError:
            self.log("Input jeda tidak valid.", "ERR")
            self._finish_task("delete")
            return

        mode = self.delete_mode.get()
        keyword = self.delete_filter_entry.get().strip().lower()
        classes = self.client.get_classes()
        self.log(f"Ditemukan {len(classes)} kelas aktif.", "INFO")

        for cls in classes:
            if self.stop_flags["delete"]:
                self.log("Autodelete dihentikan pengguna.", "WARN")
                break
            if mode == "prefix" and keyword and keyword not in cls["name"].lower():
                continue
            ok, msg = self.client.delete_class(cls["id"])
            self.log(f"[Hapus {cls['name']}] {msg}", "OK" if ok else "ERR")
            time.sleep(delay)

        self.log("Proses Autodelete selesai.", "INFO")
        self._finish_task("delete")

    # --- Worker 3: Spam Class (LIVE) ---
    def _worker_spam_class(self):
        if not self.client:
            self.log("Klik 'Cek Sesi' dengan sesi valid terlebih dahulu.", "ERR")
            self._finish_task("spam")
            return
        try:
            prefix = self.spam_prefix_entry.get().strip() or "Kelas-"
            count = int(self.spam_count_entry.get().strip() or 10)
            delay = float(self.spam_delay_entry.get().strip() or 1.5)
        except ValueError:
            self.log("Input jumlah/jeda tidak valid.", "ERR")
            self._finish_task("spam")
            return

        self.log(
            f"Spam Class dimulai: {count} kelas dengan awalan '{prefix}'", "INFO"
        )
        for i in range(1, count + 1):
            if self.stop_flags["spam"]:
                self.log("Spam Class dihentikan pengguna.", "WARN")
                break
            class_name = f"{prefix}{i}-{random.randint(100, 999)}"
            ok, msg = self.client.create_class(class_name)
            self.log(f"[{i}/{count}] {msg}", "OK" if ok else "ERR")
            time.sleep(delay)

        self.log("Spam Class selesai.", "INFO")
        self._finish_task("spam")

    # --- Worker 4: Auto-Recreate (LIVE) ---
    def _worker_auto_recreate(self):
        if not self.client:
            self.log("Klik 'Cek Sesi' dengan sesi valid terlebih dahulu.", "ERR")
            self._finish_task("recreate")
            return
        try:
            interval = float(self.recreate_interval_entry.get().strip() or 3)
        except ValueError:
            self.log("Interval tidak valid.", "ERR")
            self._finish_task("recreate")
            return

        raw_targets = self.target_classes_box.get("1.0", "end").splitlines()
        targets = [t.strip() for t in raw_targets if t.strip()]
        if not targets:
            self.log("Daftar kelas target kosong.", "ERR")
            self._finish_task("recreate")
            return

        self.log(
            f"Auto-Recreate aktif untuk {len(targets)} kelas (interval {interval}s).",
            "INFO",
        )
        while not self.stop_flags["recreate"]:
            try:
                current = self.client.get_classes()
                current_names = {c["name"] for c in current}
                missing = [t for t in targets if t not in current_names]
                if missing:
                    for name in missing:
                        if self.stop_flags["recreate"]:
                            break
                        self.log(
                            f"Kelas hilang terdeteksi: '{name}'. Membuat ulang...",
                            "WARN",
                        )
                        ok, msg = self.client.create_class(name)
                        self.log(msg, "OK" if ok else "ERR")
                        time.sleep(2)
                else:
                    self.log(f"Pantau {len(targets)} kelas target... Aman.", "INFO")
            except Exception as e:
                self.log(f"Error monitoring: {e}", "ERR")
                time.sleep(5)
            time.sleep(interval)

        self.log("Auto-Recreate dihentikan pengguna.", "WARN")
        self._finish_task("recreate")


if __name__ == "__main__":
    app = TurnitinBotApp()
    app.mainloop()
