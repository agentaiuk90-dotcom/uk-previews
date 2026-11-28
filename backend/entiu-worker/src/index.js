/**
 * ENTIU GLOBAL 4.0 — Authoritative Cloudflare Worker Backend
 * Modules:
 *  - PBKDF2-SHA256 Auth + HTTPOnly Secure SameSite Cookies + RBAC
 *  - Server-Side Authoritative Pricing + Coupon (-10% WELCOME10)
 *  - Stripe Checkout Sessions + HMAC-SHA256 Webhook Verification + Idempotency
 *  - Private R2 Expiring Download Tokens for Paid Template ZIPs
 *  - Support Tickets, GDPR Data Export, and Admin Audit API
 */

const AUTHORITATIVE_GBP_PRICES_MINOR = {
  zip: 1500,      // £15.00
  turnkey: 6000,  // £60.00 / yr
};

const ADMIN_ROLES = new Set(["owner", "super_admin", "admin", "support", "finance"]);
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const TEMPLATE_CODE_RE = /^(?:ENTIU-[A-Z0-9]+-00[1-3]|UK-\d{5})$/;

function asStr(v) {
  return typeof v === "string" ? v : "";
}

function isNonStringDefined(v) {
  return v !== undefined && v !== null && typeof v !== "string";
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
    "Access-Control-Allow-Methods": "GET, POST, PATCH, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Authorization",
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

async function getAuthUser(req, env) {
  const cookie = req.headers.get("Cookie") || "";
  const m = cookie.match(/entiu_sid=([a-f0-9]{64})/);
  if (!m) return null;
  const tokenHash = await sha256Hex(m[1]);
  const row = await env.DB.prepare(
    `SELECT u.id, u.email, u.full_name, u.company_name, u.city, u.role, u.locale, u.currency
     FROM sessions s JOIN users u ON u.id = s.user_id
     WHERE s.token_hash = ? AND s.expires_at > datetime('now')`
  ).bind(tokenHash).first();
  return row || null;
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
        return json({ ok: true, service: "entiu-global-4.0-api", time: new Date().toISOString() }, 200, cors);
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
        await env.DB.prepare(
          "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, datetime('now', '+14 days'))"
        ).bind(tokenHash, uid).run();

        await writeAudit(env, uid, "user.register", "user", uid);
        return json({ ok: true, user: { id: uid, email, full_name: fullName, role: "customer" }, promo: "WELCOME10" }, 201, {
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
        await env.DB.prepare(
          "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, datetime('now', '+14 days'))"
        ).bind(tokenHash, u.id).run();

        return json({ ok: true, user: { id: u.id, email: u.email, full_name: u.full_name, role: u.role } }, 200, {
          ...cors,
          "Set-Cookie": `entiu_sid=${rawToken}; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=1209600`,
        });
      }

      // 4. Current Authenticated User + Orders + Tickets
      if (path === "/api/me" && req.method === "GET") {
        const user = await getAuthUser(req, env);
        if (!user) return json({ error: "Unauthorized" }, 401, cors);
        const orders = await env.DB.prepare("SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC LIMIT 50").bind(user.id).all();
        const tickets = await env.DB.prepare("SELECT * FROM tickets WHERE user_id = ? ORDER BY created_at DESC LIMIT 50").bind(user.id).all();
        const domains = await env.DB.prepare("SELECT * FROM domains WHERE user_id = ? ORDER BY created_at DESC").bind(user.id).all();
        return json({ user, orders: orders.results, tickets: tickets.results, domains: domains.results }, 200, cors);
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

          let templateId = "ENTIU-AUTO-001";
          if (it.code !== undefined && it.code !== null) {
            if (typeof it.code !== "string") {
              return json({ error: "Invalid template code" }, 400, cors);
            }
            const cleanCode = it.code.trim().toUpperCase();
            if (cleanCode !== "") {
              if (!TEMPLATE_CODE_RE.test(cleanCode)) {
                return json({ error: "Invalid template code" }, 400, cors);
              }
              templateId = cleanCode;
            }
          }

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

          const unit = AUTHORITATIVE_GBP_PRICES_MINOR[pkg];
          subtotal += unit * qty;
          normalized.push({ template_id: templateId, pkg, qty, unit });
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
        const total = Math.max(50, subtotal - discount);
        const orderId = `ENT-${new Date().toISOString().slice(0, 10).replace(/-/g, "")}-${randomHex(3).toUpperCase()}`;

        const form = new URLSearchParams();
        form.set("mode", "payment");
        form.set("customer_email", email);
        form.set("client_reference_id", orderId);
        form.set("success_url", `https://entiu.store/portal.html?order=${orderId}&status=paid`);
        form.set("cancel_url", "https://entiu.store/marketplace.html?status=cancelled");
        form.set("line_items[0][price_data][currency]", "gbp");
        form.set("line_items[0][price_data][product_data][name]", `ENTIU Order ${orderId} (${normalized.map(i => i.template_id).join(", ")})`);
        form.set("line_items[0][price_data][unit_amount]", String(total));
        form.set("line_items[0][quantity]", "1");

        const stRes = await fetch("https://api.stripe.com/v1/checkout/sessions", {
          method: "POST",
          headers: { Authorization: `Bearer ${env.STRIPE_SECRET_KEY}`, "Content-Type": "application/x-www-form-urlencoded" },
          body: form.toString(),
        });
        const session = await stRes.json();
        if (!stRes.ok || !session.url) return json({ error: session.error?.message || "Stripe session failed" }, 502, cors);

        await env.DB.prepare(
          `INSERT INTO orders (id, user_id, customer_email, currency, subtotal_minor, discount_minor, total_minor, coupon_code, stripe_session_id, business_brief_json)
           VALUES (?, ?, ?, 'GBP', ?, ?, ?, ?, ?, ?)`
        ).bind(orderId, user?.id || null, email, subtotal, discount, total, appliedCoupon, session.id, JSON.stringify(body.brief || {})).run();

        for (const it of normalized) {
          await env.DB.prepare(
            `INSERT INTO order_items (id, order_id, template_id, package_type, unit_price_minor, quantity) VALUES (?, ?, ?, ?, ?, ?)`
          ).bind("ITM-" + randomHex(6), orderId, it.template_id, it.pkg, it.unit, it.qty).run();
        }

        return json({ ok: true, orderId, url: session.url }, 200, cors);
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
        if (ev.type === "checkout.session.completed" && (!ev.data || typeof ev.data.object !== "object" || !ev.data.object || typeof ev.data.object.id !== "string" || !ev.data.object.id.trim())) {
          return json({ error: "Invalid checkout.session.completed payload" }, 400);
        }

        const dup = await env.DB.prepare("SELECT event_id FROM stripe_events WHERE event_id = ?").bind(ev.id).first();
        if (dup) return json({ received: true, duplicate: true }, 200);
        await env.DB.prepare("INSERT INTO stripe_events (event_id, event_type) VALUES (?, ?)").bind(ev.id, ev.type).run();

        if (ev.type === "checkout.session.completed") {
          const sess = ev.data.object;
          const order = await env.DB.prepare("SELECT * FROM orders WHERE stripe_session_id = ?").bind(sess.id).first();
          if (order) {
            await env.DB.prepare(
              "UPDATE orders SET payment_status = 'payment_confirmed', fulfillment_status = 'ready', stripe_payment_intent = ?, updated_at = datetime('now') WHERE id = ?"
            ).bind(asStr(sess.payment_intent), order.id).run();

            const items = await env.DB.prepare("SELECT * FROM order_items WHERE order_id = ?").bind(order.id).all();
            for (const it of items.results) {
              const safeTid = sanitizeTemplateId(it.template_id);
              if (!safeTid) continue;
              const dlTok = randomHex(24);
              await env.DB.prepare(
                `INSERT INTO download_tokens (token, order_id, template_id, r2_object_key, expires_at)
                 VALUES (?, ?, ?, ?, datetime('now', '+7 days'))`
              ).bind(dlTok, order.id, safeTid, `zips/${safeTid}.zip`).run();
            }
            await writeAudit(env, "stripe_webhook", "order.paid", "order", order.id, { stripe_event: ev.id });
          }
        }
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
        if (!safeTid) {
          return json({ error: "Invalid template archive reference." }, 400, cors);
        }
        if (!env.ZIPS_BUCKET) return json({ error: "Private R2 storage not yet enabled." }, 503, cors);
        const obj = await env.ZIPS_BUCKET.get(`zips/${safeTid}.zip`);
        if (!obj) return json({ error: "Archive not found in private storage." }, 404, cors);

        await env.DB.prepare("UPDATE download_tokens SET download_count = download_count + 1 WHERE token = ?").bind(tok).run();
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

      // 9. GDPR Personal Data Export (Authenticated)
      if (path === "/api/gdpr/export" && req.method === "GET") {
        const user = await getAuthUser(req, env);
        if (!user) return json({ error: "Unauthorized" }, 401, cors);
        const orders = await env.DB.prepare("SELECT * FROM orders WHERE user_id = ?").bind(user.id).all();
        const tickets = await env.DB.prepare("SELECT * FROM tickets WHERE user_id = ?").bind(user.id).all();
        const acceptances = await env.DB.prepare("SELECT * FROM legal_acceptances WHERE user_id = ?").bind(user.id).all();
        return json({ exported_at: new Date().toISOString(), profile: user, orders: orders.results, tickets: tickets.results, legal_acceptances: acceptances.results }, 200, cors);
      }

      // 10. Admin Dashboard Overview (Strict RBAC)
      if (path === "/api/admin/overview" && req.method === "GET") {
        const user = await getAuthUser(req, env);
        if (!user || !ADMIN_ROLES.has(user.role)) return json({ error: "Forbidden — Admin role required." }, 403, cors);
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

      return json({ error: "Not found" }, 404, cors);
    } catch (err) {
      return json({ error: "Internal server error" }, 500, cors);
    }
  },
};
