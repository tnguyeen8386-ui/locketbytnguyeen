"""Vercel Serverless DNS-over-HTTPS (RFC 8484), Locket Portal & Admin Dashboard."""
from __future__ import annotations

import base64
import binascii
from datetime import datetime, timedelta, timezone
import hmac
from html import escape as html_escape
from http.cookies import SimpleCookie
import http.client
from http.server import BaseHTTPRequestHandler
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
import uuid

API_DIR = Path(__file__).resolve().parent
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from storage import (  # noqa: E402
    ADMIN_TELEGRAM_HANDLE,
    ADMIN_TELEGRAM_URL,
    DATA_DIR,
    find_by_token,
    find_by_username,
    generate_token,
    generate_uuid_v4,
    get_admin_password,
    has_persistent_kv,
    is_expired,
    load_state,
    lookup_locket_profile,
    make_admin_cookie,
    normalize_username,
    record_download_attempt,
    save_state,
    verify_admin_cookie,
)
from ui import ADMIN_HTML, PORTAL_HTML  # noqa: E402

MAX_DNS_PACKET = 65535
UPSTREAMS = [
    "https://cloudflare-dns.com/dns-query",
    "https://dns.google/dns-query",
]
BOOTSTRAP_IPS = ["1.1.1.1", "8.8.8.8", "1.0.0.1"]


_RULES_CACHE: tuple[float, dict] | None = None
_DNS_CACHE: dict[tuple[str, int, int], tuple[float, bytes]] = {}
_DNS_CACHE_LOCK = threading.Lock()
_DNS_CACHE_MAX = 2000
_DNS_CACHE_TTL = 120.0
_UPSTREAM_HOSTS = [
    ("cloudflare-dns.com", "/dns-query"),
    ("dns.google", "/dns-query"),
]
_UPSTREAM_TLS = threading.local()


def load_rules() -> dict:
    global _RULES_CACHE
    rules_path = DATA_DIR / "rules.json"
    try:
        mtime = rules_path.stat().st_mtime
        if _RULES_CACHE is not None and _RULES_CACHE[0] == mtime:
            return _RULES_CACHE[1]
        data = json.loads(rules_path.read_text(encoding="utf-8"))
        _RULES_CACHE = (mtime, data)
        return data
    except Exception:
        return {
            "ttl": 300,
            "block_subdomains": True,
            "allow_domains": [],
            "custom_records": {},
            "block_domains": [],
            "match_domains": [],
        }


def _normalize_domain(name: str) -> str:
    return name.strip().lower().rstrip(".")


def _domain_matches(qname: str, target: str, match_subdomains: bool) -> bool:
    t = _normalize_domain(target)
    if not t:
        return False
    if qname == t:
        return True
    return match_subdomains and qname.endswith("." + t)


def _parse_dns_question(packet: bytes) -> tuple[str, int, int, int]:
    if len(packet) < 12:
        raise ValueError("DNS packet too short")
    qdcount = struct.unpack("!H", packet[4:6])[0]
    if qdcount < 1:
        raise ValueError("No DNS questions")
    pos = 12
    labels: list[str] = []
    while pos < len(packet):
        length = packet[pos]
        if length == 0:
            pos += 1
            break
        if (length & 0xC0) != 0:
            raise ValueError("Compressed question not supported")
        pos += 1
        if pos + length > len(packet):
            raise ValueError("Truncated DNS label")
        labels.append(packet[pos : pos + length].decode("ascii", errors="ignore"))
        pos += length
    else:
        raise ValueError("Unterminated QNAME")
    if pos + 4 > len(packet):
        raise ValueError("Truncated QTYPE/QCLASS")
    qtype, qclass = struct.unpack("!HH", packet[pos : pos + 4])
    return _normalize_domain(".".join(labels)), qtype, qclass, pos + 4


def _build_ip_answer(query: bytes, qend: int, qtype: int, ip_str: str, ttl: int) -> bytes:
    txid = query[:2]
    req_flags = struct.unpack("!H", query[2:4])[0]
    rd = req_flags & 0x0100
    resp_flags = 0x8180 | rd
    header = txid + struct.pack("!HHHHH", resp_flags, 1, 1, 0, 0)
    question = query[12:qend]
    rdata = socket.inet_pton(socket.AF_INET6 if qtype == 28 else socket.AF_INET, ip_str)
    answer = struct.pack("!HHHIH", 0xC00C, qtype, 1, ttl, len(rdata)) + rdata
    return header + question + answer


