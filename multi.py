#!/usr/bin/env python3
"""
STAR ASN BOT - Otomatisasi Absensi Multi-Akun
=============================================
Fitur:
- Login otomatis dengan CAPTCHA PoW
- Mendukung banyak akun dari wordlist (accounts.txt)
- Presensi masuk dan pulang untuk setiap akun
- Mode headless untuk eksekusi background
- Rekap hasil per akun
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
LOGIN_URL = "https://star-asn.kemenimipas.go.id/authentication/login"
DASHBOARD_URL = "https://star-asn.kemenimipas.go.id/home/dashboard"
LOCATION = "-6.215224605755917,106.8847054949594"
WORDLIST_FILE = "accounts.txt"  # File berisi username,password per baris
DELAY_BETWEEN_ACCOUNTS = 3  # Detik jeda antar akun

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

def print_banner():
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
║  {Colors.GREEN}{Colors.BOLD}🌟 STAR ASN BOT - Multi-Akun Otomatisasi Absensi{Colors.RESET}{Colors.CYAN}          ║
║  {Colors.DIM}Kementerian Imigrasi dan Pemasyarakatan{Colors.RESET}{Colors.CYAN}                  ║
║                                                                                   ║
╚═══════════════════════════════════════════════════════════════════════════════╝{Colors.RESET}

{Colors.GREEN}✓{Colors.RESET} Script siap digunakan
{Colors.GREEN}✓{Colors.RESET} Lokasi: Rutan Cipinang
{Colors.GREEN}✓{Colors.RESET} File Wordlist: {Colors.BOLD}{WORDLIST_FILE}{Colors.RESET}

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

def load_accounts(file_path):
    """Membaca file wordlist dan mengembalikan list akun."""
    accounts = []
    if not os.path.exists(file_path):
        print_step(f"File {file_path} tidak ditemukan! Buat file dengan format username,password per baris.", "error")
        return accounts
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

# ============================================================
# KELAS BOT UNTUK SATU AKUN
# ============================================================
class STARASNBotSingle:
    def __init__(self, username, password, headless=False):
        self.username = username
        self.password = password
        self.full_name = username
        self.headless = headless
        self.driver = None
        self.wait = None
        self.success = False
        self.error_message = ""
        self._setup_driver()

    def _setup_driver(self):
        """Setup Chrome driver dengan opsi modern."""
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
            self.wait = WebDriverWait(self.driver, 60)
            self.driver.maximize_window()
        except Exception as e:
            self.success = False
            self.error_message = str(e)
            raise

    def _close_announcement_popup(self):
        try:
            modal = WebDriverWait(self.driver, 5).until(EC.presence_of_element_located((By.ID, "announcement")))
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
        max_wait = 60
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

    def login(self):
        """Proses login untuk satu akun."""
        try:
            self.driver.get(LOGIN_URL)
            time.sleep(2)
            self._close_announcement_popup()
            if not self._wait_for_captcha():
                self.driver.refresh()
                time.sleep(2)
                self._close_announcement_popup()
                if not self._wait_for_captcha():
                    self.success = False
                    self.error_message = "CAPTCHA PoW tidak selesai"
                    return False
            submit_btn = self.wait.until(EC.element_to_be_clickable((By.ID, "submit_btn")))
            username_field = self.driver.find_element(By.ID, "username")
            username_field.clear()
            username_field.send_keys(self.username)
            password_field = self.driver.find_element(By.ID, "password-input")
            password_field.clear()
            password_field.send_keys(self.password)
            submit_btn.click()
            self.wait.until(EC.url_contains("/home/dashboard"))
            # Ambil nama dari dashboard
            try:
                name_elem = self.driver.find_element(By.CSS_SELECTOR, ".user-name-text")
                self.full_name = name_elem.text.strip()
            except:
                try:
                    name_elem = self.driver.find_element(By.CSS_SELECTOR, ".hero-name")
                    self.full_name = name_elem.text.strip()
                except:
                    self.full_name = self.username
            # Tutup modal
            for modal in ["#announcement", "#survey"]:
                try:
                    close_btn = WebDriverWait(self.driver, 3).until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, f"{modal} .btn-primary, {modal} .btn-close"))
                    )
                    close_btn.click()
                    time.sleep(0.5)
                except:
                    pass
            # Set lokasi
            try:
                loc = WebDriverWait(self.driver, 5).until(EC.presence_of_element_located((By.ID, "location")))
                self.driver.execute_script(f"arguments[0].value = '{LOCATION}';", loc)
            except:
                pass
            self.success = True
            return True
        except Exception as e:
            self.success = False
            self.error_message = str(e)
            return False

    def do_presence(self, action="auto"):
        """Melakukan presensi untuk akun ini."""
        if not self.success:
            return False
        try:
            in_btn = self.driver.find_element(By.ID, "presence-in")
            out_btn = self.driver.find_element(By.ID, "presence-out")
            in_done = "done" in in_btn.get_attribute("class")
            out_done = "done" in out_btn.get_attribute("class")
            in_disabled = in_btn.get_attribute("disabled") is not None
            out_disabled = out_btn.get_attribute("disabled") is not None

            if action == "in" or (action == "auto" and not in_done and not in_disabled):
                if not in_done and not in_disabled:
                    try:
                        WebDriverWait(self.driver, 10).until(EC.element_to_be_clickable(in_btn))
                        in_btn.click()
                        time.sleep(2)
                    except:
                        self.driver.execute_script("arguments[0].click();", in_btn)
                        time.sleep(2)
            if action == "out" or (action == "auto" and not out_done and not out_disabled):
                if not out_done and not out_disabled:
                    try:
                        WebDriverWait(self.driver, 10).until(EC.element_to_be_clickable(out_btn))
                        out_btn.click()
                        time.sleep(1)
                        try:
                            confirm = WebDriverWait(self.driver, 5).until(
                                EC.element_to_be_clickable((By.XPATH, "//button[contains(@class,'swal2-confirm') and contains(text(),'Ya, Presensi Pulang')]"))
                            )
                            confirm.click()
                            time.sleep(1)
                        except:
                            pass
                        time.sleep(2)
                    except:
                        self.driver.execute_script("arguments[0].click();", out_btn)
                        time.sleep(1)
                        try:
                            confirm = WebDriverWait(self.driver, 5).until(
                                EC.element_to_be_clickable((By.XPATH, "//button[contains(@class,'swal2-confirm') and contains(text(),'Ya, Presensi Pulang')]"))
                            )
                            confirm.click()
                            time.sleep(1)
                        except:
                            pass
                        time.sleep(2)
            return True
        except Exception as e:
            self.error_message = str(e)
            return False

    def close(self):
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass

    def run(self, action="auto"):
        """Jalankan login + presensi untuk satu akun."""
        try:
            if self.login():
                self.do_presence(action)
            return self.success
        except Exception as e:
            self.success = False
            self.error_message = str(e)
            return False
        finally:
            self.close()

# ============================================================
# FUNGSI MULTI-AKUN
# ============================================================
def run_multi_accounts(action="auto", headless=True, accounts=None):
    """Menjalankan presensi untuk banyak akun."""
    if accounts is None:
        accounts = load_accounts(WORDLIST_FILE)
    if not accounts:
        print_step("Tidak ada akun yang valid!", "error")
        return

    print_banner()
    print_step(f"Mode: MULTI-AKUN (Total {len(accounts)} akun)", "info")
    print_step(f"Headless: {headless}", "info")
    print_step(f"Aksi: {action.upper()}", "info")
    print("-"*60)

    results = []
    for idx, (username, password) in enumerate(accounts, start=1):
        print(f"\n{Colors.CYAN}[{idx}/{len(accounts)}] Memproses akun: {username}{Colors.RESET}")
        bot = STARASNBotSingle(username, password, headless=headless)
        start_time = time.time()
        success = bot.run(action)
        elapsed = time.time() - start_time
        status_text = f"{Colors.GREEN}BERHASIL{Colors.RESET}" if success else f"{Colors.RED}GAGAL{Colors.RESET}"
        if not success and bot.error_message:
            print(f"   {Colors.RED}✗ Error: {bot.error_message}{Colors.RESET}")
        print(f"   Waktu: {elapsed:.2f}s | Status: {status_text}")
        results.append({
            "username": username,
            "full_name": bot.full_name if success else username,
            "success": success,
            "error": bot.error_message,
            "elapsed": elapsed
        })
        if idx < len(accounts):
            print_step(f"Menunggu {DELAY_BETWEEN_ACCOUNTS} detik sebelum akun berikutnya...", "wait")
            time.sleep(DELAY_BETWEEN_ACCOUNTS)

    # Tampilkan rekap
    print("\n" + "="*60)
    print(f"{Colors.BOLD}📊 REKAP HASIL MULTI-AKUN{Colors.RESET}")
    print("="*60)
    success_count = sum(1 for r in results if r['success'])
    fail_count = len(results) - success_count
    print(f"Total akun: {len(results)}")
    print(f"{Colors.GREEN}Berhasil: {success_count}{Colors.RESET}")
    print(f"{Colors.RED}Gagal: {fail_count}{Colors.RESET}")
    print("-"*60)
    for r in results:
        status_icon = f"{Colors.GREEN}✅{Colors.RESET}" if r['success'] else f"{Colors.RED}❌{Colors.RESET}"
        print(f"{status_icon} {r['full_name']} ({r['username']}) - {r['elapsed']:.2f}s" + (f" - {r['error']}" if not r['success'] else ""))
    print("="*60)

    # Export hasil ke CSV
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_file = f"multi_account_results_{timestamp}.csv"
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
                                                                                   
  {Colors.GREEN}{Colors.BOLD}🌟 STAR ASN BOT - Multi-Akun Absensi{Colors.RESET}{Colors.CYAN}                      
  {Colors.DIM}Kementerian Imigrasi dan Pemasyarakatan{Colors.RESET}{Colors.CYAN}                  
{Colors.RESET}

{Colors.BOLD}Pilih mode:{Colors.RESET}
  {Colors.GREEN}[1]{Colors.RESET} Presensi Masuk (Semua Akun)
  {Colors.GREEN}[2]{Colors.RESET} Presensi Pulang (Semua Akun)
  {Colors.GREEN}[3]{Colors.RESET} Auto (Masuk+Pulang) - Semua Akun
  {Colors.GREEN}[4]{Colors.RESET} Auto Headless (Background)
  {Colors.GREEN}[5]{Colors.RESET} Buat File Wordlist Contoh
  {Colors.RED}[0]{Colors.RESET} Keluar

{Colors.DIM}File wordlist: {Colors.BOLD}{WORDLIST_FILE}{Colors.RESET}
"""
    print(menu)
    return input(f"{Colors.BOLD}Pilihan Anda{Colors.RESET} [1-5/0]: ").strip()

