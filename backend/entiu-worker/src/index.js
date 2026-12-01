/**
 * ENTIU GLOBAL 4.2 — Authoritative Cloudflare Worker Backend
 * Modules:
 *  - PBKDF2-SHA256 Auth + HTTPOnly Secure SameSite Cookies + Session Management + Reset/Verify
 *  - Strict 11-Role RBAC + Optional MFA Enforcement + Mass-Assignment-Safe Profile Updates
 *  - Server-Side Authoritative Pricing + Coupon (-10% WELCOME10)
 *  - Stripe Checkout Sessions + HMAC-SHA256 Webhook Verification + Idempotency
 *  - Private R2 Expiring Download Tokens for Paid Template ZIPs
 *  - Support Tickets, GDPR Data Export & Deletion Requests, Translation Overrides, and Admin Audit API
 */

// Spacemail uses implicit TLS on port 465. Credentials are Worker secrets.
async function sendAccountCode(env, recipient, code, kind, locale = "en") {
  const sender = env.SPACEMAIL_USER;
  const mailbox = /^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+$/;
  if (!sender || !env.SPACEMAIL_PASSWORD || !mailbox.test(sender) || !mailbox.test(recipient)) return false;
  const polish = /^pl(?:-|$)/i.test(locale);
  const verify = kind === "verify";
  const subject = verify ? (polish ? "Potwierdzenie konta ENTIU" : "Verify your ENTIU account") : (polish ? "Zmiana hasla ENTIU" : "Reset your ENTIU password");
  const instruction = verify
    ? (polish ? "W panelu klienta otwórz ustawienia konta i wpisz ten kod. Kod jest ważny przez 24 godziny." : "Open your account settings in the client portal and enter this code within 24 hours.")
    : (polish ? "W formularzu zmiany hasła wpisz ten kod w ciągu godziny." : "Enter this code in the password reset form within one hour.");
  let socket, timer;
  try {
    const { connect } = await import("cloudflare:sockets");
    socket = connect({ hostname: "mail.spacemail.com", port: 465 }, { secureTransport: "on" });
    timer = setTimeout(() => { socket.close().catch(() => {}); }, 10000);
    const reader = socket.readable.getReader(), writer = socket.writable.getWriter();
    const encoder = new TextEncoder(), decoder = new TextDecoder();
    let buffer = "";
    async function reply(expected) {
      for (;;) {
        let newline;
        while ((newline = buffer.indexOf("\r\n")) !== -1) {
          const line = buffer.slice(0, newline);
          buffer = buffer.slice(newline + 2);
          if (!line.startsWith(String(expected))) throw new Error("SMTP refused request");
          if (line[3] === " ") return;
          if (line[3] !== "-") throw new Error("Invalid SMTP response");
        }
        const { value, done } = await reader.read();
        if (done || buffer.length > 16384) throw new Error("Incomplete SMTP response");
        buffer += decoder.decode(value, {stream:true});
      }
    }
    async function command(line, status) {
      await writer.write(encoder.encode(line + "\r\n"));
      await reply(status);
    }
    await reply(220);
    await command("EHLO entiu.store", 250);
    await command("AUTH LOGIN", 334);
    const encoded = text => btoa(Array.from(encoder.encode(text), byte => String.fromCharCode(byte)).join(""));
    await command(encoded(sender), 334);
    await command(encoded(env.SPACEMAIL_PASSWORD), 235);
    await command("MAIL FROM:<" + sender + ">", 250);
    await command("RCPT TO:<" + recipient + ">", 250);
    await command("DATA", 354);
    const body = [instruction, "", code, "", "https://entiu.store/portal.html"].join("\r\n");
    const mime = ["From: ENTIU <" + sender + ">", "To: <" + recipient + ">", "Date: " + new Date().toUTCString(),
      "Message-ID: <" + crypto.randomUUID() + "@entiu.store>", "Subject: " + subject, "MIME-Version: 1.0", "Content-Type: text/plain; charset=UTF-8",
      "Content-Transfer-Encoding: base64", "", encoded(body).match(/.{1,76}/g).join("\r\n"), "."].join("\r\n");
    await command(mime, 250);
    return true;
  } catch {
    return false;
  } finally {
    clearTimeout(timer);
    if (socket) await socket.close().catch(() => {});
  }
}

const AUTHORITATIVE_GBP_PRICES_MINOR = {
  zip: 1500,      // £15.00
  turnkey: 6000,  // £60.00 / yr
};

// Authoritative 33-Currency Reference FX Cross-Rates (2026-11-28, GBP = 1.0000, GBP->PLN = 5.3497)
// Matches js/global-matrix.js & docs/ENTIU_CURRENCY_REPORT.md (< ±3% parity across all 33 currencies)
const STRIPE_FX_RATES = {
  GBP: 1.0000, PLN: 5.3497, USD: 1.2680, EUR: 1.2010, CHF: 1.1210,
  CAD: 1.7780, AUD: 1.9480, NZD: 2.1420, JPY: 193.50, KRW: 1768.0,
  CNY: 9.1850, INR: 107.20, BRL: 7.3600, MXN: 25.750, SEK: 13.850,
  NOK: 14.080, DKK: 8.9580, CZK: 30.350, HUF: 493.00, RON: 5.9780,
  TRY: 43.950, AED: 4.6580, SAR: 4.7560, ZAR: 22.950, SGD: 1.7020,
  HKD: 9.8650, THB: 43.750, IDR: 20150.0, MYR: 5.6450, PHP: 74.350,
  VND: 32220.0, ILS: 4.6950, UAH: 52.650,
};
// True zero-decimal currencies in Stripe Checkout API
const STRIPE_ZERO_DECIMAL = new Set(["JPY", "KRW", "VND"]);
// Official Stripe Checkout UI locale mapping from ENTIU's 34 locales (unsupported fallback to "auto")
const STRIPE_LOCALE_MAP = {
  "en-us": "en", "en-gb": "en-GB", "pl": "pl", "de": "de",
  "fr-fr": "fr", "es-es": "es", "es-mx": "es-419", "it": "it",
  "pt-pt": "pt", "pt-br": "pt-BR", "nl": "nl", "fr-ca": "fr-CA",
  "cs": "cs", "sk": "sk", "ro": "ro", "hu": "hu",
  "sv": "sv", "nb": "nb", "da": "da", "fi": "fi",
  "el": "el", "tr": "tr", "ru": "ru",
  "zh-cn": "zh", "zh-tw": "zh-TW", "ja": "ja", "ko": "ko",
  "id": "id", "vi": "vi", "th": "th",
};

function convertGbpMinorToCurrencyMinor(gbpMinor, currencyCode) {
  const ccy = String(currencyCode || "GBP").trim().toUpperCase();
  const rate = STRIPE_FX_RATES[ccy];
  if (!rate || ccy === "GBP") return { currency: "GBP", minor: gbpMinor };
  const gbpWhole = gbpMinor / 100;
  const convertedMajor = Math.round(gbpWhole * rate);
  const minor = STRIPE_ZERO_DECIMAL.has(ccy) ? convertedMajor : convertedMajor * 100;
  return { currency: ccy, minor: Math.max(50, minor) };
}

