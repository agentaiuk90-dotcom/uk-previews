/* Entiu Store — Persistent Multi-Item Shopping Cart & AJAX Order Brief Checkout */
(function (global) {
  "use strict";

  const STORAGE_KEY = "entiu_cart_v2";
  const PROMO_KEY = "entiu_promo_v1";
  const VALID_PROMO_CODES = ["WELCOME10"];
  const MAX_ITEM_QTY = 20;
  const GLOBAL_API_CHECKOUT_URL = "https://entiu-global-api.agentaiuk90.workers.dev/api/checkout";
  let _checkoutInFlight = false;
  let _escBound = false;

  function bindEscapeKey() {
    if (_escBound) return;
    _escBound = true;
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        const dr = document.getElementById("orderDrawer");
        if (dr && !dr.classList.contains("hidden")) close();
      }
    });
  }
  const PAY_LINKS = {
    zip: "https://buy.stripe.com/dRm8wO7fV9KGeicfuQ6oo00",
    turnkey: "https://buy.stripe.com/6oU14m43J1ea2zubeA6oo01",
    provider: "Stripe · Card / Apple Pay"
  };

  function normalizePlan(plan) {
    return String(plan || "").trim().toLowerCase() === "zip" ? "zip" : "turnkey";
  }

  function sanitizeCartList(raw) {
    if (!Array.isArray(raw)) return [];
    const out = [];
    for (const item of raw) {
      if (!item || typeof item !== "object") continue;
      const plan = normalizePlan(item.plan);
      const rawQty = Number(item.qty);
      if (!Number.isFinite(rawQty) || rawQty <= 0) continue;
      const qty = Math.min(MAX_ITEM_QTY, Math.max(1, Math.floor(rawQty)));
      if (isV4Item(item)) {
        const tid = String(item.tid || item.idx || "").trim().toUpperCase();
        if (!tid) continue;
        out.push({
          kind: "v4",
          tid,
          plan,
          qty,
          brand: typeof item.brand === "string" ? item.brand : "",
          industry: typeof item.industry === "string" ? item.industry : "",
          style: typeof item.style === "string" ? item.style : "",
          templateLocale: typeof item.templateLocale === "string" && item.templateLocale.trim() ? item.templateLocale.trim().toLowerCase() : ""
        });
      } else {
        const numIdx = Number(item.idx);
        if (!Number.isInteger(numIdx) || numIdx < 0) continue;
        out.push({ idx: numIdx, plan, qty });
      }
    }
    return out;
  }

  function loadCart() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      const parsed = raw ? JSON.parse(raw) : [];
      return sanitizeCartList(parsed);
    } catch {
      return [];
    }
  }

  function saveCart(items) {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(items)); } catch {}
  }

  let cart = loadCart();

  function escHtml(v) {
    return String(v == null ? "" : v)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function tr(key, vars, fallback) {
    if (global.EntiuLang && global.EntiuLang.isReady && global.EntiuLang.isReady()) {
      const val = global.EntiuLang.t(key, vars);
      if (val && val !== "[" + key + "]") return val;
    }
    if (vars && typeof fallback === "string") {
      return fallback.replace(/\{([a-zA-Z0-9_]+)\}/g, (m, k) => (vars[k] !== undefined && vars[k] !== null ? String(vars[k]) : m));
    }
    return fallback;
  }

  function isV4Id(v) {
    return typeof v === "string" && /^ENTIU-/i.test(v.trim());
  }

  function isV4Item(item) {
    return Boolean(item && (item.kind === "v4" || isV4Id(item.tid) || isV4Id(item.idx)));
  }

  function getItemId(item) {
    if (isV4Item(item)) return String(item.tid || item.idx).trim().toUpperCase();
    return Number(item && item.idx);
  }

  function findV4CatalogEntry(tid) {
    const list = global.ENTIU_V4_CATALOG;
    if (!Array.isArray(list)) return null;
    const clean = String(tid || "").trim().toUpperCase();
    return list.find(x => String(x.id || "").toUpperCase() === clean) || null;
  }

  function formatLegacyCode(idx) {
    const n = Number(idx);
    if (global.UKLayoutEngine && typeof global.UKLayoutEngine.formatId === "function") {
      return global.UKLayoutEngine.formatId(n);
    }
    return "UK-" + String((Number.isFinite(n) ? n : 0) + 1).padStart(5, "0");
  }

  function resolveItem(item) {
    if (isV4Item(item)) {
      const tid = String(item.tid || item.idx || "").trim();
      const cat = findV4CatalogEntry(tid);
      return {
        isV4: true,
        code: tid,
        bizName: (cat && cat.brand) || item.brand || tid,
        industry: { name: (cat && cat.industry) || item.industry || "Multipage V4" },
        arch: { name: (cat && cat.style) || item.style || "6-Page V4" },
        palette: { name: "V4", bg: "#090b10", accent: "#34d399" }
      };
    }
    const E = global.UKLayoutEngine;
    const numIdx = Number(item && item.idx);
    if (E && typeof E.getLayoutByIndex === "function" && Number.isFinite(numIdx)) {
      return E.getLayoutByIndex(numIdx);
    }
    return {
      isV4: false,
      code: Number.isFinite(numIdx) ? formatLegacyCode(numIdx) : "ENT-LAYOUT",
      bizName: "Layout",
      industry: { name: "UK Business" },
      arch: { name: "Modern" },
      palette: { name: "Classic", accent: "#111", bg: "#fff" }
    };
  }

  function clampDiscountPercent(val) {
    const n = Number(val);
    if (!Number.isFinite(n) || n <= 0) return 0;
    return Math.min(90, Math.floor(n));
  }

  function readStoredPromo() {
    try {
      const p = JSON.parse(localStorage.getItem(PROMO_KEY) || "null");
      if (p && typeof p.code === "string" && p.code.trim() && clampDiscountPercent(p.percent) > 0) return p;
    } catch {}
    return null;
  }

  function getDiscountPercent() {
    if (global.EntiuPortal && typeof global.EntiuPortal.getDiscountPercent === "function") {
      return clampDiscountPercent(global.EntiuPortal.getDiscountPercent());
    }
    const p = readStoredPromo();
    return p ? clampDiscountPercent(p.percent) : 0;
  }

  function getPromoCode() {
    if (global.EntiuPortal && typeof global.EntiuPortal.getPromoCode === "function") {
      return global.EntiuPortal.getPromoCode() || "";
    }
    const p = readStoredPromo();
    return p ? String(p.code) : "";
  }

  function applyPromo(code) {
    const clean = String(code || "").trim().toUpperCase();
    if (!clean) return false;
    if (global.EntiuPortal && typeof global.EntiuPortal.activatePromo === "function") {
      const ok = Boolean(global.EntiuPortal.activatePromo(clean, "cart"));
      render();
      return ok;
    }
    if (!VALID_PROMO_CODES.includes(clean)) return false;
    try {
      localStorage.setItem(PROMO_KEY, JSON.stringify({ code: clean, percent: 10, source: "cart", at: Date.now() }));
    } catch {}
    render();
    return true;
  }

  function _applyPromoFromUi() {
    const inp = document.getElementById("cartPromoInput");
    const status = document.getElementById("cartPromoStatus");
    if (!inp) return false;
    const code = inp.value.trim().toUpperCase();
    const ok = applyPromo(code);
    if (status) {
      status.innerHTML = ok
        ? `<span class="font-bold text-emerald-700">✓ ${escHtml(tr("cart_promo_ok", { code, pct: 10 }, `${code} (-10%) active`))}</span>`
        : `<span class="text-rose-600 font-semibold">${escHtml(tr("cart_promo_bad", null, "Invalid code. Use WELCOME10 for -10% on your first order."))}</span>`;
    }
    return ok;
  }

  function getActiveCurrency() {
    if (global.EntiuGlobal && typeof global.EntiuGlobal.getState === "function") {
      const st = global.EntiuGlobal.getState();
      if (st && st.currency) return String(st.currency).toUpperCase();
    }
    if (global.EntiuGlobalMatrix && typeof global.EntiuGlobalMatrix.getPrefs === "function") {
      const prefs = global.EntiuGlobalMatrix.getPrefs();
      if (prefs && prefs.currency) return String(prefs.currency).toUpperCase();
    }
    return "GBP";
  }

  function formatGbpNumber(gbp, forceDecimals) {
    const num = Number(gbp) || 0;
    if (forceDecimals || !Number.isInteger(num)) {
      return `£${num.toFixed(2)}`;
    }
    return `£${num}`;
  }

  function formatMoney(gbp, forceDecimals) {
    const num = Number(gbp) || 0;
    const ccy = getActiveCurrency();
    if (ccy === "GBP") return formatGbpNumber(num, forceDecimals);
    if (global.EntiuGlobal && typeof global.EntiuGlobal.formatPrice === "function") {
      return global.EntiuGlobal.formatPrice(num, ccy);
    }
    const GM = global.EntiuGlobalMatrix;
    if (GM && typeof GM.convertFromGbp === "function") {
      return GM.convertFromGbp(num, ccy).formatted;
    }
    return formatGbpNumber(num, forceDecimals);
  }

  function showToast(msg) {
    if (!document.body) return;
    let el = document.getElementById("entiuToast");
    if (!el) {
      el = document.createElement("div");
      el.id = "entiuToast";
      el.style.cssText = "position:fixed;bottom:24px;left:50%;transform:translateX(-50%) translateY(20px);z-index:90;background:#111113;color:#fff;padding:12px 20px;border-radius:999px;font-size:12px;font-weight:700;box-shadow:0 18px 45px rgba(0,0,0,0.28);opacity:0;transition:all .22s ease;display:flex;align-items:center;gap:12px;max-width:calc(100vw - 32px);";
      document.body.appendChild(el);
    }
    el.innerHTML = `<span>${escHtml(msg)}</span><button onclick="EntiuCart.open()" style="background:#fff;color:#111113;border:none;border-radius:999px;padding:4px 10px;font-size:11px;font-weight:800;cursor:pointer;white-space:nowrap;">${escHtml(tr("cart_view_btn", null, "View Cart"))} →</button>`;
    requestAnimationFrame(() => {
      el.style.opacity = "1";
      el.style.transform = "translateX(-50%) translateY(0)";
    });
    clearTimeout(el._t);
    el._t = setTimeout(() => {
      el.style.opacity = "0";
      el.style.transform = "translateX(-50%) translateY(20px)";
    }, 3200);
  }

  function addItem(idOrIdx, plan, openNow, meta) {
    const p = normalizePlan(plan);
    const activeTplLoc = (meta && meta.templateLocale)
      || (global.EntiuGlobal && global.EntiuGlobal.getState && global.EntiuGlobal.getState().templateLocale)
      || (global.EntiuGlobalMatrix && global.EntiuGlobalMatrix.getPrefs && global.EntiuGlobalMatrix.getPrefs().templateLocale)
      || "en-gb";
    let code = "";
    if (isV4Id(idOrIdx)) {
      const tid = String(idOrIdx).trim().toUpperCase();
      const cat = findV4CatalogEntry(tid);
      const existing = cart.find(i => isV4Item(i) && getItemId(i) === tid && i.plan === p);
      if (existing) {
        existing.qty = Math.min(MAX_ITEM_QTY, (existing.qty || 1) + 1);
        if (cat) {
          existing.brand = cat.brand || existing.brand || "";
          existing.industry = cat.industry || existing.industry || "";
          existing.style = cat.style || existing.style || "";
        }
        if (meta && meta.templateLocale) existing.templateLocale = meta.templateLocale;
      } else {
        cart.push({
          kind: "v4",
          tid,
          plan: p,
          qty: 1,
          brand: (cat && cat.brand) || (meta && meta.brand) || "",
          industry: (cat && cat.industry) || (meta && meta.industry) || "",
          style: (cat && cat.style) || (meta && meta.style) || "",
          templateLocale: activeTplLoc
        });
      }
      code = tid;
    } else {
      if (typeof idOrIdx !== "number" && typeof idOrIdx !== "string") return;
      if (typeof idOrIdx === "string" && !idOrIdx.trim()) return;
      const numIdx = Number(idOrIdx);
      if (!Number.isInteger(numIdx) || numIdx < 0) return;
      const existing = cart.find(i => !isV4Item(i) && Number(i.idx) === numIdx && i.plan === p);
      if (existing) {
        existing.qty = Math.min(MAX_ITEM_QTY, (existing.qty || 1) + 1);
      } else {
        cart.push({ idx: numIdx, plan: p, qty: 1 });
      }
      code = formatLegacyCode(numIdx);
    }

    saveCart(cart);
    render();
    if (openNow) {
      open();
    } else {
      const priceTxt = p === "zip" ? `${formatMoney(15, false)} ${tr("pkg_zip_name", null, "ZIP")}` : `${formatMoney(60, false)} ${tr("pkg_turnkey_name", null, "Turnkey")}`;
      showToast(`✓ ${code} (${priceTxt})`);
    }
  }

  function setPlan(pos, plan) {
    if (!Number.isInteger(pos) || pos < 0 || pos >= cart.length) return;
    cart[pos].plan = normalizePlan(plan);
    saveCart(cart);
    render();
  }

  function changeQty(pos, delta) {
    if (!Number.isInteger(pos) || pos < 0 || pos >= cart.length) return;
    const d = Number(delta);
    if (!Number.isFinite(d)) return;
    const nextQty = (cart[pos].qty || 1) + Math.trunc(d);
    if (nextQty <= 0) {
      cart.splice(pos, 1);
    } else {
      cart[pos].qty = Math.min(MAX_ITEM_QTY, nextQty);
    }
    saveCart(cart);
    render();
  }

  function removeItem(pos) {
    if (!Number.isInteger(pos) || pos < 0 || pos >= cart.length) return;
    cart.splice(pos, 1);
    saveCart(cart);
    render();
  }

  function clear() {
    cart = [];
    saveCart(cart);
    render();
  }

  function totalCount() {
    return cart.reduce((s, i) => s + (i.qty || 1), 0);
  }

  function totalAmount() {
    const raw = cart.reduce((s, i) => s + (i.plan === "zip" ? 15 : 60) * (i.qty || 1), 0);
    const disc = getDiscountPercent();
    return disc > 0 ? Math.round(raw * (100 - disc)) / 100 : raw;
  }

  function subtotalAmount() {
    return cart.reduce((s, i) => s + (i.plan === "zip" ? 15 : 60) * (i.qty || 1), 0);
  }

  function generateOrderId() {
    const d = new Date().toISOString().slice(0, 10).replace(/-/g, "");
    const rnd = Math.random().toString(36).replace(/[^a-z0-9]/gi, "").slice(0, 4).padEnd(4, "A").toUpperCase();
    return `ENT-${d}-${rnd}`;
  }

  function ensureFloatingBag() {
    if (!document.body || document.getElementById("bagCount")) return;
    if (document.getElementById("entiuFloatingCartBtn")) return;
    const btn = document.createElement("button");
    btn.id = "entiuFloatingCartBtn";
    btn.type = "button";
    btn.setAttribute("onclick", "EntiuCart.open()");
    btn.style.cssText = "position:fixed;bottom:80px;right:22px;z-index:84;background:#111113;color:#fff;border:1px solid rgba(255,255,255,0.16);border-radius:999px;padding:10px 16px;font-size:12px;font-weight:800;display:inline-flex;align-items:center;gap:8px;box-shadow:0 14px 36px rgba(0,0,0,0.28);cursor:pointer;";
    btn.innerHTML = `<span data-t="nav_cart">${escHtml(tr("nav_cart", null, "Cart"))}</span><span id="bagCount" style="background:#34d399;color:#090b10;border-radius:999px;padding:2px 7px;font-size:10px;font-weight:800;">0</span>`;
    document.body.appendChild(btn);
  }

  function ensureCatalogueDrawerExtras() {
    const drawer = document.getElementById("orderDrawer");
    if (!drawer) return;
    drawer.style.zIndex = "98";
    const bdEl = document.getElementById("drawerBackdrop");
    if (bdEl) bdEl.style.zIndex = "97";
    if (!document.getElementById("orderRef")) {
      const totalEl = document.getElementById("drawerTotal");
      const box = totalEl ? totalEl.closest("div.rounded-2xl, div.rounded-xl") : null;
      if (box) {
        const refRow = document.createElement("div");
        refRow.className = "mt-2 flex items-center justify-between gap-2 text-[11px] text-zinc-400";
        refRow.innerHTML = `<span data-t="cart_order_ref">${escHtml(tr("cart_order_ref", null, "Order Reference:"))}</span><code id="orderRef" class="font-bold text-emerald-400 break-all text-right ltr-keep">ENT-NEW</code>`;
        box.appendChild(refRow);
      }
    }
    if (!document.getElementById("cartCurrencyNotice")) {
      const totalEl = document.getElementById("drawerTotal") || document.getElementById("drawerPriceLabel");
      const box = totalEl ? totalEl.closest("div.rounded-2xl, div.rounded-xl") : null;
      if (box) {
        const note = document.createElement("div");
        note.id = "cartCurrencyNotice";
        note.className = "mt-2 text-[11px] text-zinc-600 leading-relaxed";
        box.appendChild(note);
      }
    }
    if (!document.getElementById("cartPromoInput")) {
      const payEl = document.getElementById("revolutPayBtn") || document.getElementById("payStripeBtn");
      if (payEl && payEl.parentNode) {
        const promoWrap = document.createElement("div");
        promoWrap.className = "rounded-xl border border-zinc-200 bg-zinc-50 p-3 space-y-1.5";
        promoWrap.innerHTML = `
          <div class="flex items-center gap-2">
            <input id="cartPromoInput" type="text" data-t-placeholder="cart_promo_ph" placeholder="${escHtml(tr("cart_promo_ph", null, "WELCOME10"))}" class="min-w-0 flex-1 rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs text-zinc-950 focus:border-zinc-900 focus:outline-none" />
            <button id="cartPromoBtn" type="button" onclick="EntiuCart._applyPromoFromUi()" data-t="cart_promo_btn" class="shrink-0 rounded-lg bg-zinc-950 px-3 py-2 text-xs font-bold text-white hover:bg-zinc-800 cursor-pointer">${escHtml(tr("cart_promo_btn", null, "Apply"))}</button>
          </div>
          <div id="cartPromoStatus" class="text-[11px] text-zinc-500"></div>`;
        payEl.parentNode.insertBefore(promoWrap, payEl);
      }
    }
  }

  function ensureDrawer() {
    if (!document.body) return;
    if (document.getElementById("orderDrawer")) {
      ensureCatalogueDrawerExtras();
      return;
    }
    const bd = document.createElement("div");
    bd.id = "drawerBackdrop";
    bd.className = "fixed inset-0 z-[59] hidden bg-black/40 backdrop-blur-xs";
    bd.style.zIndex = "97";
    bd.setAttribute("onclick", "EntiuCart.close()");
    document.body.appendChild(bd);

    const locales = (global.EntiuGlobalMatrix && global.EntiuGlobalMatrix.LOCALES) || [];
    const activeTplLoc = (global.EntiuGlobal && global.EntiuGlobal.getState && global.EntiuGlobal.getState().templateLocale) || "en-gb";
    const aside = document.createElement("aside");
    aside.id = "orderDrawer";
    aside.className = "fixed right-0 top-0 z-[60] hidden h-full w-full max-w-lg overflow-y-auto border-l border-zinc-200 bg-white p-5 sm:p-6 shadow-2xl";
    aside.style.zIndex = "98";
    aside.innerHTML = `
      <div class="flex items-center justify-between border-b border-zinc-200 pb-4 gap-3">
        <div class="min-w-0">
          <div data-t="cart_title" class="font-display text-lg font-extrabold text-zinc-950">${escHtml(tr("cart_title", null, "Your Cart"))}</div>
          <div data-t="cart_subtitle" class="text-xs text-zinc-500">${escHtml(tr("cart_subtitle", { zip: formatMoney(15, false), turnkey: formatMoney(60, false) }, "Pick ZIP or Turnkey & customise your launch"))}</div>
        </div>
        <button type="button" onclick="EntiuCart.close()" aria-label="${escHtml(tr("reg_modal_close", null, "Close"))}" class="shrink-0 rounded-full border border-zinc-200 px-2.5 py-1 text-xs text-zinc-500 hover:text-zinc-950 cursor-pointer">✕</button>
      </div>
      <div class="mt-5 space-y-5">
        <div>
          <div class="flex items-center justify-between mb-2">
            <span data-t="cart_items_heading" class="text-[11px] font-bold uppercase tracking-wider text-zinc-600">${escHtml(tr("cart_items_heading", null, "Items in Cart"))}</span>
            <button type="button" onclick="EntiuCart.clear()" data-t="cart_clear" class="text-[11px] font-semibold text-zinc-600 hover:text-rose-600 cursor-pointer">${escHtml(tr("cart_clear", null, "Clear cart"))}</button>
          </div>
          <div id="cartItemsList" class="space-y-2"></div>
        </div>

        <div id="drawerDomainBlock">
          <label for="drawerDomain" data-t="cart_domain_label" class="text-xs font-semibold text-zinc-700">${escHtml(tr("cart_domain_label", null, "Desired Domain (.com / .pl / .de / .co.uk)"))}</label>
          <div class="mt-1.5 flex gap-2">
            <input id="drawerDomain" type="text" data-t-placeholder="cart_domain_ph" placeholder="${escHtml(tr("cart_domain_ph", null, "yourbusiness.com"))}" class="min-w-0 flex-1 rounded-xl border border-zinc-200 px-3 py-2.5 text-xs text-zinc-950 focus:border-zinc-900 focus:outline-none ltr-keep" />
          </div>
          <div id="drawerDomainStatus" class="mt-1.5 text-[11px] text-zinc-500"></div>
        </div>

        <div class="rounded-2xl border border-zinc-200 bg-[#fafafa] p-4 space-y-3">
          <div data-t="cart_brief_heading" class="text-[11px] font-bold uppercase tracking-wider text-zinc-500">${escHtml(tr("cart_brief_heading", null, "What Should Go On Your Website?"))}</div>
          <div>
            <label for="cartTplLangSelect" data-t="reg_axis_tpl_lang" class="text-[11px] font-semibold text-zinc-700">${escHtml(tr("reg_axis_tpl_lang", null, "Purchased Website Language"))}</label>
            <select id="cartTplLangSelect" class="mt-1 w-full rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs font-semibold text-zinc-950 focus:border-zinc-900 focus:outline-none">
              ${locales.map(l => `<option value="${escHtml(l.code)}" ${l.code === activeTplLoc ? "selected" : ""}>${escHtml(l.name)}</option>`).join("")}
            </select>
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <div class="min-w-0">
              <label for="drawerBiz" data-t="cart_biz_label" class="text-[11px] font-semibold text-zinc-700">${escHtml(tr("cart_biz_label", null, "Business Name *"))}</label>
              <input id="drawerBiz" type="text" data-t-placeholder="cart_biz_ph" placeholder="${escHtml(tr("cart_biz_ph", null, "Business Name *"))}" class="mt-1 w-full rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs text-zinc-950 focus:border-zinc-900 focus:outline-none" />
            </div>
            <div class="min-w-0">
              <label for="drawerCity" data-t="cart_city_label" class="text-[11px] font-semibold text-zinc-700">${escHtml(tr("cart_city_label", null, "City & Postal Code *"))}</label>
              <input id="drawerCity" type="text" data-t-placeholder="cart_city_ph" placeholder="${escHtml(tr("cart_city_ph", null, "City & Country"))}" class="mt-1 w-full rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs text-zinc-950 focus:border-zinc-900 focus:outline-none" />
            </div>
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <div class="min-w-0">
              <label for="drawerPhone" data-t="cart_phone_label" class="text-[11px] font-semibold text-zinc-700">${escHtml(tr("cart_phone_label", null, "Phone / WhatsApp *"))}</label>
              <input id="drawerPhone" type="text" data-t-placeholder="cart_phone_ph" placeholder="${escHtml(tr("cart_phone_ph", null, "Phone / WhatsApp"))}" class="mt-1 w-full rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs text-zinc-950 focus:border-zinc-900 focus:outline-none ltr-keep" />
            </div>
            <div class="min-w-0">
              <label for="drawerEmail" data-t="cart_email_label" class="text-[11px] font-semibold text-zinc-700">${escHtml(tr("cart_email_label", null, "Your Email *"))}</label>
              <input id="drawerEmail" type="email" data-t-placeholder="cart_email_ph" placeholder="${escHtml(tr("cart_email_ph", null, "Email Address *"))}" class="mt-1 w-full rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs text-zinc-950 focus:border-zinc-900 focus:outline-none ltr-keep" />
            </div>
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <div class="min-w-0">
              <label for="drawerAddress" data-t="cart_address_label" class="text-[11px] font-semibold text-zinc-700">${escHtml(tr("cart_address_label", null, "Street Address (for Map)"))}</label>
              <input id="drawerAddress" type="text" data-t-placeholder="cart_address_ph" placeholder="${escHtml(tr("cart_address_ph", null, "42 High Street"))}" class="mt-1 w-full rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs text-zinc-950 focus:border-zinc-900 focus:outline-none" />
            </div>
            <div class="min-w-0">
              <label for="drawerHours" data-t="cart_hours_label" class="text-[11px] font-semibold text-zinc-700">${escHtml(tr("cart_hours_label", null, "Opening Hours"))}</label>
              <input id="drawerHours" type="text" data-t-placeholder="cart_hours_ph" placeholder="${escHtml(tr("cart_hours_ph", null, "Mon–Sat 8:00–18:00"))}" class="mt-1 w-full rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs text-zinc-950 focus:border-zinc-900 focus:outline-none" />
            </div>
          </div>
          <div>
            <label for="drawerServices" data-t="cart_services_label" class="text-[11px] font-semibold text-zinc-700">${escHtml(tr("cart_services_label", null, "Services & Specialisations"))}</label>
            <textarea id="drawerServices" rows="2" data-t-placeholder="cart_services_ph" placeholder="${escHtml(tr("cart_services_ph", null, "List your core services..."))}" class="mt-1 w-full rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs text-zinc-950 focus:border-zinc-900 focus:outline-none"></textarea>
          </div>
          <div>
            <label for="drawerAbout" data-t="cart_about_label" class="text-[11px] font-semibold text-zinc-700">${escHtml(tr("cart_about_label", null, "About Your Company"))}</label>
            <textarea id="drawerAbout" rows="2" data-t-placeholder="cart_about_ph" placeholder="${escHtml(tr("cart_about_ph", null, "Experience, accreditations, areas covered..."))}" class="mt-1 w-full rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs text-zinc-950 focus:border-zinc-900 focus:outline-none"></textarea>
          </div>
          <div>
            <div data-t="cart_features_label" class="text-[11px] font-semibold text-zinc-700 mb-1.5">${escHtml(tr("cart_features_label", null, "Features Included:"))}</div>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-1.5 text-[11px] text-zinc-700">
              <label class="flex items-center gap-1.5 cursor-pointer"><input type="checkbox" class="feat-cb accent-zinc-950" value="Interactive Google Map" checked /> <span data-t="cart_feat_map">${escHtml(tr("cart_feat_map", null, "Google Map"))}</span></label>
              <label class="flex items-center gap-1.5 cursor-pointer"><input type="checkbox" class="feat-cb accent-zinc-950" value="Click-to-Call & WhatsApp" checked /> <span data-t="cart_feat_call">${escHtml(tr("cart_feat_call", null, "Click-to-Call / WhatsApp"))}</span></label>
              <label class="flex items-center gap-1.5 cursor-pointer"><input type="checkbox" class="feat-cb accent-zinc-950" value="Quote Form" checked /> <span data-t="cart_feat_quote">${escHtml(tr("cart_feat_quote", null, "Instant Quote Form"))}</span></label>
              <label class="flex items-center gap-1.5 cursor-pointer"><input type="checkbox" class="feat-cb accent-zinc-950" value="Photo Gallery" /> <span data-t="cart_feat_gallery">${escHtml(tr("cart_feat_gallery", null, "Photo Gallery"))}</span></label>
            </div>
          </div>
        </div>

        <div class="rounded-xl border border-zinc-200 bg-zinc-50 p-3 space-y-1.5">
          <div class="flex items-center gap-2">
            <input id="cartPromoInput" type="text" data-t-placeholder="cart_promo_ph" placeholder="${escHtml(tr("cart_promo_ph", null, "WELCOME10"))}" class="min-w-0 flex-1 rounded-lg border border-zinc-200 bg-white px-3 py-2 text-xs text-zinc-950 focus:border-zinc-900 focus:outline-none" />
            <button id="cartPromoBtn" type="button" onclick="EntiuCart._applyPromoFromUi()" data-t="cart_promo_btn" class="shrink-0 rounded-lg bg-zinc-950 px-3 py-2 text-xs font-bold text-white hover:bg-zinc-800 cursor-pointer">${escHtml(tr("cart_promo_btn", null, "Apply"))}</button>
          </div>
          <div id="cartPromoStatus" class="text-[11px] text-zinc-500"></div>
        </div>

        <div class="rounded-xl border border-zinc-200 bg-zinc-50 p-4 text-xs space-y-2">
          <div class="flex items-center justify-between gap-2 text-zinc-600"><span id="drawerSummaryLabel" class="min-w-0" data-t="cart_total_label">${escHtml(tr("cart_total_label", null, "Cart Total"))}</span><strong id="drawerPriceLabel" class="text-base text-zinc-950 shrink-0 ltr-keep">£0.00</strong></div>
          <div id="drawerTotal" class="hidden">£0.00</div>
          <div class="flex items-start justify-between gap-2 text-zinc-500"><span data-t="cart_order_ref" class="shrink-0">${escHtml(tr("cart_order_ref", null, "Order Reference:"))}</span><code id="orderRef" class="font-bold text-emerald-700 break-all text-right ltr-keep">ENT-NEW</code></div>
          <div id="cartCurrencyNotice" class="text-[11px] text-zinc-600 leading-relaxed pt-1 border-t border-zinc-200"></div>
        </div>

        <a id="revolutPayBtn" href="${PAY_LINKS.turnkey}" target="_blank" rel="noopener" class="flex w-full items-center justify-center rounded-full bg-zinc-950 py-3.5 px-4 text-center text-sm font-bold text-white hover:bg-zinc-800 transition">
          ${escHtml(tr("btn_checkout", { total: formatMoney(totalAmount(), true) }, "Proceed to Checkout"))}
        </a>
        <button id="submitBriefBtn" type="button" onclick="EntiuCart.submitBriefAjax(event)" class="w-full rounded-full border border-zinc-950 bg-white py-3 text-xs font-extrabold text-zinc-950 hover:bg-zinc-950 hover:text-white transition cursor-pointer">
          ✓ ${escHtml(tr("cart_submit_brief", null, "Save Order Brief"))}
        </button>
        <div id="briefSubmitStatus" class="text-center text-xs min-h-[18px]"></div>
      </div>`;
    document.body.appendChild(aside);

    const domInp = document.getElementById("drawerDomain");
    if (domInp) domInp.addEventListener("input", render);
    const tplSel = document.getElementById("cartTplLangSelect");
    if (tplSel) {
      tplSel.addEventListener("change", () => {
        const nextVal = tplSel.value;
        const norm = (global.EntiuGlobal && typeof global.EntiuGlobal.normalizeLocale === "function")
          ? global.EntiuGlobal.normalizeLocale(nextVal)
          : ((global.EntiuLang && typeof global.EntiuLang.normalizeLocale === "function")
            ? global.EntiuLang.normalizeLocale(nextVal)
            : String(nextVal || "en-gb").trim().toLowerCase());
        let changed = false;
        cart.forEach(item => {
          if (isV4Item(item)) {
            item.templateLocale = norm;
            changed = true;
          }
        });
        if (changed) saveCart(cart);
        if (global.EntiuGlobal && typeof global.EntiuGlobal.setTemplateLocale === "function") {
          global.EntiuGlobal.setTemplateLocale(norm);
        }
        render();
      });
    }
  }

  function open() {
    bindEscapeKey();
    ensureDrawer();
    if (global.EntiuPortal && typeof global.EntiuPortal.getSession === "function") {
      const u = global.EntiuPortal.getSession();
      if (u) {
        const setIfEmpty = (id, val) => { const el = document.getElementById(id); if (el && !el.value && typeof val === "string" && val) el.value = val; };
        setIfEmpty("drawerBiz", u.name || u.full_name);
        setIfEmpty("drawerEmail", u.email);
        setIfEmpty("drawerCity", u.city);
      }
    }
    render();
    const bd = document.getElementById("drawerBackdrop");
    const dr = document.getElementById("orderDrawer");
    if (bd) { bd.style.zIndex = "97"; bd.classList.remove("hidden"); }
    if (dr) { dr.style.zIndex = "98"; dr.classList.remove("hidden"); }
  }

  function close() {
    const bd = document.getElementById("drawerBackdrop");
    const dr = document.getElementById("orderDrawer");
    if (bd) bd.classList.add("hidden");
    if (dr) dr.classList.add("hidden");
  }

  function render() {
    ensureFloatingBag();
    if (document.getElementById("orderDrawer")) {
      ensureCatalogueDrawerExtras();
    }

    const badge = document.getElementById("bagCount");
    if (badge) badge.textContent = String(totalCount());
    const floatBtn = document.getElementById("entiuFloatingCartBtn");
    if (floatBtn) {
      const lblSpan = floatBtn.querySelector("span:first-child");
      if (lblSpan) lblSpan.textContent = tr("nav_cart", null, "Cart");
    }

    const listEl = document.getElementById("cartItemsList");
    if (!listEl) return;

    const dr = document.getElementById("orderDrawer");
    if (dr) {
      if (global.EntiuLang && global.EntiuLang.isReady && global.EntiuLang.isReady() && typeof global.EntiuLang.applyDom === "function") {
        global.EntiuLang.applyDom(dr);
      }
      const submitBtnEl = document.getElementById("submitBriefBtn");
      if (submitBtnEl && !submitBtnEl.disabled) submitBtnEl.textContent = "✓ " + tr("cart_submit_brief", null, "Save Order Brief");
      const tplSel = document.getElementById("cartTplLangSelect");
      if (tplSel && global.EntiuGlobal && typeof global.EntiuGlobal.getState === "function") {
        const tLoc = global.EntiuGlobal.getState().templateLocale;
        if (tLoc && tplSel.value !== tLoc) tplSel.value = tLoc;
      }
    }

    const fmt = g => formatMoney(g, false);
    const activeTplLoc = (global.EntiuGlobal && global.EntiuGlobal.getState && global.EntiuGlobal.getState().templateLocale) || "en-gb";
    if (!cart.length) {
      listEl.innerHTML = `
        <div class="rounded-2xl border border-dashed border-zinc-300 bg-zinc-50 p-5 text-center text-xs text-zinc-500">
          ${escHtml(tr("cart_empty", null, "Your cart is currently empty."))}
        </div>`;
    } else {
      listEl.innerHTML = cart.map((item, pos) => {
        const l = resolveItem(item);
        const isZip = item.plan === "zip";
        const lineTotal = (isZip ? 15 : 60) * (item.qty || 1);
        const badgeText = l.isV4 ? "V4" : escHtml(l.code.slice(-3));
        const itemTplLoc = item.templateLocale || activeTplLoc;
        const tplLangTxt = tr("cart_tpl_lang_badge", { tplLocale: String(itemTplLoc).toUpperCase() }, `Site language: ${String(itemTplLoc).toUpperCase()}`);
        return `
          <div class="flex items-center justify-between gap-2.5 rounded-xl border border-zinc-200 bg-white p-3 shadow-2xs">
            <div class="flex items-center gap-2.5 min-w-0">
              <span class="h-9 w-9 shrink-0 rounded-lg border border-zinc-200 flex items-center justify-center text-[10px] font-extrabold" style="background:${escHtml(l.palette.bg)};color:${escHtml(l.palette.accent)};">${badgeText}</span>
              <div class="min-w-0">
                <div class="truncate font-display text-xs font-extrabold text-zinc-950">${escHtml(l.code)} — ${escHtml(l.bizName)}</div>
                <div class="truncate text-[11px] text-zinc-500">${escHtml(l.industry.name)} · ${escHtml(l.arch.name)} · <span class="ltr-keep">${escHtml(tplLangTxt)}</span></div>
                <div class="mt-1 flex flex-wrap items-center gap-1.5">
                  <button type="button" onclick="EntiuCart.setPlan(${pos}, 'zip')" class="rounded px-1.5 py-0.5 text-[10px] font-bold cursor-pointer ${isZip ? 'bg-zinc-950 text-white' : 'bg-zinc-100 text-zinc-600'}">ZIP ${escHtml(fmt(15))}</button>
                  <button type="button" onclick="EntiuCart.setPlan(${pos}, 'turnkey')" class="rounded px-1.5 py-0.5 text-[10px] font-bold cursor-pointer ${!isZip ? 'bg-zinc-950 text-white' : 'bg-zinc-100 text-zinc-600'}">${escHtml(tr("pkg_turnkey_name", null, "Turnkey"))} ${escHtml(fmt(60))}</button>
                </div>
              </div>
            </div>
            <div class="flex flex-col items-end gap-1 shrink-0">
              <div class="text-xs font-extrabold text-zinc-950 ltr-keep">${escHtml(fmt(lineTotal))}</div>
              <div class="flex items-center gap-1">
                <button type="button" onclick="EntiuCart.changeQty(${pos}, -1)" class="h-5 w-5 rounded border border-zinc-200 text-xs leading-none text-zinc-600 hover:bg-zinc-100 cursor-pointer">−</button>
                <span class="w-4 text-center text-[11px] font-bold">${item.qty || 1}</span>
                <button type="button" onclick="EntiuCart.changeQty(${pos}, 1)" class="h-5 w-5 rounded border border-zinc-200 text-xs leading-none text-zinc-600 hover:bg-zinc-100 cursor-pointer">+</button>
                <button type="button" onclick="EntiuCart.removeItem(${pos})" class="ml-1 text-xs text-zinc-600 hover:text-rose-600 cursor-pointer" title="${escHtml(tr("cart_remove", null, "Remove"))}">✕</button>
              </div>
            </div>
          </div>`;
      }).join("");
    }

    const hasTurnkey = cart.some(i => i.plan === "turnkey");
    const domBlock = document.getElementById("drawerDomainBlock");
    if (domBlock) domBlock.style.display = hasTurnkey ? "block" : "none";

    const subtotal = subtotalAmount();
    const total = totalAmount();
    const promoPct = getDiscountPercent();
    const promoCode = getPromoCode();
    const ccy = getActiveCurrency();
    const isNonGbp = ccy !== "GBP";
    const fmtTotal = formatMoney(total, true);
    const fmtSub = formatMoney(subtotal, true);
    const codes = cart.map(i => {
      const c = resolveItem(i).code;
      return `${c}(${i.plan === "zip" ? "ZIP" : "60"}x${i.qty || 1})`;
    }).join(", ");
    const domInput = document.getElementById("drawerDomain");
    const dom = domInput ? domInput.value.trim() : "";

    const sumLabel = document.getElementById("drawerSummaryLabel");
    const priceLabel = document.getElementById("drawerPriceLabel");
    const drawerTotalEl = document.getElementById("drawerTotal");
    const refEl = document.getElementById("orderRef");
    const payBtn = document.getElementById("revolutPayBtn") || document.getElementById("payStripeBtn");
    const promoStatus = document.getElementById("cartPromoStatus");
    const promoInp = document.getElementById("cartPromoInput");
    const ccyNoticeEl = document.getElementById("cartCurrencyNotice");

    if (promoStatus && promoPct > 0 && promoCode) {
      promoStatus.innerHTML = `<span class="font-bold text-emerald-700">✓ ${escHtml(tr("cart_promo_ok", { code: promoCode, pct: promoPct }, `${promoCode} (-${promoPct}%) active`))}</span>`;
      if (promoInp && !promoInp.value) promoInp.value = promoCode;
    }

    if (sumLabel) {
      sumLabel.textContent = promoPct > 0
        ? tr("cart_items_promo", { count: totalCount(), code: promoCode, pct: promoPct }, `${totalCount()} item(s) · ${promoCode} (-${promoPct}%)`)
        : tr("cart_items_count", { count: totalCount() }, `${totalCount()} item(s) in cart`);
    }
    const gbpTotalText = formatGbpNumber(total, true);
    const priceStr = promoPct > 0
      ? (isNonGbp ? `${fmtTotal} (-${promoPct}% · ${gbpTotalText})` : `${gbpTotalText} (-${promoPct}%)`)
      : (isNonGbp ? `${fmtTotal} (${gbpTotalText})` : gbpTotalText);
    if (priceLabel) priceLabel.textContent = priceStr;
    if (drawerTotalEl) drawerTotalEl.textContent = priceStr;
    if (refEl) refEl.textContent = dom ? `${codes || generateOrderId()} | ${dom}` : (codes || generateOrderId());

    if (ccyNoticeEl) {
      if (global.EntiuGlobal && typeof global.EntiuGlobal.getStripeCurrencyInfo === "function") {
        const st = global.EntiuGlobal.getState();
        const sInfo = global.EntiuGlobal.getStripeCurrencyInfo(ccy, st.country);
        if (sInfo.sanctioned) {
          ccyNoticeEl.innerHTML = `<span class="font-bold text-rose-600">${escHtml(sInfo.notice)}</span>`;
        } else if (sInfo.currencyFallbackApplied) {
          ccyNoticeEl.innerHTML = `<span class="font-semibold text-amber-800">${escHtml(tr("ccy_stripe_fallback_title", null, "Settlement Currency Notice"))}: ${escHtml(sInfo.notice)}</span>`;
        } else {
          ccyNoticeEl.textContent = tr("cart_currency_note", { currency: ccy }, `Display currency: ${ccy}. Final Stripe settlement currency and applicable taxes are confirmed at checkout.`);
        }
      } else {
        ccyNoticeEl.textContent = tr("cart_currency_note", { currency: ccy }, `Display currency: ${ccy}.`);
      }
    }

    if (payBtn) {
      const secondary = document.getElementById("stripeSecondaryPayBtn");
      if (secondary) secondary.classList.add("hidden");
      payBtn.href = "#";
      payBtn.onclick = startSingleStripeCheckout;
      payBtn.textContent = total > 0
        ? tr("btn_checkout", { total: fmtTotal }, `Proceed to Checkout (${fmtTotal})`)
        : tr("btn_checkout_empty", null, "Add a template to checkout");
    }
  }

  async function startSingleStripeCheckout(e) {
    if (e) e.preventDefault();
    if (_checkoutInFlight) return;
    const statusEl = document.getElementById("briefSubmitStatus");
    if (!cart.length) {
      if (statusEl) statusEl.innerHTML = `<span class="text-rose-600 font-semibold">${escHtml(tr("cart_err_empty", null, "Please add at least 1 template to your cart first."))}</span>`;
      return;
    }
    const payBtn = document.getElementById("revolutPayBtn") || document.getElementById("payStripeBtn");
    const total = totalAmount();
    const emailInput = document.getElementById("drawerEmail");
    const sessionUser = (global.EntiuPortal && typeof global.EntiuPortal.getSession === "function") ? global.EntiuPortal.getSession() : null;
    const custEmail = ((emailInput && emailInput.value) || (sessionUser && sessionUser.email) || "").trim();
    const domain = (document.getElementById("drawerDomain")?.value || "").trim();
    const business = (document.getElementById("drawerBiz")?.value || "").trim();

    if (!custEmail || !custEmail.includes("@")) {
      if (statusEl) statusEl.innerHTML = `<span class="text-rose-600 font-semibold">${escHtml(tr("cart_err_required", null, "Please enter your Business Name and Email."))}</span>`;
      if (emailInput) emailInput.focus();
      return;
    }

    const gState = (global.EntiuGlobal && typeof global.EntiuGlobal.getState === "function") ? global.EntiuGlobal.getState() : null;
    const activeLocale = (gState && gState.locale) || (global.EntiuLang && global.EntiuLang.getLocale && global.EntiuLang.getLocale()) || "en-gb";
    const activeTplLocale = (gState && gState.templateLocale) || activeLocale;
    const activeCountry = (gState && gState.country) || "GB";
    const ccy = getActiveCurrency();

    if (global.EntiuGlobal && typeof global.EntiuGlobal.getStripeCurrencyInfo === "function") {
      const sInfo = global.EntiuGlobal.getStripeCurrencyInfo(ccy, activeCountry);
      if (sInfo.sanctioned) {
        if (statusEl) statusEl.innerHTML = `<span class="text-rose-600 font-semibold">${escHtml(sInfo.notice)}</span>`;
        return;
      }
    }

    const itemsPayload = cart.map(i => ({
      templateId: resolveItem(i).code,
      code: resolveItem(i).code,
      tier: i.plan,
      plan: i.plan,
      qty: Math.min(MAX_ITEM_QTY, Math.max(1, Math.floor(Number(i.qty) || 1))),
      templateLocale: i.templateLocale || activeTplLocale
    }));
    const refStr = itemsPayload.map(i => `${i.code}(${i.plan === "zip" ? "ZIP" : "60"}x${i.qty})`).join(",");

    _checkoutInFlight = true;
    const setBusy = (busy) => {
      if (!payBtn) return;
      if (busy) {
        payBtn.setAttribute("aria-disabled", "true");
        payBtn.setAttribute("aria-busy", "true");
        payBtn.style.pointerEvents = "none";
        if ("disabled" in payBtn) payBtn.disabled = true;
        payBtn.textContent = tr("cart_opening_checkout", { total: formatMoney(total, true) }, `Opening Stripe Checkout (${formatMoney(total, true)})...`);
      } else {
        payBtn.removeAttribute("aria-disabled");
        payBtn.removeAttribute("aria-busy");
        payBtn.style.pointerEvents = "";
        if ("disabled" in payBtn) payBtn.disabled = false;
      }
    };
    setBusy(true);
    try {
      const apiBase = (global.EntiuGlobal && global.EntiuGlobal.API_BASE) || "https://entiu-global-api.agentaiuk90.workers.dev";
      const checkoutUrl = apiBase + "/api/checkout";
      const returnPaths = (global.EntiuGlobal && typeof global.EntiuGlobal.getCheckoutReturnUrls === "function")
        ? global.EntiuGlobal.getCheckoutReturnUrls(activeLocale)
        : undefined;
      const res = await fetch(checkoutUrl, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          items: itemsPayload,
          email: custEmail,
          domain,
          business,
          reference: refStr,
          coupon: getPromoCode(),
          couponCode: getPromoCode(),
          currency: ccy,
          locale: activeLocale,
          country: activeCountry,
          templateLocale: activeTplLocale,
          template_locale: activeTplLocale,
          returnOrigin: "https://entiu.store",
          returnPaths,
          allowCurrencyFallback: true,
          brief: { business, domain, reference: refStr, template_locale: activeTplLocale }
        })
      });
      const data = await res.json();
      if (res.ok && data.url) {
        if (data.currencyFallbackApplied && statusEl) {
          statusEl.innerHTML = `<span class="text-amber-700 text-[11px]">${escHtml(tr("ccy_stripe_fallback_desc", {
            displayCurrency: data.displayCurrency || ccy,
            settlementCurrency: data.settlementCurrency || "GBP",
            reason: data.fallbackReason || "Stripe"
          }, data.fallbackReason || ""))}</span>`;
        }
        window.location.href = data.url;
        return;
      }
      if (res.status >= 400 && res.status < 500) {
        if (statusEl) statusEl.innerHTML = `<span class="text-rose-600 font-semibold">${escHtml(data.error || "Checkout error")}</span>`;
        render();
        return;
      }
      throw new Error(data.error || "Worker checkout fallback");
    } catch (err) {
      const onlyZip = cart.every(i => i.plan === "zip");
      const fallbackUrl = (onlyZip ? PAY_LINKS.zip : PAY_LINKS.turnkey) + (custEmail ? `?prefilled_email=${encodeURIComponent(custEmail)}` : "");
      if (statusEl) statusEl.innerHTML = `<span class="text-amber-700 text-[11px]">${escHtml(tr("cart_redirecting_stripe", null, "Redirecting to Stripe Checkout..."))}</span>`;
      window.open(fallbackUrl, "_blank", "noopener");
      render();
    } finally {
      _checkoutInFlight = false;
      setBusy(false);
    }
  }

  async function submitBriefAjax(e) {
    if (e) e.preventDefault();
    const statusEl = document.getElementById("briefSubmitStatus");
    const submitBtn = document.getElementById("submitBriefBtn");
    const biz = (document.getElementById("drawerBiz")?.value || "").trim();
    const email = (document.getElementById("drawerEmail")?.value || "").trim();
    const phone = (document.getElementById("drawerPhone")?.value || "").trim();

    if (!cart.length) {
      if (statusEl) statusEl.innerHTML = `<span class="text-rose-600 font-semibold">${escHtml(tr("cart_err_empty", null, "Please add at least 1 template to your cart first."))}</span>`;
      return;
    }
    if (!biz || !email) {
      if (statusEl) statusEl.innerHTML = `<span class="text-rose-600 font-semibold">${escHtml(tr("cart_err_required", null, "Please enter your Business Name and Email."))}</span>`;
      return;
    }

    const total = totalAmount();
    const gState = (global.EntiuGlobal && typeof global.EntiuGlobal.getState === "function") ? global.EntiuGlobal.getState() : null;
    const activeCountry = (gState && gState.country) || "GB";
    const ccy = getActiveCurrency();
    if (global.EntiuGlobal && typeof global.EntiuGlobal.getStripeCurrencyInfo === "function") {
      const sInfo = global.EntiuGlobal.getStripeCurrencyInfo(ccy, activeCountry);
      if (sInfo.sanctioned) {
        if (statusEl) statusEl.innerHTML = `<span class="text-rose-600 font-semibold">${escHtml(sInfo.notice)}</span>`;
        return;
      }
    }
    const activeTplLoc = (gState && gState.templateLocale) || "en-gb";
    const itemsList = cart.map(i => {
      const l = resolveItem(i);
      return `${l.code} (${l.bizName} / ${l.arch.name} / tpl:${i.templateLocale || activeTplLoc}) — ${i.plan === "zip" ? "£15 ZIP" : "£60/yr Turnkey"} x${i.qty || 1}`;
    }).join(" | ");

    const features = Array.from(document.querySelectorAll(".feat-cb:checked")).map(cb => cb.value).join(", ");
    const payload = {
      _subject: `NEW ENTIU.STORE ORDER (${formatMoney(total, true)}) — ${biz}`,
      Order_Total: formatMoney(total, true),
      Order_Total_GBP: formatGbpNumber(total, true),
      Template_Locale: activeTplLoc,
      Items: itemsList,
      Business_Name: biz,
      City_Postcode: document.getElementById("drawerCity")?.value || "",
      Street_Address_Map: document.getElementById("drawerAddress")?.value || "",
      Opening_Hours: document.getElementById("drawerHours")?.value || "",
      Phone_WhatsApp: phone,
      Customer_Email: email,
      Desired_Domain: document.getElementById("drawerDomain")?.value || "",
      Specialisations_Services: document.getElementById("drawerServices")?.value || "",
      About_Company: document.getElementById("drawerAbout")?.value || "",
      Requested_Features: features
    };

    if (submitBtn) { submitBtn.disabled = true; submitBtn.textContent = tr("cart_sending_brief", null, "Submitting your website brief..."); }
    if (statusEl) statusEl.innerHTML = `<span class="text-zinc-600">${escHtml(tr("cart_sending_brief", null, "Submitting your website brief..."))}</span>`;

    const descText = Object.entries(payload).filter(([k]) => !k.startsWith("_")).map(([k, v]) => `${k}: ${v}`).join("\n");
    try {
      const apiBase = (global.EntiuGlobal && global.EntiuGlobal.API_BASE) || "https://entiu-global-api.agentaiuk90.workers.dev";
      const res = await fetch(apiBase + "/api/tickets", {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json", "Accept": "application/json" },
        body: JSON.stringify({
          email: email,
          category: "order_brief",
          subject: payload._subject,
          description: descText
        })
      });
      if (res.ok) {
        if (statusEl) statusEl.innerHTML = `<span class="text-emerald-700 font-bold">✓ ${escHtml(tr("cart_brief_sent", { total: formatMoney(total, true) }, `Order brief received! Click Checkout above (${formatMoney(total, true)}) to activate launch.`))}</span>`;
      } else {
        throw new Error("Ticket API returned " + res.status);
      }
    } catch {
      const subj = encodeURIComponent(payload._subject);
      const body = encodeURIComponent(descText);
      window.location.href = `mailto:hello@entiu.store?subject=${subj}&body=${body}`;
      if (statusEl) statusEl.innerHTML = `<span class="text-emerald-700 font-semibold">${escHtml(tr("cart_brief_mailto", null, "Opened your email app with the pre-filled brief."))}</span>`;
    } finally {
      if (submitBtn) { submitBtn.disabled = false; submitBtn.textContent = "✓ " + tr("cart_submit_brief", null, "Save Order Brief"); }
    }
  }

  global.EntiuCart = {
    PAY_LINKS,
    addItem,
    setPlan,
    changeQty,
    removeItem,
    clear,
    open,
    close,
    render,
    totalAmount,
    subtotalAmount,
    totalCount,
    submitBriefAjax,
    checkout: startSingleStripeCheckout,
    applyPromo,
    getDiscountPercent,
    getPromoCode,
    _applyPromoFromUi
  };

  global.addEventListener("entiu:prefs", render);
  global.addEventListener("entiu:lang", render);
  global.addEventListener("entiu:template-locale", render);
  document.addEventListener("DOMContentLoaded", function () {
    ensureFloatingBag();
    render();
    if (global.location.hash === "#cart") {
      open();
    }
  });
})(window);
