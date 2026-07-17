#!/usr/bin/env python3
"""
STAR ASN BOT UNIFIED - Otomatisasi Absensi Lengkap
==================================================
Fitur:
- Single akun (masuk, pulang, auto, headless)
- Kalender aktivitas + CSV
- Penjadwalan presensi
- Multi-akun dari accounts.txt
- Manajemen wordlist
- WAF bypass dengan undetected-chromedriver
- Screenshot error
"""

import os
import sys
import time
import csv
import traceback
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple

# ============================================================
# DEPENDENSI
# ============================================================
try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from selenium.common.exceptions import (
        TimeoutException, NoSuchElementException,
        WebDriverException, ElementNotInteractableException
    )
except ImportError:
    print("Error: Selenium tidak terinstall. Jalankan: pip install selenium webdriver-manager")
    sys.exit(1)

try:
    import undetected_chromedriver as uc
    HAS_UNDETECTED = True
except ImportError:
    HAS_UNDETECTED = False
    print("⚠️ undetected-chromedriver tidak terinstall. Install: pip install undetected-chromedriver")
    print("   Akan menggunakan Selenium biasa (mungkin terdeteksi WAF).")

try:
    from webdriver_manager.chrome import ChromeDriverManager
except ImportError:
    print("Error: webdriver-manager tidak terinstall. Jalankan: pip install webdriver-manager")
    sys.exit(1)

# ============================================================
# KONFIGURASI
# ============================================================
LOGIN_URL = "https://star-asn.kemenimipas.go.id/authentication/login"
DASHBOARD_URL = "https://star-asn.kemenimipas.go.id/home/dashboard"
LOCATION = "-6.215224605755917,106.8847054949594"  # Rutan Cipinang
WORDLIST_FILE = "accounts.txt"
DELAY_BETWEEN_ACCOUNTS = 3  # detik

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
    MAGENTA = '\033[35m'

# ============================================================
# FUNGSI UTILITY
# ============================================================
def print_banner(full_name="Pengguna", mode="Single"):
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
║  {Colors.GREEN}{Colors.BOLD}🌟 STAR ASN BOT UNIFIED - {mode}{Colors.RESET}{Colors.CYAN}                           ║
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

