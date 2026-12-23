"""
Ephemeral local servers for self-contained E2E testing of ENTIU GLOBAL 4.2.

1. StaticStorefrontServer: ThreadingTCPServer serving the static storefront
   with Cloudflare Pages / GitHub Pages clean URL resolution and explicit MIME
   types.
2. MockWorkerApiServer: ThreadingTCPServer faithfully implementing the M1
   Cloudflare Worker Interface Contract (GET /api/health, GET /api/geo,
   GET /api/currencies, /api/auth/*, /api/me, POST /api/checkout,
   POST /api/tickets, POST /api/_mock/confirm_order).
"""

from __future__ import annotations

import hashlib
import http.server
import json
import math
import os
import re
import secrets
import socketserver
import threading
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from .constants import (
    BASE_PRICES_PENCE,
    CANONICAL_34_LOCALES,
    COUNTRY_DEFAULTS,
    CURRENCIES_33,
    LOCALE_ALIASES,
    NON_STRIPE_SETTLED_CURRENCIES,
    SANCTIONED_COUNTRIES,
    STRIPE_ZERO_DEC_CURRENCIES,
    js_round,
    normalize_canonical_locale,
)

MIME_MAP: Dict[str, str] = {
    ".html": "text/html; charset=utf-8",
    ".htm": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".mjs": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
    ".xml": "application/xml; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".ico": "image/x-icon",
    ".zip": "application/zip",
}

