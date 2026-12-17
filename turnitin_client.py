import re
from datetime import datetime, timedelta
import requests
from bs4 import BeautifulSoup


class TurnitinClient:
    def __init__(self, cookie_string: str, base_url: str = "https://www.turnitin.com", aid: str = "102413"):
        self.base_url = base_url.rstrip("/")
        self.aid = str(aid).strip() or "102413"
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/158.0.0.0 Safari/537.36"
            ),
            "Accept": (
                "text/html,application/xhtml+xml,application/xml;q=0.9,"
                "image/avif,image/webp,*/*;q=0.8"
            ),
            "Accept-Language": "en-US,en;q=0.9,id;q=0.8",
            "Origin": self.base_url,
            "Referer": f"{self.base_url}/t_home.asp?lang=en_us",
        })
        self.session_id = ""
        self._load_cookies(cookie_string)

    def _load_cookies(self, cookie_string: str):
        for part in cookie_string.split(";"):
            part = part.strip()
            if not part or "=" not in part:
                continue
            k, v = part.split("=", 1)
            k, v = k.strip(), v.strip()
            self.session.cookies.set(k, v, domain="www.turnitin.com")
            if k == "session-id":
                self.session_id = v

    def check_session(self):
        """Mengecek apakah cookie masih valid dan mengambil aid jika ada."""
        url = f"{self.base_url}/t_home.asp?lang=en_us"
        resp = self.session.get(url, timeout=15)
        if resp.status_code != 200:
            return False, f"HTTP {resp.status_code}"
        if "logout" not in resp.text.lower() and "add class" not in resp.text.lower():
            return False, "Cookie expired atau belum login."

        # Deteksi aid otomatis dari link Add Class jika tersedia
        match = re.search(r"aid=(\d+)", resp.text)
        if match:
            self.aid = match.group(1)

        return True, f"Terhubung (AID: {self.aid})"

    def get_classes(self):
        """Mengambil daftar kelas aktif berupa list dict: [{'id': ..., 'name': ...}]."""
        url = f"{self.base_url}/t_home.asp?lang=en_us"
        resp = self.session.get(url, timeout=15)
        soup = BeautifulSoup(resp.text, "html.parser")
        classes = []
        seen_ids = set()

        # Cari pola input hidden victim="<aid>_<class_id>" atau link edit kelas
        for inp in soup.find_all("input", {"name": "victim"}):
            val = inp.get("value", "")
            if "_" in val:
                aid_part, cid = val.split("_", 1)
                if cid.isdigit() and cid not in seen_ids:
                    seen_ids.add(cid)
                    self.aid = aid_part
                    row = inp.find_parent("tr")
                    name = f"Class-{cid}"
                    if row:
                        cols = row.find_all("td")
                        if len(cols) >= 2:
                            text = cols[1].get_text(strip=True)
                            if text:
                                name = text
                    classes.append({"id": cid, "name": name})

        # Fallback: cari dari link /class/<id>/edit atau t_class_home
        if not classes:
            for a in soup.find_all("a", href=True):
                m = re.search(r"/class/(\d+)", a["href"])
                if m:
                    cid = m.group(1)
                    if cid not in seen_ids:
                        name = a.get_text(strip=True) or f"Class-{cid}"
                        if name.lower() not in ("edit", "delete", "add class"):
                            seen_ids.add(cid)
                            classes.append({"id": cid, "name": name})

        return classes

    def _get_create_csrf(self):
        """Mengambil csrf_token terbaru dari halaman form tambah kelas."""
        url = f"{self.base_url}/class?aid={self.aid}&lang=en_us"
        resp = self.session.get(url, timeout=15)
        soup = BeautifulSoup(resp.text, "html.parser")
        csrf_inp = soup.find("input", {"name": "csrf_token"})
        if csrf_inp and csrf_inp.get("value"):
            return csrf_inp["value"]
        return None

    def create_class(self, class_name: str, subject_area: str = "54", student_level: str = "1"):
        """Membuat kelas baru sesuai payload asli Turnitin."""
        csrf_token = self._get_create_csrf()
        if not csrf_token:
            return False, "Gagal mengambil csrf_token (pastikan cookie valid)."

        end_date = (datetime.now() + timedelta(days=365)).strftime("%m/%d/%y")
        url = f"{self.base_url}/class?aid={self.aid}&lang=en_us"
        payload = {
            "csrf_token": csrf_token,
            "class_type": "1",
            "title": class_name,
            "tag_subject_area": subject_area,
            "tag_student_level": student_level,
            "date_end_date": end_date,
        }
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Referer": f"{self.base_url}/",
        }
        resp = self.session.post(url, data=payload, headers=headers, timeout=15, allow_redirects=True)
        if resp.status_code in (200, 302, 303) and (
            "class created" in resp.text.lower() or class_name.lower() in resp.text.lower()
        ):
            return True, f"Kelas '{class_name}' berhasil dibuat."
        return False, f"HTTP {resp.status_code} (cek apakah nama kelas muncul di dashboard)."

    def delete_class(self, class_id: str):
        """Menghapus kelas berdasarkan class_id menggunakan payload asli victim=<aid>_<class_id>."""
        url = f"{self.base_url}/t_home.asp?lang=en_us"
        payload = {
            "msg_to_hide": "",
            "session_id": self.session_id,
            "victim": f"{self.aid}_{class_id}",
        }
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Referer": url,
        }
        resp = self.session.post(url, data=payload, headers=headers, timeout=15, allow_redirects=True)
        if resp.status_code in (200, 302, 303):
            return True, f"Request hapus kelas ID {class_id} terkirim."
        return False, f"Gagal hapus ID {class_id} (HTTP {resp.status_code})."
