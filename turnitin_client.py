import json
import re
from datetime import datetime, timedelta
import requests
from bs4 import BeautifulSoup


class TurnitinClient:
    def __init__(
        self,
        cookie_string: str = "",
        base_url: str = "https://www.turnitin.com",
        aid: str = "102413",
    ):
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
            "Referer": f"{self.base_url}/login_page.asp?lang=en_us",
        })
        self.session_id = ""
        if cookie_string:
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

    def login(self, email: str, password: str):
        """Login langsung dengan Email & Password ke Turnitin."""
        login_url = f"{self.base_url}/login_page.asp?lang=en_us"
        try:
            page = self.session.get(login_url, timeout=15)
            if (
                "verify that you're not a robot" in page.text.lower()
                or "javascript is disabled" in page.text.lower()
            ):
                return (
                    False,
                    "Terhalang verifikasi anti-bot/JavaScript Turnitin. Gunakan Cookie manual.",
                )

            soup = BeautifulSoup(page.text, "html.parser")
            payload = {
                "email": email,
                "user_password": password,
                "submit": "Log in",
            }
            for inp in soup.find_all("input", {"type": "hidden"}):
                name = inp.get("name")
                if name:
                    payload[name] = inp.get("value", "")

            self.session.post(
                login_url,
                data=payload,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=15,
                allow_redirects=True,
            )

            sid = self.session.cookies.get("session-id")
            if sid:
                self.session_id = sid

            return self.check_session()
        except Exception as e:
            return False, f"Gagal login: {e}"

    def check_session(self):
        """Mengecek apakah sesi/cookie valid dan mengambil AID otomatis."""
        url = f"{self.base_url}/t_home.asp?lang=en_us"
        resp = self.session.get(url, timeout=15)
        if resp.status_code != 200:
            return False, f"HTTP {resp.status_code}"
        if "logout" not in resp.text.lower() and "add class" not in resp.text.lower():
            return (
                False,
                "Login gagal atau sesi tidak valid (cek email/password atau cookie).",
            )

        match = re.search(r"aid=(\d+)", resp.text)
        if match:
            self.aid = match.group(1)

        if not self.session_id:
            self.session_id = self.session.cookies.get("session-id", "")

        return True, f"Terhubung (AID: {self.aid})"

    def get_classes(self):
        """Mengambil daftar kelas aktif berupa list dict: [{'id': ..., 'name': ...}]."""
        url = f"{self.base_url}/t_home.asp?lang=en_us"
        resp = self.session.get(url, timeout=15)
        soup = BeautifulSoup(resp.text, "html.parser")
        classes = []
        seen_ids = set()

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
        url = f"{self.base_url}/class?aid={self.aid}&lang=en_us"
        resp = self.session.get(url, timeout=15)
        soup = BeautifulSoup(resp.text, "html.parser")
        csrf_inp = soup.find("input", {"name": "csrf_token"})
        if csrf_inp and csrf_inp.get("value"):
            return csrf_inp["value"]
        return None

    def create_class(
        self, class_name: str, subject_area: str = "54", student_level: str = "1"
    ):
        """Membuat kelas baru sesuai payload asli Turnitin."""
        csrf_token = self._get_create_csrf()
        if not csrf_token:
            return False, "Gagal mengambil csrf_token (pastikan sesi valid)."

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
        resp = self.session.post(
            url, data=payload, headers=headers, timeout=15, allow_redirects=True
        )
        if resp.status_code in (200, 302, 303) and (
            "class created" in resp.text.lower()
            or class_name.lower() in resp.text.lower()
        ):
            return True, f"Kelas '{class_name}' berhasil dibuat."
        return False, f"HTTP {resp.status_code} (cek dashboard)."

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
        resp = self.session.post(
            url, data=payload, headers=headers, timeout=15, allow_redirects=True
        )
        if resp.status_code in (200, 302, 303):
            return True, f"Request hapus kelas ID {class_id} terkirim."
        return False, f"Gagal hapus ID {class_id} (HTTP {resp.status_code})."

    def create_account(
        self,
        email: str,
        password: str,
        enrollment_key: str,
        first_name: str = "Student",
        last_name: str = "User",
        security_question_id: int = 14,
        security_answer: str = "default",
    ):
        """Mendaftarkan akun student baru via endpoint anonim Turnitin dengan header Chrome lengkap."""
        url = "https://user-anonymous-api-usw2.platform.turnitin.com/learners"
        payload = {
            "classEnrollmentKey": enrollment_key.strip(),
            "firstName": first_name.strip(),
            "lastName": last_name.strip(),
            "email": email.strip(),
            "password": password,
            "securityQuestionId": security_question_id,
            "securityQuestionAnswer": security_answer,
        }
        headers = {
            "Accept": "*/*",
            "Accept-Language": "en-US,en;q=0.9,id;q=0.8",
            "Content-Type": "text/plain;charset=UTF-8",
            "Origin": "https://home.turnitin.com",
            "Referer": "https://home.turnitin.com/",
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/158.0.0.0 Safari/537.36"
            ),
            "sec-ch-ua": '"Chromium";v="158", "Not.A/Brand";v="24", "Google Chrome";v="158"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-site",
        }
        try:
            resp = self.session.post(
                url,
                data=json.dumps(payload),
                headers=headers,
                timeout=15,
            )
            if resp.status_code in (200, 201, 204):
                return (
                    True,
                    f"Akun '{email}' berhasil dibuat (HTTP {resp.status_code}).",
                )
            return (
                False,
                f"Gagal buat '{email}' (HTTP {resp.status_code}): {resp.text[:120]}",
            )
        except Exception as e:
            return False, f"Error koneksi saat daftar '{email}': {e}"
