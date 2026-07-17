#!/usr/bin/env python3
"""
STAR ASN BOT - Multi-Akun & WAF Bypass
=======================================
Script otomatis untuk login dan presensi di STAR ASN dengan dukungan:
- WAF Challenge bypass (undetected-chromedriver)
- Multi-akun (25+ akun)
- Presensi masuk / pulang / auto
- Tampilan modern dengan logging
"""

import os
import sys
import time
import csv
import json
import random
import traceback
from datetime import datetime, timedelta
from typing import List, Dict, Optional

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
    from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException, ElementNotInteractableException
except ImportError:
    print("Error: Selenium tidak terinstall. Jalankan: pip install selenium webdriver-manager undetected-chromedriver")
    sys.exit(1)

try:
    import undetected_chromedriver as uc
    HAS_UNDETECTED = True
except ImportError:
    HAS_UNDETECTED = False
    print("⚠️ undetected-chromedriver tidak terinstall. Install: pip install undetected-chromedriver")
    print("   Akan menggunakan Selenium biasa (mungkin terdeteksi WAF).")

# ============================================================
# KONFIGURASI
# ============================================================
LOGIN_URL = "https://star-asn.kemenimipas.go.id/authentication/login"
DASHBOARD_URL = "https://star-asn.kemenimipas.go.id/home/dashboard"
WAF_CHALLENGE_URL = "https://star-asn.kemenimipas.go.id/waf/challenge?original_url=/authentication/login"
LOCATION = "-6.215224605755917,106.8847054949594"  # Rutan Cipinang

# ============================================================
# WORDLIST AKUN (25 akun contoh)
# ============================================================
ACCOUNT_WORDLIST = [
    {"username": "198501112007031001", "password": "Agus1985", "name": "AGUS HENDRO RIYANTO"},
    {"username": "199112282018122002", "password": "Kamazavi18", "name": "SITI AISYAH"},
    {"username": "199201292019123003", "password": "Kamazavi19", "name": "BUDI SANTOSO"},
    {"username": "199302302020124004", "password": "Kamazavi20", "name": "DEWI KARTIKA"},
    {"username": "199403312021125005", "password": "Kamazavi21", "name": "ANDI PRATAMA"},
    {"username": "199504012022126006", "password": "Kamazavi22", "name": "RINA MULYANI"},
    {"username": "199605022023127007", "password": "Kamazavi23", "name": "FAISAL RIZKY"},
    {"username": "199706032024128008", "password": "Kamazavi24", "name": "LISA ANGGRAINI"},
    {"username": "199807042025129009", "password": "Kamazavi25", "name": "DIMAS ADI"},
    {"username": "199908052026130010", "password": "Kamazavi26", "name": "PUTRI MAYA"},
    {"username": "200009062027131011", "password": "Kamazavi27", "name": "HENDRA GUNAWAN"},
    {"username": "200110072028132012", "password": "Kamazavi28", "name": "RATNA SARI"},
    {"username": "200211082029133013", "password": "Kamazavi29", "name": "AGUS WAHYUDI"},
    {"username": "200312092030134014", "password": "Kamazavi30", "name": "SARI DEWI"},
    {"username": "200413102031135015", "password": "Kamazavi31", "name": "IRVAN SETIAWAN"},
    {"username": "200514112032136016", "password": "Kamazavi32", "name": "MAYA SEPTIA"},
    {"username": "200615122033137017", "password": "Kamazavi33", "name": "DEDY PRASETYO"},
    {"username": "200716132034138018", "password": "Kamazavi34", "name": "RINI ASTUTI"},
    {"username": "200817142035139019", "password": "Kamazavi35", "name": "FERDIAN ALAMSYAH"},
    {"username": "200918152036140020", "password": "Kamazavi36", "name": "ANISA RAHMA"},
    {"username": "201019162037141021", "password": "Kamazavi37", "name": "ROBI DARMAWAN"},
    {"username": "201120172038142022", "password": "Kamazavi38", "name": "SILVIA KUSUMA"},
    {"username": "201221182039143023", "password": "Kamazavi39", "name": "ALEXANDER HUTAGAOL"},
    {"username": "201322192040144024", "password": "Kamazavi40", "name": "NOVI ALVIONITA"},
    {"username": "201423202041145025", "password": "Kamazavi41", "name": "RIZAL FAHMI"},
]