const ADMIN_ROLES = new Set(["owner", "super_admin", "admin", "support", "finance"]);
const TRANSLATION_ADMIN_ROLES = new Set(["owner", "super_admin", "admin", "content_manager"]);
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const TEMPLATE_CODE_RE = /^(?:ENTIU-[A-Z0-9]+-00[1-3]|UK-\d{5})$/; // historical downloads only
const LOCALE_CODE_RE = /^[a-z]{2}(?:-[a-z]{2})?$/;
const SUPPORTED_PROJECT_LOCALES = new Set([...Object.keys(STRIPE_LOCALE_MAP), "uk", "ar", "he", "hi"]);
const CURRENT_TEMPLATE_CODE_RE = /^ENTIU-(?:AUTO|GASTRO|BUILD|HOTEL|BEAUTY|ESTATE|PHOTO|LAW|CLINIC|AGENCY|PLUMB|SOLAR|BARBER|VET|FINANCE|LOGISTICS|FITNESS|ACADEMY|BAKERY|EVENTS)-00[1-3]$/;
const CURRENCY_CODE_RE = /^[A-Z]{3}$/;
const COUNTRY_CODE_RE = /^[A-Z]{2}$/;
const TRANSLATION_KEY_RE = /^[a-zA-Z0-9_.-]{1,100}$/;
const HEX_TOKEN_RE = /^[a-f0-9]{32,128}$/;
const SESSION_PREFIX_RE = /^[a-f0-9]{8,32}$/;

function asStr(v) {
  return typeof v === "string" ? v : "";
}

function isNonStringDefined(v) {
  return v !== undefined && v !== null && typeof v !== "string";
}

function zipObjectKey(tid, locale) {
  if (!CURRENT_TEMPLATE_CODE_RE.test(tid) || !SUPPORTED_PROJECT_LOCALES.has(locale)) return null;
  return locale === "en-gb" ? `zips/${tid}.zip` : `zips/${locale}/${tid}.zip`;
}

function sanitizeTemplateId(raw) {
  return asStr(raw).replace(/[^A-Za-z0-9_-]/g, "");
}

async function readJson(req) {
  try {
    const parsed = await req.json();
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) return null;
    return parsed;
  } catch {
    return null;
  }
}

async function readOptionalJson(req) {
  const text = await req.text();
  if (!text.trim()) return {};
  try {
    const parsed = JSON.parse(text);
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) return null;
    return parsed;
  } catch {
    return null;
  }
}

function json(data, status = 200, extraHeaders = {}) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "X-Content-Type-Options": "nosniff",
      "Cache-Control": "no-store",
      ...extraHeaders,
    },
  });
}

function corsHeaders(req, env) {
  const origin = req.headers.get("Origin") || "";
  const allowed = (env.ALLOWED_ORIGIN || "https://entiu.store").split(",").map(s => s.trim());
  const allow = allowed.includes(origin) ? origin : allowed[0];
  return {
    "Access-Control-Allow-Origin": allow,
    "Access-Control-Allow-Credentials": "true",
    "Access-Control-Allow-Methods": "GET, POST, PATCH, PUT, DELETE, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Authorization",
    "Vary": "Origin",
  };
}

function randomHex(bytes = 16) {
  const buf = new Uint8Array(bytes);
  crypto.getRandomValues(buf);
  return Array.from(buf).map(b => b.toString(16).padStart(2, "0")).join("");
}

async function sha256Hex(str) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(str));
  return Array.from(new Uint8Array(buf)).map(b => b.toString(16).padStart(2, "0")).join("");
}

async function hashPassword(password, salt) {
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(password), "PBKDF2", false, ["deriveBits"]);
  const bits = await crypto.subtle.deriveBits(
    { name: "PBKDF2", salt: new TextEncoder().encode(salt), iterations: 100000, hash: "SHA-256" },
    key,
    256
  );
  return Array.from(new Uint8Array(bits)).map(b => b.toString(16).padStart(2, "0")).join("");
}

async function verifyStripeSignature(rawBody, sigHeader, secret) {
  if (!sigHeader || !secret || typeof sigHeader !== "string") return false;

  let ts = null;
  const v1List = [];
  for (const rawSeg of sigHeader.split(",")) {
    const seg = rawSeg.trim();
    if (!seg) return false;
    const eqIdx = seg.indexOf("=");
    if (eqIdx <= 0) return false;
    const key = seg.slice(0, eqIdx).trim();
    const val = seg.slice(eqIdx + 1).trim();
    if (!key || !val) return false;
    if (key === "t") {
      if (ts !== null) return false;
      ts = val;
    } else if (key === "v1") {
      v1List.push(val);
    }
  }

  if (!ts || !/^\d+$/.test(ts) || v1List.length === 0) return false;
  for (const v1 of v1List) {
    if (!/^[0-9a-f]{64}$/.test(v1)) return false;
  }

  const ageSec = Math.abs(Math.floor(Date.now() / 1000) - Number(ts));
  if (Number.isNaN(ageSec) || ageSec > 300) return false;

  const key = await crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"]
  );
  const sig = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(`${ts}.${rawBody}`));
  const expected = Array.from(new Uint8Array(sig)).map(b => b.toString(16).padStart(2, "0")).join("");

  let matched = false;
  for (const v1 of v1List) {
    if (expected.length !== v1.length) continue;
    let diff = 0;
    for (let i = 0; i < expected.length; i++) diff |= expected.charCodeAt(i) ^ v1.charCodeAt(i);
    if (diff === 0) matched = true;
  }
  return matched;
}

async function getAuthSession(req, env) {
  const cookie = req.headers.get("Cookie") || "";
  const m = cookie.match(/entiu_sid=([a-f0-9]{64})/);
  if (!m) return null;
  const tokenHash = await sha256Hex(m[1]);
  const row = await env.DB.prepare(
    `SELECT u.id, u.email, u.full_name, u.company_name, u.city, u.country_code, u.role, u.locale, u.currency, u.email_verified, u.mfa_enabled
     FROM sessions s JOIN users u ON u.id = s.user_id
     WHERE s.token_hash = ? AND s.expires_at > datetime('now')`
  ).bind(tokenHash).first();
  if (!row) return null;
  return { user: row, tokenHash };
}

async function getAuthUser(req, env) {
  const sess = await getAuthSession(req, env);
  return sess ? sess.user : null;
}

function checkMfaSatisfied(_req, user) {
  // No server-verified MFA session is implemented yet. Fail closed for enrolled accounts;
  // never allow an arbitrary client header or six-digit string to bypass MFA.
  return Boolean(user) && Number(user.mfa_enabled) !== 1;
}

function clearSessionCookie() {
  return "entiu_sid=; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=0";
}

async function writeAudit(env, actorId, action, targetType, targetId, meta = {}) {
  await env.DB.prepare(
    `INSERT INTO audit_logs (id, actor_user_id, action, target_type, target_id, meta_json) VALUES (?, ?, ?, ?, ?, ?)`
  ).bind("AUD-" + randomHex(8), actorId || "system", action, targetType, targetId, JSON.stringify(meta)).run();
}

