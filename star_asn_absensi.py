import os
import time
import requests
from PIL import Image
from io import BytesIO
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# Konfigurasi
USERNAME = "199012272017121001"
PASSWORD = "Kamazavi17"
LOGIN_URL = "https://star-asn.kemenimipas.go.id/authentication/login"
DASHBOARD_URL = "https://star-asn.kemenimipas.go.id/home/dashboard"
LOCATION = "-6.215224605755917,106.8847054949594"  # Rutan Cipinang

class STARASNBot:
    def __init__(self, headless=False):
        options = Options()
        if headless:
            options.add_argument("--headless")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        self.driver = webdriver.Chrome(
            service=Service(ChromeDriverManager().install()),
            options=options
        )
        self.wait = WebDriverWait(self.driver, 20)
        self.driver.maximize_window()

    def _solve_captcha_manual(self):
        """
        Menampilkan gambar CAPTCHA dan meminta input dari pengguna secara manual.
        """
        try:
            # Cari elemen gambar CAPTCHA (asumsi ada img dengan class atau id tertentu)
            captcha_img = self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "img[src*='captcha']"))
            )
            src = captcha_img.get_attribute("src")
            if src.startswith("data:image"):
                # Base64 image
                import base64
                header, encoded = src.split(",", 1)
                img_data = base64.b64decode(encoded)
                img = Image.open(BytesIO(img_data))
            else:
                # URL image
                response = requests.get(src)
                img = Image.open(BytesIO(response.content))
            
            # Tampilkan gambar
            img.show()
            print("Gambar CAPTCHA telah dibuka. Silakan lihat dan masukkan kode.")
            captcha_text = input("Masukkan kode CAPTCHA: ")
            return captcha_text
        except Exception as e:
            print(f"Gagal mengambil CAPTCHA otomatis: {e}")
            print("Mohon buka browser dan masukkan CAPTCHA secara manual di halaman.")
            input("Setelah selesai mengisi CAPTCHA, tekan Enter untuk melanjutkan...")
            return None  # tidak perlu diisi karena sudah manual

    def login(self):
        """Melakukan login ke STAR ASN."""
        self.driver.get(LOGIN_URL)
        print("Halaman login dimuat.")

        # Tunggu hingga CAPTCHA selesai diverifikasi (spinner hilang)
        try:
            self.wait.until(
                EC.invisibility_of_element_located((By.CSS_SELECTOR, "#kv_captcha_status .spinner-border"))
            )
            print("Verifikasi CAPTCHA selesai.")
        except:
            print("Tidak menemukan spinner verifikasi, lanjutkan...")

        # Isi username dan password
        username_field = self.wait.until(EC.presence_of_element_located((By.NAME, "username")))
        username_field.clear()
        username_field.send_keys(USERNAME)

        password_field = self.driver.find_element(By.NAME, "password")
        password_field.clear()
        password_field.send_keys(PASSWORD)

        # Tangani CAPTCHA
        # Coba cari input captcha (biasanya name="captcha" atau id="captcha")
        captcha_input = None
        try:
            captcha_input = self.driver.find_element(By.CSS_SELECTOR, "input[type='text'][name*='captcha']")
        except:
            pass

        if captcha_input:
            # Jika ada input, kita isi dengan manual
            captcha_text = self._solve_captcha_manual()
            if captcha_text:
                captcha_input.clear()
                captcha_input.send_keys(captcha_text)
        else:
            print("Tidak menemukan input CAPTCHA. Mungkin sudah terisi atau menggunakan metode lain.")
            input("Jika diperlukan, isi CAPTCHA secara manual di browser, lalu tekan Enter...")

        # Klik tombol login
        login_button = self.driver.find_element(By.CSS_SELECTOR, "button[type='submit']")
        login_button.click()
        print("Tombol login diklik.")

        # Tunggu hingga dashboard muncul
        self.wait.until(EC.url_contains("/home/dashboard"))
        print("Login berhasil, dashboard dimuat.")

        # Tutup popup pengumuman jika ada
        try:
            close_announcement = self.wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "#announcement .btn-primary"))
            )
            close_announcement.click()
            print("Popup pengumuman ditutup.")
        except:
            print("Tidak ada popup pengumuman atau sudah tertutup.")

        # Pastikan lokasi terisi (hidden input sudah memiliki default, tapi kita set ulang)
        self.driver.execute_script(f"$('#location').val('{LOCATION}');")

    def get_presence_status(self):
        """Mengembalikan status tombol presensi masuk dan pulang."""
        # Cek tombol presence-in
        in_button = self.driver.find_element(By.ID, "presence-in")
        in_disabled = in_button.get_attribute("disabled") is not None
        in_done = "done" in in_button.get_attribute("class")
        in_text = in_button.text

        # Cek tombol presence-out
        out_button = self.driver.find_element(By.ID, "presence-out")
        out_disabled = out_button.get_attribute("disabled") is not None
        out_done = "done" in out_button.get_attribute("class")
        out_text = out_button.text

        return {
            "in": {"button": in_button, "disabled": in_disabled, "done": in_done, "text": in_text},
            "out": {"button": out_button, "disabled": out_disabled, "done": out_done, "text": out_text}
        }

    def do_presence(self, action="auto"):
        """
        Melakukan presensi.
        action: 'in' untuk masuk, 'out' untuk pulang, 'auto' untuk otomatis (cek status)
        """
        status = self.get_presence_status()
        print("Status presensi:")
        print(f"  Masuk : {'SUDAH' if status['in']['done'] else 'BELUM'} ({status['in']['text'].strip()})")
        print(f"  Pulang: {'SUDAH' if status['out']['done'] else 'BELUM'} ({status['out']['text'].strip()})")

        if action == "in":
            if status['in']['done']:
                print("Presensi masuk sudah dilakukan.")
            elif status['in']['disabled']:
                print("Tombol presensi masuk tidak aktif (mungkin bukan jam presensi).")
            else:
                print("Melakukan presensi masuk...")
                status['in']['button'].click()
                time.sleep(2)
                # Cek apakah berhasil (tombol menjadi done)
                new_status = self.get_presence_status()
                if new_status['in']['done']:
                    print("Presensi masuk berhasil!")
                else:
                    print("Presensi masuk gagal atau perlu konfirmasi.")
        elif action == "out":
            if status['out']['done']:
                print("Presensi pulang sudah dilakukan.")
            elif status['out']['disabled']:
                print("Tombol presensi pulang tidak aktif.")
            else:
                print("Melakukan presensi pulang...")
                status['out']['button'].click()
                time.sleep(2)
                new_status = self.get_presence_status()
                if new_status['out']['done']:
                    print("Presensi pulang berhasil!")
                else:
                    print("Presensi pulang gagal atau perlu konfirmasi.")
        else:  # auto
            # Lakukan yang belum
            if not status['in']['done'] and not status['in']['disabled']:
                print("Melakukan presensi masuk...")
                status['in']['button'].click()
                time.sleep(2)
                # Re-check
                status = self.get_presence_status()
                if status['in']['done']:
                    print("Presensi masuk berhasil!")
                else:
                    print("Presensi masuk gagal.")
            else:
                print("Presensi masuk tidak dilakukan (sudah atau disabled).")

            if not status['out']['done'] and not status['out']['disabled']:
                print("Melakukan presensi pulang...")
                status['out']['button'].click()
                time.sleep(2)
                status = self.get_presence_status()
                if status['out']['done']:
                    print("Presensi pulang berhasil!")
                else:
                    print("Presensi pulang gagal.")
            else:
                print("Presensi pulang tidak dilakukan (sudah atau disabled).")

    def close(self):
        self.driver.quit()

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Otomatisasi absensi STAR ASN")
    parser.add_argument("--action", choices=["in", "out", "auto"], default="auto",
                        help="in: presensi masuk, out: presensi pulang, auto: lakukan yang belum")
    parser.add_argument("--headless", action="store_true", help="Jalankan browser tanpa GUI")
    args = parser.parse_args()

    bot = STARASNBot(headless=args.headless)
    try:
        bot.login()
        bot.do_presence(action=args.action)
        print("Proses selesai. Browser akan ditutup dalam 5 detik.")
        time.sleep(5)
    except Exception as e:
        print(f"Terjadi kesalahan: {e}")
    finally:
        bot.close()