def create_sample_wordlist():
    """Membuat file wordlist contoh dengan 25 akun."""
    sample_data = [
        ("199012272017121001", "Kamazavi17"),
        ("198805102015121001", "Password123"),
        ("199109152018121001", "SecurePass456"),
        ("198702202014121001", "MyPassword789"),
        ("199311052019121001", "StarAsn2024"),
        ("198412302011121001", "Admin12345"),
        ("199007172016121001", "User67890"),
        ("198805102015121002", "Pass98765"),
        ("199109152018121002", "Secure4321"),
        ("198702202014121002", "MyPass000"),
        ("199311052019121002", "StarBot123"),
        ("198412302011121002", "Admin5678"),
        ("199007172016121002", "User11223"),
        ("198805102015121003", "PasswordABC"),
        ("199109152018121003", "SecureXYZ"),
        ("198702202014121003", "MyPass456"),
        ("199311052019121003", "StarBot456"),
        ("198412302011121003", "Admin9012"),
        ("199007172016121003", "User33445"),
        ("198805102015121004", "Pass7890"),
        ("199109152018121004", "Secure567"),
        ("198702202014121004", "MyPass890"),
        ("199311052019121004", "StarBot789"),
        ("198412302011121004", "Admin3456"),
        ("199007172016121004", "User55667"),
    ]
    try:
        with open(WORDLIST_FILE, 'w', encoding='utf-8') as f:
            f.write("# Format: username,password\n")
            for user, pwd in sample_data:
                f.write(f"{user},{pwd}\n")
        print_step(f"File wordlist contoh berhasil dibuat: {WORDLIST_FILE} ({len(sample_data)} akun)", "success")
    except Exception as e:
        print_step(f"Gagal membuat file: {e}", "error")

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

    while True:
        choice = show_menu()
        if choice == "0":
            print(f"\n{Colors.GREEN}Terima kasih! Sampai jumpa 👋{Colors.RESET}")
            sys.exit(0)
        elif choice == "1":
            run_multi_accounts(action="in", headless=False)
            input(f"\n{Colors.BOLD}Tekan Enter untuk kembali ke menu...{Colors.RESET}")
        elif choice == "2":
            run_multi_accounts(action="out", headless=False)
            input(f"\n{Colors.BOLD}Tekan Enter untuk kembali ke menu...{Colors.RESET}")
        elif choice == "3":
            run_multi_accounts(action="auto", headless=False)
            input(f"\n{Colors.BOLD}Tekan Enter untuk kembali ke menu...{Colors.RESET}")
        elif choice == "4":
            run_multi_accounts(action="auto", headless=True)
            input(f"\n{Colors.BOLD}Tekan Enter untuk kembali ke menu...{Colors.RESET}")
        elif choice == "5":
            create_sample_wordlist()
            input(f"\n{Colors.BOLD}Tekan Enter untuk kembali ke menu...{Colors.RESET}")
        else:
            print(f"{Colors.RED}Pilihan tidak valid.{Colors.RESET}\n")

if __name__ == "__main__":
    main()