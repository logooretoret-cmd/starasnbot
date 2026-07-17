#!/usr/bin/env python3
"""
STAR ASN BOT - Otomatisasi Absensi
===================================
Fitur:
- Login otomatis dengan CAPTCHA PoW
- Menampilkan nama asli pengguna dari dashboard
- Presensi masuk dan pulang (manual, auto, atau terjadwal)
- Kalender aktivitas dengan export CSV
- Mode headless untuk penjadwalan
- Screenshot error dengan timestamp
"""

import os
import sys
import time
import csv
import traceback
from datetime import datetime, timedelta
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException, ElementNotInteractableException

# ============================================================
# KONFIGURASI
# ============================================================
DEFAULT_USERNAME = "199012272017121001"
DEFAULT_PASSWORD = "Kamazavi17"
LOGIN_URL = "https://star-asn.kemenimipas.go.id/authentication/login"
DASHBOARD_URL = "https://star-asn.kemenimipas.go.id/home/dashboard"
LOCATION = "-6.215224605755917,106.8847054949594"

CURRENT_USERNAME = DEFAULT_USERNAME
CURRENT_PASSWORD = DEFAULT_PASSWORD

# ============================================================
# WARNA
# ============================================================
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BOLD = '\033[1m'
    DIM = '\033[2m'
    RESET = '\033[0m'
    WHITE = '\033[97m'

# ============================================================
# FUNGSI UTILITY
# ============================================================
def print_banner(full_name="Pengguna"):
    """Menampilkan banner dengan nama pengguna."""
    banner = f"""
{Colors.CYAN}╔═══════════════════════════════════════════════════════════════════════════╗
║                                                                                   ║
║  {Colors.WHITE}{Colors.BOLD}███████╗████████╗ █████╗ ██████╗     █████╗ ███████╗███╗   ██╗{Colors.RESET}{Colors.CYAN}  ║
║  {Colors.WHITE}{Colors.BOLD}██╔════╝╚══██╔══╝██╔══██╗██╔══██╗   ██╔══██╗██╔════╝████╗  ██║{Colors.RESET}{Colors.CYAN}  ║
║  {Colors.WHITE}{Colors.BOLD}███████╗   ██║   ███████║██████╔╝   ███████║███████╗██╔██╗ ██║{Colors.RESET}{Colors.CYAN}  ║
║  {Colors.WHITE}{Colors.BOLD}╚════██║   ██║   ██╔══██║██╔══██╗   ██╔══██║╚════██║██║╚██╗██║{Colors.RESET}{Colors.CYAN}  ║
║  {Colors.WHITE}{Colors.BOLD}███████║   ██║   ██║  ██║██║  ██║   ██║  ██║███████║██║ ╚████║{Colors.RESET}{Colors.CYAN}  ║
║  {Colors.WHITE}{Colors.BOLD}╚══════╝   ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═╝   ╚═╝  ╚═╝╚══════╝╚═╝  ╚═══╝{Colors.RESET}{Colors.CYAN}  ║
║                                                                                   ║
║  {Colors.GREEN}{Colors.BOLD}🌟 STAR ASN BOT - Otomatisasi Absensi{Colors.RESET}{Colors.CYAN}                    ║
║  {Colors.DIM}Kementerian Imigrasi dan Pemasyarakatan{Colors.RESET}{Colors.CYAN}                  ║
║                                                                                   ║
╚═══════════════════════════════════════════════════════════════════════════════╝{Colors.RESET}

{Colors.GREEN}✓{Colors.RESET} Script siap digunakan
{Colors.GREEN}✓{Colors.RESET} Lokasi: Rutan Cipinang
{Colors.GREEN}✓{Colors.RESET} Pengguna: {Colors.BOLD}{full_name}{Colors.RESET}

{Colors.DIM}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{Colors.RESET}
"""
    print(banner)