def _build_nodata(query: bytes, qend: int) -> bytes:
    txid = query[:2]
    req_flags = struct.unpack("!H", query[2:4])[0]
    rd = req_flags & 0x0100
    resp_flags = 0x8180 | rd
    header = txid + struct.pack("!HHHHH", resp_flags, 1, 0, 0, 0)
    return header + query[12:qend]


def _forward_upstream_doh(packet: bytes) -> bytes:
    """Chuyển tiếp DNS-over-HTTPS bằng kết nối HTTPS keep-alive để giảm độ trễ."""
    conns: dict[str, http.client.HTTPSConnection] = getattr(_UPSTREAM_TLS, "conns", None)
    if conns is None:
        conns = {}
        _UPSTREAM_TLS.conns = conns

    last_err: Exception | None = None
    headers = {
        "Content-Type": "application/dns-message",
        "Accept": "application/dns-message",
        "User-Agent": "Locket-DNS-DoH/1.1",
        "Connection": "keep-alive",
    }
    for host, path in _UPSTREAM_HOSTS:
        for attempt in range(2):
            conn = conns.get(host)
            if conn is None:
                conn = http.client.HTTPSConnection(host, 443, timeout=3.5)
                conns[host] = conn
            try:
                conn.request("POST", path, body=packet, headers=headers)
                resp = conn.getresponse()
                data = resp.read(MAX_DNS_PACKET)
                if resp.status == 200 and len(data) >= 12:
                    return data
                last_err = RuntimeError(f"{host} HTTP {resp.status}")
                break
            except Exception as exc:
                last_err = exc
                try:
                    conn.close()
                except Exception:
                    pass
                conns.pop(host, None)
                if attempt == 1:
                    break
    raise RuntimeError(f"All upstreams failed: {last_err}")


def resolve_dns(packet: bytes, rules: dict) -> bytes:
    qname, qtype, qclass, qend = _parse_dns_question(packet)
    ttl = int(rules.get("ttl", 300))
    block_sub = bool(rules.get("block_subdomains", True))

    if qclass == 1:
        allowed = any(_domain_matches(qname, d, True) for d in rules.get("allow_domains", []))
        if not allowed:
            custom = rules.get("custom_records", {})
            if isinstance(custom, dict) and qname in custom:
                ip_val = str(custom[qname])
                try:
                    ip_obj = ipaddress.ip_address(ip_val)
                    if ip_obj.version == 4 and qtype == 1:
                        return _build_ip_answer(packet, qend, 1, ip_val, ttl)
                    if ip_obj.version == 6 and qtype == 28:
                        return _build_ip_answer(packet, qend, 28, ip_val, ttl)
                    return _build_nodata(packet, qend)
                except ValueError:
                    pass
            if any(_domain_matches(qname, d, block_sub) for d in rules.get("block_domains", [])):
                if qtype == 1:
                    return _build_ip_answer(packet, qend, 1, "0.0.0.0", ttl)
                if qtype == 28:
                    return _build_ip_answer(packet, qend, 28, "::", ttl)
                return _build_nodata(packet, qend)

    cache_key = (qname, qtype, qclass)
    now = time.monotonic()
    with _DNS_CACHE_LOCK:
        cached = _DNS_CACHE.get(cache_key)
        if cached is not None and cached[0] > now:
            return packet[:2] + cached[1][2:]

    data = _forward_upstream_doh(packet)
    with _DNS_CACHE_LOCK:
        if len(_DNS_CACHE) >= _DNS_CACHE_MAX:
            expired_keys = [k for k, (exp, _) in _DNS_CACHE.items() if exp <= now]
            for k in expired_keys:
                _DNS_CACHE.pop(k, None)
            if len(_DNS_CACHE) >= _DNS_CACHE_MAX:
                _DNS_CACHE.pop(next(iter(_DNS_CACHE)), None)
        _DNS_CACHE[cache_key] = (now + _DNS_CACHE_TTL, data)
    return data