export default {
  async fetch(req, env) {
    const cors = corsHeaders(req, env);
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: cors });

    const url = new URL(req.url);
    const path = url.pathname;

    try {
      // 1. Health Check
      if (path === "/api/health" && req.method === "GET") {
        return json({ ok: true, service: "entiu-global-4.2-api", time: new Date().toISOString() }, 200, cors);
      }

      // Approximate country only: no GPS, no IP returned.
      if (path === "/api/geo" && req.method === "GET") {
        const candidate = asStr(req.cf?.country).toUpperCase();
        return json({country: /^[A-Z]{2}$/.test(candidate) && !["XX","T1"].includes(candidate) ? candidate : null},200,cors);
      }

      // 2. Auth: Register
      if (path === "/api/auth/register" && req.method === "POST") {
        const body = await readJson(req);
        if (!body) return json({ error: "Invalid JSON body" }, 400, cors);
        if (isNonStringDefined(body.email) || isNonStringDefined(body.password) || isNonStringDefined(body.full_name)) {
          return json({ error: "Valid email and password (min 8 chars) required." }, 400, cors);
        }
        const email = asStr(body.email).trim().toLowerCase();
        const password = asStr(body.password);
        const fullName = asStr(body.full_name).trim().slice(0, 120);
        if (!EMAIL_RE.test(email) || password.trim().length < 8) {
          return json({ error: "Valid email and password (min 8 chars) required." }, 400, cors);
        }
        const exists = await env.DB.prepare("SELECT id FROM users WHERE email = ?").bind(email).first();
        if (exists) return json({ error: "Account already exists." }, 409, cors);

        const uid = "USR-" + randomHex(8);
        const salt = randomHex(16);
        const hash = await hashPassword(password, salt);
        await env.DB.prepare(
          "INSERT INTO users (id, email, password_hash, password_salt, full_name) VALUES (?, ?, ?, ?, ?)"
        ).bind(uid, email, hash, salt, fullName).run();

        const rawToken = randomHex(32);
        const tokenHash = await sha256Hex(rawToken);
        const ipHint = asStr(req.headers.get("CF-Connecting-IP")).slice(0, 64);
        const ua = asStr(req.headers.get("User-Agent")).slice(0, 180);
        await env.DB.prepare(
          "INSERT INTO sessions (token_hash, user_id, ip_hint, user_agent, expires_at) VALUES (?, ?, ?, ?, datetime('now', '+14 days'))"
        ).bind(tokenHash, uid, ipHint, ua).run();

        const verifyRaw = randomHex(32);
        const verifyHash = await sha256Hex(verifyRaw);
        await env.DB.prepare(
          "INSERT INTO email_verifications (token_hash, user_id, expires_at) VALUES (?, ?, datetime('now', '+24 hours'))"
        ).bind(verifyHash, uid).run();

        await writeAudit(env, uid, "user.register", "user", uid);
        const payload = { ok: true, user: { id: uid, email, full_name: fullName, role: "customer", email_verified: 0, mfa_enabled: 0 }, promo: "WELCOME10" };
        payload.verification_email_sent = await sendAccountCode(env, email, verifyRaw, "verify", body.locale);
        if (env.ALLOW_TEST_TOKENS === "1") payload.verify_token = verifyRaw;
        return json(payload, 201, {
          ...cors,
          "Set-Cookie": `entiu_sid=${rawToken}; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=1209600`,
        });
      }

      // 3. Auth: Login
      if (path === "/api/auth/login" && req.method === "POST") {
        const body = await readJson(req);
        if (!body) return json({ error: "Invalid JSON body" }, 400, cors);
        if (isNonStringDefined(body.email) || isNonStringDefined(body.password)) {
          return json({ error: "Valid email and password required." }, 400, cors);
        }
        const email = asStr(body.email).trim().toLowerCase();
        const password = asStr(body.password);
        const u = await env.DB.prepare("SELECT * FROM users WHERE email = ?").bind(email).first();
        if (!u) return json({ error: "Invalid credentials." }, 401, cors);
        const candidate = await hashPassword(password, u.password_salt);
        if (candidate !== u.password_hash) return json({ error: "Invalid credentials." }, 401, cors);

        const rawToken = randomHex(32);
        const tokenHash = await sha256Hex(rawToken);
        const ipHint = asStr(req.headers.get("CF-Connecting-IP")).slice(0, 64);
        const ua = asStr(req.headers.get("User-Agent")).slice(0, 180);
        await env.DB.prepare(
          "INSERT INTO sessions (token_hash, user_id, ip_hint, user_agent, expires_at) VALUES (?, ?, ?, ?, datetime('now', '+14 days'))"
        ).bind(tokenHash, u.id, ipHint, ua).run();

        await writeAudit(env, u.id, "user.login", "user", u.id);
        return json({
          ok: true,
          user: {
            id: u.id,
            email: u.email,
            full_name: u.full_name,
            role: u.role,
            locale: u.locale,
            currency: u.currency,
            email_verified: u.email_verified,
            mfa_enabled: u.mfa_enabled,
          },
        }, 200, {
          ...cors,
          "Set-Cookie": `entiu_sid=${rawToken}; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=1209600`,
        });
      }

      // 3b. Auth: Logout (deletes current session from D1 and clears cookie)
      if (path === "/api/auth/logout" && req.method === "POST") {
        const sess = await getAuthSession(req, env);
        if (sess) {
          await env.DB.prepare("DELETE FROM sessions WHERE token_hash = ?").bind(sess.tokenHash).run();
          await writeAudit(env, sess.user.id, "user.logout", "session", sess.tokenHash.slice(0, 12));
        }
        return json({ ok: true }, 200, {
          ...cors,
          "Set-Cookie": clearSessionCookie(),
        });
      }

      // 3c. Auth: List Active Sessions for Authenticated User
      if (path === "/api/auth/sessions" && req.method === "GET") {
        const sess = await getAuthSession(req, env);
        if (!sess) return json({ error: "Unauthorized" }, 401, cors);
        const rows = await env.DB.prepare(
          `SELECT token_hash, ip_hint, user_agent, expires_at, created_at
           FROM sessions
           WHERE user_id = ? AND expires_at > datetime('now')
           ORDER BY created_at DESC LIMIT 30`
        ).bind(sess.user.id).all();
        const sessions = rows.results.map(r => ({
          prefix: r.token_hash.slice(0, 12),
          ip_hint: r.ip_hint || "",
          user_agent: r.user_agent || "",
          expires_at: r.expires_at,
          created_at: r.created_at,
          is_current: r.token_hash === sess.tokenHash,
        }));
        return json({ sessions }, 200, cors);
      }

      // 3d. Auth: Revoke Specific Active Session by Prefix (Scoped strictly to Authenticated User)
      if (path.startsWith("/api/auth/sessions/") && req.method === "DELETE") {
        const sess = await getAuthSession(req, env);
        if (!sess) return json({ error: "Unauthorized" }, 401, cors);
        const prefix = path.slice("/api/auth/sessions/".length).trim().toLowerCase();
        if (!SESSION_PREFIX_RE.test(prefix)) {
          return json({ error: "Invalid session prefix." }, 400, cors);
        }
        const del = await env.DB.prepare(
          "DELETE FROM sessions WHERE user_id = ? AND token_hash LIKE ?"
        ).bind(sess.user.id, `${prefix}%`).run();
        const revoked = del?.meta?.changes || 0;
        if (revoked === 0) {
          return json({ error: "Session not found." }, 404, cors);
        }
        await writeAudit(env, sess.user.id, "session.revoked", "session", prefix);
        const headers = { ...cors };
        if (sess.tokenHash.startsWith(prefix)) {
          headers["Set-Cookie"] = clearSessionCookie();
        }
        return json({ ok: true, revoked }, 200, headers);
      }

      // 3e. Auth: Request Password Reset
      if (path === "/api/auth/request-reset" && req.method === "POST") {
        const body = await readJson(req);
        if (!body) return json({ error: "Invalid JSON body" }, 400, cors);
        if (isNonStringDefined(body.email)) {
          return json({ error: "Valid email required." }, 400, cors);
        }
        const email = asStr(body.email).trim().toLowerCase();
        if (!EMAIL_RE.test(email)) {
          return json({ error: "Valid email required." }, 400, cors);
        }
        const u = await env.DB.prepare("SELECT id FROM users WHERE email = ?").bind(email).first();
        const resp = {
          ok: true,
          message: "If an account exists for that email, a password reset link has been prepared.",
        };
        if (u) {
          const rawToken = randomHex(32);
          const tokenHash = await sha256Hex(rawToken);
          if (env.SPACEMAIL_USER && env.SPACEMAIL_PASSWORD) {
            const issued = await env.DB.prepare(
              "INSERT INTO password_resets (token_hash, user_id, expires_at) SELECT ?, ?, datetime('now', '+1 hour') WHERE NOT EXISTS (SELECT 1 FROM password_resets WHERE user_id = ? AND created_at > datetime('now', '-60 seconds'))"
            ).bind(tokenHash, u.id, u.id).run();
            if (!issued.meta?.changes) return json(resp, 200, cors);
          } else await env.DB.prepare(
            "INSERT INTO password_resets (token_hash, user_id, expires_at) VALUES (?, ?, datetime('now', '+1 hour'))"
          ).bind(tokenHash, u.id).run();
          await sendAccountCode(env, email, rawToken, "reset", body.locale);
          await writeAudit(env, u.id, "auth.reset_requested", "user", u.id);
          if (env.ALLOW_TEST_TOKENS === "1") resp.reset_token = rawToken;
        }
        return json(resp, 200, cors);
      }

      // 3f. Auth: Complete Password Reset (PBKDF2 re-hash + invalidate all old sessions)
      if (path === "/api/auth/reset-password" && req.method === "POST") {
        const body = await readJson(req);
        if (!body) return json({ error: "Invalid JSON body" }, 400, cors);
        const rawPwField = body.new_password !== undefined ? body.new_password : body.password;
        if (isNonStringDefined(body.token) || isNonStringDefined(rawPwField)) {
          return json({ error: "Valid reset token and new password (min 8 chars) required." }, 400, cors);
        }
        const token = asStr(body.token).trim().toLowerCase();
        const newPassword = asStr(rawPwField);
        if (!HEX_TOKEN_RE.test(token) || newPassword.trim().length < 8) {
          return json({ error: "Valid reset token and new password (min 8 chars) required." }, 400, cors);
        }
        const tokenHash = await sha256Hex(token);
        const rec = await env.DB.prepare(
          "SELECT token_hash, user_id FROM password_resets WHERE token_hash = ? AND used = 0 AND expires_at > datetime('now')"
        ).bind(tokenHash).first();
        if (!rec) {
          return json({ error: "Invalid or expired reset token." }, 400, cors);
        }
        const newSalt = randomHex(16);
        const newHash = await hashPassword(newPassword, newSalt);
        await env.DB.prepare(
          "UPDATE users SET password_hash = ?, password_salt = ?, updated_at = datetime('now') WHERE id = ?"
        ).bind(newHash, newSalt, rec.user_id).run();
        await env.DB.prepare("UPDATE password_resets SET used = 1 WHERE token_hash = ?").bind(tokenHash).run();
        await env.DB.prepare("DELETE FROM sessions WHERE user_id = ?").bind(rec.user_id).run();
        await writeAudit(env, rec.user_id, "auth.password_reset", "user", rec.user_id);
        return json({ ok: true }, 200, {
          ...cors,
          "Set-Cookie": clearSessionCookie(),
        });
      }

      // 3g. Auth: Verify Email (marks email_verified = 1)
      if (path === "/api/auth/verify-email" && req.method === "POST") {
        const body = await readJson(req);
        if (!body) return json({ error: "Invalid JSON body" }, 400, cors);
        if (body.action === "resend") {
          const user = await getAuthUser(req, env);
          if (!user) return json({ error: "Unauthorized" }, 401, cors);
          const verifyRaw = randomHex(32);
          const verifyHash = await sha256Hex(verifyRaw);
          if (env.SPACEMAIL_USER && env.SPACEMAIL_PASSWORD) {
            const issued = await env.DB.prepare(
              "INSERT INTO email_verifications (token_hash, user_id, expires_at) SELECT ?, ?, datetime('now', '+24 hours') WHERE NOT EXISTS (SELECT 1 FROM email_verifications WHERE user_id = ? AND created_at > datetime('now', '-60 seconds'))"
            ).bind(verifyHash, user.id, user.id).run();
            if (!issued.meta?.changes) return json({ error: "Please wait a minute before requesting another code." }, 429, cors);
          } else await env.DB.prepare(
            "INSERT INTO email_verifications (token_hash, user_id, expires_at) VALUES (?, ?, datetime('now', '+24 hours'))"
          ).bind(verifyHash, user.id).run();
          if (!await sendAccountCode(env, user.email, verifyRaw, "verify", body.locale) && env.ALLOW_TEST_TOKENS !== "1") return json({error: "Email delivery is unavailable."}, 503, cors);
          await writeAudit(env, user.id, "auth.verify_email_sent", "user", user.id);
          const payload = { ok: true, message: "Verification token issued." };
          if (env.ALLOW_TEST_TOKENS === "1") payload.verify_token = verifyRaw;
          return json(payload, 200, cors);
        }
        if (isNonStringDefined(body.token)) {
          return json({ error: "Valid verification token required." }, 400, cors);
        }
        const token = asStr(body.token).trim().toLowerCase();
        if (!HEX_TOKEN_RE.test(token)) {
          return json({ error: "Valid verification token required." }, 400, cors);
        }
        const tokenHash = await sha256Hex(token);
        const rec = await env.DB.prepare(
          "SELECT token_hash, user_id FROM email_verifications WHERE token_hash = ? AND used = 0 AND expires_at > datetime('now')"
        ).bind(tokenHash).first();
        if (!rec) {
          return json({ error: "Invalid or expired verification token." }, 400, cors);
        }
        await env.DB.prepare("UPDATE users SET email_verified = 1, updated_at = datetime('now') WHERE id = ?").bind(rec.user_id).run();
        await env.DB.prepare("UPDATE email_verifications SET used = 1 WHERE token_hash = ?").bind(tokenHash).run();
        await writeAudit(env, rec.user_id, "auth.email_verified", "user", rec.user_id);
        return json({ ok: true, email_verified: true }, 200, cors);
      }

      // 4. Current Authenticated User + Orders + Tickets + Domains + GDPR Requests
      if (path === "/api/me" && req.method === "GET") {
        const user = await getAuthUser(req, env);
        if (!user) return json({ error: "Unauthorized" }, 401, cors);
        const orders = await env.DB.prepare("SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC LIMIT 50").bind(user.id).all();
        const tickets = await env.DB.prepare("SELECT * FROM tickets WHERE user_id = ? ORDER BY created_at DESC LIMIT 50").bind(user.id).all();
        const domains = await env.DB.prepare("SELECT * FROM domains WHERE user_id = ? ORDER BY created_at DESC").bind(user.id).all();
        const gdprRequests = await env.DB.prepare("SELECT id, request_type, status, created_at FROM gdpr_requests WHERE user_id = ? ORDER BY created_at DESC LIMIT 20").bind(user.id).all();
        return json({ user, orders: orders.results, tickets: tickets.results, domains: domains.results, gdpr_requests: gdprRequests.results }, 200, cors);
      }

      // 4b. Update Safe Profile Fields (Mass-Assignment Protected)
      if (path === "/api/me" && req.method === "PATCH") {
        const user = await getAuthUser(req, env);
        if (!user) return json({ error: "Unauthorized" }, 401, cors);
        const body = await readJson(req);
        if (!body) return json({ error: "Invalid JSON body" }, 400, cors);

        const allowedFields = ["full_name", "company_name", "city", "country_code", "locale", "currency"];
        for (const f of allowedFields) {
          if (isNonStringDefined(body[f])) {
            return json({ error: `Invalid field type for ${f}.` }, 400, cors);
          }
        }

        const updates = [];
        const params = [];

        if (body.full_name !== undefined && body.full_name !== null) {
          updates.push("full_name = ?");
          params.push(asStr(body.full_name).trim().slice(0, 120));
        }
        if (body.company_name !== undefined && body.company_name !== null) {
          updates.push("company_name = ?");
          params.push(asStr(body.company_name).trim().slice(0, 120));
        }
        if (body.city !== undefined && body.city !== null) {
          updates.push("city = ?");
          params.push(asStr(body.city).trim().slice(0, 80));
        }
        if (body.country_code !== undefined && body.country_code !== null) {
          const cc = asStr(body.country_code).trim().toUpperCase();
          if (!COUNTRY_CODE_RE.test(cc)) return json({ error: "Invalid country_code (ISO-2 required)." }, 400, cors);
          updates.push("country_code = ?");
          params.push(cc);
        }
        if (body.locale !== undefined && body.locale !== null) {
          const loc = asStr(body.locale).trim().toLowerCase();
          if (!LOCALE_CODE_RE.test(loc)) return json({ error: "Invalid locale format." }, 400, cors);
          updates.push("locale = ?");
          params.push(loc);
        }
        if (body.currency !== undefined && body.currency !== null) {
          const ccy = asStr(body.currency).trim().toUpperCase();
          if (!CURRENCY_CODE_RE.test(ccy)) return json({ error: "Invalid currency format." }, 400, cors);
          updates.push("currency = ?");
          params.push(ccy);
        }

        if (updates.length > 0) {
          updates.push("updated_at = datetime('now')");
          params.push(user.id);
          await env.DB.prepare(`UPDATE users SET ${updates.join(", ")} WHERE id = ?`).bind(...params).run();
          await writeAudit(env, user.id, "user.profile_updated", "user", user.id, { fields: updates.slice(0, -1).map(s => s.split(" ")[0]) });
        }

        const refreshed = await env.DB.prepare(
          `SELECT id, email, full_name, company_name, city, country_code, role, locale, currency, email_verified, mfa_enabled
           FROM users WHERE id = ?`
        ).bind(user.id).first();
        return json({ ok: true, user: refreshed }, 200, cors);
      }

      // 5. Create Authoritative Server-Side Stripe Checkout Session
      if (path === "/api/checkout" && req.method === "POST") {
        if (!env.STRIPE_SECRET_KEY) return json({ error: "Stripe secret not configured on Worker." }, 503, cors);
        const body = await readJson(req);
        if (!body) return json({ error: "Invalid JSON body" }, 400, cors);
        if (isNonStringDefined(body.email)) return json({ error: "Items and customer email required." }, 400, cors);
        if (isNonStringDefined(body.coupon)) return json({ error: "Invalid or inactive coupon code" }, 400, cors);
        const items = Array.isArray(body.items) ? body.items : [];
        const email = asStr(body.email).trim().toLowerCase();
        const couponCode = asStr(body.coupon).trim().toUpperCase();
        if (!items.length || !EMAIL_RE.test(email)) return json({ error: "Items and customer email required." }, 400, cors);

        let subtotal = 0;
        const normalized = [];
        for (const it of items) {
          if (!it || typeof it !== "object" || Array.isArray(it)) {
            return json({ error: "Invalid item" }, 400, cors);
          }
          const rawPlan = it.plan;
          let pkg = "turnkey";
          if (rawPlan !== undefined && rawPlan !== null) {
            if (typeof rawPlan !== "string") {
              return json({ error: "Invalid plan" }, 400, cors);
            }
            const trimmedPlan = rawPlan.trim().toLowerCase();
            if (trimmedPlan !== "") pkg = trimmedPlan;
          }
          if (pkg !== "zip" && pkg !== "turnkey") {
            return json({ error: "Invalid plan" }, 400, cors);
          }

          const templateId = asStr(it.code).trim().toUpperCase();
          if (!CURRENT_TEMPLATE_CODE_RE.test(templateId)) return json({ error: "Invalid template code" }, 400, cors);

          let qty = 1;
          if (it.qty !== undefined && it.qty !== null) {
            if (Array.isArray(it.qty) || typeof it.qty === "object") {
              return json({ error: "Quantity must be a finite integer" }, 400, cors);
            }
            const rawQtyStr = typeof it.qty === "string" ? it.qty.trim() : "";
            if (typeof it.qty !== "string" || rawQtyStr !== "") {
              const n = Number(it.qty);
              if (
                (typeof it.qty === "number" && !Number.isFinite(it.qty)) ||
                (rawQtyStr && !Number.isFinite(n) && (/^[+-]?infinity$/i.test(rawQtyStr) || /^[+-]?\d/.test(rawQtyStr) || /^[+-]?\./.test(rawQtyStr)))
              ) {
                return json({ error: "Quantity must be a finite integer" }, 400, cors);
              }
              if (Number.isFinite(n) && !Number.isInteger(n)) {
                return json({ error: "Quantity must be an integer" }, 400, cors);
              }
              qty = Math.max(1, Math.min(20, Math.floor(n || 1)));
            }
          }

          const requestedProjectLocale = it.template_locale ?? body.template_locale ?? body.locale ?? "en-gb";
          const projectLocale = asStr(requestedProjectLocale).trim().toLowerCase();
          if (!SUPPORTED_PROJECT_LOCALES.has(projectLocale)) return json({ error: "Unsupported project locale" }, 400, cors);
          const unit = AUTHORITATIVE_GBP_PRICES_MINOR[pkg];
          subtotal += unit * qty;
          normalized.push({ template_id: templateId, pkg, qty, unit, project_locale: projectLocale });
        }

        const user = await getAuthUser(req, env);
        let discount = 0;
        let appliedCoupon = null;
        if (couponCode) {
          const cp = await env.DB.prepare("SELECT * FROM coupons WHERE code = ? AND active = 1").bind(couponCode).first();
          if (!cp) {
            return json({ error: "Invalid or inactive coupon code" }, 400, cors);
          }
          if (cp.first_order_only) {
            const userEmail = user?.email ? asStr(user.email).trim().toLowerCase() : null;
            const priorOrder = await env.DB.prepare(
              `SELECT id FROM orders
               WHERE payment_status IN ('payment_confirmed', 'paid')
                 AND (customer_email = ? OR (? IS NOT NULL AND (user_id = ? OR customer_email = ?)))
               LIMIT 1`
            ).bind(email, user?.id || null, user?.id || null, userEmail).first();
            if (priorOrder) {
              return json({ error: "Coupon is valid for first orders only" }, 400, cors);
            }
          }
          discount = Math.round(subtotal * (cp.discount_percent / 100));
          appliedCoupon = cp.code;
        }
        const totalGbp = Math.max(50, subtotal - discount);
        const rawReqCurrency = typeof body.currency === "string" ? body.currency.trim().toUpperCase() : "GBP";
        const checkoutCurrency = STRIPE_FX_RATES[rawReqCurrency] ? rawReqCurrency : "GBP";
        const convSubtotal = convertGbpMinorToCurrencyMinor(subtotal, checkoutCurrency).minor;
        const convDiscount = discount > 0 ? convertGbpMinorToCurrencyMinor(discount, checkoutCurrency).minor : 0;
        const convTotal = convertGbpMinorToCurrencyMinor(totalGbp, checkoutCurrency).minor;

        const rawLocale = typeof body.locale === "string" ? body.locale.trim().toLowerCase() : "en-gb";
        const safeLocale = LOCALE_CODE_RE.test(rawLocale) ? rawLocale : "en-gb";
        const stripeLocale = STRIPE_LOCALE_MAP[safeLocale] || "auto";
        const rawTplLocale = typeof body.template_locale === "string" ? body.template_locale.trim().toLowerCase() : safeLocale;
        const safeTplLocale = LOCALE_CODE_RE.test(rawTplLocale) ? rawTplLocale : safeLocale;

        // A ZIP must exist in the exact requested language before Stripe can accept payment.
        const zipItems = normalized.filter(it => it.pkg === "zip");
        if (zipItems.length) {
          if (!env.ZIPS_BUCKET || typeof env.ZIPS_BUCKET.head !== "function") return json({ error: "Digital downloads temporarily unavailable" }, 503, cors);
          const keys = [...new Set(zipItems.map(it => zipObjectKey(it.template_id, it.project_locale)))];
          if (keys.includes(null)) return json({ error: "Unsupported digital product" }, 400, cors);
          for (const key of keys) {
            if (!(await env.ZIPS_BUCKET.head(key))) return json({ error: "Requested language archive temporarily unavailable" }, 503, cors);
          }
        }

        const orderId = `ENT-${new Date().toISOString().slice(0, 10).replace(/-/g, "")}-${randomHex(3).toUpperCase()}`;

        const form = new URLSearchParams();
        form.set("mode", "payment");
        form.set("customer_email", email);
        form.set("client_reference_id", orderId);
        form.set("locale", stripeLocale);
        form.set("billing_address_collection", "required");
        form.set("name_collection[business][enabled]", "true");
        form.set("name_collection[business][optional]", "true");
        form.set("tax_id_collection[enabled]", "true");
        form.set("invoice_creation[enabled]", "true");
        form.set("invoice_creation[invoice_data][metadata][order_id]", orderId);
        form.set("metadata[order_id]", orderId);
        form.set("metadata[buyer_locale]", safeLocale);
        form.set("metadata[template_locale]", safeTplLocale);
        form.set("success_url", `https://entiu.store/portal.html?order=${orderId}&status=paid&lang=${encodeURIComponent(safeLocale)}`);
        form.set("cancel_url", `https://entiu.store/marketplace.html?status=cancelled&lang=${encodeURIComponent(safeLocale)}`);
        form.set("line_items[0][price_data][currency]", checkoutCurrency.toLowerCase());
        form.set("line_items[0][price_data][product_data][name]", `ENTIU Order ${orderId} (${normalized.map(i => i.template_id).join(", ")})`);
        form.set("line_items[0][price_data][unit_amount]", String(convTotal));
        form.set("line_items[0][quantity]", "1");

        const stRes = await fetch("https://api.stripe.com/v1/checkout/sessions", {
          method: "POST",
          headers: { Authorization: `Bearer ${env.STRIPE_SECRET_KEY}`, "Content-Type": "application/x-www-form-urlencoded" },
          body: form.toString(),
        });
        const session = await stRes.json();
        if (!stRes.ok || !session.url) return json({ error: session.error?.message || "Stripe session failed" }, 502, cors);

        const enrichedBrief = Object.assign({}, body.brief || {}, {
          buyer_locale: safeLocale,
          template_locale: safeTplLocale,
          checkout_currency: checkoutCurrency,
        });

        const orderStatements = [env.DB.prepare(
          `INSERT INTO orders (id, user_id, customer_email, currency, subtotal_minor, discount_minor, total_minor, coupon_code, stripe_session_id, business_brief_json)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`
        ).bind(orderId, user?.id || null, email, checkoutCurrency, convSubtotal, convDiscount, convTotal, appliedCoupon, session.id, JSON.stringify(enrichedBrief))];

        for (const it of normalized) {
          orderStatements.push(env.DB.prepare(
            `INSERT INTO order_items (id, order_id, template_id, package_type, unit_price_minor, quantity, project_locale) VALUES (?, ?, ?, ?, ?, ?, ?)`
          ).bind("ITM-" + randomHex(6), orderId, it.template_id, it.pkg, it.unit, it.qty, it.project_locale));
        }
        await env.DB.batch(orderStatements);

        return json({ ok: true, orderId, url: session.url, currency: checkoutCurrency, locale: stripeLocale }, 200, cors);
      }

      // 6. Stripe Webhook (HMAC-SHA256 verified + Idempotent + Issues Private R2 Download Tokens)
      if (path === "/api/webhooks/stripe" && req.method === "POST") {
        const rawBody = await req.text();
        const okSig = await verifyStripeSignature(rawBody, req.headers.get("Stripe-Signature"), env.STRIPE_WEBHOOK_SECRET);
        if (!okSig) return json({ error: "Invalid Stripe signature" }, 400);

        let ev;
        try {
          ev = JSON.parse(rawBody);
        } catch {
          return json({ error: "Invalid JSON body" }, 400);
        }
        if (!ev || typeof ev !== "object" || Array.isArray(ev) || typeof ev.id !== "string" || !ev.id.trim() || typeof ev.type !== "string" || !ev.type.trim()) {
          return json({ error: "Invalid webhook event payload" }, 400);
        }
        const isCheckoutEvent = ev.type === "checkout.session.completed" || ev.type === "checkout.session.async_payment_succeeded";
        if (isCheckoutEvent && (!ev.data || typeof ev.data.object !== "object" || !ev.data.object || typeof ev.data.object.id !== "string" || !ev.data.object.id.trim())) {
          return json({ error: "Invalid checkout.session.completed payload" }, 400);
        }

        const dup = await env.DB.prepare("SELECT event_id FROM stripe_events WHERE event_id = ?").bind(ev.id).first();
        if (dup) return json({ received: true, duplicate: true }, 200);
        if (isCheckoutEvent) {
          const sess = ev.data.object;
          const order = await env.DB.prepare("SELECT * FROM orders WHERE stripe_session_id = ?").bind(sess.id).first();
          if (order && order.payment_status === "pending_payment" && sess.payment_status === "paid") {
            if (!Number.isInteger(sess.amount_total) || sess.amount_total !== order.total_minor ||
                asStr(sess.currency).toUpperCase() !== order.currency.toUpperCase()) {
              return json({ error: "Stripe payment amount or currency mismatch" }, 400);
            }
            const items = await env.DB.prepare("SELECT * FROM order_items WHERE order_id = ?").bind(order.id).all();
            const statements = [];
            for (const it of items.results) {
              const safeTid = sanitizeTemplateId(it.template_id);
              if (it.package_type !== "zip" || !safeTid || safeTid !== it.template_id) continue;
              const objectKey = zipObjectKey(safeTid, it.project_locale);
              if (!objectKey) continue;
              const dlTok = randomHex(24);
              statements.push(env.DB.prepare(
                `INSERT INTO download_tokens (token, order_id, template_id, r2_object_key, expires_at)
                 SELECT ?, ?, ?, ?, datetime('now', '+7 days')
                 WHERE EXISTS (SELECT 1 FROM orders WHERE id = ? AND payment_status = 'pending_payment')`
              ).bind(dlTok, order.id, safeTid, objectKey, order.id));
            }
            statements.push(env.DB.prepare(
              `INSERT INTO audit_logs (id, actor_user_id, action, target_type, target_id, meta_json)
               SELECT ?, 'stripe_webhook', 'order.paid', 'order', ?, ?
               WHERE EXISTS (SELECT 1 FROM orders WHERE id = ? AND payment_status = 'pending_payment')`
            ).bind("AUD-" + randomHex(8), order.id, JSON.stringify({stripe_event: ev.id}), order.id));
            statements.push(env.DB.prepare(
              "UPDATE orders SET payment_status = 'payment_confirmed', fulfillment_status = ?, stripe_payment_intent = ?, updated_at = datetime('now') WHERE id = ? AND payment_status = 'pending_payment'"
            ).bind(items.results.some(it => it.package_type !== "zip") ? "awaiting_information" : "ready", asStr(sess.payment_intent), order.id));
            statements.push(env.DB.prepare("INSERT OR IGNORE INTO stripe_events (event_id, event_type) VALUES (?, ?)").bind(ev.id, ev.type));
            await env.DB.batch(statements);
            return json({ received: true }, 200);
          }
        }
        // Lifecycle updates must not overwrite already-paid orders, or revoke access on partial refunds.
        if (ev.type === "checkout.session.expired" || ev.type === "checkout.session.async_payment_failed") {
          const sid = asStr(ev.data?.object?.id);
          if (sid) await env.DB.prepare("UPDATE orders SET payment_status = ?, fulfillment_status = ?, updated_at = datetime(\'now\') WHERE stripe_session_id = ? AND payment_status = \'pending_payment\'").bind(ev.type === "checkout.session.expired" ? "cancelled" : "failed", ev.type === "checkout.session.expired" ? "cancelled" : "failed", sid).run();
        }
        if (ev.type === "charge.refunded") {
          const charge = ev.data?.object;
          const pi = asStr(charge?.payment_intent);
          if (pi && charge.refunded === true && Number.isInteger(charge.amount_refunded) && charge.amount_refunded === charge.amount) {
            await env.DB.batch([
              env.DB.prepare("UPDATE orders SET payment_status = \'refunded\', fulfillment_status = \'refunded\', updated_at = datetime(\'now\') WHERE stripe_payment_intent = ? AND payment_status = \'payment_confirmed\' AND total_minor = ? AND currency = ?").bind(pi, charge.amount, asStr(charge.currency).toUpperCase()),
              env.DB.prepare("DELETE FROM download_tokens WHERE order_id IN (SELECT id FROM orders WHERE stripe_payment_intent = ? AND payment_status = \'refunded\')").bind(pi)
            ]);
          }
        }
        // A completed checkout can still be unpaid. Its later async_payment_succeeded event has a distinct ID.
        await env.DB.prepare("INSERT OR IGNORE INTO stripe_events (event_id, event_type) VALUES (?, ?)").bind(ev.id, ev.type).run();
        return json({ received: true }, 200);
      }

      // 7. Protected Paid ZIP Download from Private R2 Bucket
      if (path.startsWith("/api/downloads/") && req.method === "GET") {
        const tok = path.slice("/api/downloads/".length);
        const rec = await env.DB.prepare(
          `SELECT d.*, o.payment_status FROM download_tokens d JOIN orders o ON o.id = d.order_id
           WHERE d.token = ? AND d.expires_at > datetime('now') AND d.download_count < d.max_downloads`
        ).bind(tok).first();
        if (!rec || rec.payment_status !== "payment_confirmed") {
          return json({ error: "Unauthorized or expired download token." }, 403, cors);
        }
        const safeTid = sanitizeTemplateId(rec.template_id);
        if (!safeTid || safeTid !== rec.template_id || !TEMPLATE_CODE_RE.test(safeTid)) {
          return json({ error: "Invalid template archive reference." }, 400, cors);
        }
        const objectKey = asStr(rec.r2_object_key);
        const validKey = objectKey === `zips/${safeTid}.zip` || [...SUPPORTED_PROJECT_LOCALES].some(l => objectKey === zipObjectKey(safeTid, l));
        if (!validKey) return json({ error: "Invalid template archive reference." }, 400, cors);
        if (!env.ZIPS_BUCKET) return json({ error: "Private R2 storage not yet enabled." }, 503, cors);
        const obj = await env.ZIPS_BUCKET.get(objectKey);
        if (!obj) return json({ error: "Archive not found in private storage." }, 404, cors);

        const claimed = await env.DB.prepare("UPDATE download_tokens SET download_count = download_count + 1 WHERE token = ? AND download_count < max_downloads AND expires_at > datetime(\'now\') AND EXISTS (SELECT 1 FROM orders WHERE id = download_tokens.order_id AND payment_status = \'payment_confirmed\')").bind(tok).run();
        if (claimed.meta?.changes !== 1) return json({ error: "Unauthorized or expired download token." }, 403, cors);
        return new Response(obj.body, {
          headers: {
            "Content-Type": "application/zip",
            "Content-Disposition": `attachment; filename="${safeTid}.zip"`,
            "Cache-Control": "private, no-store",
          },
        });
      }

      // 8. Support Tickets
      if (path === "/api/tickets" && req.method === "POST") {
        const user = await getAuthUser(req, env);
        const body = await readJson(req);
        if (!body) return json({ error: "Invalid JSON body" }, 400, cors);
        if (
          (!user?.email && isNonStringDefined(body.email)) ||
          isNonStringDefined(body.subject) ||
          isNonStringDefined(body.description) ||
          isNonStringDefined(body.category) ||
          isNonStringDefined(body.order_id)
        ) {
          return json({ error: "Invalid ticket field type." }, 400, cors);
        }
        const email = user?.email || asStr(body.email).trim().toLowerCase();
        const subject = asStr(body.subject).trim().slice(0, 160);
        const desc = asStr(body.description).trim().slice(0, 4000);
        if (!EMAIL_RE.test(email) || !subject || !desc) return json({ error: "Email, subject and description required." }, 400, cors);

        let orderId = null;
        const rawOrderId = asStr(body.order_id).trim();
        if (rawOrderId !== "") {
          orderId = rawOrderId;
          const ord = await env.DB.prepare("SELECT id FROM orders WHERE id = ?").bind(orderId).first();
          if (!ord) {
            return json({ error: "Referenced order_id not found." }, 400, cors);
          }
        }

        const category = asStr(body.category).trim().slice(0, 60) || "general";
        const tid = "TKT-" + randomHex(5).toUpperCase();
        await env.DB.prepare(
          "INSERT INTO tickets (id, user_id, order_id, customer_email, category, subject, description) VALUES (?, ?, ?, ?, ?, ?, ?)"
        ).bind(tid, user?.id || null, orderId, email, category, subject, desc).run();
        return json({ ok: true, ticket_id: tid }, 201, cors);
      }

      // 9. GDPR Personal Data Export (Authenticated — Strictly Isolated to Current User)
      if (path === "/api/gdpr/export" && req.method === "GET") {
        const user = await getAuthUser(req, env);
        if (!user) return json({ error: "Unauthorized" }, 401, cors);
        const orders = await env.DB.prepare("SELECT * FROM orders WHERE user_id = ?").bind(user.id).all();
        const tickets = await env.DB.prepare("SELECT * FROM tickets WHERE user_id = ?").bind(user.id).all();
        const domains = await env.DB.prepare("SELECT * FROM domains WHERE user_id = ?").bind(user.id).all();
        const acceptances = await env.DB.prepare("SELECT * FROM legal_acceptances WHERE user_id = ?").bind(user.id).all();
        const gdprReqs = await env.DB.prepare("SELECT id, request_type, status, created_at FROM gdpr_requests WHERE user_id = ?").bind(user.id).all();
        return json({
          exported_at: new Date().toISOString(),
          profile: user,
          orders: orders.results,
          tickets: tickets.results,
          domains: domains.results,
          legal_acceptances: acceptances.results,
          gdpr_requests: gdprReqs.results,
        }, 200, cors);
      }

      // 9b. GDPR Account Deletion Request (Authenticated)
      if (path === "/api/gdpr/delete-request" && req.method === "POST") {
        const user = await getAuthUser(req, env);
        if (!user) return json({ error: "Unauthorized" }, 401, cors);
        const body = await readOptionalJson(req);
        if (body === null) return json({ error: "Invalid JSON body" }, 400, cors);
        if (isNonStringDefined(body.reason)) return json({ error: "Invalid reason field." }, 400, cors);
        const reason = asStr(body.reason).trim().slice(0, 500);
        const reqId = "GDPR-" + randomHex(6).toUpperCase();
        await env.DB.prepare(
          "INSERT INTO gdpr_requests (id, user_id, request_type, status) VALUES (?, ?, 'account_deletion', 'pending')"
        ).bind(reqId, user.id).run();
        await writeAudit(env, user.id, "gdpr.delete_requested", "gdpr_request", reqId, reason ? { reason } : {});
        return json({ ok: true, request_id: reqId, request_type: "account_deletion", status: "pending" }, 201, cors);
      }

      // 10. Admin Dashboard Overview (Strict RBAC)
      if (path === "/api/admin/overview" && req.method === "GET") {
        const user = await getAuthUser(req, env);
        if (!user || !ADMIN_ROLES.has(user.role)) return json({ error: "Forbidden — Admin role required." }, 403, cors);
        if (!checkMfaSatisfied(req, user)) return json({ error: "MFA verification required." }, 403, cors);
        const stats = await env.DB.prepare(
          `SELECT
            (SELECT COUNT(*) FROM users) AS total_users,
            (SELECT COUNT(*) FROM orders WHERE payment_status = 'payment_confirmed') AS paid_orders,
            (SELECT COALESCE(SUM(total_minor), 0) FROM orders WHERE payment_status = 'payment_confirmed') AS revenue_minor,
            (SELECT COUNT(*) FROM tickets WHERE status IN ('open','in_progress')) AS open_tickets`
        ).first();
        const recentOrders = await env.DB.prepare("SELECT id, customer_email, total_minor, currency, payment_status, fulfillment_status, created_at FROM orders ORDER BY created_at DESC LIMIT 20").all();
        const logs = await env.DB.prepare("SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT 25").all();
        return json({ stats, recentOrders: recentOrders.results, auditLogs: logs.results }, 200, cors);
      }

      // 10b. Admin Orders (Strict RBAC — Live D1 Data, Zero Fake Metrics)
      if (path === "/api/admin/orders" && req.method === "GET") {
        const user = await getAuthUser(req, env);
        if (!user || !ADMIN_ROLES.has(user.role)) return json({ error: "Forbidden — Admin role required." }, 403, cors);
        if (!checkMfaSatisfied(req, user)) return json({ error: "MFA verification required." }, 403, cors);
        const rows = await env.DB.prepare(
          `SELECT id, user_id, customer_email, currency, subtotal_minor, discount_minor, total_minor, coupon_code, payment_status, fulfillment_status, created_at, updated_at
           FROM orders ORDER BY created_at DESC LIMIT 100`
        ).all();
        return json({ orders: rows.results, count: rows.results.length }, 200, cors);
      }

      // 10c. Admin Users (Strict RBAC — Live D1 Data, Password Hash/Salt Never Exposed)
      if (path === "/api/admin/users" && req.method === "GET") {
        const user = await getAuthUser(req, env);
        if (!user || !ADMIN_ROLES.has(user.role)) return json({ error: "Forbidden — Admin role required." }, 403, cors);
        if (!checkMfaSatisfied(req, user)) return json({ error: "MFA verification required." }, 403, cors);
        const rows = await env.DB.prepare(
          `SELECT id, email, full_name, company_name, city, country_code, locale, currency, role, email_verified, mfa_enabled, created_at
           FROM users ORDER BY created_at DESC LIMIT 100`
        ).all();
        return json({ users: rows.results, count: rows.results.length }, 200, cors);
      }

      // 10d. Admin Tickets (Strict RBAC — Live D1 Data)
      if (path === "/api/admin/tickets" && req.method === "GET") {
        const user = await getAuthUser(req, env);
        if (!user || !ADMIN_ROLES.has(user.role)) return json({ error: "Forbidden — Admin role required." }, 403, cors);
        if (!checkMfaSatisfied(req, user)) return json({ error: "MFA verification required." }, 403, cors);
        const rows = await env.DB.prepare(
          `SELECT id, user_id, order_id, customer_email, category, subject, description, priority, status, created_at, updated_at
           FROM tickets ORDER BY created_at DESC LIMIT 100`
        ).all();
        return json({ tickets: rows.results, count: rows.results.length }, 200, cors);
      }

      // 10e. Admin Translation Overrides (GET & PUT — owner, super_admin, admin, content_manager + MFA when enabled)
      if (path.startsWith("/api/admin/translations/") && (req.method === "GET" || req.method === "PUT")) {
        const user = await getAuthUser(req, env);
        if (!user || !TRANSLATION_ADMIN_ROLES.has(user.role)) {
          return json({ error: "Forbidden — Translation Admin role required." }, 403, cors);
        }
        if (!checkMfaSatisfied(req, user)) {
          return json({ error: "MFA verification required." }, 403, cors);
        }
        const locale = path.slice("/api/admin/translations/".length).trim().toLowerCase();
        if (!LOCALE_CODE_RE.test(locale)) {
          return json({ error: "Invalid locale parameter." }, 400, cors);
        }

        if (req.method === "GET") {
          const rows = await env.DB.prepare(
            "SELECT key, value, updated_by, updated_at FROM translation_overrides WHERE locale = ? ORDER BY key ASC"
          ).bind(locale).all();
          const overrides = {};
          for (const r of rows.results) overrides[r.key] = r.value;
          return json({ locale, overrides, entries: rows.results, count: rows.results.length }, 200, cors);
        }

        const body = await readJson(req);
        if (!body) return json({ error: "Invalid JSON body" }, 400, cors);

        const pairs = [];
        if (body.overrides && typeof body.overrides === "object" && !Array.isArray(body.overrides)) {
          for (const [k, v] of Object.entries(body.overrides)) {
            if (!TRANSLATION_KEY_RE.test(k) || typeof v !== "string") {
              return json({ error: "Invalid translation key or value." }, 400, cors);
            }
            pairs.push([k, v.slice(0, 2000)]);
          }
        } else {
          if (isNonStringDefined(body.key) || isNonStringDefined(body.value)) {
            return json({ error: "Valid translation key and string value required." }, 400, cors);
          }
          const k = asStr(body.key).trim();
          const v = asStr(body.value);
          if (!TRANSLATION_KEY_RE.test(k) || !v.trim()) {
            return json({ error: "Valid translation key and non-empty value required." }, 400, cors);
          }
          pairs.push([k, v.slice(0, 2000)]);
        }

        if (pairs.length === 0 || pairs.length > 200) {
          return json({ error: "Provide between 1 and 200 translation overrides." }, 400, cors);
        }

        for (const [k, v] of pairs) {
          await env.DB.prepare(
            `INSERT INTO translation_overrides (locale, key, value, updated_by, updated_at)
             VALUES (?, ?, ?, ?, datetime('now'))
             ON CONFLICT(locale, key) DO UPDATE SET value = excluded.value, updated_by = excluded.updated_by, updated_at = datetime('now')`
          ).bind(locale, k, v, user.email).run();
        }
        await writeAudit(env, user.id, "admin.translation_updated", "translation_overrides", locale, { keys: pairs.map(p => p[0]) });
        return json({ ok: true, locale, updated: pairs.length }, 200, cors);
      }

      return json({ error: "Not found" }, 404, cors);
    } catch (err) {
      return json({ error: "Internal server error" }, 500, cors);
    }
  },
};