def print_step(message, status="info"):
    icons = {
        "info": f"{Colors.BLUE}➜{Colors.RESET}",
        "success": f"{Colors.GREEN}✓{Colors.RESET}",
        "warning": f"{Colors.YELLOW}⚠{Colors.RESET}",
        "error": f"{Colors.RED}✗{Colors.RESET}",
        "wait": f"{Colors.CYAN}⏳{Colors.RESET}",
        "done": f"{Colors.GREEN}✅{Colors.RESET}",
    }
    print(f"{icons.get(status, icons['info'])} {message}")

def set_account_manual():
    global CURRENT_USERNAME, CURRENT_PASSWORD
    print(f"\n{Colors.BOLD}🔐 SETEL AKUN MANUAL{Colors.RESET}")
    print("="*50)
    print(f"Username saat ini: {Colors.BOLD}{CURRENT_USERNAME}{Colors.RESET}")
    print(f"Password saat ini: {Colors.DIM}{'*' * len(CURRENT_PASSWORD)}{Colors.RESET}")
    print("-"*50)
    username = input(f"{Colors.BOLD}Username baru{Colors.RESET} (kosongkan untuk tetap): ").strip()
    password = input(f"{Colors.BOLD}Password baru{Colors.RESET} (kosongkan untuk tetap): ").strip()
    if username:
        CURRENT_USERNAME = username
        print_step(f"Username diubah menjadi: {CURRENT_USERNAME}", "success")
    if password:
        CURRENT_PASSWORD = password
        print_step("Password diubah", "success")
    print_step("Akun berhasil diperbarui!", "success")
    time.sleep(1)

def show_help():
    help_text = f"""
{Colors.CYAN}╔═══════════════════════════════════════════════════════════════════════════╗
║  {Colors.WHITE}{Colors.BOLD}📖 PANDUAN PENGGUNA - STAR ASN BOT{Colors.RESET}{Colors.CYAN}                            ║
╚═══════════════════════════════════════════════════════════════════════════════╝{Colors.RESET}

{Colors.BOLD}📌 DESKRIPSI{Colors.RESET}
  STAR ASN BOT adalah script otomatisasi untuk presensi di STAR ASN.

{Colors.BOLD}🚀 CARA MENGGUNAKAN{Colors.RESET}
  1. Jalankan script: {Colors.CYAN}python star_asn_bot.py{Colors.RESET}
  2. Pilih menu:
     {Colors.GREEN}[1]{Colors.RESET} Presensi Masuk
     {Colors.GREEN}[2]{Colors.RESET} Presensi Pulang
     {Colors.GREEN}[3]{Colors.RESET} Auto (Masuk+Pulang)
     {Colors.GREEN}[4]{Colors.RESET} Headless Auto
     {Colors.GREEN}[5]{Colors.RESET} Setel Akun Manual
     {Colors.GREEN}[6]{Colors.RESET} Bantuan
     {Colors.GREEN}[7]{Colors.RESET} Kalender Aktivitas + CSV
     {Colors.GREEN}[8]{Colors.RESET} Jadwalkan Presensi (Masuk & Pulang)
     {Colors.RED}[0]{Colors.RESET} Keluar

{Colors.BOLD}⚙️ FITUR{Colors.RESET}
  • Login otomatis dengan CAPTCHA PoW
  • Menampilkan nama asli pengguna dari dashboard
  • Tutup popup otomatis
  • Presensi cerdas (cek status tombol)
  • Mode headless
  • Screenshot error dengan timestamp
  • Export CSV rekap presensi
  • Jadwalkan presensi pada jam tertentu

{Colors.BOLD}🐛 TROUBLESHOOTING{Colors.RESET}
  • Error "element not interactable" → script sudah menggunakan wait & fallback JS click.
  • Screenshot disimpan sebagai {Colors.CYAN}error_YYYYMMDD_HHMMSS.png{Colors.RESET}

{Colors.CYAN}═══════════════════════════════════════════════════════════════════════════{Colors.RESET}
Tekan {Colors.BOLD}Enter{Colors.RESET} untuk kembali...
"""
    input(help_text)