def _load_pem_source(env_name: str, file_path: Path) -> bytes:
    raw = os.environ.get(env_name, "").strip()
    if raw:
        if "-----BEGIN " in raw:
            return raw.replace("\\n", "\n").encode("utf-8")
        try:
            decoded = base64.b64decode(raw, validate=True)
            if b"-----BEGIN " in decoded:
                return decoded
        except Exception:
            pass
    if file_path.is_file():
        try:
            return file_path.read_bytes()
        except Exception:
            pass
    return b""


def _pem_cert_to_der_b64_lines(pem_bytes: bytes) -> str:
    """Chuyển chứng chỉ X.509 PEM thành chuỗi base64 DER (76 ký tự/dòng) để nhúng vào .mobileconfig."""
    if not pem_bytes:
        return ""
    text = pem_bytes.decode("ascii", errors="ignore")
    m = re.search(
        r"-----BEGIN CERTIFICATE-----\s*([A-Za-z0-9+/=\s]+?)\s*-----END CERTIFICATE-----",
        text,
    )
    if not m:
        return ""
    clean_b64 = re.sub(r"\s+", "", m.group(1))
    try:
        # Xác nhận hợp lệ base64 trước khi nhúng
        raw_der = base64.b64decode(clean_b64, validate=True)
        if not raw_der:
            return ""
    except Exception:
        return ""
    lines = [clean_b64[i : i + 76] for i in range(0, len(clean_b64), 76)]
    return "\n".join(lines)


def _load_root_ca_der_b64() -> str:
    pem = _load_pem_source("ROOT_CA_CERT_PEM", DATA_DIR / "root-ca.crt")
    return _pem_cert_to_der_b64_lines(pem)


def has_root_ca() -> bool:
    return bool(_load_root_ca_der_b64())


def has_signing_certs() -> bool:
    certs_dir = Path(__file__).resolve().parent.parent / "certs"
    cert = _load_pem_source("SIGN_CERT_PEM", certs_dir / "sign.crt")
    key = _load_pem_source("SIGN_KEY_PEM", certs_dir / "sign.key")
    return bool(cert and key)


def sign_mobileconfig_if_configured(xml_bytes: bytes) -> bytes:
    """Ký số PKCS#7 / CMS DER bằng OpenSSL để iPhone hiện tích xanh 'Đã xác minh ✓' (Verified)."""
    certs_dir = Path(__file__).resolve().parent.parent / "certs"
    cert = _load_pem_source("SIGN_CERT_PEM", certs_dir / "sign.crt")
    key = _load_pem_source("SIGN_KEY_PEM", certs_dir / "sign.key")
    if not cert or not key:
        return xml_bytes
    chain = _load_pem_source("SIGN_CHAIN_PEM", certs_dir / "chain.crt")

    try:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            in_file = tmp_path / "in.mobileconfig"
            out_file = tmp_path / "out.mobileconfig"
            cert_file = tmp_path / "sign.crt"
            key_file = tmp_path / "sign.key"
            in_file.write_bytes(xml_bytes)
            cert_file.write_bytes(cert)
            key_file.write_bytes(key)

            cmd = [
                "openssl", "smime", "-sign",
                "-in", str(in_file),
                "-out", str(out_file),
                "-signer", str(cert_file),
                "-inkey", str(key_file),
                "-outform", "der",
                "-nodetach",
            ]
            if chain:
                chain_file = tmp_path / "chain.crt"
                chain_file.write_bytes(chain)
                cmd.extend(["-certfile", str(chain_file)])

            proc = subprocess.run(cmd, capture_output=True, timeout=6)
            if proc.returncode == 0 and out_file.is_file() and out_file.stat().st_size > 0:
                return out_file.read_bytes()
    except Exception:
        pass
    return xml_bytes