def print_progress(current, total, prefix="", suffix="", bar_length=40):
    percent = current / total * 100
    filled = int(bar_length * current // total)
    bar = "█" * filled + "░" * (bar_length - filled)
    print(f"\r{prefix} |{bar}| {percent:.1f}% {suffix}", end="")
    if current == total:
        print()

def load_accounts(file_path: str) -> List[Tuple[str, str]]:
    """Membaca file wordlist dan mengembalikan list (username, password)."""
    accounts = []
    if not os.path.exists(file_path):
        print_step(f"File {file_path} tidak ditemukan! Buat file dengan format username,password per baris.", "warning")
        create_sample_wordlist(file_path)
        return load_accounts(file_path)  # reload after creation
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            parts = line.split(',')
            if len(parts) >= 2:
                username = parts[0].strip()
                password = parts[1].strip()
                if username and password:
                    accounts.append((username, password))
    return accounts

def create_sample_wordlist(file_path: str):
    """Membuat file wordlist contoh jika belum ada."""
    sample = [
        ("199012272017121001", "Kamazavi17"),
        ("198805102015121001", "Password123"),
        ("199109152018121001", "SecurePass456"),
    ]
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write("# Format: username,password\n")
            for u, p in sample:
                f.write(f"{u},{p}\n")
        print_step(f"File wordlist contoh dibuat: {file_path} ({len(sample)} akun)", "success")
    except Exception as e:
        print_step(f"Gagal membuat file: {e}", "error")

def manage_wordlist():
    """Manajemen wordlist: lihat, tambah, hapus."""
    print(f"\n{Colors.BOLD}📝 MANAJEMEN WORDLIST AKUN{Colors.RESET}")
    print("="*50)
    accounts = load_accounts(WORDLIST_FILE)
    print(f"Total akun: {len(accounts)}")
    for idx, (user, pwd) in enumerate(accounts, 1):
        print(f"  {idx}. {user} (pwd: {'*' * len(pwd)})")
    print("-"*50)
    print("[1] Tambah akun")
    print("[2] Hapus akun (berdasarkan nomor)")
    print("[0] Kembali")
    choice = input("Pilihan: ").strip()
    if choice == "1":
        new_user = input("Username: ").strip()
        new_pwd = input("Password: ").strip()
        if new_user and new_pwd:
            with open(WORDLIST_FILE, 'a', encoding='utf-8') as f:
                f.write(f"{new_user},{new_pwd}\n")
            print_step(f"Akun {new_user} ditambahkan!", "success")
        else:
            print_step("Data tidak lengkap!", "error")
    elif choice == "2":
        try:
            idx = int(input("Nomor akun yang akan dihapus: ").strip()) - 1
            if 0 <= idx < len(accounts):
                removed = accounts.pop(idx)
                # Tulis ulang file
                with open(WORDLIST_FILE, 'w', encoding='utf-8') as f:
                    f.write("# Format: username,password\n")
                    for u, p in accounts:
                        f.write(f"{u},{p}\n")
                print_step(f"Akun {removed[0]} dihapus!", "success")
            else:
                print_step("Nomor tidak valid!", "error")
        except:
            print_step("Input tidak valid!", "error")
    input("\nTekan Enter untuk kembali...")

# ============================================================
# KELAS BOT SINGLE AKUN
# ============================================================
class STARASNBot:
    def __init__(self, headless=False, username=None, password=None, use_undetected=True):
        self.headless = headless
        self.username = username or ""
        self.password = password or ""
        self.full_name = self.username
        self.driver = None
        self.wait = None
        self.use_undetected = use_undetected and HAS_UNDETECTED
        self._setup_driver()

    def _setup_driver(self):
        print_step("Menyiapkan browser...", "wait")
        if self.use_undetected:
            try:
                options = uc.ChromeOptions()
                if self.headless:
                    options.add_argument("--headless")
                options.add_argument("--window-size=1366,768")
                self.driver = uc.Chrome(options=options)
                print_step("Menggunakan undetected-chromedriver (WAF bypass)", "success")
            except Exception as e:
                print_step(f"undetected-chromedriver gagal: {e}, fallback ke Selenium biasa", "warning")
                self.use_undetected = False

        if not self.use_undetected:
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
            self.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

        try:
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        except:
            pass
        self.wait = WebDriverWait(self.driver, 120)
        self.driver.maximize_window()
        print_step("Browser berhasil dimulai", "success")

    def _close_announcement_popup(self):
        try:
            modal = WebDriverWait(self.driver, 10).until(EC.presence_of_element_located((By.ID, "announcement")))
            if modal.is_displayed():
                try:
                    close_btn = self.driver.find_element(By.CSS_SELECTOR, "#announcement .btn-close")
                except:
                    close_btn = self.driver.find_element(By.CSS_SELECTOR, "#announcement .btn-primary")
                close_btn.click()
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
                    return True
                if "spinner" not in status_elem.get_attribute("innerHTML"):
                    captcha_input = self.driver.find_element(By.ID, "kv_captcha_input")
                    if captcha_input.get_attribute("value") != "":
                        return True
                time.sleep(1)
            except:
                time.sleep(1)
        return False

    def _handle_waf_challenge(self):
        """Menangani WAF challenge jika muncul."""
        if "waf/challenge" in self.driver.current_url:
            print_step("⚠️ Mendeteksi WAF Challenge, menunggu penyelesaian...", "warning")
            start_time = time.time()
            while "waf/challenge" in self.driver.current_url:
                if time.time() - start_time > 60:
                    raise Exception("WAF Challenge tidak selesai dalam 60 detik")
                time.sleep(1)
            print_step("✅ WAF Challenge selesai", "success")
            return True
        return False

    def login(self, retry=3):
        for attempt in range(retry):
            try:
                print_step(f"Login attempt {attempt+1}/{retry} untuk {self.username}", "info")
                self.driver.get(LOGIN_URL)
                time.sleep(2)
                if self._handle_waf_challenge():
                    time.sleep(2)
                    self.driver.get(LOGIN_URL)
                    time.sleep(2)

                self._close_announcement_popup()

                if not self._wait_for_captcha():
                    print_step("CAPTCHA gagal, reload...", "warning")
                    self.driver.refresh()
                    time.sleep(3)
                    self._close_announcement_popup()
                    if not self._wait_for_captcha():
                        if attempt < retry - 1:
                            continue
                        else:
                            raise Exception("CAPTCHA PoW tidak selesai setelah reload")

                submit_btn = self.wait.until(EC.element_to_be_clickable((By.ID, "submit_btn")))
                username_field = self.driver.find_element(By.ID, "username")
                username_field.clear()
                username_field.send_keys(self.username)
                password_field = self.driver.find_element(By.ID, "password-input")
                password_field.clear()
                password_field.send_keys(self.password)
                submit_btn.click()

                self.wait.until(EC.url_contains("/home/dashboard") or EC.url_contains("/waf/challenge"))
                if self._handle_waf_challenge():
                    self.wait.until(EC.url_contains("/home/dashboard"))

                print_step(f"✅ Login berhasil untuk {self.username}", "success")

                try:
                    name_elem = self.driver.find_element(By.CSS_SELECTOR, ".user-name-text, .hero-name")
                    self.full_name = name_elem.text.strip()
                except:
                    self.full_name = self.username

                self._close_dashboard_modals()
                try:
                    loc = WebDriverWait(self.driver, 5).until(EC.presence_of_element_located((By.ID, "location")))
                    self.driver.execute_script(f"arguments[0].value = '{LOCATION}';", loc)
                except:
                    pass
                return True

            except Exception as e:
                print_step(f"Login attempt {attempt+1} gagal: {e}", "error")
                if attempt < retry - 1:
                    time.sleep(3)
                else:
                    raise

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
                },
                "out": {
                    "element": out_btn,
                    "done": "done" in out_btn.get_attribute("class"),
                    "disabled": out_btn.get_attribute("disabled") is not None,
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
            try:
                self.driver.execute_script("arguments[0].click();", element)
                return True
            except:
                return False
        except:
            return False

    def do_presence(self, action="auto"):
        status = self.get_presence_status()
        if not status:
            return False

        print(f"\n{Colors.BOLD}📊 STATUS PRESENSI{Colors.RESET}")
        in_status = "✅" if status['in']['done'] else "❌"
        out_status = "✅" if status['out']['done'] else "❌"
        print(f"  Masuk: {in_status}  |  Pulang: {out_status}")

        if action == "in":
            return self._do_presence_in(status)
        elif action == "out":
            return self._do_presence_out(status)
        else:  # auto
            success = True
            if not status['in']['done'] and not status['in']['disabled']:
                success = self._do_presence_in(status) and success
            if not status['out']['done'] and not status['out']['disabled']:
                success = self._do_presence_out(status) and success
            return success

    def _do_presence_in(self, status):
        if status['in']['done']:
            print_step("Presensi masuk sudah dilakukan", "info")
            return True
        if status['in']['disabled']:
            print_step("Tombol masuk tidak aktif", "warning")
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
            print_step("Tombol pulang tidak aktif", "warning")
            return False
        print_step("Melakukan presensi pulang...", "wait")
        if self._click_with_fallback(status['out']['element'], "presensi pulang"):
            time.sleep(1)
            try:
                confirm_btn = WebDriverWait(self.driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(@class,'swal2-confirm') and contains(text(),'Ya, Presensi Pulang')]"))
                )
                confirm_btn.click()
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
            with open(filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(headers)
                writer.writerows(data)
            print_step(f"✅ Data diexport ke: {Colors.BOLD}{filename}{Colors.RESET}", "success")
        except Exception as e:
            print_step(f"Gagal export CSV: {e}", "error")

    def run_calendar(self):
        try:
            print_banner(self.full_name, "Kalender")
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

    def run_scheduled(self, in_time_str, out_time_str):
        try:
            in_hour, in_min = map(int, in_time_str.split(':'))
            out_hour, out_min = map(int, out_time_str.split(':'))
        except:
            print_step("Format waktu salah! Gunakan HH:MM", "error")
            return

        self.login()
        print_banner(self.full_name, "Jadwal")
        print_step("Mode: JADWAL PRESENSI OTOMATIS", "info")
        print(f"{Colors.DIM}Masuk : {in_time_str}  |  Pulang : {out_time_str}{Colors.RESET}")
        print("-"*60)

        self._wait_until_time(in_hour, in_min, "Presensi Masuk")
        self.do_presence(action="in")
        self._wait_until_time(out_hour, out_min, "Presensi Pulang")
        self.do_presence(action="out")

        print("\n" + "="*60)
        print(f"{Colors.GREEN}✅ SEMUA PRESENSI SELESAI SESUAI JADWAL{Colors.RESET}")
        print("="*60)
        print_step("Browser ditutup dalam 5 detik...", "wait")
        time.sleep(5)

    def _wait_until_time(self, hour, minute, label):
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
            # PERBAIKAN: Hapus '02d}' tambahan
            print(f"\r   ⏳ Sisa waktu: {hours:02d}:{minutes:02d}:{seconds:02d}  ", end="")
            time.sleep(1)
            diff -= 1
        print("\r   ✅ Waktu tiba!                         ")
        return True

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

    def run(self, action="auto"):
        try:
            self.login()
            print_banner(self.full_name, "Single")
            print_step(f"Mode: {action.upper()}", "info")
            print_step(f"Headless: {self.headless}", "info")
            print("-"*60)
            result = self.do_presence(action)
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

# ============================================================
# FUNGSI MULTI-AKUN
# ============================================================
def run_multi_accounts(action="auto", headless=False, use_undetected=True):
    accounts = load_accounts(WORDLIST_FILE)
    if not accounts:
        print_step("Tidak ada akun yang valid!", "error")
        return

    total = len(accounts)
    print_banner(f"{total} akun", "Multi")
    print_step(f"Mode: MULTI-AKUN (Total {total})", "info")
    print_step(f"Headless: {headless}", "info")
    print_step(f"Aksi: {action.upper()}", "info")
    print(f"{Colors.DIM}Delay antar akun: {DELAY_BETWEEN_ACCOUNTS} detik{Colors.RESET}")
    print("-"*60)

    results = []
    for idx, (username, password) in enumerate(accounts, 1):
        print(f"\n{Colors.CYAN}[{idx}/{total}] Memproses akun: {username}{Colors.RESET}")
        bot = STARASNBot(
            headless=headless,
            username=username,
            password=password,
            use_undetected=use_undetected
        )
        start_time = time.time()
        try:
            bot.login(retry=2)
            success = bot.do_presence(action)
        except Exception as e:
            success = False
            bot.error_message = str(e)
        elapsed = time.time() - start_time
        status_text = f"{Colors.GREEN}BERHASIL{Colors.RESET}" if success else f"{Colors.RED}GAGAL{Colors.RESET}"
        if not success and hasattr(bot, 'error_message'):
            print(f"   {Colors.RED}✗ Error: {bot.error_message}{Colors.RESET}")
        print(f"   Waktu: {elapsed:.2f}s | Status: {status_text}")
        results.append({
            "username": username,
            "full_name": bot.full_name if success else username,
            "success": success,
            "error": bot.error_message if hasattr(bot, 'error_message') else "",
            "elapsed": elapsed
        })
        bot.close()
        if idx < total:
            time.sleep(DELAY_BETWEEN_ACCOUNTS)

    # Rekap
    print("\n" + "="*60)
    print(f"{Colors.BOLD}📊 REKAP HASIL MULTI-AKUN{Colors.RESET}")
    print("="*60)
    success_count = sum(1 for r in results if r['success'])
    fail_count = total - success_count
    print(f"Total akun: {total}")
    print(f"{Colors.GREEN}Berhasil: {success_count}{Colors.RESET}")
    print(f"{Colors.RED}Gagal: {fail_count}{Colors.RESET}")
    print("-"*60)
    for r in results:
        status_icon = f"{Colors.GREEN}✅{Colors.RESET}" if r['success'] else f"{Colors.RED}❌{Colors.RESET}"
        print(f"{status_icon} {r['full_name']} ({r['username']}) - {r['elapsed']:.2f}s" + (f" - {r['error']}" if not r['success'] else ""))
    print("="*60)

    # Export CSV
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_file = f"multi_results_{timestamp}.csv"
    try:
        with open(csv_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["Username", "Nama", "Status", "Error", "Waktu(Detik)"])
            for r in results:
                writer.writerow([r['username'], r['full_name'], "Berhasil" if r['success'] else "Gagal", r['error'], f"{r['elapsed']:.2f}"])
        print_step(f"Rekap disimpan ke {csv_file}", "success")
    except Exception as e:
        print_step(f"Gagal export CSV: {e}", "error")

# ============================================================
# MENU UTAMA
# ============================================================
def show_menu():
    menu = f"""
{Colors.CYAN}
  {Colors.WHITE}{Colors.BOLD}███████╗████████╗ █████╗ ██████╗     █████╗ ███████╗███╗   ██╗{Colors.RESET}{Colors.CYAN}  
  {Colors.WHITE}{Colors.BOLD}██╔════╝╚══██╔══╝██╔══██╗██╔══██╗   ██╔══██╗██╔════╝████╗  ██║{Colors.RESET}{Colors.CYAN}  
  {Colors.WHITE}{Colors.BOLD}███████╗   ██║   ███████║██████╔╝   ███████║███████╗██╔██╗ ██║{Colors.RESET}{Colors.CYAN}  
  {Colors.WHITE}{Colors.BOLD}╚════██║   ██║   ██╔══██║██╔══██╗   ██╔══██║╚════██║██║╚██╗██║{Colors.RESET}{Colors.CYAN}  
  {Colors.WHITE}{Colors.BOLD}███████║   ██║   ██║  ██║██║  ██║   ██║  ██║███████║██║ ╚████║{Colors.RESET}{Colors.CYAN}  
  {Colors.WHITE}{Colors.BOLD}╚══════╝   ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═╝   ╚═╝  ╚═╝╚══════╝╚═╝  ╚═══╝{Colors.RESET}{Colors.CYAN}  
                                                                                   
  {Colors.GREEN}{Colors.BOLD}🌟 STAR ASN BOT UNIFIED - Lengkap & Modern{Colors.RESET}{Colors.CYAN}                  
  {Colors.DIM}Kementerian Imigrasi dan Pemasyarakatan{Colors.RESET}{Colors.CYAN}                  
{Colors.RESET}

{Colors.BOLD}Pilih fitur:{Colors.RESET}
  {Colors.GREEN}[1]{Colors.RESET} Presensi Masuk (Single)
  {Colors.GREEN}[2]{Colors.RESET} Presensi Pulang (Single)
  {Colors.GREEN}[3]{Colors.RESET} Auto Masuk+Pulang (Single)
  {Colors.GREEN}[4]{Colors.RESET} Headless Auto (Single)
  {Colors.GREEN}[5]{Colors.RESET} Setel Akun Manual (Single)
  {Colors.GREEN}[6]{Colors.RESET} Kalender Aktivitas + CSV
  {Colors.GREEN}[7]{Colors.RESET} Jadwalkan Presensi
  {Colors.GREEN}[8]{Colors.RESET} Multi-Akun: Presensi Masuk
  {Colors.GREEN}[9]{Colors.RESET} Multi-Akun: Presensi Pulang
  {Colors.GREEN}[10]{Colors.RESET} Multi-Akun: Auto
  {Colors.GREEN}[11]{Colors.RESET} Multi-Akun: Headless Auto
  {Colors.GREEN}[12]{Colors.RESET} Kelola Wordlist Akun
  {Colors.GREEN}[13]{Colors.RESET} Bantuan
  {Colors.RED}[0]{Colors.RESET} Keluar

{Colors.DIM}File wordlist: {Colors.BOLD}{WORDLIST_FILE}{Colors.RESET}
"""
    print(menu)
    return input(f"{Colors.BOLD}Pilihan Anda{Colors.RESET} [0-13]: ").strip()

def show_help():
    help_text = f"""
{Colors.CYAN}╔═══════════════════════════════════════════════════════════════════════════╗
║  {Colors.WHITE}{Colors.BOLD}📖 PANDUAN PENGGUNA - STAR ASN BOT UNIFIED{Colors.RESET}{Colors.CYAN}                  ║
╚═══════════════════════════════════════════════════════════════════════════════╝{Colors.RESET}

{Colors.BOLD}📌 DESKRIPSI{Colors.RESET}
  STAR ASN BOT UNIFIED adalah script otomatisasi presensi di STAR ASN
  dengan dukungan single akun, multi-akun, penjadwalan, dan WAF bypass.

{Colors.BOLD}⚙️ FITUR{Colors.RESET}
  • Login otomatis dengan CAPTCHA PoW
  • WAF Challenge bypass (undetected-chromedriver)
  • Single akun & multi-akun (dari accounts.txt)
  • Presensi masuk, pulang, auto, headless
  • Kalender aktivitas dengan export CSV
  • Penjadwalan presensi (masuk & pulang)
  • Manajemen wordlist (tambah/hapus akun)
  • Screenshot error otomatis

{Colors.BOLD}📁 FILE{Colors.RESET}
  • {Colors.CYAN}accounts.txt{Colors.RESET} – daftar akun (format: username,password)
  • {Colors.CYAN}rekap_presensi_*.csv{Colors.RESET} – hasil kalender
  • {Colors.CYAN}multi_results_*.csv{Colors.RESET} – rekap multi-akun
  • {Colors.CYAN}error_*.png{Colors.RESET} – screenshot saat error

{Colors.BOLD}🔧 PERSYARATAN{Colors.RESET}
  • Python 3.7+
  • Chrome browser
  • Install: {Colors.CYAN}pip install selenium webdriver-manager undetected-chromedriver{Colors.RESET}

{Colors.CYAN}═══════════════════════════════════════════════════════════════════════════{Colors.RESET}
Tekan {Colors.BOLD}Enter{Colors.RESET} untuk kembali...
"""
    input(help_text)

def set_account_manual():
    global SINGLE_USERNAME, SINGLE_PASSWORD
    print(f"\n{Colors.BOLD}🔐 SETEL AKUN MANUAL{Colors.RESET}")
    print("="*50)
    print(f"Username saat ini: {Colors.BOLD}{SINGLE_USERNAME}{Colors.RESET}")
    print(f"Password saat ini: {Colors.DIM}{'*' * len(SINGLE_PASSWORD)}{Colors.RESET}")
    print("-"*50)
    username = input(f"{Colors.BOLD}Username baru{Colors.RESET} (kosongkan untuk tetap): ").strip()
    password = input(f"{Colors.BOLD}Password baru{Colors.RESET} (kosongkan untuk tetap): ").strip()
    if username:
        SINGLE_USERNAME = username
        print_step(f"Username diubah menjadi: {SINGLE_USERNAME}", "success")
    if password:
        SINGLE_PASSWORD = password
        print_step("Password diubah", "success")
    print_step("Akun berhasil diperbarui!", "success")
    time.sleep(1)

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
    bot = STARASNBot(headless=True, username=SINGLE_USERNAME, password=SINGLE_PASSWORD, use_undetected=True)
    try:
        bot.run_scheduled(in_time, out_time)
    except Exception as e:
        bot._handle_error(e, "scheduled")
    finally:
        bot.close()

# ============================================================
# MAIN
# ============================================================
SINGLE_USERNAME = "199012272017121001"
SINGLE_PASSWORD = "Kamazavi17"

def main():
    try:
        import selenium, webdriver_manager
    except ImportError:
        print(f"{Colors.RED}Error: Selenium atau webdriver-manager tidak terinstall{Colors.RESET}")
        print("Install: pip install selenium webdriver-manager")
        sys.exit(1)

    # Buat file wordlist jika belum ada
    if not os.path.exists(WORDLIST_FILE):
        create_sample_wordlist(WORDLIST_FILE)

    current_display_name = SINGLE_USERNAME

    while True:
        choice = show_menu()
        if choice == "0":
            print(f"\n{Colors.GREEN}Terima kasih! Sampai jumpa 👋{Colors.RESET}")
            sys.exit(0)

        elif choice == "1":  # Single in
            bot = STARASNBot(headless=False, username=SINGLE_USERNAME, password=SINGLE_PASSWORD, use_undetected=True)
            bot.run("in")
            current_display_name = bot.full_name
            input("\nTekan Enter untuk kembali...")

        elif choice == "2":  # Single out
            bot = STARASNBot(headless=False, username=SINGLE_USERNAME, password=SINGLE_PASSWORD, use_undetected=True)
            bot.run("out")
            current_display_name = bot.full_name
            input("\nTekan Enter untuk kembali...")

        elif choice == "3":  # Single auto
            bot = STARASNBot(headless=False, username=SINGLE_USERNAME, password=SINGLE_PASSWORD, use_undetected=True)
            bot.run("auto")
            current_display_name = bot.full_name
            input("\nTekan Enter untuk kembali...")

        elif choice == "4":  # Single headless auto
            bot = STARASNBot(headless=True, username=SINGLE_USERNAME, password=SINGLE_PASSWORD, use_undetected=True)
            bot.run("auto")
            current_display_name = bot.full_name
            input("\nTekan Enter untuk kembali...")

        elif choice == "5":  # Set account
            set_account_manual()
            current_display_name = SINGLE_USERNAME

        elif choice == "6":  # Calendar
            bot = STARASNBot(headless=False, username=SINGLE_USERNAME, password=SINGLE_PASSWORD, use_undetected=True)
            bot.run_calendar()
            current_display_name = bot.full_name
            input("\nTekan Enter untuk kembali...")

        elif choice == "7":  # Schedule
            schedule_presence()
            input("\nTekan Enter untuk kembali...")

        elif choice == "8":  # Multi in
            run_multi_accounts(action="in", headless=False, use_undetected=True)
            input("\nTekan Enter untuk kembali...")

        elif choice == "9":  # Multi out
            run_multi_accounts(action="out", headless=False, use_undetected=True)
            input("\nTekan Enter untuk kembali...")

        elif choice == "10":  # Multi auto
            run_multi_accounts(action="auto", headless=False, use_undetected=True)
            input("\nTekan Enter untuk kembali...")

        elif choice == "11":  # Multi headless auto
            run_multi_accounts(action="auto", headless=True, use_undetected=True)
            input("\nTekan Enter untuk kembali...")

        elif choice == "12":  # Manage wordlist
            manage_wordlist()

        elif choice == "13":  # Help
            show_help()

        else:
            print(f"{Colors.RED}Pilihan tidak valid.{Colors.RESET}\n")
            time.sleep(1)

if __name__ == "__main__":
    main()