# ============================================================
# KELAS UTAMA
# ============================================================
class STARASNBot:
    def __init__(self, headless=False, action="auto", username=None, password=None):
        self.headless = headless
        self.action = action
        self.username = username or CURRENT_USERNAME
        self.password = password or CURRENT_PASSWORD
        self.full_name = self.username  # Default ke username
        self.driver = None
        self.wait = None
        self._setup_driver()

    def _setup_driver(self):
        print_step("Menyiapkan browser...", "wait")
        options = Options()
        if self.headless:
            options.add_argument("--headless")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--window-size=1366,768")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        try:
            self.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            self.wait = WebDriverWait(self.driver, 120)
            self.driver.maximize_window()
            print_step("Browser berhasil dimulai", "success")
        except Exception as e:
            print_step(f"Gagal memulai browser: {e}", "error")
            raise

    def _close_announcement_popup(self):
        try:
            print_step("Mencari popup pengumuman...", "wait")
            modal = WebDriverWait(self.driver, 10).until(EC.presence_of_element_located((By.ID, "announcement")))
            if modal.is_displayed():
                try:
                    close_btn = self.driver.find_element(By.CSS_SELECTOR, "#announcement .btn-close")
                except:
                    close_btn = self.driver.find_element(By.CSS_SELECTOR, "#announcement .btn-primary")
                close_btn.click()
                print_step("Popup pengumuman ditutup", "success")
                time.sleep(0.5)
        except:
            pass

    def _wait_for_captcha(self):
        print_step("Menunggu verifikasi keamanan (PoW)...", "wait")
        max_wait = 120
        start = time.time()
        while time.time() - start < max_wait:
            try:
                status_elem = self.driver.find_element(By.ID, "kv_captcha_status")
                if "selesai" in status_elem.text.lower():
                    print_step("Verifikasi selesai", "success")
                    return True
                if "spinner" not in status_elem.get_attribute("innerHTML"):
                    captcha_input = self.driver.find_element(By.ID, "kv_captcha_input")
                    if captcha_input.get_attribute("value") != "":
                        print_step("CAPTCHA PoW selesai", "success")
                        return True
                time.sleep(1)
            except:
                time.sleep(1)
        return False

    def login(self):
        print_step("Membuka halaman login...", "wait")
        self.driver.get(LOGIN_URL)
        time.sleep(2)
        self._close_announcement_popup()
        if not self._wait_for_captcha():
            print_step("CAPTCHA gagal, reload...", "warning")
            self.driver.refresh()
            time.sleep(3)
            self._close_announcement_popup()
            if not self._wait_for_captcha():
                raise Exception("CAPTCHA PoW tidak selesai setelah reload")
        print_step("Menunggu tombol login aktif...", "wait")
        submit_btn = self.wait.until(EC.element_to_be_clickable((By.ID, "submit_btn")))
        print_step("Tombol login aktif", "success")
        username_field = self.driver.find_element(By.ID, "username")
        username_field.clear()
        username_field.send_keys(self.username)
        password_field = self.driver.find_element(By.ID, "password-input")
        password_field.clear()
        password_field.send_keys(self.password)
        print_step(f"Kredensial terisi (username: {self.username})", "success")
        submit_btn.click()
        print_step("Menunggu dashboard...", "wait")
        self.wait.until(EC.url_contains("/home/dashboard"))
        print_step("Login berhasil! 🎉", "success")
        
        # --- AMBIL NAMA ASLI DARI DASHBOARD ---
        try:
            # Metode 1: Dari elemen user-name-text di header
            name_element = self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, ".user-name-text"))
            )
            self.full_name = name_element.text.strip()
        except:
            try:
                # Metode 2: Dari elemen hero-name di hero section
                name_element = self.driver.find_element(By.CSS_SELECTOR, ".hero-name")
                self.full_name = name_element.text.strip()
            except:
                # Jika semua gagal, gunakan username sebagai fallback
                self.full_name = self.username
                print_step("Gagal mengambil nama dari dashboard, menggunakan username sebagai fallback.", "warning")
        
        print_step(f"Nama Pengguna: {self.full_name}", "success")
        # --- AKHIR AMBIL NAMA ---

        self._close_dashboard_modals()
        # Set lokasi
        try:
            loc = WebDriverWait(self.driver, 5).until(EC.presence_of_element_located((By.ID, "location")))
            self.driver.execute_script(f"arguments[0].value = '{LOCATION}';", loc)
            print_step(f"Lokasi di-set ke: {LOCATION}", "success")
        except:
            print_step("Elemen lokasi tidak ditemukan, lewati.", "warning")

    def _close_dashboard_modals(self):
        for modal in ["#announcement", "#survey"]:
            try:
                close_btn = WebDriverWait(self.driver, 3).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, f"{modal} .btn-primary, {modal} .btn-close"))
                )
                close_btn.click()
                time.sleep(0.5)
            except:
                pass

    def get_presence_status(self):
        try:
            in_btn = self.driver.find_element(By.ID, "presence-in")
            out_btn = self.driver.find_element(By.ID, "presence-out")
            return {
                "in": {
                    "element": in_btn,
                    "done": "done" in in_btn.get_attribute("class"),
                    "disabled": in_btn.get_attribute("disabled") is not None,
                    "time": in_btn.find_element(By.CSS_SELECTOR, ".presence-time").text if not "empty" in in_btn.find_element(By.CSS_SELECTOR, ".presence-time").get_attribute("class") else ""
                },
                "out": {
                    "element": out_btn,
                    "done": "done" in out_btn.get_attribute("class"),
                    "disabled": out_btn.get_attribute("disabled") is not None,
                    "time": out_btn.find_element(By.CSS_SELECTOR, ".presence-time").text if not "empty" in out_btn.find_element(By.CSS_SELECTOR, ".presence-time").get_attribute("class") else ""
                }
            }
        except Exception as e:
            print_step(f"Gagal membaca status presensi: {e}", "error")
            return None

    def _click_with_fallback(self, element, description="tombol"):
        try:
            WebDriverWait(self.driver, 10).until(EC.element_to_be_clickable(element))
            element.click()
            return True
        except ElementNotInteractableException:
            print_step(f"Element {description} tidak interaktif, mencoba JavaScript click...", "warning")
            try:
                self.driver.execute_script("arguments[0].click();", element)
                return True
            except:
                print_step(f"JavaScript click gagal untuk {description}", "error")
                return False
        except Exception as e:
            print_step(f"Gagal klik {description}: {e}", "error")
            return False

    def _do_presence_in(self, status):
        if status['in']['done']:
            print_step("Presensi masuk sudah dilakukan", "info")
            return True
        if status['in']['disabled']:
            print_step("Tombol presensi masuk tidak aktif", "warning")
            return False
        print_step("Melakukan presensi masuk...", "wait")
        if self._click_with_fallback(status['in']['element'], "presensi masuk"):
            time.sleep(3)
            new_status = self.get_presence_status()
            if new_status and new_status['in']['done']:
                print_step("✅ Presensi masuk berhasil!", "success")
                return True
        print_step("❌ Presensi masuk gagal", "error")
        return False

    def _do_presence_out(self, status):
        if status['out']['done']:
            print_step("Presensi pulang sudah dilakukan", "info")
            return True
        if status['out']['disabled']:
            print_step("Tombol presensi pulang tidak aktif", "warning")
            return False
        print_step("Melakukan presensi pulang...", "wait")
        if self._click_with_fallback(status['out']['element'], "presensi pulang"):
            time.sleep(1)
            try:
                confirm_btn = WebDriverWait(self.driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(@class,'swal2-confirm') and contains(text(),'Ya, Presensi Pulang')]"))
                )
                confirm_btn.click()
                print_step("Konfirmasi SweetAlert diklik", "success")
                time.sleep(1)
            except:
                pass
            time.sleep(3)
            new_status = self.get_presence_status()
            if new_status and new_status['out']['done']:
                print_step("✅ Presensi pulang berhasil!", "success")
                return True
        print_step("❌ Presensi pulang gagal", "error")
        return False

    def do_presence(self, action="auto"):
        status = self.get_presence_status()
        if not status:
            return False
        print("\n" + "="*60)
        print(f"{Colors.BOLD}📊 STATUS PRESENSI HARI INI{Colors.RESET}")
        print("="*60)
        in_status = f"{Colors.GREEN}✓ SUDAH{Colors.RESET}" if status['in']['done'] else f"{Colors.RED}✗ BELUM{Colors.RESET}"
        out_status = f"{Colors.GREEN}✓ SUDAH{Colors.RESET}" if status['out']['done'] else f"{Colors.RED}✗ BELUM{Colors.RESET}"
        print(f"  {Colors.BOLD}Presensi Masuk{Colors.RESET}  : {in_status}  {Colors.DIM}({status['in']['time'] or '—'}){Colors.RESET}")
        print(f"  {Colors.BOLD}Presensi Pulang{Colors.RESET} : {out_status}  {Colors.DIM}({status['out']['time'] or '—'}){Colors.RESET}")
        print("="*60 + "\n")
        if action == "in":
            return self._do_presence_in(status)
        elif action == "out":
            return self._do_presence_out(status)
        else:
            success = True
            if not status['in']['done'] and not status['in']['disabled']:
                success = self._do_presence_in(status) and success
            if not status['out']['done'] and not status['out']['disabled']:
                success = self._do_presence_out(status) and success
            return success

    # ============================================================
    # KALENDER AKTIVITAS
    # ============================================================
    def fetch_attendance_recap(self):
        try:
            WebDriverWait(self.driver, 15).until(EC.presence_of_element_located((By.ID, "datalist_home__dashboard")))
            rows = self.driver.find_elements(By.CSS_SELECTOR, "#datalist_home__dashboard tbody tr")
            if not rows:
                rows = self.driver.find_elements(By.CSS_SELECTOR, ".table-responsive table tbody tr")
            data = []
            for row in rows:
                cells = row.find_elements(By.TAG_NAME, "td")
                if len(cells) >= 7:
                    row_data = [cell.text.strip() for cell in cells]
                    if any(row_data):
                        data.append(row_data)
            return data
        except Exception as e:
            print_step(f"Gagal mengambil data rekap: {e}", "error")
            return []

    def print_calendar(self, data):
        if not data:
            print_step("Tidak ada data presensi.", "info")
            return
        headers = ["Tanggal Masuk", "Jam Masuk", "Tanggal Pulang", "Jam Pulang", "Jam Kerja", "Total Jam", "Keterangan"]
        col_widths = [16, 12, 16, 12, 12, 12, 30]
        print("\n" + "="*120)
        print(f"{Colors.BOLD}📅 KALENDER AKTIVITAS - REKAP PRESENSI{Colors.RESET}")
        print("="*120)
        header_line = "│ " + " │ ".join(f"{h:<{col_widths[i]}}" for i, h in enumerate(headers)) + " │"
        print(header_line)
        print("─" * 120)
        for row in data:
            while len(row) < 7:
                row.append("")
            line = "│ "
            for i, cell in enumerate(row):
                cell_display = cell[:col_widths[i]-1] if len(cell) > col_widths[i] else cell
                if i == 6:
                    if "tolak" in cell.lower():
                        cell_display = f"{Colors.RED}{cell_display}{Colors.RESET}"
                    elif "hadir" in cell.lower():
                        cell_display = f"{Colors.GREEN}{cell_display}{Colors.RESET}"
                    elif "terlambat" in cell.lower():
                        cell_display = f"{Colors.YELLOW}{cell_display}{Colors.RESET}"
                line += f"{cell_display:<{col_widths[i]}} │ "
            print(line)
        print("="*120)
        print(f"{Colors.DIM}Total data: {len(data)} baris{Colors.RESET}\n")

    def export_to_csv(self, data, username):
        if not data:
            return
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_username = "".join(c for c in username if c.isalnum() or c in "._-")
        filename = f"rekap_presensi_{safe_username}_{timestamp}.csv"
        headers = ["Tanggal Masuk", "Jam Masuk", "Tanggal Pulang", "Jam Pulang", "Jam Kerja", "Total Jam", "Keterangan"]
        try:
            with open(filename, mode='w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(headers)
                writer.writerows(data)
            print_step(f"✅ Data diexport ke: {Colors.BOLD}{filename}{Colors.RESET}", "success")
        except Exception as e:
            print_step(f"Gagal export CSV: {e}", "error")

    def run_calendar(self):
        try:
            print_banner(self.full_name)
            print_step("Mode: KALENDER AKTIVITAS", "info")
            self.driver.get(DASHBOARD_URL)
            time.sleep(2)
            if "login" in self.driver.current_url:
                self.login()
            else:
                self._close_dashboard_modals()
                try:
                    loc = WebDriverWait(self.driver, 5).until(EC.presence_of_element_located((By.ID, "location")))
                    self.driver.execute_script(f"arguments[0].value = '{LOCATION}';", loc)
                except:
                    pass
            data = self.fetch_attendance_recap()
            self.print_calendar(data)
            if data:
                choice = input(f"\n{Colors.BOLD}Download rekap sebagai CSV? (y/n): {Colors.RESET}").strip().lower()
                if choice == 'y':
                    self.export_to_csv(data, self.full_name)
            print_step("Browser ditutup dalam 5 detik...", "wait")
            time.sleep(5)
        except Exception as e:
            self._handle_error(e, "calendar")
        finally:
            self.close()

    # ============================================================
    # JADWAL PRESENSI
    # ============================================================
    def wait_until_time(self, hour, minute, label):
        now = datetime.now()
        target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if target < now:
            target += timedelta(days=1)
        diff = (target - now).total_seconds()
        if diff <= 0:
            print_step(f"⏰ {label} sudah lewat, menjalankan sekarang...", "warning")
            return True
        print_step(f"⏳ Menunggu {label} ({target.strftime('%H:%M')})... {Colors.DIM}({int(diff)} detik){Colors.RESET}", "wait")
        while diff > 0:
            minutes, seconds = divmod(int(diff), 60)
            hours, minutes = divmod(minutes, 60)
            print(f"\r   ⏳ Sisa waktu: {hours:02d}:{minutes:02d}:{seconds:02d}  ", end="")
            time.sleep(1)
            diff -= 1
        print("\r   ✅ Waktu tiba!                         ")
        return True

    def run_scheduled(self, in_time_str, out_time_str):
        try:
            in_hour, in_min = map(int, in_time_str.split(':'))
            out_hour, out_min = map(int, out_time_str.split(':'))
        except:
            print_step("Format waktu salah! Gunakan HH:MM", "error")
            return
        self.login()  # Login untuk mendapatkan nama
        print_banner(self.full_name)
        print_step("Mode: JADWAL PRESENSI OTOMATIS", "info")
        print(f"{Colors.DIM}Masuk : {in_time_str}  |  Pulang : {out_time_str}{Colors.RESET}")
        print("-"*60)
        self.wait_until_time(in_hour, in_min, "Presensi Masuk")
        self.do_presence(action="in")
        self.wait_until_time(out_hour, out_min, "Presensi Pulang")
        self.do_presence(action="out")
        print("\n" + "="*60)
        print(f"{Colors.GREEN}✅ SEMUA PRESENSI SELESAI SESUAI JADWAL{Colors.RESET}")
        print("="*60)
        print_step("Browser ditutup dalam 5 detik...", "wait")
        time.sleep(5)

    # ============================================================
    # RUN UTAMA
    # ============================================================
    def run(self):
        try:
            self.login()  # Login untuk mendapatkan nama
            print_banner(self.full_name)
            print_step(f"Mode: {self.action.upper()}", "info")
            print_step(f"Headless: {self.headless}", "info")
            print(f"{Colors.DIM}Akun: {self.username}{Colors.RESET}")
            print("-"*60)
            result = self.do_presence(self.action)
            print("\n" + "="*60)
            if result:
                print(f"{Colors.GREEN}✅ PROSES SELESAI{Colors.RESET}")
            else:
                print(f"{Colors.YELLOW}⚠ PROSES SELESAI DENGAN PERINGATAN{Colors.RESET}")
            print("="*60)
            print_step("Browser ditutup dalam 5 detik...", "wait")
            time.sleep(5)
        except Exception as e:
            self._handle_error(e, "run")
        finally:
            self.close()

    def _handle_error(self, error, context=""):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"error_{timestamp}.png"
        try:
            if self.driver:
                self.driver.save_screenshot(filename)
                print_step(f"Screenshot disimpan sebagai {filename}", "info")
        except:
            pass
        print_step(f"Terjadi kesalahan ({context}): {error}", "error")
        traceback.print_exc()

    def close(self):
        if self.driver:
            try:
                self.driver.quit()
                print_step("Browser ditutup", "done")
            except:
                pass

# ============================================================
# MENU DAN FUNGSI SCHEDULE
# ============================================================
def schedule_presence():
    print(f"\n{Colors.BOLD}⏰ JADWALKAN PRESENSI OTOMATIS{Colors.RESET}")
    print("="*50)
    print("Masukkan waktu dalam format HH:MM (24 jam)")
    print(f"Contoh: {Colors.DIM}06:05 untuk masuk, 22:02 untuk pulang{Colors.RESET}")
    print("-"*50)
    in_time = input(f"{Colors.BOLD}Jam Masuk{Colors.RESET} (HH:MM): ").strip()
    out_time = input(f"{Colors.BOLD}Jam Pulang{Colors.RESET} (HH:MM): ").strip()
    if not in_time or not out_time:
        print_step("Waktu tidak boleh kosong!", "error")
        return
    try:
        datetime.strptime(in_time, "%H:%M")
        datetime.strptime(out_time, "%H:%M")
    except ValueError:
        print_step("Format waktu salah! Gunakan HH:MM", "error")
        return
    print("\n" + f"{Colors.GREEN}Jadwal diterima!{Colors.RESET}")
    print(f"  Masuk : {in_time}")
    print(f"  Pulang: {out_time}")
    print(f"{Colors.DIM}Script akan berjalan di background (headless).{Colors.RESET}")
    print("="*50)
    bot = STARASNBot(headless=True, action="scheduled")
    try:
        bot.run_scheduled(in_time, out_time)
    except Exception as e:
        bot._handle_error(e, "scheduled")
    finally:
        bot.close()

def show_menu(full_name="Pengguna"):
    menu = f"""
{Colors.CYAN}
  {Colors.WHITE}{Colors.BOLD}███████╗████████╗ █████╗ ██████╗     █████╗ ███████╗███╗   ██╗{Colors.RESET}{Colors.CYAN}  
  {Colors.WHITE}{Colors.BOLD}██╔════╝╚══██╔══╝██╔══██╗██╔══██╗   ██╔══██╗██╔════╝████╗  ██║{Colors.RESET}{Colors.CYAN}  
  {Colors.WHITE}{Colors.BOLD}███████╗   ██║   ███████║██████╔╝   ███████║███████╗██╔██╗ ██║{Colors.RESET}{Colors.CYAN}  
  {Colors.WHITE}{Colors.BOLD}╚════██║   ██║   ██╔══██║██╔══██╗   ██╔══██║╚════██║██║╚██╗██║{Colors.RESET}{Colors.CYAN}  
  {Colors.WHITE}{Colors.BOLD}███████║   ██║   ██║  ██║██║  ██║   ██║  ██║███████║██║ ╚████║{Colors.RESET}{Colors.CYAN}  
  {Colors.WHITE}{Colors.BOLD}╚══════╝   ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═╝   ╚═╝  ╚═╝╚══════╝╚═╝  ╚═══╝{Colors.RESET}{Colors.CYAN}  
                                                                                   
  {Colors.GREEN}{Colors.BOLD}🌟 STAR ASN BOT BY RUDHO PEKSO PETIR KERIS PAMUNGKAS{Colors.RESET}{Colors.CYAN}                    
  {Colors.DIM}Kementerian Imigrasi dan Pemasyarakatan{Colors.RESET}{Colors.CYAN}                  
{Colors.RESET}

{Colors.BOLD}Pilih aksi:{Colors.RESET}
  {Colors.GREEN}[1]{Colors.RESET} Presensi Masuk
  {Colors.GREEN}[2]{Colors.RESET} Presensi Pulang
  {Colors.GREEN}[3]{Colors.RESET} Auto (Masuk+Pulang)
  {Colors.GREEN}[4]{Colors.RESET} Headless Auto
  {Colors.GREEN}[5]{Colors.RESET} Setel Akun Manual
  {Colors.GREEN}[6]{Colors.RESET} Bantuan
  {Colors.GREEN}[7]{Colors.RESET} Kalender Aktivitas + CSV
  {Colors.GREEN}[8]{Colors.RESET} ⏰ Jadwalkan Presensi
  {Colors.RED}[0]{Colors.RESET} Keluar
{Colors.DIM}Pengguna aktif: {Colors.BOLD}{full_name}{Colors.RESET}
"""
    print(menu)
    return input(f"{Colors.BOLD}Pilihan Anda{Colors.RESET} [1-8/0]: ").strip()

# ============================================================
# MAIN
# ============================================================
def main():
    try:
        import selenium, webdriver_manager
    except ImportError:
        print(f"{Colors.RED}Error: Selenium atau webdriver-manager tidak terinstall{Colors.RESET}")
        print("Install: pip install selenium webdriver-manager")
        sys.exit(1)

    # Untuk menampilkan nama di menu utama, kita perlu melakukan login sekali
    # atau menggunakan nilai default. Karena menu ditampilkan sebelum login,
    # kita gunakan username sebagai default.
    current_display_name = CURRENT_USERNAME

    while True:
        choice = show_menu(current_display_name)
        if choice == "0":
            print(f"\n{Colors.GREEN}Terima kasih! Sampai jumpa 👋{Colors.RESET}")
            sys.exit(0)
        elif choice == "1":
            bot = STARASNBot(headless=False, action="in")
            bot.run()
            current_display_name = bot.full_name  # Update nama setelah login
            input(f"\n{Colors.BOLD}Tekan Enter untuk kembali ke menu...{Colors.RESET}")
        elif choice == "2":
            bot = STARASNBot(headless=False, action="out")
            bot.run()
            current_display_name = bot.full_name
            input(f"\n{Colors.BOLD}Tekan Enter untuk kembali ke menu...{Colors.RESET}")
        elif choice == "3":
            bot = STARASNBot(headless=False, action="auto")
            bot.run()
            current_display_name = bot.full_name
            input(f"\n{Colors.BOLD}Tekan Enter untuk kembali ke menu...{Colors.RESET}")
        elif choice == "4":
            bot = STARASNBot(headless=True, action="auto")
            bot.run()
            current_display_name = bot.full_name
            input(f"\n{Colors.BOLD}Tekan Enter untuk kembali ke menu...{Colors.RESET}")
        elif choice == "5":
            set_account_manual()
            # Reset display name ke username baru
            current_display_name = CURRENT_USERNAME
        elif choice == "6":
            show_help()
        elif choice == "7":
            bot = STARASNBot(headless=False, action="calendar")
            bot.run_calendar()
            current_display_name = bot.full_name
            input(f"\n{Colors.BOLD}Tekan Enter untuk kembali ke menu...{Colors.RESET}")
        elif choice == "8":
            schedule_presence()
            # Schedule sudah menjalankan bot, tapi kita tidak bisa dapat nama tanpa login ulang
            # Biarkan saja display name tetap
            input(f"\n{Colors.BOLD}Tekan Enter untuk kembali ke menu...{Colors.RESET}")
        else:
            print(f"{Colors.RED}Pilihan tidak valid.{Colors.RESET}\n")

if __name__ == "__main__":
    main()