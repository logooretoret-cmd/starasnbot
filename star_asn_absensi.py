#!/usr/bin/env python3
"""
STAR ASN BOT – Otomatisasi Absensi (Versi Final & Stabil)
==========================================================
Fitur:
- Login otomatis dengan CAPTCHA PoW dan WAF bypass
- Single akun (masuk, pulang, auto, headless)
- Multi akun dari accounts.txt (masuk, pulang, auto, headless)
- Kalender aktivitas + export CSV
- Penjadwalan presensi (masuk & pulang)
- Klik aman dengan 4 metode fallback
- Screenshot error otomatis
- Dukungan undetected-chromedriver
"""

import os
import sys
import time
import csv
import traceback
from datetime import datetime, timedelta
from typing import List, Tuple, Optional

# ============================================================
# CEK DEPENDENSI
# ============================================================
try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.common.action_chains import ActionChains
    from selenium.common.exceptions import (
        TimeoutException, NoSuchElementException,
        WebDriverException, ElementNotInteractableException,
        ElementClickInterceptedException, StaleElementReferenceException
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
DELAY_BETWEEN_ACCOUNTS = 3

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

def print_step(msg, status="info"):
    icons = {
        "info": f"{Colors.BLUE}➜{Colors.RESET}",
        "success": f"{Colors.GREEN}✓{Colors.RESET}",
        "warning": f"{Colors.YELLOW}⚠{Colors.RESET}",
        "error": f"{Colors.RED}✗{Colors.RESET}",
        "wait": f"{Colors.CYAN}⏳{Colors.RESET}",
        "done": f"{Colors.GREEN}✅{Colors.RESET}",
    }
    print(f"{icons.get(status, icons['info'])} {msg}")

def print_banner(full_name="Pengguna", mode="Single"):
    banner = f"""
{Colors.CYAN}╔═══════════════════════════════════════════════════════════════════════════╗
║  {Colors.WHITE}{Colors.BOLD}STAR ASN BOT – Otomatisasi Absensi{Colors.RESET}{Colors.CYAN}                        ║
║  {Colors.DIM}Kementerian Imigrasi dan Pemasyarakatan{Colors.RESET}{Colors.CYAN}                  ║
║  {Colors.GREEN}Mode: {mode}{Colors.RESET}{Colors.CYAN}                                                    ║
╚═══════════════════════════════════════════════════════════════════════════════╝{Colors.RESET}
{Colors.GREEN}✓{Colors.RESET} Pengguna: {Colors.BOLD}{full_name}{Colors.RESET}
{Colors.GREEN}✓{Colors.RESET} Lokasi: Rutan Cipinang
"""
    print(banner)

# ============================================================
# UTILITY
# ============================================================
def load_accounts(file_path: str) -> List[Tuple[str, str]]:
    """Membaca file accounts.txt, return list (username, password)"""
    accounts = []
    if not os.path.exists(file_path):
        print_step(f"File {file_path} tidak ditemukan, membuat contoh...", "warning")
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write("# Format: username,password\n")
            f.write("199012272017121001,Kamazavi17\n")
            f.write("198805102015121001,Password123\n")
        return load_accounts(file_path)
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            parts = line.split(',')
            if len(parts) >= 2:
                user, pwd = parts[0].strip(), parts[1].strip()
                if user and pwd:
                    accounts.append((user, pwd))
    return accounts

def save_accounts(file_path: str, accounts: List[Tuple[str, str]]):
    """Menyimpan daftar akun ke file"""
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write("# Format: username,password\n")
        for user, pwd in accounts:
            f.write(f"{user},{pwd}\n")

# ============================================================
# KELAS UTAMA – STARASNBot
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

    # ---------- DRIVER SETUP ----------
    def _setup_driver(self):
        print_step("Menyiapkan browser...", "wait")
        if self.use_undetected:
            try:
                options = uc.ChromeOptions()
                if self.headless:
                    options.add_argument("--headless")
                options.add_argument("--window-size=1920,1080")
                options.add_argument("--start-maximized")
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
            options.add_argument("--window-size=1920,1080")
            options.add_argument("--start-maximized")
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
            options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
            self.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

        try:
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        except:
            pass
        self.wait = WebDriverWait(self.driver, 60)
        print_step("Browser siap", "success")

    # ---------- POPUP & CAPTCHA ----------
    def _close_announcement(self):
        try:
            modal = WebDriverWait(self.driver, 5).until(EC.presence_of_element_located((By.ID, "announcement")))
            if modal.is_displayed():
                try:
                    close_btn = self.driver.find_element(By.CSS_SELECTOR, "#announcement .btn-close")
                except:
                    close_btn = self.driver.find_element(By.CSS_SELECTOR, "#announcement .btn-primary")
                self._click_safely(close_btn, "tutup pengumuman")
                time.sleep(0.5)
        except:
            pass

    def _wait_for_captcha(self):
        print_step("Menunggu CAPTCHA PoW...", "wait")
        max_wait = 120
        start = time.time()
        while time.time() - start < max_wait:
            try:
                status = self.driver.find_element(By.ID, "kv_captcha_status")
                if "selesai" in status.text.lower():
                    return True
                if "spinner" not in status.get_attribute("innerHTML"):
                    inp = self.driver.find_element(By.ID, "kv_captcha_input")
                    if inp.get_attribute("value") != "":
                        return True
                time.sleep(1)
            except:
                time.sleep(1)
        return False

    def _handle_waf(self):
        if "waf/challenge" in self.driver.current_url:
            print_step("WAF Challenge terdeteksi, menunggu...", "warning")
            start = time.time()
            while "waf/challenge" in self.driver.current_url:
                if time.time() - start > 60:
                    raise Exception("WAF Challenge timeout")
                time.sleep(1)
            print_step("WAF Challenge selesai", "success")
            return True
        return False

    # ---------- KLIK AMAN (FALLBACK) ----------
    def _click_safely(self, element, desc="tombol", max_retry=5):
        """
        Mencoba mengklik elemen dengan berbagai metode:
        1. Scroll ke tengah + hilangkan overlay
        2. Tunggu clickable
        3. Klik biasa
        4. JavaScript click
        5. ActionChains
        """
        for attempt in range(max_retry):
            try:
                # Scroll ke elemen
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", element)
                time.sleep(0.5)

                # Coba hilangkan overlay/modal yang menghalangi
                try:
                    overlay = self.driver.find_element(By.CLASS_NAME, "modal-backdrop")
                    if overlay.is_displayed():
                        self.driver.execute_script("arguments[0].style.display='none';", overlay)
                        print_step("Overlay dihilangkan", "warning")
                        time.sleep(0.5)
                except:
                    pass

                # Tunggu hingga elemen bisa diklik
                WebDriverWait(self.driver, 10).until(EC.element_to_be_clickable(element))

                # Coba klik biasa
                element.click()
                return True

            except (ElementNotInteractableException, ElementClickInterceptedException, StaleElementReferenceException) as e:
                print_step(f"Klik biasa gagal (percobaan {attempt+1}): {str(e)[:50]}", "warning")
                try:
                    # JavaScript click
                    self.driver.execute_script("arguments[0].click();", element)
                    return True
                except:
                    try:
                        # ActionChains
                        ActionChains(self.driver).move_to_element(element).click().perform()
                        return True
                    except Exception as e2:
                        print_step(f"Semua metode klik gagal: {e2}", "error")

            except Exception as e:
                print_step(f"Error tak terduga: {e}", "error")

            time.sleep(1)  # jeda

        print_step(f"Gagal mengklik {desc} setelah {max_retry} percobaan", "error")
        return False

    # ---------- LOGIN ----------
    def login(self, retry=3):
        for attempt in range(retry):
            try:
                self.driver.get(LOGIN_URL)
                time.sleep(2)
                self._handle_waf()
                self._close_announcement()

                if not self._wait_for_captcha():
                    print_step("CAPTCHA gagal, reload...", "warning")
                    self.driver.refresh()
                    time.sleep(2)
                    self._close_announcement()
                    if not self._wait_for_captcha():
                        if attempt < retry - 1:
                            continue
                        else:
                            raise Exception("CAPTCHA PoW tidak selesai")

                # Tunggu elemen login
                username_field = WebDriverWait(self.driver, 20).until(
                    EC.presence_of_element_located((By.ID, "username"))
                )
                password_field = WebDriverWait(self.driver, 20).until(
                    EC.presence_of_element_located((By.ID, "password-input"))
                )
                submit_btn = WebDriverWait(self.driver, 20).until(
                    EC.element_to_be_clickable((By.ID, "submit_btn"))
                )

                # Scroll ke form
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", username_field)
                time.sleep(0.5)

                # Isi kredensial
                username_field.clear()
                username_field.send_keys(self.username)
                password_field.clear()
                password_field.send_keys(self.password)

                # Klik login
                self._click_safely(submit_btn, "tombol login")

                # Tunggu dashboard
                self.wait.until(EC.url_contains("/home/dashboard") or EC.url_contains("/waf/challenge"))
                self._handle_waf()
                self.wait.until(EC.url_contains("/home/dashboard"))

                # Ambil nama
                try:
                    name_elem = WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, ".user-name-text, .hero-name"))
                    )
                    self.full_name = name_elem.text.strip()
                except:
                    self.full_name = self.username

                # Tutup modal
                self._close_dashboard_modals()

                # Set lokasi
                try:
                    loc = WebDriverWait(self.driver, 5).until(
                        EC.presence_of_element_located((By.ID, "location"))
                    )
                    self.driver.execute_script(f"arguments[0].value = '{LOCATION}';", loc)
                except:
                    pass

                print_step(f"Login berhasil sebagai {self.full_name}", "success")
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
                btn = WebDriverWait(self.driver, 3).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, f"{modal} .btn-primary, {modal} .btn-close"))
                )
                self._click_safely(btn, f"tutup {modal}")
            except:
                pass

    # ---------- PRESENSI ----------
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
            print_step(f"Gagal baca status presensi: {e}", "error")
            return None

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
        if self._click_safely(status['in']['element'], "tombol masuk"):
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
        if self._click_safely(status['out']['element'], "tombol pulang"):
            time.sleep(1)
            # Konfirmasi SweetAlert
            try:
                confirm = WebDriverWait(self.driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(@class,'swal2-confirm') and contains(text(),'Ya, Presensi Pulang')]"))
                )
                self._click_safely(confirm, "konfirmasi pulang")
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

    # ---------- KALENDER ----------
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
            print_step(f"Gagal ambil rekap: {e}", "error")
            return []

    def print_calendar(self, data):
        if not data:
            print_step("Tidak ada data presensi.", "info")
            return
        headers = ["Tanggal Masuk", "Jam Masuk", "Tanggal Pulang", "Jam Pulang", "Jam Kerja", "Total Jam", "Keterangan"]
        col_widths = [16, 12, 16, 12, 12, 12, 30]
        print("\n" + "="*120)
        print(f"{Colors.BOLD}📅 KALENDER AKTIVITAS{Colors.RESET}")
        print("="*120)
        print("│ " + " │ ".join(f"{h:<{col_widths[i]}}" for i, h in enumerate(headers)) + " │")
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
        safe_user = "".join(c for c in username if c.isalnum() or c in "._-")
        filename = f"rekap_presensi_{safe_user}_{timestamp}.csv"
        headers = ["Tanggal Masuk", "Jam Masuk", "Tanggal Pulang", "Jam Pulang", "Jam Kerja", "Total Jam", "Keterangan"]
        try:
            with open(filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(headers)
                writer.writerows(data)
            print_step(f"✅ Data diexport ke {filename}", "success")
        except Exception as e:
            print_step(f"Gagal export CSV: {e}", "error")

    def run_calendar(self):
        try:
            self.driver.get(DASHBOARD_URL)
            time.sleep(2)
            if "login" in self.driver.current_url:
                self.login()
            else:
                self._close_dashboard_modals()
                try:
                    loc = self.driver.find_element(By.ID, "location")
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

    # ---------- JADWAL ----------
    def _wait_until_time(self, hour, minute, label):
        now = datetime.now()
        target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if target < now:
            target += timedelta(days=1)
        diff = (target - now).total_seconds()
        if diff <= 0:
            print_step(f"{label} sudah lewat, menjalankan sekarang...", "warning")
            return True
        print_step(f"⏳ Menunggu {label} ({target.strftime('%H:%M')})... ({int(diff)} detik)", "wait")
        while diff > 0:
            minutes, seconds = divmod(int(diff), 60)
            hours, minutes = divmod(minutes, 60)
            print(f"\r   Sisa waktu: {hours:02d}:{minutes:02d}:{seconds:02d}  ", end="")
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

        self.login()
        print(f"\n{Colors.BOLD}⏰ JADWAL PRESENSI{Colors.RESET}")
        print(f"  Masuk : {in_time_str}  |  Pulang : {out_time_str}")
        print("-"*50)

        self._wait_until_time(in_hour, in_min, "Presensi Masuk")
        self.do_presence(action="in")
        self._wait_until_time(out_hour, out_min, "Presensi Pulang")
        self.do_presence(action="out")

        print(f"\n{Colors.GREEN}✅ Semua presensi selesai sesuai jadwal{Colors.RESET}")
        time.sleep(5)

    # ---------- ERROR HANDLING ----------
    def _handle_error(self, error, context=""):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"error_{timestamp}.png"
        try:
            if self.driver:
                self.driver.save_screenshot(filename)
                print_step(f"Screenshot disimpan: {filename}", "info")
        except:
            pass
        print_step(f"Error ({context}): {error}", "error")
        traceback.print_exc()

    def close(self):
        if self.driver:
            try:
                self.driver.quit()
                print_step("Browser ditutup", "done")
            except:
                pass

    # ---------- RUN SINGLE ----------
    def run(self, action="auto"):
        try:
            self.login()
            print_banner(self.full_name, "Single")
            print_step(f"Mode: {action.upper()}", "info")
            print("-"*50)
            result = self.do_presence(action)
            print("\n" + "="*50)
            print(f"{Colors.GREEN}✅ PROSES SELESAI{Colors.RESET}" if result else f"{Colors.YELLOW}⚠ PROSES SELESAI DENGAN PERINGATAN{Colors.RESET}")
            print("="*50)
            print_step("Browser ditutup dalam 5 detik...", "wait")
            time.sleep(5)
        except Exception as e:
            self._handle_error(e, "run")
        finally:
            self.close()

# ============================================================
# FUNGSI MULTI AKUN
# ============================================================
def run_multi_accounts(action="auto", headless=False):
    accounts = load_accounts(WORDLIST_FILE)
    if not accounts:
        print_step("Tidak ada akun di wordlist!", "error")
        return

    total = len(accounts)
    print_banner(f"{total} akun", "Multi")
    print_step(f"Mode MULTI-AKUN – {action.upper()}", "info")
    print(f"Headless: {headless}\n")

    results = []
    for idx, (user, pwd) in enumerate(accounts, 1):
        print(f"\n{Colors.CYAN}[{idx}/{total}] Memproses: {user}{Colors.RESET}")
        bot = STARASNBot(headless=headless, username=user, password=pwd, use_undetected=True)
        start = time.time()
        try:
            bot.login(retry=2)
            success = bot.do_presence(action)
        except Exception as e:
            success = False
            bot.error_message = str(e)
        elapsed = time.time() - start
        status = f"{Colors.GREEN}BERHASIL{Colors.RESET}" if success else f"{Colors.RED}GAGAL{Colors.RESET}"
        if not success and hasattr(bot, 'error_message'):
            print(f"   {Colors.RED}✗ {bot.error_message}{Colors.RESET}")
        print(f"   Waktu: {elapsed:.2f}s | Status: {status}")
        results.append({
            "username": user,
            "name": bot.full_name if success else user,
            "success": success,
            "error": bot.error_message if hasattr(bot, 'error_message') else "",
            "elapsed": elapsed
        })
        bot.close()
        if idx < total:
            time.sleep(DELAY_BETWEEN_ACCOUNTS)

    # Rekap
    print("\n" + "="*60)
    print(f"{Colors.BOLD}📊 REKAP MULTI-AKUN{Colors.RESET}")
    print("="*60)
    ok = sum(1 for r in results if r['success'])
    print(f"Total: {total} | {Colors.GREEN}Berhasil: {ok}{Colors.RESET} | {Colors.RED}Gagal: {total-ok}{Colors.RESET}")
    for r in results:
        icon = f"{Colors.GREEN}✅{Colors.RESET}" if r['success'] else f"{Colors.RED}❌{Colors.RESET}"
        print(f"{icon} {r['name']} ({r['username']}) - {r['elapsed']:.2f}s" + (f" - {r['error']}" if not r['success'] else ""))
    print("="*60)

    # CSV
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_file = f"multi_results_{ts}.csv"
    try:
        with open(csv_file, 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f)
            w.writerow(["Username", "Nama", "Status", "Error", "Waktu"])
            for r in results:
                w.writerow([r['username'], r['name'], "Berhasil" if r['success'] else "Gagal", r['error'], f"{r['elapsed']:.2f}"])
        print_step(f"Rekap disimpan ke {csv_file}", "success")
    except Exception as e:
        print_step(f"Gagal simpan CSV: {e}", "error")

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
                                                                                   
  {Colors.GREEN}{Colors.BOLD}🌟 STAR ASN BOT – Versi Final & Stabil{Colors.RESET}{Colors.CYAN}                      
{Colors.RESET}

{Colors.BOLD}Pilih fitur:{Colors.RESET}
  {Colors.GREEN}[1]{Colors.RESET} Presensi Masuk (Single)
  {Colors.GREEN}[2]{Colors.RESET} Presensi Pulang (Single)
  {Colors.GREEN}[3]{Colors.RESET} Auto (Single)
  {Colors.GREEN}[4]{Colors.RESET} Headless Auto (Single)
  {Colors.GREEN}[5]{Colors.RESET} Kalender Aktivitas + CSV
  {Colors.GREEN}[6]{Colors.RESET} Jadwalkan Presensi
  {Colors.GREEN}[7]{Colors.RESET} Multi-Akun: Masuk
  {Colors.GREEN}[8]{Colors.RESET} Multi-Akun: Pulang
  {Colors.GREEN}[9]{Colors.RESET} Multi-Akun: Auto
  {Colors.GREEN}[10]{Colors.RESET} Multi-Akun: Headless Auto
  {Colors.GREEN}[11]{Colors.RESET} Ganti Akun Default
  {Colors.RED}[0]{Colors.RESET} Keluar
"""
    print(menu)
    return input(f"{Colors.BOLD}Pilihan Anda{Colors.RESET} [0-11]: ").strip()

def set_default_account():
    global DEFAULT_USERNAME, DEFAULT_PASSWORD
    print(f"\n{Colors.BOLD}🔐 GANTI AKUN DEFAULT{Colors.RESET}")
    user = input("Username baru (kosongkan jika tetap): ").strip()
    pwd = input("Password baru (kosongkan jika tetap): ").strip()
    if user:
        DEFAULT_USERNAME = user
    if pwd:
        DEFAULT_PASSWORD = pwd
    print_step("Akun default diperbarui", "success")

# ============================================================
# MAIN
# ============================================================
DEFAULT_USERNAME = "199012272017121001"
DEFAULT_PASSWORD = "Kamazavi17"

def main():
    try:
        import selenium, webdriver_manager
    except:
        print(f"{Colors.RED}Error: Selenium atau webdriver-manager tidak terinstall{Colors.RESET}")
        print("Install: pip install selenium webdriver-manager undetected-chromedriver")
        sys.exit(1)

    if not os.path.exists(WORDLIST_FILE):
        with open(WORDLIST_FILE, 'w', encoding='utf-8') as f:
            f.write("# Format: username,password\n")
            f.write("199012272017121001,Kamazavi17\n")
            f.write("198805102015121001,Password123\n")

    while True:
        choice = show_menu()
        if choice == "0":
            print(f"\n{Colors.GREEN}Terima kasih! 👋{Colors.RESET}")
            sys.exit(0)

        elif choice == "1":
            bot = STARASNBot(headless=False, username=DEFAULT_USERNAME, password=DEFAULT_PASSWORD)
            bot.run("in")
            input("\nTekan Enter untuk kembali...")
        elif choice == "2":
            bot = STARASNBot(headless=False, username=DEFAULT_USERNAME, password=DEFAULT_PASSWORD)
            bot.run("out")
            input("\nTekan Enter untuk kembali...")
        elif choice == "3":
            bot = STARASNBot(headless=False, username=DEFAULT_USERNAME, password=DEFAULT_PASSWORD)
            bot.run("auto")
            input("\nTekan Enter untuk kembali...")
        elif choice == "4":
            bot = STARASNBot(headless=True, username=DEFAULT_USERNAME, password=DEFAULT_PASSWORD)
            bot.run("auto")
            input("\nTekan Enter untuk kembali...")

        elif choice == "5":
            bot = STARASNBot(headless=False, username=DEFAULT_USERNAME, password=DEFAULT_PASSWORD)
            bot.run_calendar()
            input("\nTekan Enter untuk kembali...")

        elif choice == "6":
            print(f"\n{Colors.BOLD}⏰ JADWALKAN PRESENSI{Colors.RESET}")
            in_time = input("Jam Masuk (HH:MM): ").strip()
            out_time = input("Jam Pulang (HH:MM): ").strip()
            try:
                datetime.strptime(in_time, "%H:%M")
                datetime.strptime(out_time, "%H:%M")
            except:
                print_step("Format waktu salah!", "error")
                input("Tekan Enter...")
                continue
            bot = STARASNBot(headless=True, username=DEFAULT_USERNAME, password=DEFAULT_PASSWORD)
            bot.run_scheduled(in_time, out_time)
            input("\nTekan Enter untuk kembali...")

        elif choice == "7":
            run_multi_accounts(action="in", headless=False)
            input("\nTekan Enter untuk kembali...")
        elif choice == "8":
            run_multi_accounts(action="out", headless=False)
            input("\nTekan Enter untuk kembali...")
        elif choice == "9":
            run_multi_accounts(action="auto", headless=False)
            input("\nTekan Enter untuk kembali...")
        elif choice == "10":
            run_multi_accounts(action="auto", headless=True)
            input("\nTekan Enter untuk kembali...")

        elif choice == "11":
            set_default_account()

        else:
            print(f"{Colors.RED}Pilihan tidak valid.{Colors.RESET}")
            time.sleep(1)

if __name__ == "__main__":
    main()