def build_mobileconfig(host: str, token: str, mode: str, rules: dict, label: str = "") -> bytes:
    safe_host = re.sub(r"[^a-zA-Z0-9.\-:]", "", host) or "localhost"
    doh_url = f"https://{safe_host}/dns-query"
    if token:
        doh_url += "?token=" + urllib.parse.quote(token, safe="")

    top_uuid = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{safe_host}:{mode}:{token}:top")).upper()
    dns_uuid = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{safe_host}:{mode}:{token}:dns")).upper()
    ca_uuid = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{safe_host}:{mode}:{token}:rootca")).upper()

    display_name = "Locket DNS" + (f" - @{label.lstrip('@')}" if label else "")
    org_name = "tnguyeendepzaii cre:jayteam"
    profile_desc = "Xác nhận bởi tnguyeendepzaii cre:jayteam · Cấu hình DNS-over-HTTPS bảo mật & chặn quảng cáo."
    bootstrap_xml = "\n".join(f"                    <string>{ip}</string>" for ip in BOOTSTRAP_IPS)

    root_ca_b64 = _load_root_ca_der_b64()
    root_ca_xml = ""
    if root_ca_b64:
        ca_name = os.environ.get("ROOT_CA_NAME", "LocketGold Custom Root CA").strip() or "LocketGold Custom Root CA"
        root_ca_xml = f"""        <dict>
            <key>PayloadCertificateFileName</key>
            <string>LocketGoldCustomRootCA.cer</string>
            <key>PayloadContent</key>
            <data>
{root_ca_b64}
            </data>
            <key>PayloadDescription</key>
            <string>Chứng chỉ gốc tin cậy cho cấu hình Locket DNS (bật trong Cài đặt chung → Giới thiệu → Cài đặt tin cậy chứng nhận).</string>
            <key>PayloadDisplayName</key>
            <string>{html_escape(ca_name, quote=True)}</string>
            <key>PayloadIdentifier</key>
            <string>local.locket.doh.rootca.{ca_uuid}</string>
            <key>PayloadType</key>
            <string>com.apple.security.root</string>
            <key>PayloadUUID</key>
            <string>{ca_uuid}</string>
            <key>PayloadVersion</key>
            <integer>1</integer>
        </dict>
"""

    supplemental_xml = ""
    if mode == "split":
        domains = sorted({
            _normalize_domain(d).lstrip("*.")
            for d in list(rules.get("match_domains", [])) + list(rules.get("block_domains", []))
            if _normalize_domain(d)
        })
        if domains:
            dom_xml = "\n".join(
                f"                    <string>{html_escape(d, quote=True)}</string>" for d in domains
            )
            supplemental_xml = f"""
                <key>SupplementalMatchDomains</key>
                <array>
{dom_xml}
                </array>"""

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>PayloadContent</key>
    <array>
{root_ca_xml}        <dict>
            <key>DNSSettings</key>
            <dict>
                <key>DNSProtocol</key>
                <string>HTTPS</string>
                <key>ServerAddresses</key>
                <array>
{bootstrap_xml}
                </array>
                <key>ServerURL</key>
                <string>{html_escape(doh_url, quote=True)}</string>{supplemental_xml}
            </dict>
            <key>PayloadDescription</key>
            <string>Cấu hình DNS-over-HTTPS cá nhân bảo mật &amp; chặn quảng cáo trên iOS/iPadOS/macOS.</string>
            <key>PayloadDisplayName</key>
            <string>{html_escape(display_name, quote=True)}</string>
            <key>PayloadIdentifier</key>
            <string>local.locket.doh.dns.{dns_uuid}</string>
            <key>PayloadType</key>
            <string>com.apple.dnsSettings.managed</string>
            <key>PayloadUUID</key>
            <string>{dns_uuid}</string>
            <key>PayloadVersion</key>
            <integer>1</integer>
            <key>ProhibitDisablement</key>
            <false/>
        </dict>
    </array>
    <key>PayloadDescription</key>
    <string>{html_escape(profile_desc, quote=True)}</string>
    <key>PayloadDisplayName</key>
    <string>{html_escape(display_name, quote=True)}</string>
    <key>PayloadIdentifier</key>
    <string>local.locket.doh.profile.{top_uuid}</string>
    <key>PayloadOrganization</key>
    <string>{html_escape(org_name, quote=True)}</string>
    <key>PayloadRemovalDisallowed</key>
    <false/>
    <key>PayloadType</key>
    <string>Configuration</string>
    <key>PayloadUUID</key>
    <string>{top_uuid}</string>
    <key>PayloadVersion</key>
    <integer>1</integer>
