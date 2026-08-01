import json
import os
import tempfile
import time
from .utils import get_cookie_dir


class CookieManager:
    PLATFORM_DOMAINS = {
        'tiktok': ('tiktok.com',),
        'douyin': ('douyin.com',),
        'rednote': ('xiaohongshu.com',),
        'instagram': ('instagram.com',),
        'facebook': ('facebook.com',),
    }

    @staticmethod
    def load_json_cookies(file_path: str) -> list:
        if not os.path.exists(file_path):
            return []
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if isinstance(data, dict):
                data = data.get('cookies', [])
            if not isinstance(data, list):
                return []
            normalized = []
            for cookie in data:
                try:
                    normalized.append(CookieManager._normalize_cookie(cookie))
                except ValueError:
                    continue
            return normalized
        except Exception:
            return []

    @staticmethod
    def _normalize_cookie(cookie: dict) -> dict:
        """Normalize a browser-exported cookie without exposing its value."""
        if not isinstance(cookie, dict):
            raise ValueError("Mỗi cookie phải là một object")

        name = cookie.get('name')
        value = cookie.get('value')
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Cookie thiếu trường name")
        if not isinstance(value, str):
            raise ValueError(f"Cookie {name} thiếu trường value")

        expires = cookie.get('expirationDate', cookie.get('expires', 0))
        try:
            expires = float(expires or 0)
        except (TypeError, ValueError):
            expires = 0

        normalized = {
            'domain': str(cookie.get('domain') or ''),
            'path': str(cookie.get('path') or '/'),
            'secure': bool(cookie.get('secure', False)),
            'expirationDate': expires,
            'name': name,
            'value': value,
        }
        if 'httpOnly' in cookie:
            normalized['httpOnly'] = bool(cookie['httpOnly'])
        if cookie.get('sameSite'):
            normalized['sameSite'] = cookie['sameSite']
        return normalized

    @staticmethod
    def _load_netscape_cookies(file_path: str) -> list:
        cookies = []
        with open(file_path, 'r', encoding='utf-8-sig') as f:
            for line_number, raw_line in enumerate(f, start=1):
                line = raw_line.rstrip('\r\n')
                http_only = line.startswith('#HttpOnly_')
                if http_only:
                    line = line[len('#HttpOnly_'):]
                elif not line or line.startswith('#'):
                    continue

                parts = line.split('\t')
                if len(parts) != 7:
                    raise ValueError(f"Dòng Netscape {line_number} không hợp lệ")
                domain, _, path, secure, expires, name, value = parts
                try:
                    expiration = float(expires or 0)
                except ValueError:
                    expiration = 0
                cookies.append({
                    'domain': domain,
                    'path': path or '/',
                    'secure': secure.upper() == 'TRUE',
                    'expirationDate': expiration,
                    'name': name,
                    'value': value,
                    'httpOnly': http_only,
                })
        return cookies

    @staticmethod
    def load_cookie_source(file_path: str) -> tuple:
        """Load JSON/browser export or Netscape cookies."""
        if not file_path or not os.path.isfile(file_path):
            raise ValueError("Không tìm thấy file cookie")

        try:
            with open(file_path, 'r', encoding='utf-8-sig') as f:
                first_char = f.read(1)
            if first_char in ('[', '{'):
                with open(file_path, 'r', encoding='utf-8-sig') as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    data = data.get('cookies', [])
                if not isinstance(data, list):
                    raise ValueError("JSON phải là danh sách cookie hoặc có trường cookies")
                cookies = []
                for cookie in data:
                    try:
                        cookies.append(CookieManager._normalize_cookie(cookie))
                    except ValueError:
                        continue
                if data and not cookies:
                    raise ValueError("File không có cookie hợp lệ")
                return cookies, 'json'

            source_cookies = CookieManager._load_netscape_cookies(file_path)
            cookies = []
            for cookie in source_cookies:
                try:
                    cookies.append(CookieManager._normalize_cookie(cookie))
                except ValueError:
                    continue
            if source_cookies and not cookies:
                raise ValueError("File không có cookie hợp lệ")
            return cookies, 'netscape'
        except (UnicodeError, json.JSONDecodeError) as e:
            raise ValueError("Không đọc được định dạng file cookie") from e

    @staticmethod
    def _domain_matches(platform: str, domain: str) -> bool:
        allowed = CookieManager.PLATFORM_DOMAINS.get(platform, ())
        clean_domain = (domain or '').lower().lstrip('.')
        return any(
            clean_domain == expected or clean_domain.endswith(f'.{expected}')
            for expected in allowed
        )

    @staticmethod
    def inspect_platform(platform: str) -> dict:
        """Inspect local cookie structure and expiry without making a network call."""
        if platform not in CookieManager.PLATFORM_DOMAINS:
            return {"status": "error", "platform": platform, "message": "Nền tảng không hợp lệ"}

        cookie_path = CookieManager.get_cookie_file(platform)
        if not os.path.exists(cookie_path):
            return {
                "status": "missing",
                "platform": platform,
                "total": 0,
                "usable": 0,
                "expired": 0,
                "domain_mismatch": 0,
            }

        try:
            cookies, source_format = CookieManager.load_cookie_source(cookie_path)
        except ValueError as e:
            return {
                "status": "invalid",
                "platform": platform,
                "total": 0,
                "usable": 0,
                "expired": 0,
                "domain_mismatch": 0,
                "message": str(e),
            }

        now = time.time()
        expired = 0
        domain_mismatch = 0
        usable = 0
        for cookie in cookies:
            matches = CookieManager._domain_matches(platform, cookie['domain'])
            is_expired = 0 < cookie['expirationDate'] <= now
            if not matches:
                domain_mismatch += 1
            if is_expired:
                expired += 1
            if matches and not is_expired:
                usable += 1

        if not cookies:
            status = 'empty'
        elif usable == 0:
            status = 'expired' if expired else 'invalid'
        elif expired or domain_mismatch:
            status = 'warning'
        else:
            status = 'ready'

        return {
            "status": status,
            "platform": platform,
            "format": source_format,
            "total": len(cookies),
            "usable": usable,
            "expired": expired,
            "domain_mismatch": domain_mismatch,
            "updated_at": os.path.getmtime(cookie_path),
        }

    @staticmethod
    def _atomic_write(path: str, content: str):
        directory = os.path.dirname(path)
        os.makedirs(directory, exist_ok=True)
        fd, temp_path = tempfile.mkstemp(prefix='.cookies-', dir=directory, text=True)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                f.write(content)
            os.chmod(temp_path, 0o600)
            os.replace(temp_path, path)
        except Exception:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
            raise

    @staticmethod
    def import_cookie_file(platform: str, source_path: str) -> dict:
        """Validate and store cookies for one platform in canonical formats."""
        if platform not in CookieManager.PLATFORM_DOMAINS:
            return {"status": "error", "message": "Nền tảng không hợp lệ"}

        try:
            cookies, source_format = CookieManager.load_cookie_source(source_path)
            matching = []
            for cookie in cookies:
                if not cookie['domain']:
                    cookie['domain'] = f".{CookieManager.PLATFORM_DOMAINS[platform][0]}"
                if CookieManager._domain_matches(platform, cookie['domain']):
                    matching.append(cookie)

            if not matching:
                return {
                    "status": "error",
                    "message": "File không có cookie thuộc đúng tên miền nền tảng",
                }

            json_path = CookieManager.get_cookie_file(platform)
            json_content = json.dumps(matching, ensure_ascii=False, indent=2)
            CookieManager._atomic_write(json_path, json_content)

            netscape_path = CookieManager._netscape_cookie_path(platform)
            CookieManager._atomic_write(
                netscape_path,
                CookieManager._to_netscape_content(matching),
            )

            result = CookieManager.inspect_platform(platform)
            result.update({
                "status": "success",
                "cookie_status": result["status"],
                "source_format": source_format,
                "imported": len(matching),
                "ignored": len(cookies) - len(matching),
            })
            return result
        except (OSError, ValueError) as e:
            return {"status": "error", "message": str(e)}

    @staticmethod
    def _to_netscape_content(json_cookies: list) -> str:
        lines = [
            "# Netscape HTTP Cookie File",
            "# This is a generated file!  Do not edit.",
            "",
        ]
        for cookie in json_cookies:
            domain = cookie.get('domain', '')
            domain_specified = "TRUE" if domain.startswith('.') else "FALSE"
            path = cookie.get('path', '/')
            secure = "TRUE" if cookie.get('secure', False) else "FALSE"
            expires = str(int(cookie.get('expirationDate', 0)))
            name = cookie.get('name', '')
            value = cookie.get('value', '')
            prefix = '#HttpOnly_' if cookie.get('httpOnly') else ''
            lines.append(
                f"{prefix}{domain}\t{domain_specified}\t{path}\t"
                f"{secure}\t{expires}\t{name}\t{value}"
            )
        return '\n'.join(lines) + '\n'

    @staticmethod
    def to_netscape_format(json_cookies: list, output_path: str):
        """Convert JSON cookies to Netscape format for yt-dlp."""
        CookieManager._atomic_write(
            output_path,
            CookieManager._to_netscape_content(json_cookies),
        )
        return output_path

    @staticmethod
    def get_requests_cookies(json_cookies: list) -> dict:
        """Convert JSON cookies to dict for requests."""
        return {cookie['name']: cookie['value'] for cookie in json_cookies}

    @staticmethod
    def get_cookie_file(platform: str) -> str:
        """Get the path to the original JSON cookie file."""
        return os.path.join(get_cookie_dir(), f'{platform}.json')

    @staticmethod
    def _netscape_cookie_path(platform: str) -> str:
        return os.path.join(get_cookie_dir(), f'{platform}_netscape.txt')

    @staticmethod
    def get_netscape_cookie_file(platform: str) -> str:
        """Get the Netscape formatted cookie file path and generate it if needed."""
        json_path = CookieManager.get_cookie_file(platform)
        if not os.path.exists(json_path):
            return ""
        
        netscape_path = CookieManager._netscape_cookie_path(platform)
        cookies = CookieManager.load_json_cookies(json_path)
        if cookies:
            return CookieManager.to_netscape_format(cookies, netscape_path)
        return ""
