"""Storage, Token/User management, Download Logs, and Stateless Admin Auth for Vercel."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import hmac
from html import unescape as html_unescape
import json
import os
from pathlib import Path
import re
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
TMP_STATE_FILE = Path(os.environ.get("STATE_FILE") or "/tmp/doh_vercel_state.json")
KV_STATE_KEY = "doh_vercel:state:v1"
ADMIN_TELEGRAM_HANDLE = "@iloveyouabcxyz"
ADMIN_TELEGRAM_URL = "https://t.me/iloveyouabcxyz"


def normalize_username(raw: str) -> str:
    text = raw.strip()
    if not text:
        return ""
    # Hỗ trợ dán link như https://locket.cam/tnguyen hoặc locket.cam/tnguyen?...
    m = re.search(r"(?:https?://)?(?:www\.)?locket\.(?:cam|camera)/([^/?#\s]+)", text, re.I)
    if m:
        text = m.group(1)
    cleaned = text.strip().lstrip("@").lower()
    return re.sub(r"[^a-z0-9._-]", "", cleaned)


def lookup_locket_profile(username: str) -> dict:
    """Tra cứu trang mời công khai https://locket.cam/<username> để kiểm tra tài khoản Locket & lấy avatar."""
    norm = normalize_username(username)
    if not norm:
        return {"exists": False, "avatar": "", "initials": "", "display_name": ""}

    url = f"https://locket.cam/{urllib.parse.quote(norm, safe='')}"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1",
            "Accept": "text/html,application/xhtml+xml",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=4.5) as resp:
            if resp.status != 200:
                return {"exists": False, "avatar": "", "initials": "", "display_name": ""}
            html = resp.read(65536).decode("utf-8", errors="ignore")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return {"exists": False, "avatar": "", "initials": "", "display_name": ""}
        return {"exists": False, "avatar": "", "initials": "", "display_name": "", "lookup_error": True}
    except Exception:
        return {"exists": False, "avatar": "", "initials": "", "display_name": "", "lookup_error": True}

    avatar = ""
    m_img = re.search(r'<img[^>]+class="profile-pic-img"[^>]+src="([^"]+)"', html, re.I)
    if not m_img:
        m_img = re.search(r'<img[^>]+src="([^"]+)"[^>]+class="profile-pic-img"', html, re.I)
    if m_img:
        avatar = html_unescape(m_img.group(1)).strip()

    initials = ""
    m_init = re.search(r'class="profile-pic-initials"[^>]*>([^<]+)<', html, re.I)
    if m_init:
        initials = html_unescape(m_init.group(1)).strip()

    display_name = ""
    m_title = re.search(r'<h2[^>]+class="title"[^>]*>([^<]+)</h2>', html, re.I)
    if m_title:
        t = html_unescape(m_title.group(1)).strip()
        if t and t.lower() not in ("add me on locket", "add me on locket 💛"):
            display_name = t

    has_invite = ("locket.camera%2Finvites%2F" in html) or bool(avatar) or bool(initials)
    return {
        "exists": has_invite,
        "avatar": avatar,
        "initials": initials,
        "display_name": display_name,
    }


def generate_token(prefix: str = "dn_") -> str:
    return prefix + secrets.token_hex(16)


def generate_uuid_v4() -> str:
    return str(uuid.uuid4())


def parse_device_label(ua: str) -> str:
    low = ua.lower()
    if "iphone" in low:
        return "iPhone"
    if "ipad" in low:
        return "iPad"
    if "macintosh" in low or "mac os" in low:
        return "macOS"
    if "android" in low:
        return "Android"
    if "windows" in low:
        return "Windows"
    if "curl" in low or "powershell" in low or "python" in low:
        return "CLI / Bot"
    return "Thiết bị khác"