</dict>
</plist>
"""
    return xml.encode("utf-8")


def _render_error_page(title: str, message: str, show_telegram: bool = True) -> bytes:
    t = html_escape(title)
    m = html_escape(message)
    tg_btn = (
        f'<a class="tg" href="{ADMIN_TELEGRAM_URL}" target="_blank" rel="noopener">✈️ Liên hệ Admin Telegram ({ADMIN_TELEGRAM_HANDLE})</a>'
        if show_telegram
        else ""
    )
    html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>{t}</title>
<style>
body{{background:#070709;color:#fafafa;font-family:-apple-system,sans-serif;min-height:100vh;margin:0;display:grid;place-items:center;padding:20px}}
.box{{background:#14151c;border:1px solid rgba(251,113,133,.35);border-radius:24px;max-width:420px;width:100%;padding:28px 22px;text-align:center}}
h1{{font-size:19px;margin:10px 0}}p{{font-size:13.5px;color:#cbd5e1;line-height:1.6;margin:0 0 18px}}
a{{display:block;text-decoration:none;font-weight:800;padding:12px 18px;border-radius:13px;font-size:14px;margin-top:10px}}
a.tg{{background:linear-gradient(135deg,#38bdf8,#2563eb);color:#fff}}
a.back{{background:rgba(255,255,255,.07);color:#e5e7eb;border:1px solid rgba(255,255,255,.12)}}
</style>
</head>
<body><div class="box"><div style="font-size:38px">🔒</div><h1>{t}</h1><p>{m}</p>{tg_btn}<a class="back" href="/">← Quay lại trang chính</a></div></body>
</html>"""
    return html.encode("utf-8")


class handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _cookies(self) -> dict[str, str]:
        raw = self.headers.get("Cookie", "")
        jar = SimpleCookie()
        try:
            jar.load(raw)
        except Exception:
            return {}
        return {k: v.value for k, v in jar.items()}

    def _is_admin(self) -> bool:
        val = self._cookies().get("locket_admin_session", "")
        return verify_admin_cookie(val)

    def _client_ip(self) -> str:
        xff = self.headers.get("x-forwarded-for", "")
        if xff:
            return xff.split(",")[0].strip()
        return self.headers.get("x-real-ip") or (self.client_address[0] if self.client_address else "unknown")

    def _request_host(self) -> str:
        return (
            self.headers.get("x-forwarded-host")
            or self.headers.get("host")
            or os.environ.get("VERCEL_PROJECT_PRODUCTION_URL")
            or os.environ.get("VERCEL_URL")
            or "localhost"
        ).strip()

    def _read_json_body(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0 or length > 100000:
            return {}
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _reply(
        self,
        status: int,
        body: bytes,
        content_type: str,
        filename: str | None = None,
        extra_headers: list[tuple[str, str]] | None = None,
    ):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        if extra_headers:
            for k, v in extra_headers:
                self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _reply_json(self, status: int, data: dict, extra_headers: list[tuple[str, str]] | None = None):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self._reply(status, body, "application/json; charset=utf-8", extra_headers=extra_headers)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path.rstrip("/") or "/"
        qs = urllib.parse.parse_qs(parsed.query)

        if path in ("/", "/portal", "/portal.php"):
            self._reply(200, PORTAL_HTML.encode("utf-8"), "text/html; charset=utf-8")
            return

        if path in ("/admin", "/admin.php"):
            self._reply(200, ADMIN_HTML.encode("utf-8"), "text/html; charset=utf-8")
            return

        if path == "/health":
            state = load_state()
            self._reply_json(200, {
                "status": "ok",
                "users": len(state.get("tokens", {})),
                "downloads": len(state.get("downloads", [])),
                "persistent": has_persistent_kv(),
                "signed": has_signing_certs(),
                "root_ca": has_root_ca(),
            })
            return

        if path == "/api/admin/state":
            if not self._is_admin():
                self._reply_json(401, {"ok": False, "message": "Unauthorized"})
                return
            state = load_state()
            self._reply_json(200, {
                "ok": True,
                "tokens": state.get("tokens", {}),
                "downloads": state.get("downloads", []),
                "persistent": has_persistent_kv(),
                "signed": has_signing_certs(),
                "root_ca": has_root_ca(),
            })
            return

        if path == "/api/check-user":
            raw_user = (qs.get("username") or [""])[0]
            norm_user = normalize_username(raw_user)
            if len(norm_user) < 2:
                self._reply_json(400, {
                    "ok": False,
                    "code": "invalid_username",
                    "message": "Vui lòng nhập username hợp lệ (tối thiểu 2 ký tự).",
                })
                return

            locket_info = lookup_locket_profile(norm_user)
            state = load_state()
            rec = find_by_username(state, norm_user)

            if rec is None:
                if locket_info.get("exists"):
                    self._reply_json(200, {
                        "ok": False,
                        "code": "locket_found_not_activated",
                        "username": "@" + norm_user,
                        "locket": locket_info,
                        "message": f"Đã tìm thấy tài khoản Locket @{norm_user}, nhưng tài khoản này chưa được Admin cấp quyền tải DNS trên máy chủ.",
                    })
                else:
                    self._reply_json(404, {
                        "ok": False,
                        "code": "not_found",
                        "username": "@" + norm_user,
                        "locket": locket_info,
                        "message": f"Không tìm thấy tài khoản @{norm_user} trên Locket hoặc trên máy chủ DNS. Vui lòng kiểm tra lại chính tả username.",
                    })
                return

            if not rec.get("active", True):
                self._reply_json(403, {
                    "ok": False,
                    "code": "disabled",
                    "username": "@" + norm_user,
                    "locket": locket_info,
                    "message": f"Tài khoản @{norm_user} hiện đang bị tạm khóa.",
                })
                return
            if is_expired(rec):
                self._reply_json(403, {
                    "ok": False,
                    "code": "expired",
                    "username": "@" + norm_user,
                    "locket": locket_info,
                    "message": f"Tài khoản @{norm_user} đã hết hạn sử dụng.",
                })
                return

            devices = rec.get("devices") or []
            used = len(devices)
            dl_count = int(rec.get("download_count", 0))
            max_dev = int(rec.get("max_devices", 1))
            cookie_uuid = self._cookies().get("doh_device_uuid", "")
            already = any(isinstance(d, dict) and hmac.compare_digest(str(d.get("uuid", "")), cookie_uuid) for d in devices) if cookie_uuid else False

            is_single_locked = (max_dev == 1) and (dl_count >= 1 or used >= 1)
            is_multi_locked = (max_dev > 1) and (used >= max_dev) and (not already)

            if is_single_locked or is_multi_locked:
                lock_msg = (
                    f"DNS này chỉ cho duy nhất trên 1 thiết bị. Nếu cần hỗ trợ hãy liên hệ Admin Telegram: {ADMIN_TELEGRAM_HANDLE}"
                    if max_dev == 1
                    else f"Tài khoản @{norm_user} đã đạt giới hạn {used}/{max_dev} thiết bị. Nếu cần hỗ trợ hãy liên hệ Admin Telegram: {ADMIN_TELEGRAM_HANDLE}"
                )
                self._reply_json(403, {
                    "ok": False,
                    "code": "limit_reached",
                    "username": "@" + norm_user,
                    "locket": locket_info,
                    "used": max(used, 1 if is_single_locked else 0),
                    "max_devices": max_dev,
                    "admin_telegram": ADMIN_TELEGRAM_URL,
                    "admin_handle": ADMIN_TELEGRAM_HANDLE,
                    "message": lock_msg,
                })
                return

            token = str(rec.get("token", ""))
            server = max(1, int(rec.get("server", 1)))
            mode = "split" if rec.get("mode") == "split" else "full"
            self._reply_json(200, {
                "ok": True,
                "username": "@" + norm_user,
                "label": str(rec.get("label") or locket_info.get("display_name") or ("@" + norm_user)),
                "locket": locket_info,
                "mode": mode,
                "used": used,
                "max_devices": max_dev,
                "expires_at": str(rec.get("expires_at") or ""),
                "download_url": f"/download?token={urllib.parse.quote(token, safe='')}&server={server}",
                "message": f"Đã xác nhận tài khoản @{norm_user} trên máy chủ!",
            })
            return

        if path in ("/download", "/download.php"):
            token = (qs.get("token") or [""])[0].strip()
            cookies = self._cookies()
            device_uuid = cookies.get("doh_device_uuid", "")
            extra_headers: list[tuple[str, str]] = []
            if not re.match(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$", device_uuid, re.I):
                device_uuid = generate_uuid_v4()
                extra_headers.append((
                    "Set-Cookie",
                    f"doh_device_uuid={device_uuid}; Path=/; Max-Age=315360000; HttpOnly; Secure; SameSite=Lax",
                ))

            ok, reason, rec = record_download_attempt(
                token,
                device_uuid,
                self._client_ip(),
                self.headers.get("User-Agent", ""),
            )
            if not ok or rec is None:
                msg_map = {
                    "limit_reached": (
                        "DNS Đã Được Tải Xuống",
                        f"DNS này chỉ cho duy nhất trên 1 thiết bị. Nếu cần hỗ trợ hoặc mở lại lượt tải, hãy liên hệ Admin Telegram: {ADMIN_TELEGRAM_HANDLE}",
                    ),
                    "disabled": ("Tài khoản đang tạm khóa", f"Hồ sơ DNS này hiện đang bị tạm khóa bởi Admin ({ADMIN_TELEGRAM_HANDLE})."),
                    "expired": ("Hồ sơ đã hết hạn", f"Hồ sơ DNS này đã hết thời hạn sử dụng. Liên hệ Admin Telegram: {ADMIN_TELEGRAM_HANDLE}"),
                }
                title, msg = msg_map.get(reason, ("Liên kết không hợp lệ", "Không tìm thấy mã cấu hình DNS tương ứng."))
                self._reply(403, _render_error_page(title, msg), "text/html; charset=utf-8", extra_headers=extra_headers)
                return

            custom_url = str(rec.get("custom_url") or "").strip()
            if custom_url.startswith(("https://", "http://")):
                redirect_headers = list(extra_headers)
                redirect_headers.append(("Location", custom_url))
                self._reply(302, b"", "text/plain; charset=utf-8", extra_headers=redirect_headers)
                return

            mode = (qs.get("mode") or [rec.get("mode", "full")])[0]
            mode = "split" if mode == "split" else "full"
            rules = load_rules()
            profile = build_mobileconfig(
                self._request_host(),
                token,
                mode,
                rules,
                str(rec.get("username") or rec.get("label") or ""),
            )
            profile = sign_mobileconfig_if_configured(profile)
            filename = f"locket-dns-{mode}.mobileconfig"
            self._reply(200, profile, "application/x-apple-aspen-config", filename=filename, extra_headers=extra_headers)
            return

        if path in ("/dns-query", "/doh.php"):
            token = (qs.get("token") or [""])[0].strip()
            if token:
                state = load_state()
                rec = find_by_token(state, token)
                if rec is None or not rec.get("active", True) or is_expired(rec):
                    self._reply(403, b"Forbidden", "text/plain; charset=utf-8")
                    return
            dns_vals = qs.get("dns", [])
            if len(dns_vals) != 1 or len(dns_vals[0]) > 87380:
                self._reply_json(200, {"service": "Locket DoH Vercel", "status": "ready"})
                return
            try:
                raw_b64 = dns_vals[0].encode("ascii")
                query = base64.b64decode(raw_b64 + b"=" * (-len(raw_b64) % 4), altchars=b"-_", validate=True)
                answer = resolve_dns(query, load_rules())
                self._reply(200, answer, "application/dns-message")
            except (ValueError, UnicodeError, binascii.Error, struct.error):
                self._reply(400, b"Bad DNS query", "text/plain; charset=utf-8")
            except Exception:
                self._reply(502, b"Upstream error", "text/plain; charset=utf-8")
            return

        self._reply(404, b"Not Found", "text/plain; charset=utf-8")

    def do_POST(self):
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path.rstrip("/") or "/"
        qs = urllib.parse.parse_qs(parsed.query)

        if path == "/api/admin/login":
            body = self._read_json_body()
            pwd = str(body.get("password") or "")
            if hmac.compare_digest(pwd, get_admin_password()):
                cookie_val = make_admin_cookie()
                self._reply_json(
                    200,
                    {"ok": True},
                    extra_headers=[("Set-Cookie", f"locket_admin_session={cookie_val}; Path=/; Max-Age=604800; HttpOnly; Secure; SameSite=Lax")],
                )
            else:
                self._reply_json(401, {"ok": False, "message": "Mật khẩu quản trị không đúng."})
            return

        if path == "/api/admin/logout":
            self._reply_json(
                200,
                {"ok": True},
                extra_headers=[("Set-Cookie", "locket_admin_session=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Lax")],
            )
            return

        if path == "/api/admin/users":
            if not self._is_admin():
                self._reply_json(401, {"ok": False, "message": "Unauthorized"})
                return
            body = self._read_json_body()
            action = str(body.get("action") or "")
            state = load_state()
            tokens = state.setdefault("tokens", {})

            if action == "create":
                username = normalize_username(str(body.get("username") or ""))
                if len(username) < 2:
                    self._reply_json(400, {"ok": False, "message": "Username tối thiểu 2 ký tự."})
                    return
                if find_by_username(state, username) is not None:
                    self._reply_json(409, {"ok": False, "message": f"Username @{username} đã tồn tại."})
                    return
                max_dev = max(0, int(body.get("max_devices") or 1))
                mode = "split" if body.get("mode") == "split" else "full"
                expire_days = max(0, int(body.get("expire_days") or 0))
                expires_at = (datetime.now(timezone.utc) + timedelta(days=expire_days)).isoformat() if expire_days > 0 else ""
                label = str(body.get("label") or "").strip() or ("@" + username)
                custom_url = str(body.get("custom_url") or "").strip()
                if custom_url and not custom_url.startswith(("https://", "http://")):
                    self._reply_json(400, {"ok": False, "message": "Link DNS riêng phải bắt đầu bằng https:// hoặc http://"})
                    return
                tk = generate_token()
                rec = {
                    "token": tk,
                    "username": username,
                    "label": label,
                    "custom_url": custom_url,
                    "max_devices": max_dev,
                    "mode": mode,
                    "server": 1,
                    "active": True,
                    "expires_at": expires_at,
                    "devices": [],
                    "download_count": 0,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                }
                tokens[tk] = rec
                save_state(state)
                self._reply_json(200, {"ok": True, "record": rec})
                return

            tk = str(body.get("token") or "").strip()
            if tk not in tokens:
                self._reply_json(404, {"ok": False, "message": "Không tìm thấy token."})
                return

            if action == "update_limit":
                tokens[tk]["max_devices"] = max(0, int(body.get("max_devices") or 0))
            elif action == "update_link":
                new_url = str(body.get("custom_url") or "").strip()
                if new_url and not new_url.startswith(("https://", "http://")):
                    self._reply_json(400, {"ok": False, "message": "Link DNS riêng phải bắt đầu bằng https:// hoặc http://"})
                    return
                tokens[tk]["custom_url"] = new_url
            elif action == "reset":
                tokens[tk]["devices"] = []
                tokens[tk]["download_count"] = 0
            elif action == "toggle":
                tokens[tk]["active"] = not bool(tokens[tk].get("active", True))
            elif action == "delete":
                del tokens[tk]
            else:
                self._reply_json(400, {"ok": False, "message": "Unknown action"})
                return

            save_state(state)
            self._reply_json(200, {"ok": True})
            return

        if path not in ("/dns-query", "/doh.php"):
            self._reply(404, b"Not Found", "text/plain; charset=utf-8")
            return

        token = (qs.get("token") or [""])[0].strip()
        if token:
            state = load_state()
            rec = find_by_token(state, token)
            if rec is None or not rec.get("active", True) or is_expired(rec):
                self._reply(403, b"Forbidden", "text/plain; charset=utf-8")
                return

        ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if ctype != "application/dns-message":
            self._reply(415, b"Unsupported Media Type", "text/plain; charset=utf-8")
            return
        try:
            length = int(self.headers.get("Content-Length", "-1"))
        except ValueError:
            length = -1
        if not 12 <= length <= MAX_DNS_PACKET:
            self._reply(400, b"Invalid DNS length", "text/plain; charset=utf-8")
            return
        try:
            answer = resolve_dns(self.rfile.read(length), load_rules())
            self._reply(200, answer, "application/dns-message")
        except (ValueError, UnicodeError, struct.error):
            self._reply(400, b"Bad DNS query", "text/plain; charset=utf-8")
        except Exception:
            self._reply(502, b"Upstream error", "text/plain; charset=utf-8")