# ============================================================
# WARNA & UTILITY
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
║  {Colors.GREEN}{Colors.BOLD}🌟 STAR ASN BOT - Multi Akun & WAF Bypass{Colors.RESET}{Colors.CYAN}                 ║
║  {Colors.DIM}Kementerian Imigrasi dan Pemasyarakatan{Colors.RESET}{Colors.CYAN}                  ║
║                                                                                   ║
╚═══════════════════════════════════════════════════════════════════════════════╝{Colors.RESET}

{Colors.GREEN}✓{Colors.RESET} {Colors.BOLD}{len(ACCOUNT_WORDLIST)}{Colors.RESET} akun siap digunakan
{Colors.GREEN}✓{Colors.RESET} Lokasi: Rutan Cipinang
{Colors.GREEN}✓{Colors.RESET} Mode: {Colors.BOLD}WAF Bypass{Colors.RESET} aktif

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

# ============================================================
# KELAS STARASNBot (Single Akun) - DENGAN WAF HANDLING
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
            self.driver = webdriver.Chrome(service=Service(), options=options)
        
        # Sembunyikan tanda webdriver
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
        """Proses login dengan retry jika WAF challenge muncul."""
        for attempt in range(retry):
            try:
                print_step(f"Login attempt {attempt+1}/{retry} untuk {self.username}", "info")
                self.driver.get(LOGIN_URL)
                time.sleep(2)
                
                # Cek WAF Challenge
                if self._handle_waf_challenge():
                    time.sleep(2)
                    # Refresh halaman login setelah WAF selesai
                    self.driver.get(LOGIN_URL)
                    time.sleep(2)
                
                # Tutup popup pengumuman
                self._close_announcement_popup()
                
                # Tunggu CAPTCHA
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
                
                # Tunggu tombol login aktif
                submit_btn = self.wait.until(EC.element_to_be_clickable((By.ID, "submit_btn")))
                
                # Isi kredensial
                username_field = self.driver.find_element(By.ID, "username")
                username_field.clear()
                username_field.send_keys(self.username)
                
                password_field = self.driver.find_element(By.ID, "password-input")
                password_field.clear()
                password_field.send_keys(self.password)
                
                # Klik login
                submit_btn.click()
                
                # Tunggu dashboard atau redirect
                print_step("Menunggu dashboard...", "wait")
                self.wait.until(EC.url_contains("/home/dashboard") or EC.url_contains("/waf/challenge"))
                
                # Cek WAF Challenge lagi setelah login
                if self._handle_waf_challenge():
                    # Tunggu redirect ke dashboard
                    self.wait.until(EC.url_contains("/home/dashboard"))
                
                print_step(f"✅ Login berhasil untuk {self.username}", "success")
                
                # Ambil nama dari dashboard
                try:
                    name_elem = self.driver.find_element(By.CSS_SELECTOR, ".user-name-text, .hero-name")
                    self.full_name = name_elem.text.strip()
                except:
                    self.full_name = self.username
                
                # Tutup modal dashboard
                self._close_dashboard_modals()
                
                # Set lokasi
                try:
                    loc = WebDriverWait(self.driver, 5).until(EC.presence_of_element_located((By.ID, "location")))
                    self.driver.execute_script(f"arguments[0].value = '{LOCATION}';", loc)
                except:
                    pass
                
                return True
                
            except Exception as e:
                print_step(f"Login attempt {attempt+1} gagal: {e}", "error")
                if attempt < retry - 1:
                    print_step("Mencoba lagi...", "wait")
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
        
        print_step(f"Status presensi {self.full_name}:", "info")
        in_status = "✅" if status['in']['done'] else "❌"
        out_status = "✅" if status['out']['done'] else "❌"
        print(f"  Masuk: {in_status} | Pulang: {out_status}")
        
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

    def close(self):
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass

# ============================================================
# FUNGSI MULTI-AKUN
# ============================================================
def run_multi_accounts(action="auto", headless=False, account_list=None, use_undetected=True, delay_between=5):
    """
    Menjalankan presensi untuk banyak akun.
    """
    if account_list is None:
        account_list = ACCOUNT_WORDLIST
    
    total = len(account_list)
    results = []
    
    print_banner()
    print_step(f"Menjalankan {action.upper()} untuk {total} akun", "info")
    print(f"{Colors.DIM}Delay antar akun: {delay_between} detik{Colors.RESET}")
    print("="*60)
    
    for idx, acc in enumerate(account_list, 1):
        username = acc.get("username", "")
        password = acc.get("password", "")
        name = acc.get("name", username)
        
        print_step(f"[{idx}/{total}] Memproses akun: {name} ({username})", "info")
        
        bot = None
        try:
            bot = STARASNBot(
                headless=headless,
                username=username,
                password=password,
                use_undetected=use_undetected
            )
            bot.login(retry=3)
            result = bot.do_presence(action)
            results.append({
                "username": username,
                "name": name,
                "success": result,
                "status": "BERHASIL" if result else "GAGAL"
            })
            print_step(f"✅ {name} selesai ({'BERHASIL' if result else 'GAGAL'})", "success" if result else "error")
            
        except Exception as e:
            print_step(f"❌ Error pada {name}: {e}", "error")
            results.append({
                "username": username,
                "name": name,
                "success": False,
                "status": f"ERROR: {str(e)[:50]}"
            })
        finally:
            if bot:
                bot.close()
                time.sleep(delay_between)
        
        # Progress
        print_progress(idx, total, prefix="Progress", suffix=f"{idx}/{total}")
    
    print("\n" + "="*60)
    print(f"{Colors.BOLD}📊 HASIL REKAP PRESENSI MULTI-AKUN{Colors.RESET}")
    print("="*60)
    success_count = sum(1 for r in results if r["success"])
    print(f"  Total akun : {total}")
    print(f"  Berhasil   : {Colors.GREEN}{success_count}{Colors.RESET}")
    print(f"  Gagal      : {Colors.RED}{total - success_count}{Colors.RESET}")
    print("="*60)
    
    # Tampilkan detail
    for r in results:
        status_color = Colors.GREEN if r["success"] else Colors.RED
        print(f"  {r['name']:20} : {status_color}{r['status']}{Colors.RESET}")
    
    # Simpan hasil ke CSV
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"hasil_presensi_multi_{timestamp}.csv"
    try:
        with open(filename, mode='w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=["username", "name", "success", "status"])
            writer.writeheader()
            writer.writerows(results)
        print_step(f"Hasil disimpan ke {filename}", "success")
    except Exception as e:
        print_step(f"Gagal simpan CSV: {e}", "warning")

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
                                                                                   
  {Colors.GREEN}{Colors.BOLD}🌟 STAR ASN BOT - Multi Akun & WAF Bypass{Colors.RESET}{Colors.CYAN}                 
{Colors.RESET}

{Colors.BOLD}Pilih mode:{Colors.RESET}
  {Colors.GREEN}[1]{Colors.RESET} Presensi Masuk (Semua akun)
  {Colors.GREEN}[2]{Colors.RESET} Presensi Pulang (Semua akun)
  {Colors.GREEN}[3]{Colors.RESET} Auto (Masuk+Pulang) - Semua akun
  {Colors.GREEN}[4]{Colors.RESET} Headless Auto (Background)
  {Colors.GREEN}[5]{Colors.RESET} Pilih Akun Manual (Single)
  {Colors.GREEN}[6]{Colors.RESET} Edit Wordlist Akun
  {Colors.GREEN}[7]{Colors.RESET} Bantuan
  {Colors.RED}[0]{Colors.RESET} Keluar

{Colors.DIM}Jumlah akun: {Colors.BOLD}{len(ACCOUNT_WORDLIST)}{Colors.RESET}
"""
    print(menu)
    return input(f"{Colors.BOLD}Pilihan Anda{Colors.RESET} [0-7]: ").strip()

def edit_wordlist():
    """Edit wordlist akun."""
    print(f"\n{Colors.BOLD}📝 EDIT WORDLIST AKUN{Colors.RESET}")
    print("="*50)
    print(f"Total akun saat ini: {len(ACCOUNT_WORDLIST)}")
    print("Format: username,password,nama")
    print("Contoh: 199012272017121001,Kamazavi17,FATHURRAHMAN JAMIL")
    print("-"*50)
    
    choice = input("Mau tambah akun? (y/n): ").strip().lower()
    if choice == 'y':
        new_username = input("Username: ").strip()
        new_password = input("Password: ").strip()
        new_name = input("Nama: ").strip()
        if new_username and new_password:
            ACCOUNT_WORDLIST.append({"username": new_username, "password": new_password, "name": new_name or new_username})
            print_step(f"Akun {new_name} ditambahkan!", "success")
            print(f"Total akun sekarang: {len(ACCOUNT_WORDLIST)}")
        else:
            print_step("Data tidak lengkap!", "error")
    
    # Tampilkan daftar akun
    print("\n📋 DAFTAR AKUN:")
    for idx, acc in enumerate(ACCOUNT_WORDLIST, 1):
        print(f"  {idx}. {acc.get('name', acc.get('username'))} ({acc.get('username')})")
    
    input("\nTekan Enter untuk kembali...")

def select_single_account():
    """Pilih satu akun dari wordlist."""
    print(f"\n{Colors.BOLD}👤 PILIH AKUN MANUAL{Colors.RESET}")
    print("="*50)
    for idx, acc in enumerate(ACCOUNT_WORDLIST, 1):
        print(f"  {idx}. {acc.get('name', acc.get('username'))} ({acc.get('username')})")
    print("-"*50)
    choice = input(f"Pilih nomor akun [1-{len(ACCOUNT_WORDLIST)}]: ").strip()
    try:
        idx = int(choice) - 1
        if 0 <= idx < len(ACCOUNT_WORDLIST):
            acc = ACCOUNT_WORDLIST[idx]
            print_step(f"Memilih akun: {acc.get('name')} ({acc.get('username')})", "info")
            
            # Jalankan single akun
            action = input("Aksi (in/out/auto): ").strip().lower()
            if action not in ["in", "out", "auto"]:
                action = "auto"
            
            bot = STARASNBot(
                headless=False,
                username=acc.get("username"),
                password=acc.get("password"),
                use_undetected=True
            )
            try:
                bot.login()
                bot.do_presence(action)
                input("\nTekan Enter untuk kembali...")
            except Exception as e:
                print_step(f"Error: {e}", "error")
            finally:
                bot.close()
        else:
            print_step("Nomor tidak valid!", "error")
    except:
        print_step("Input tidak valid!", "error")

# ============================================================
# MAIN
# ============================================================
def main():
    try:
        import selenium, webdriver_manager
    except ImportError:
        print(f"{Colors.RED}Error: Selenium tidak terinstall{Colors.RESET}")
        print("Install: pip install selenium webdriver-manager undetected-chromedriver")
        sys.exit(1)
    
    print_banner()
    
    while True:
        choice = show_menu()
        
        if choice == "0":
            print(f"\n{Colors.GREEN}Terima kasih! Sampai jumpa 👋{Colors.RESET}")
            sys.exit(0)
        elif choice == "1":
            run_multi_accounts(action="in", headless=False, use_undetected=True, delay_between=3)
            input(f"\n{Colors.BOLD}Tekan Enter untuk kembali ke menu...{Colors.RESET}")
        elif choice == "2":
            run_multi_accounts(action="out", headless=False, use_undetected=True, delay_between=3)
            input(f"\n{Colors.BOLD}Tekan Enter untuk kembali ke menu...{Colors.RESET}")
        elif choice == "3":
            run_multi_accounts(action="auto", headless=False, use_undetected=True, delay_between=3)
            input(f"\n{Colors.BOLD}Tekan Enter untuk kembali ke menu...{Colors.RESET}")
        elif choice == "4":
            run_multi_accounts(action="auto", headless=True, use_undetected=True, delay_between=2)
            input(f"\n{Colors.BOLD}Tekan Enter untuk kembali ke menu...{Colors.RESET}")
        elif choice == "5":
            select_single_account()
        elif choice == "6":
            edit_wordlist()
        elif choice == "7":
            show_help()
        else:
            print(f"{Colors.RED}Pilihan tidak valid.{Colors.RESET}\n")

def show_help():
    help_text = f"""
{Colors.CYAN}╔═══════════════════════════════════════════════════════════════════════════╗
║  {Colors.WHITE}{Colors.BOLD}📖 PANDUAN - STAR ASN BOT MULTI AKUN{Colors.RESET}{Colors.CYAN}                        ║
╚═══════════════════════════════════════════════════════════════════════════════╝{Colors.RESET}

{Colors.BOLD}📌 FITUR{Colors.RESET}
  • WAF Challenge bypass dengan undetected-chromedriver
  • Multi-akun (25+ akun)
  • Presensi masuk / pulang / auto
  • Headless mode untuk background
  • Export hasil ke CSV

{Colors.BOLD}🔧 PERSYARATAN{Colors.RESET}
  • Python 3.7+
  • Chrome browser
  • Install: {Colors.CYAN}pip install selenium webdriver-manager undetected-chromedriver{Colors.RESET}

{Colors.BOLD}🚀 CARA PAKAI{Colors.RESET}
  • Pilih mode [1-4] untuk semua akun
  • Pilih [5] untuk satu akun manual
  • Pilih [6] untuk tambah/lihat akun

{Colors.BOLD}📁 HASIL{Colors.RESET}
  • File CSV: hasil_presensi_multi_YYYYMMDD_HHMMSS.csv

{Colors.CYAN}═══════════════════════════════════════════════════════════════════════════{Colors.RESET}
Tekan {Colors.BOLD}Enter{Colors.RESET} untuk kembali...
"""
    input(help_text)

if __name__ == "__main__":
    main()