def is_expired(record: dict) -> bool:
    exp = str(record.get("expires_at") or "").strip()
    if not exp:
        return False
    try:
        dt = datetime.fromisoformat(exp.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt < datetime.now(timezone.utc)
    except Exception:
        return False


def _kv_credentials() -> tuple[str, str]:
    url = (
        os.environ.get("UPSTASH_REDIS_REST_URL")
        or os.environ.get("KV_REST_API_URL")
        or ""
    ).strip().rstrip("/")
    token = (
        os.environ.get("UPSTASH_REDIS_REST_TOKEN")
        or os.environ.get("KV_REST_API_TOKEN")
        or ""
    ).strip()
    return url, token


def has_persistent_kv() -> bool:
    url, token = _kv_credentials()
    return bool(url and token)


def _kv_command(args: list[str]):
    url, token = _kv_credentials()
    if not url or not token:
        return None
    req = urllib.request.Request(
        url,
        data=json.dumps(args).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=4.0) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data.get("result")


def _load_seed_tokens() -> dict[str, dict]:
    tokens: dict[str, dict] = {}
    seed_path = DATA_DIR / "tokens.json"
    if seed_path.is_file():
        try:
            raw = json.loads(seed_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict) and isinstance(raw.get("tokens"), dict):
                tokens.update(raw["tokens"])
        except Exception:
            pass
    env_raw = os.environ.get("USERS_JSON", "").strip()
    if env_raw:
        try:
            extra = json.loads(env_raw)
            if isinstance(extra, dict):
                if isinstance(extra.get("tokens"), dict):
                    tokens.update(extra["tokens"])
                else:
                    tokens.update(extra)
        except Exception:
            pass
    for tk, rec in list(tokens.items()):
        if isinstance(rec, dict):
            rec.setdefault("token", tk)
            rec.setdefault("devices", [])
            rec.setdefault("download_count", 0)
            rec.setdefault("active", True)
            rec.setdefault("server", 1)
            rec.setdefault("mode", "split")
            rec.setdefault("max_devices", 1)
            rec.setdefault("expires_at", "")
            rec.setdefault("created_at", datetime.now(timezone.utc).isoformat())
    return tokens


def load_state() -> dict:
    # 1. Persistent Redis/KV if configured
    if has_persistent_kv():
        try:
            raw = _kv_command(["GET", KV_STATE_KEY])
            if isinstance(raw, str) and raw.strip():
                parsed = json.loads(raw)
                if isinstance(parsed, dict) and isinstance(parsed.get("tokens"), dict):
                    parsed.setdefault("downloads", [])
                    return parsed
        except Exception:
            pass

    # 2. Warm /tmp cache on same serverless instance
    if TMP_STATE_FILE.is_file():
        try:
            parsed = json.loads(TMP_STATE_FILE.read_text(encoding="utf-8"))
            if isinstance(parsed, dict) and isinstance(parsed.get("tokens"), dict):
                parsed.setdefault("downloads", [])
                return parsed
        except Exception:
            pass

    # 3. Seed from data/tokens.json + USERS_JSON
    return {
        "tokens": _load_seed_tokens(),
        "downloads": [],
    }


def save_state(state: dict) -> None:
    payload = json.dumps(state, ensure_ascii=False)
    try:
        TMP_STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        TMP_STATE_FILE.write_text(payload, encoding="utf-8")
    except Exception:
        pass
    if has_persistent_kv():
        try:
            _kv_command(["SET", KV_STATE_KEY, payload])
        except Exception:
            pass


def find_by_username(state: dict, username: str) -> dict | None:
    norm = normalize_username(username)
    if not norm:
        return None
    for rec in state.get("tokens", {}).values():
        if not isinstance(rec, dict):
            continue
        rec_user = normalize_username(str(rec.get("username", "")))
        if rec_user and hmac.compare_digest(rec_user, norm):
            return rec
    return None


def find_by_token(state: dict, token: str) -> dict | None:
    token = token.strip()
    if not token:
        return None
    for key, rec in state.get("tokens", {}).items():
        if isinstance(rec, dict) and hmac.compare_digest(str(key), token):
            return rec
    return None


def record_download_attempt(
    token: str,
    device_uuid: str,
    ip: str,
    user_agent: str,
) -> tuple[bool, str, dict | None]:
    state = load_state()
    rec = find_by_token(state, token)
    now_iso = datetime.now(timezone.utc).isoformat()
    device_label = parse_device_label(user_agent)

    if rec is None:
        return False, "not_found", None

    username = "@" + normalize_username(str(rec.get("username") or "")) if rec.get("username") else str(rec.get("label") or token[:10])

    def _append_log(status: str) -> None:
        logs = state.setdefault("downloads", [])
        logs.insert(0, {
            "time": now_iso,
            "username": username,
            "token": token,
            "device": device_label,
            "device_uuid": device_uuid[:8],
            "ip": ip or "unknown",
            "status": status,
        })
        if len(logs) > 300:
            del logs[300:]

    if not rec.get("active", True):
        _append_log("disabled")
        save_state(state)
        return False, "disabled", rec

    if is_expired(rec):
        _append_log("expired")
        save_state(state)
        return False, "expired", rec

    devices = rec.setdefault("devices", [])
    max_devices = int(rec.get("max_devices", 1))
    dl_count = int(rec.get("download_count", 0))

    # Chế độ khóa cứng 1 thiết bị / 1 lần tải duy nhất:
    # Chỉ cần đã bấm tải xuống 1 lần là khóa ngay (kể cả nhập lại hay gửi link cho máy khác)
    if max_devices == 1 and (dl_count >= 1 or len(devices) >= 1):
        _append_log("limit_reached")
        save_state(state)
        return False, "limit_reached", rec

    existing = None
    for d in devices:
        if isinstance(d, dict) and hmac.compare_digest(str(d.get("uuid", "")), device_uuid):
            existing = d
            break

    if existing is not None and max_devices != 1:
        existing["last_seen"] = now_iso
        existing["ip"] = ip
        existing["device"] = device_label
        rec["download_count"] = dl_count + 1
        _append_log("re_download")
        save_state(state)
        return True, "existing_device", rec

    if max_devices > 0 and len(devices) >= max_devices:
        _append_log("limit_reached")
        save_state(state)
        return False, "limit_reached", rec

    devices.append({
        "uuid": device_uuid,
        "device": device_label,
        "ip": ip,
        "first_seen": now_iso,
        "last_seen": now_iso,
    })
    if max_devices == 0 and len(devices) > 500:
        rec["devices"] = devices[-500:]
    rec["download_count"] = dl_count + 1
    _append_log("success")
    save_state(state)
    return True, "ok", rec


# --- Stateless Admin Auth (HMAC-SHA256 cookie) ---

def get_admin_password() -> str:
    return (os.environ.get("ADMIN_PASSWORD") or "locket2026").strip()


def _signing_secret() -> bytes:
    seed = os.environ.get("ADMIN_SECRET") or (get_admin_password() + ":doh-vercel-admin-v1")
    return hashlib.sha256(seed.encode("utf-8")).digest()


def make_admin_cookie() -> str:
    exp = int(time.time()) + 86400 * 7
    payload = f"admin:{exp}"
    sig = hmac.new(_signing_secret(), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}:{sig}"


def verify_admin_cookie(cookie_val: str) -> bool:
    parts = cookie_val.strip().split(":")
    if len(parts) != 3 or parts[0] != "admin":
        return False
    try:
        exp = int(parts[1])
    except ValueError:
        return False
    if exp < int(time.time()):
        return False
    payload = f"{parts[0]}:{parts[1]}"
    expected = hmac.new(_signing_secret(), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, parts[2])