ISO2_RE = re.compile(r"^[A-Z]{2}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
TEMPLATE_CODE_RE = re.compile(r"^ENTIU-[A-Z0-9-]+$")
CURRENCY_RE = re.compile(r"^[A-Z]{3}$")


class _ReuseThreadingTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 128

    def handle_error(self, request: Any, client_address: Any) -> None:
        import sys as _sys
        exc = _sys.exc_info()[1]
        if isinstance(exc, (BrokenPipeError, ConnectionAbortedError, ConnectionResetError)):
            return
        super().handle_error(request, client_address)


def _safe_join(root: Path, url_path: str) -> Optional[Path]:
    clean = urllib.parse.unquote(url_path.split("?", 1)[0].split("#", 1)[0])
    rel = clean.lstrip("/")
    if "\x00" in rel:
        return None
    candidate = (root / rel).resolve()
    root_resolved = root.resolve()
    try:
        common = os.path.commonpath([str(root_resolved), str(candidate)])
    except ValueError:
        return None
    if common != str(root_resolved):
        return None
    return candidate


class StaticStorefrontServer:
    """Ephemeral HTTP static storefront server with clean URL resolution."""

    def __init__(self, root_dir: str | Path) -> None:
        self.root_dir = Path(root_dir).resolve()
        self._httpd: Optional[_ReuseThreadingTCPServer] = None
        self._thread: Optional[threading.Thread] = None
        self.port: int = 0
        self.base_url: str = ""
        self.requests_log: List[Dict[str, Any]] = []
        self._lock = threading.RLock()

    def _resolve_file(self, url_path: str) -> Tuple[Optional[Path], int]:
        clean = urllib.parse.unquote(url_path.split("?", 1)[0].split("#", 1)[0])
        if clean == "/" or clean == "":
            idx = self.root_dir / "index.html"
            return (idx, 200) if idx.is_file() else (None, 404)

        candidate = _safe_join(self.root_dir, clean)
        if candidate is None:
            return (None, 404)

        # 1. Exact file match
        if candidate.is_file():
            return (candidate, 200)

        # 2. Directory -> <dir>/index.html
        if candidate.is_dir():
            idx = candidate / "index.html"
            if idx.is_file():
                return (idx, 200)

        # 3. Extensionless HTML -> <path>.html
        if not candidate.suffix:
            html_file = candidate.with_suffix(".html")
            if html_file.is_file():
                return (html_file, 200)

        # 4. 404 fallback
        custom_404 = self.root_dir / "404.html"
        if custom_404.is_file():
            return (custom_404, 404)
        return (None, 404)

    def start(self) -> Tuple[str, int]:
        outer = self

        class Handler(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, fmt: str, *args: Any) -> None:
                return

            def _serve(self, send_body: bool = True) -> None:
                with outer._lock:
                    outer.requests_log.append(
                        {
                            "method": self.command,
                            "path": self.path,
                            "headers": {k.lower(): v for k, v in self.headers.items()},
                        }
                    )
                file_path, status = outer._resolve_file(self.path)
                if file_path is None:
                    body = b"<!doctype html><title>404 Not Found</title><h1>404 Not Found</h1>"
                    self.send_response(404)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    if send_body:
                        self.wfile.write(body)
                    return

                data = file_path.read_bytes()
                ext = file_path.suffix.lower()
                mime = MIME_MAP.get(ext, "application/octet-stream")
                self.send_response(status)
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                if send_body:
                    self.wfile.write(data)

            def do_GET(self) -> None:
                self._serve(send_body=True)

            def do_HEAD(self) -> None:
                self._serve(send_body=False)

        self._httpd = _ReuseThreadingTCPServer(("127.0.0.1", 0), Handler)
        self.port = int(self._httpd.server_address[1])
        self.base_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()
        return self.base_url, self.port

    def stop(self) -> None:
        if self._httpd is not None:
            try:
                self._httpd.shutdown()
                self._httpd.server_close()
            finally:
                self._httpd = None
                self._thread = None

    def __enter__(self) -> Tuple[str, int]:
        return self.start()

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.stop()


class MockWorkerApiServer:
    """Thread-safe in-memory mock Cloudflare Worker API server for E2E testing."""

    def __init__(
        self,
        allowed_origins: Optional[Iterable[str]] = None,
        non_stripe_currencies: Optional[Iterable[str]] = None,
    ) -> None:
        self._lock = threading.RLock()
        self.mock_country: str = "GB"
        self.allowed_origins: Set[str] = {
            o.strip().rstrip("/").lower() for o in (allowed_origins or []) if o and o.strip()
        }
        self.non_stripe_currencies: Set[str] = {
            c.strip().upper()
            for c in (
                non_stripe_currencies
                if non_stripe_currencies is not None
                else NON_STRIPE_SETTLED_CURRENCIES
            )
        }
        self.requests_log: List[Dict[str, Any]] = []
        self.users: Dict[str, Dict[str, Any]] = {}  # user_id -> user dict
        self.users_by_email: Dict[str, str] = {}  # email -> user_id
        self.sessions: Dict[str, str] = {}  # sid -> user_id
        self.orders: Dict[str, Dict[str, Any]] = {}
        self.order_items: List[Dict[str, Any]] = []
        self.tickets: List[Dict[str, Any]] = []
        self._httpd: Optional[_ReuseThreadingTCPServer] = None
        self._thread: Optional[threading.Thread] = None
        self.port: int = 0
        self.api_url: str = ""

    def reset(self) -> None:
        with self._lock:
            self.mock_country = "GB"
            self.requests_log.clear()
            self.users.clear()
            self.users_by_email.clear()
            self.sessions.clear()
            self.orders.clear()
            self.order_items.clear()
            self.tickets.clear()

    def set_mock_country(self, country_code: str) -> None:
        with self._lock:
            self.mock_country = str(country_code or "XX").strip().upper()

    def _public_user(self, u: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": u["id"],
            "email": u["email"],
            "full_name": u.get("full_name", ""),
            "company_name": u.get("company_name", ""),
            "city": u.get("city", ""),
            "country_code": u.get("country_code", "GB"),
            "locale": u.get("locale", "en-gb"),
            "currency": u.get("currency", "GBP"),
            "role": u.get("role", "customer"),
            "email_verified": u.get("email_verified", 0),
            "mfa_enabled": u.get("mfa_enabled", 0),
        }

    def _validate_return_url(self, raw_url: Any) -> Optional[str]:
        if not isinstance(raw_url, str) or not raw_url or len(raw_url) > 2048:
            return None
        if re.search(r"[\s\x00-\x1f\x7f\\]", raw_url) or ".." in raw_url:
            return None
        try:
            parsed = urllib.parse.urlsplit(raw_url)
        except ValueError:
            return None
        scheme = parsed.scheme.lower()
        if scheme not in ("http", "https"):
            return None
        if not parsed.netloc or "@" in parsed.netloc or parsed.username is not None or parsed.password is not None:
            return None
        host_only = (parsed.hostname or "").lower()
        origin = f"{scheme}://{parsed.netloc.lower()}"

        allowed_hosts = {"entiu.store"}
        is_allowed_origin = False
        if host_only in allowed_hosts:
            # Mirror backend/entiu-worker/src/index.js:310-312: strict https, no explicit port
            if scheme == "https" and parsed.port is None and ":" not in parsed.netloc:
                is_allowed_origin = True
        elif origin in self.allowed_origins:
            is_allowed_origin = True
        elif not self.allowed_origins and host_only in ("127.0.0.1", "localhost"):
            is_allowed_origin = True

        if not is_allowed_origin:
            return None

        path = parsed.path or "/"
        if path.startswith("//") or ".." in path:
            return None
        # Mirror JS decodeURIComponent URIError on malformed %-escapes (e.g. %ZZ, truncated %2)
        invalid_pct = re.compile(r"%(?![0-9A-Fa-f]{2})")
        if invalid_pct.search(path):
            return None
        if parsed.query and invalid_pct.search(parsed.query):
            return None
        if parsed.fragment and invalid_pct.search(parsed.fragment):
            return None
        try:
            decoded_path = urllib.parse.unquote(path)
            if parsed.query:
                decoded_query = urllib.parse.unquote(parsed.query)
                if re.search(r"[\x00-\x1f\x7f]", decoded_query):
                    return None
            if parsed.fragment:
                decoded_frag = urllib.parse.unquote(parsed.fragment)
                if re.search(r"[\x00-\x1f\x7f]", decoded_frag):
                    return None
        except Exception:
            return None
        if (
            decoded_path.startswith("//")
            or ".." in decoded_path
            or re.search(r"[\s\x00-\x1f\x7f\\]", decoded_path)
        ):
            return None

        segs = [s for s in path.split("/") if s]
        if not segs:
            return None
        first_seg = segs[0].lower()
        if first_seg in CANONICAL_34_LOCALES or first_seg in LOCALE_ALIASES:
            return raw_url
        return None

    def _resolve_geo(self, headers: Dict[str, str]) -> Dict[str, Any]:
        mock_hdr = headers.get("x-mock-cf-country")
        cf_hdr = headers.get("cf-ipcountry")
        if mock_hdr is not None and mock_hdr.strip() != "":
            raw_cc = mock_hdr.strip().upper()
            source = "x-mock-cf-country"
        elif cf_hdr is not None and cf_hdr.strip() != "":
            raw_cc = cf_hdr.strip().upper()
            source = "cf-ipcountry"
        else:
            raw_cc = str(self.mock_country or "XX").strip().upper()
            source = "mock-default"

        if not ISO2_RE.match(raw_cc) or raw_cc in ("XX", "T1", "A1"):
            cc = "XX"
        else:
            cc = raw_cc

        sanctioned = cc in SANCTIONED_COUNTRIES
        info = COUNTRY_DEFAULTS.get(cc)
        if info:
            region = str(info["region"])
            continent = str(info["continent"])
            suggested_locale = str(info["default_locale"])
            suggested_currency = str(info["default_currency"])
        else:
            region = "Europa"
            continent = "EU"
            suggested_locale = "en-gb"
            suggested_currency = "GBP"

        stripe_supported = (not sanctioned) and (suggested_currency not in self.non_stripe_currencies)
        return {
            "ok": True,
            "country": cc,
            "region": region,
            "continent": continent,
            "suggestedLocale": suggested_locale,
            "suggestedCurrency": suggested_currency,
            "stripeSupported": stripe_supported,
            "sanctioned": sanctioned,
            "source": source,
        }

    def start(self) -> Tuple[str, int]:
        outer = self

        class Handler(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, fmt: str, *args: Any) -> None:
                return

            def _cors_headers(self) -> Dict[str, str]:
                origin = self.headers.get("Origin")
                allow_origin = origin if origin else "*"
                return {
                    "Access-Control-Allow-Origin": allow_origin,
                    "Access-Control-Allow-Credentials": "true",
                    "Access-Control-Allow-Methods": "GET, POST, PATCH, DELETE, OPTIONS",
                    "Access-Control-Allow-Headers": (
                        "Content-Type, Authorization, X-MFA-Verified, "
                        "X-MFA-Code, X-Mock-CF-Country, CF-IPCountry"
                    ),
                    "Vary": "Origin",
                }

            def _send_json(
                self,
                payload: Any,
                status: int = 200,
                extra_headers: Optional[Dict[str, str]] = None,
            ) -> None:
                body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                for k, v in self._cors_headers().items():
                    self.send_header(k, v)
                if extra_headers:
                    for k, v in extra_headers.items():
                        self.send_header(k, v)
                self.end_headers()
                self.wfile.write(body)

            def _read_json(self) -> Tuple[Optional[Dict[str, Any]], bool]:
                length = int(self.headers.get("Content-Length") or "0")
                if length <= 0:
                    return ({}, True)
                raw = self.rfile.read(length)
                try:
                    data = json.loads(raw.decode("utf-8"))
                    if not isinstance(data, dict):
                        return (None, False)
                    return (data, True)
                except Exception:
                    return (None, False)

            def _get_session_user(self) -> Optional[Dict[str, Any]]:
                cookie_hdr = self.headers.get("Cookie") or ""
                sid = None
                for part in cookie_hdr.split(";"):
                    k, _, v = part.strip().partition("=")
                    if k == "entiu_sid":
                        sid = v.strip()
                        break
                if not sid:
                    return None
                uid = outer.sessions.get(sid)
                if not uid:
                    return None
                return outer.users.get(uid)

            def _log_request(self, path: str, query: str, body: Any = None) -> None:
                outer.requests_log.append(
                    {
                        "method": self.command,
                        "path": path,
                        "query": query,
                        "headers": {k.lower(): v for k, v in self.headers.items()},
                        "body": body,
                    }
                )

            def do_OPTIONS(self) -> None:
                self.send_response(204)
                for k, v in self._cors_headers().items():
                    self.send_header(k, v)
                self.send_header("Content-Length", "0")
                self.end_headers()

            def do_GET(self) -> None:
                parsed = urllib.parse.urlsplit(self.path)
                path = parsed.path
                hdrs = {k.lower(): v for k, v in self.headers.items()}
                with outer._lock:
                    self._log_request(path, parsed.query)

                    if path == "/api/health":
                        self._send_json(
                            {
                                "ok": True,
                                "service": "entiu-global-4.2-mock-api",
                                "time": datetime.now(timezone.utc).isoformat(),
                            },
                            200,
                        )
                        return

                    if path == "/api/geo":
                        geo = outer._resolve_geo(hdrs)
                        self._send_json(
                            geo,
                            200,
                            {
                                "Cache-Control": "no-store",
                                "Vary": "CF-IPCountry, Origin",
                            },
                        )
                        return

                    if path == "/api/currencies":
                        currencies = []
                        for code, info in CURRENCIES_33.items():
                            currencies.append(
                                {
                                    "code": code,
                                    "symbol": info["sym"],
                                    "pos": info["pos"],
                                    "rate": info["rate"],
                                    "displayZeroDec": info["display_zero_dec"],
                                    "stripeZeroDec": info["stripe_zero_dec"],
                                    "minorUnitMultiplier": 1 if info["stripe_zero_dec"] else 100,
                                    "stripeSupported": code not in outer.non_stripe_currencies,
                                }
                            )
                        self._send_json(
                            {
                                "ok": True,
                                "baseCurrency": "GBP",
                                "anchorPair": {"from": "GBP", "to": "PLN", "rate": 5.3497},
                                "currencies": currencies,
                            },
                            200,
                        )
                        return

                    if path == "/api/me":
                        user = self._get_session_user()
                        if not user:
                            self._send_json({"ok": False, "error": "Unauthorized"}, 401)
                            return
                        user_orders = [
                            o
                            for o in outer.orders.values()
                            if o.get("user_id") == user["id"] or o.get("customer_email") == user["email"]
                        ]
                        user_tickets = [
                            t
                            for t in outer.tickets
                            if t.get("user_id") == user["id"] or t.get("email") == user["email"]
                        ]
                        self._send_json(
                            {
                                "ok": True,
                                "user": outer._public_user(user),
                                "orders": user_orders,
                                "tickets": user_tickets,
                                "domains": [],
                                "gdpr_requests": [],
                            },
                            200,
                        )
                        return

                    self._send_json({"ok": False, "error": "Not found"}, 404)

            def do_POST(self) -> None:
                parsed = urllib.parse.urlsplit(self.path)
                path = parsed.path
                hdrs = {k.lower(): v for k, v in self.headers.items()}
                body, valid_json = self._read_json()
                with outer._lock:
                    self._log_request(path, parsed.query, body)

                    if path == "/api/geo":
                        self._send_json({"ok": False, "error": "Method not allowed"}, 405)
                        return

                    if not valid_json or body is None:
                        self._send_json({"ok": False, "error": "Invalid JSON body"}, 400)
                        return

                    if path == "/api/auth/register":
                        email = str(body.get("email") or "").strip().lower()
                        password = str(body.get("password") or "")
                        full_name = str(body.get("full_name") or "").strip()[:120]
                        if not EMAIL_RE.match(email) or len(password.strip()) < 8:
                            self._send_json(
                                {"ok": False, "error": "Valid email and password (min 8 chars) required."},
                                400,
                            )
                            return
                        if email in outer.users_by_email:
                            self._send_json({"ok": False, "error": "Account already exists."}, 409)
                            return
                        uid = "USR-" + secrets.token_hex(4).upper()
                        pw_hash = hashlib.sha256(password.encode("utf-8")).hexdigest()
                        u = {
                            "id": uid,
                            "email": email,
                            "password_hash": pw_hash,
                            "full_name": full_name,
                            "company_name": "",
                            "city": "",
                            "country_code": "GB",
                            "locale": "en-gb",
                            "currency": "GBP",
                            "role": "customer",
                            "email_verified": 0,
                            "mfa_enabled": 0,
                        }
                        outer.users[uid] = u
                        outer.users_by_email[email] = uid
                        sid = secrets.token_hex(32)
                        outer.sessions[sid] = uid
                        self._send_json(
                            {"ok": True, "user": outer._public_user(u), "promo": "WELCOME10"},
                            201,
                            {
                                "Set-Cookie": f"entiu_sid={sid}; HttpOnly; SameSite=Lax; Path=/; Max-Age=1209600"
                            },
                        )
                        return

                    if path == "/api/auth/login":
                        email = str(body.get("email") or "").strip().lower()
                        password = str(body.get("password") or "")
                        uid = outer.users_by_email.get(email)
                        u = outer.users.get(uid) if uid else None
                        pw_hash = hashlib.sha256(password.encode("utf-8")).hexdigest()
                        if not u or u["password_hash"] != pw_hash:
                            self._send_json({"ok": False, "error": "Invalid credentials."}, 401)
                            return
                        sid = secrets.token_hex(32)
                        outer.sessions[sid] = uid
                        self._send_json(
                            {"ok": True, "user": outer._public_user(u)},
                            200,
                            {
                                "Set-Cookie": f"entiu_sid={sid}; HttpOnly; SameSite=Lax; Path=/; Max-Age=1209600"
                            },
                        )
                        return

                    if path == "/api/auth/logout":
                        cookie_hdr = self.headers.get("Cookie") or ""
                        for part in cookie_hdr.split(";"):
                            k, _, v = part.strip().partition("=")
                            if k == "entiu_sid" and v.strip():
                                outer.sessions.pop(v.strip(), None)
                        self._send_json(
                            {"ok": True},
                            200,
                            {"Set-Cookie": "entiu_sid=; HttpOnly; SameSite=Lax; Path=/; Max-Age=0"},
                        )
                        return

                    if path == "/api/tickets":
                        raw_email = body.get("email")
                        raw_subject = body.get("subject")
                        raw_desc = body.get("description")
                        user = self._get_session_user()
                        if (
                            (not (user and user.get("email")) and raw_email is not None and not isinstance(raw_email, str))
                            or (raw_subject is not None and not isinstance(raw_subject, str))
                            or not isinstance(raw_desc, str)
                        ):
                            self._send_json(
                                {"ok": False, "error": "Invalid ticket field type."},
                                400,
                            )
                            return
                        email = (raw_email or "").strip().lower() if isinstance(raw_email, str) else ""
                        subject = (raw_subject or "").strip() if isinstance(raw_subject, str) else ""
                        desc = raw_desc.strip()
                        effective_email = email or (user["email"] if user else "")
                        if not desc or not subject or not EMAIL_RE.match(effective_email):
                            self._send_json(
                                {
                                    "ok": False,
                                    "error": "email, subject and non-empty description are required",
                                },
                                400,
                            )
                            return
                        tid = "TKT-" + secrets.token_hex(4).upper()
                        rec = {
                            "id": tid,
                            "user_id": user["id"] if user else None,
                            "email": effective_email,
                            "subject": subject,
                            "description": desc,
                            "created_at": datetime.now(timezone.utc).isoformat(),
                        }
                        outer.tickets.append(rec)
                        self._send_json({"ok": True, "ticket_id": tid}, 201)
                        return

                    if path == "/api/_mock/confirm_order":
                        oid = str(body.get("orderId") or "").strip()
                        if not oid or oid not in outer.orders:
                            self._send_json({"ok": False, "error": "Order not found"}, 404)
                            return
                        outer.orders[oid]["payment_status"] = "paid"
                        self._send_json({"ok": True, "order": outer.orders[oid]}, 200)
                        return

                    if path == "/api/checkout":
                        def _is_non_string_defined(val: Any) -> bool:
                            return val is not None and not isinstance(val, str)

                        if _is_non_string_defined(body.get("email")):
                            self._send_json(
                                {"ok": False, "error": "Items and customer email required."},
                                400,
                            )
                            return
                        if _is_non_string_defined(body.get("coupon")) or _is_non_string_defined(
                            body.get("couponCode")
                        ):
                            self._send_json(
                                {"ok": False, "error": "Invalid or inactive coupon code"},
                                400,
                            )
                            return
                        if any(
                            _is_non_string_defined(body.get(f))
                            for f in (
                                "currency",
                                "fallbackCurrency",
                                "locale",
                                "template_locale",
                                "templateLocale",
                                "country",
                                "country_code",
                                "returnOrigin",
                            )
                        ):
                            self._send_json(
                                {"ok": False, "error": "Invalid checkout field type."},
                                400,
                            )
                            return

                        items = body.get("items")
                        email = str(body.get("email") or "").strip().lower()
                        if not isinstance(items, list) or not items or not EMAIL_RE.match(email):
                            self._send_json(
                                {"ok": False, "error": "Items and customer email required."},
                                400,
                            )
                            return

                        raw_return_origin = body.get("returnOrigin")
                        if raw_return_origin is not None:
                            trimmed_origin = raw_return_origin.strip()
                            if (
                                trimmed_origin != ""
                                and trimmed_origin != "https://entiu.store"
                                and trimmed_origin.rstrip("/").lower() not in outer.allowed_origins
                            ):
                                self._send_json({"ok": False, "error": "Invalid returnOrigin"}, 400)
                                return

                        # Sanctions check (body country or header)
                        req_country = str(body.get("country") or body.get("country_code") or "").strip().upper()
                        if req_country and not ISO2_RE.match(req_country):
                            self._send_json({"ok": False, "error": "Invalid country ISO-2 code"}, 400)
                            return
                        geo_info = outer._resolve_geo(hdrs)
                        effective_country = req_country or geo_info["country"]
                        if geo_info.get("sanctioned") or effective_country in SANCTIONED_COUNTRIES:
                            blocked_country = geo_info["country"] if geo_info.get("sanctioned") else effective_country
                            self._send_json(
                                {
                                    "ok": False,
                                    "error": "Service unavailable in sanctioned jurisdiction",
                                    "code": "SANCTIONED_JURISDICTION",
                                    "sanctioned": True,
                                    "country": blocked_country,
                                },
                                403,
                            )
                            return

                        # Validate returnPaths strictly
                        validated_success: Optional[str] = None
                        validated_cancel: Optional[str] = None
                        return_paths = body.get("returnPaths")
                        if return_paths is not None:
                            if not isinstance(return_paths, dict):
                                self._send_json({"ok": False, "error": "Invalid returnPaths"}, 400)
                                return
                            if return_paths.get("successUrl") is not None:
                                validated_success = outer._validate_return_url(return_paths["successUrl"])
                                if not validated_success:
                                    self._send_json(
                                        {"ok": False, "error": "Invalid returnPaths.successUrl"},
                                        400,
                                    )
                                    return
                            if return_paths.get("cancelUrl") is not None:
                                validated_cancel = outer._validate_return_url(return_paths["cancelUrl"])
                                if not validated_cancel:
                                    self._send_json(
                                        {"ok": False, "error": "Invalid returnPaths.cancelUrl"},
                                        400,
                                    )
                                    return

                        raw_locale = str(body.get("locale") or "en-gb").strip().lower()
                        safe_locale = normalize_canonical_locale(raw_locale)
                        locale_meta = CANONICAL_34_LOCALES[safe_locale]
                        stripe_locale = locale_meta["stripe_locale"]

                        raw_tpl_locale = body.get("templateLocale")
                        if raw_tpl_locale is None:
                            raw_tpl_locale = body.get("template_locale")
                        safe_tpl_locale = normalize_canonical_locale(
                            str(raw_tpl_locale) if raw_tpl_locale else safe_locale
                        )

                        # Validate items & compute GBP subtotal
                        subtotal_pence = 0
                        norm_items: List[Dict[str, Any]] = []
                        for it in items:
                            if not isinstance(it, dict):
                                self._send_json({"ok": False, "error": "Invalid item"}, 400)
                                return
                            if _is_non_string_defined(it.get("plan")) or _is_non_string_defined(
                                it.get("tier")
                            ):
                                self._send_json({"ok": False, "error": "Invalid plan"}, 400)
                                return
                            if _is_non_string_defined(it.get("code")) or _is_non_string_defined(
                                it.get("templateId")
                            ):
                                self._send_json({"ok": False, "error": "Invalid template code"}, 400)
                                return
                            if _is_non_string_defined(
                                it.get("templateLocale")
                            ) or _is_non_string_defined(it.get("template_locale")):
                                self._send_json({"ok": False, "error": "Invalid template locale"}, 400)
                                return
                            tid = str(it.get("templateId") or it.get("code") or "ENTIU-AUTO-001").strip().upper()
                            if not TEMPLATE_CODE_RE.match(tid):
                                self._send_json({"ok": False, "error": "Invalid template code"}, 400)
                                return
                            tier = str(it.get("tier") or it.get("plan") or "turnkey").strip().lower()
                            if tier not in ("zip", "turnkey"):
                                self._send_json({"ok": False, "error": "Invalid plan/tier"}, 400)
                                return
                            if "qty" in it or "quantity" in it:
                                raw_qty = it["qty"] if "qty" in it else it["quantity"]
                                if isinstance(raw_qty, bool) or not isinstance(raw_qty, (int, float)):
                                    if isinstance(raw_qty, str) and re.match(r"^[+-]?\d+\.\d+$", raw_qty.strip()):
                                        self._send_json({"ok": False, "error": "Quantity must be an integer"}, 400)
                                        return
                                    self._send_json({"ok": False, "error": "Quantity must be a finite integer"}, 400)
                                    return
                                if not math.isfinite(raw_qty):
                                    self._send_json({"ok": False, "error": "Quantity must be a finite integer"}, 400)
                                    return
                                if isinstance(raw_qty, float) and not raw_qty.is_integer():
                                    self._send_json({"ok": False, "error": "Quantity must be an integer"}, 400)
                                    return
                                qty_int = int(raw_qty)
                                if qty_int < 1 or qty_int > 20:
                                    self._send_json({"ok": False, "error": "Quantity must be between 1 and 20"}, 400)
                                    return
                            else:
                                qty_int = 1

                            item_tpl = it.get("templateLocale")
                            if item_tpl is None:
                                item_tpl = it.get("template_locale")
                            project_locale = normalize_canonical_locale(
                                str(item_tpl) if item_tpl else safe_tpl_locale
                            )
                            unit_pence = BASE_PRICES_PENCE[tier]
                            subtotal_pence += unit_pence * qty_int
                            norm_items.append(
                                {
                                    "template_id": tid,
                                    "tier": tier,
                                    "qty": qty_int,
                                    "unit_price_minor": unit_pence,
                                    "project_locale": project_locale,
                                }
                            )

                        # Coupon / WELCOME10 first-order enforcement
                        user = self._get_session_user()
                        raw_coupon = body.get("coupon")
                        if raw_coupon is None:
                            raw_coupon = body.get("couponCode")
                        coupon_code = str(raw_coupon or "").strip().upper()
                        discount_pence = 0
                        applied_coupon: Optional[str] = None
                        if coupon_code:
                            if coupon_code != "WELCOME10":
                                self._send_json({"ok": False, "error": "Invalid or inactive coupon code"}, 400)
                                return
                            uid = user["id"] if user else None
                            uemail = user["email"] if user else None
                            now_utc = datetime.now(timezone.utc)
                            for o in outer.orders.values():
                                if (
                                    o.get("payment_status") in ("pending", "pending_payment")
                                    and o.get("coupon_code") == coupon_code
                                    and (
                                        o.get("customer_email") == email
                                        or (uid and o.get("user_id") == uid)
                                        or (uemail and o.get("customer_email") == uemail)
                                    )
                                ):
                                    raw_ca = o.get("created_at")
                                    if raw_ca:
                                        try:
                                            ca_dt = datetime.fromisoformat(str(raw_ca).replace("Z", "+00:00"))
                                            if ca_dt.tzinfo is None:
                                                ca_dt = ca_dt.replace(tzinfo=timezone.utc)
                                            if (now_utc - ca_dt).total_seconds() >= 86400:
                                                o["payment_status"] = "cancelled"
                                                o["fulfillment_status"] = "cancelled"
                                        except Exception:
                                            pass
                            prior_paid = any(
                                (
                                    o.get("payment_status") in ("paid", "payment_confirmed")
                                    or (
                                        o.get("payment_status") in ("pending", "pending_payment")
                                        and o.get("coupon_code") == coupon_code
                                    )
                                )
                                and (
                                    o.get("customer_email") == email
                                    or (uid and o.get("user_id") == uid)
                                    or (uemail and o.get("customer_email") == uemail)
                                )
                                for o in outer.orders.values()
                            )
                            if prior_paid:
                                self._send_json(
                                    {"ok": False, "error": "Coupon WELCOME10 is valid for first orders only"},
                                    400,
                                )
                                return
                            discount_pence = js_round(subtotal_pence * 0.10)
                            applied_coupon = "WELCOME10"

                        total_pence = max(50, subtotal_pence - discount_pence)

                        # Currency & Stripe fallback handling
                        req_ccy = str(body.get("currency") or "GBP").strip().upper()
                        if not CURRENCY_RE.match(req_ccy):
                            self._send_json({"ok": False, "error": "Invalid currency format"}, 400)
                            return

                        display_currency = req_ccy
                        settlement_currency = req_ccy
                        currency_fallback_applied = False
                        fallback_reason: Optional[str] = None

                        is_unknown = req_ccy not in CURRENCIES_33
                        is_non_stripe = req_ccy in outer.non_stripe_currencies
                        if is_unknown or is_non_stripe:
                            allow_fallback = body.get("allowCurrencyFallback") is True
                            if not allow_fallback:
                                self._send_json(
                                    {
                                        "ok": False,
                                        "error": f"Currency {req_ccy} is not supported for Stripe settlement",
                                        "code": "STRIPE_CURRENCY_UNSUPPORTED",
                                        "displayCurrency": display_currency,
                                        "settlementCurrency": "GBP",
                                        "currencyFallbackApplied": False,
                                        "fallbackReason": "unsupported_currency",
                                    },
                                    422,
                                )
                                return
                            fb = str(body.get("fallbackCurrency") or "GBP").strip().upper()
                            if fb not in CURRENCIES_33 or fb in outer.non_stripe_currencies:
                                fb = "GBP"
                            settlement_currency = fb
                            currency_fallback_applied = True
                            fallback_reason = (
                                "unknown_currency" if is_unknown else "unsupported_stripe_settlement_currency"
                            )

                        ccy_info = CURRENCIES_33[settlement_currency]
                        rate = float(ccy_info["rate"])
                        stripe_zero = bool(ccy_info["stripe_zero_dec"])

                        def _to_minor(pence: int) -> int:
                            if settlement_currency == "GBP":
                                return max(50, pence)
                            major = js_round((pence / 100.0) * rate)
                            return max(50, major) if stripe_zero else max(50, major * 100)

                        conv_subtotal_minor = _to_minor(subtotal_pence)
                        conv_total_minor = _to_minor(total_pence)
                        if discount_pence > 0:
                            conv_discount_minor = (
                                discount_pence
                                if settlement_currency == "GBP"
                                else max(0, conv_subtotal_minor - conv_total_minor)
                            )
                        else:
                            conv_discount_minor = 0

                        order_id = f"ENT-MOCK-{secrets.token_hex(4).upper()}"
                        success_url = (
                            validated_success
                            or f"https://entiu.store/{safe_locale}/portal/?order={order_id}&status=paid&currency={settlement_currency}"
                        )
                        cancel_url = (
                            validated_cancel
                            or f"https://entiu.store/{safe_locale}/catalogue/?status=cancelled&currency={settlement_currency}"
                        )

                        order_record = {
                            "id": order_id,
                            "user_id": user["id"] if user else None,
                            "customer_email": email,
                            "currency": settlement_currency,
                            "display_currency": display_currency,
                            "settlement_currency": settlement_currency,
                            "currency_fallback_applied": currency_fallback_applied,
                            "fallback_reason": fallback_reason,
                            "buyer_locale": safe_locale,
                            "template_locale": safe_tpl_locale,
                            "buyer_country": effective_country,
                            "subtotal_minor": conv_subtotal_minor,
                            "discount_minor": conv_discount_minor,
                            "total_minor": conv_total_minor,
                            "coupon_code": applied_coupon,
                            "payment_status": "pending",
                            "items": norm_items,
                            "created_at": datetime.now(timezone.utc).isoformat(),
                        }
                        outer.orders[order_id] = order_record
                        for idx, it in enumerate(norm_items):
                            outer.order_items.append(
                                {
                                    "id": f"ITM-{order_id}-{idx+1}",
                                    "order_id": order_id,
                                    **it,
                                }
                            )

                        self._send_json(
                            {
                                "ok": True,
                                "orderId": order_id,
                                "url": f"https://checkout.stripe.com/c/pay/mock_{order_id}",
                                "currency": settlement_currency,
                                "displayCurrency": display_currency,
                                "settlementCurrency": settlement_currency,
                                "currencyFallbackApplied": currency_fallback_applied,
                                "fallbackReason": fallback_reason,
                                "unitAmountMinor": conv_total_minor,
                                "subtotalMinor": conv_subtotal_minor,
                                "discountMinor": conv_discount_minor,
                                "totalMinor": conv_total_minor,
                                "coupon": applied_coupon,
                                "locale": stripe_locale,
                                "buyerLocale": safe_locale,
                                "templateLocale": safe_tpl_locale,
                                "buyerCountry": effective_country,
                                "country": effective_country,
                                "successUrl": success_url,
                                "cancelUrl": cancel_url,
                                "items": norm_items,
                                "metadata": {
                                    "order_id": order_id,
                                    "buyer_locale": safe_locale,
                                    "template_locale": safe_tpl_locale,
                                    "buyer_country": effective_country,
                                    "email_locale": safe_locale,
                                    "email_bcp47": locale_meta["bcp47"],
                                    "email_dir": locale_meta["dir"],
                                },
                            },
                            200,
                        )
                        return

                    self._send_json({"ok": False, "error": "Not found"}, 404)

            def do_PATCH(self) -> None:
                parsed = urllib.parse.urlsplit(self.path)
                path = parsed.path
                body, valid_json = self._read_json()
                with outer._lock:
                    self._log_request(path, parsed.query, body)
                    if path != "/api/me":
                        self._send_json({"ok": False, "error": "Not found"}, 404)
                        return
                    user = self._get_session_user()
                    if not user:
                        self._send_json({"ok": False, "error": "Unauthorized"}, 401)
                        return
                    if not valid_json or body is None:
                        self._send_json({"ok": False, "error": "Invalid JSON body"}, 400)
                        return

                    if body.get("full_name") is not None:
                        if not isinstance(body["full_name"], str):
                            self._send_json({"ok": False, "error": "Invalid full_name"}, 400)
                            return
                        user["full_name"] = body["full_name"].strip()[:120]
                    if body.get("company_name") is not None:
                        if not isinstance(body["company_name"], str):
                            self._send_json({"ok": False, "error": "Invalid company_name"}, 400)
                            return
                        user["company_name"] = body["company_name"].strip()[:120]
                    if body.get("city") is not None:
                        if not isinstance(body["city"], str):
                            self._send_json({"ok": False, "error": "Invalid city"}, 400)
                            return
                        user["city"] = body["city"].strip()[:80]
                    if body.get("country_code") is not None:
                        if not isinstance(body["country_code"], str):
                            self._send_json({"ok": False, "error": "Invalid country_code"}, 400)
                            return
                        cc = body["country_code"].strip().upper()
                        if not ISO2_RE.match(cc):
                            self._send_json({"ok": False, "error": "Invalid country_code (ISO-2 required)"}, 400)
                            return
                        user["country_code"] = cc
                    if body.get("locale") is not None:
                        if not isinstance(body["locale"], str):
                            self._send_json({"ok": False, "error": "Invalid locale"}, 400)
                            return
                        raw_loc = body["locale"].strip().lower().replace("_", "-")
                        if raw_loc not in CANONICAL_34_LOCALES and raw_loc not in LOCALE_ALIASES:
                            self._send_json({"ok": False, "error": "Unsupported locale"}, 400)
                            return
                        user["locale"] = normalize_canonical_locale(raw_loc)
                    if body.get("currency") is not None:
                        if not isinstance(body["currency"], str):
                            self._send_json({"ok": False, "error": "Invalid currency"}, 400)
                            return
                        ccy = body["currency"].strip().upper()
                        if ccy not in CURRENCIES_33:
                            self._send_json({"ok": False, "error": "Unsupported currency"}, 400)
                            return
                        user["currency"] = ccy

                    # Explicitly ignore privileged fields: role, email, email_verified, mfa_enabled
                    self._send_json({"ok": True, "user": outer._public_user(user)}, 200)

        self._httpd = _ReuseThreadingTCPServer(("127.0.0.1", 0), Handler)
        self.port = int(self._httpd.server_address[1])
        self.api_url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()
        return self.api_url, self.port

    def stop(self) -> None:
        if self._httpd is not None:
            try:
                self._httpd.shutdown()
                self._httpd.server_close()
            finally:
                self._httpd = None
                self._thread = None

    def __enter__(self) -> Tuple[str, int]:
        return self.start()

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.stop()
