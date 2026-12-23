/* Entiu Store — Intelligent 24/7 UK Sales Concierge & Interactive Chat Widget */
(function () {
  "use strict";

  const STRIPE_ZIP = "https://buy.stripe.com/dRm8wO7fV9KGeicfuQ6oo00";
  const STRIPE_TURNKEY = "https://buy.stripe.com/6oU14m43J1ea2zubeA6oo01";

  const TRADE_KEYWORDS = [
    { id: "plumber", label: "Plumbing & Heating", words: ["plumb", "boiler", "heating", "gas", "leak", "hydraulik"] },
    { id: "electrician", label: "Electrical", words: ["electr", "spark", "rewire", "ev charger", "elektryk"] },
    { id: "mechanic", label: "Mobile Mechanic & Auto", words: ["mechanic", "auto", "car", "garage", "mot", "tyre", "mechanik", "warsztat"] },
    { id: "roofer", label: "Roofing", words: ["roof", "slate", "chimney", "gutter", "dekarz", "dach"] },
    { id: "landscaper", label: "Landscaping & Gardens", words: ["landscap", "garden", "patio", "lawn", "driveway", "ogrod"] },
    { id: "builder", label: "Builder & Extensions", words: ["build", "extension", "loft", "renovat", "construct", "budow"] },
    { id: "carpenter", label: "Carpentry & Joinery", words: ["carpent", "joiner", "wardrobe", "wood", "kitchen", "stolarz"] },
    { id: "painter", label: "Painter & Decorator", words: ["paint", "decorat", "wallpaper", "spray", "malarz"] },
    { id: "solar", label: "Solar & Renewables", words: ["solar", "battery", "renewable", "panel", "fotowolt"] },
    { id: "hvac", label: "Air Con & Heat Pumps", words: ["hvac", "air con", "heat pump", "cooling", "klimatyz"] },
    { id: "locksmith", label: "24/7 Locksmith", words: ["locksmith", "lock", "key", "security", "slusarz"] },
    { id: "cleaning", label: "Cleaning Services", words: ["clean", "tenancy", "housekeep", "sprzat"] },
    { id: "manvan", label: "Man & Van / Removals", words: ["man and van", "van", "removal", "moving", "courier", "przeprowadz"] },
    { id: "handyman", label: "Handyman & Maintenance", words: ["handyman", "maintenance", "odd job", "repair", "zlota raczka"] },
    { id: "treesurgeon", label: "Tree Surgeon", words: ["tree", "arborist", "hedge", "stump"] },
    { id: "pestcontrol", label: "Pest Control", words: ["pest", "rat", "wasp", "rodent"] },
    { id: "carpet", label: "Carpet & Upholstery", words: ["carpet", "sofa", "rug", "upholstery"] },
    { id: "scaffolding", label: "Scaffolding", words: ["scaffold", "access", "rusztow"] },
    { id: "garagedoors", label: "Garage Doors & Gates", words: ["garage door", "gate", "roller door"] },
    { id: "fencing", label: "Fencing & Paving", words: ["fenc", "paving", "cedar", "ogrodzen"] }
  ];

  function escHtml(v) {
    return String(v == null ? "" : v)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function findTradeMatch(text) {
    const t = text.toLowerCase();
    for (const item of TRADE_KEYWORDS) {
      if (item.words.some(w => t.includes(w))) return item;
    }
    return null;
  }

  function tr(key, vars, fallback) {
    if (window.EntiuLang && window.EntiuLang.isReady && window.EntiuLang.isReady()) {
      const val = window.EntiuLang.t(key, vars);
      if (val && val !== "[" + key + "]") return val;
    }
    return fallback;
  }

  function fmtPrice(gbp) {
    if (window.EntiuGlobal && typeof window.EntiuGlobal.formatPrice === "function") {
      return window.EntiuGlobal.formatPrice(gbp);
    }
    if (window.EntiuGlobalMatrix && typeof window.EntiuGlobalMatrix.convertFromGbp === "function") {
      return window.EntiuGlobalMatrix.convertFromGbp(gbp).formatted;
    }
    return "£" + gbp;
  }

  function rootPrefix() {
    if (window.EntiuGlobal && typeof window.EntiuGlobal.resolveRootPrefix === "function") {
      return window.EntiuGlobal.resolveRootPrefix();
    }
    if (window.EntiuLang && typeof window.EntiuLang.resolveRootPrefix === "function") {
      return window.EntiuLang.resolveRootPrefix();
    }
    return "";
  }

  function extractDomain(text) {
    const m = text.toLowerCase().match(/\b([a-z0-9-]{2,40}\.(?:co\.uk|uk|com|pl|de|fr|es|it|nl|eu|store|org))\b/);
    return m ? m[1] : null;
  }

  function isPolish(text) {
    const active = (window.EntiuGlobal && window.EntiuGlobal.getState && window.EntiuGlobal.getState().locale) || "";
    return active === "pl" || /[ąćęłńóśźż]|cześć|hej|ile kosztuje|strona|domena|pomoc|dzień dobry|witam/i.test(text);
  }

  function getSampleLayoutsForTrade(tradeId) {
    const v4 = Array.isArray(window.ENTIU_V4_CATALOG) ? window.ENTIU_V4_CATALOG : [];
    if (v4.length) {
      const m = v4.filter(x => String(x.industryKey || "").toLowerCase().includes(tradeId.slice(0, 4)) || String(x.industry || "").toLowerCase().includes(tradeId)).slice(0, 3);
      if (m.length) return m.map(x => ({ code: x.id, isV4: true, arch: { name: x.style }, palette: { name: x.brand }, productUrl: x.productUrl }));
    }
    const E = window.UKLayoutEngine;
    if (!E) return [];
    const matches = [];
    for (let k = 0; k < E.TOTAL_LAYOUTS && matches.length < 3; k++) {
      const idx = (k * 251 + 17) % E.TOTAL_LAYOUTS;
      const l = E.getLayoutByIndex(idx);
      if (l.industry.id === tradeId) matches.push(l);
    }
    return matches;
  }

  async function checkRdapLive(domain) {
    const d = domain.toLowerCase();
    const url = d.endsWith(".uk")
      ? `https://rdap.nominet.uk/uk/domain/${encodeURIComponent(d)}`
      : `https://rdap.org/domain/${encodeURIComponent(d)}`;
    try {
      const r = await fetch(url);
      if (r.status === 404) return { ok: true, domain: d, available: true };
      if (r.status === 200) return { ok: true, domain: d, available: false };
      return { ok: false, domain: d };
    } catch {
      return { ok: false, domain: d };
    }
  }

  function injectChat() {
    if (document.getElementById("entiuChatRoot")) return;
    const root = document.createElement("div");
    root.id = "entiuChatRoot";
    root.innerHTML = `
      <style>
        #entiuChatBtn { position:fixed; bottom:22px; right:22px; z-index:85; display:flex; align-items:center; gap:9px; background:#111113; color:#fff; border:1px solid rgba(255,255,255,0.14); border-radius:999px; padding:12px 18px; font-family:'Inter',sans-serif; font-size:12px; font-weight:700; box-shadow:0 16px 40px rgba(0,0,0,0.26); cursor:pointer; transition:transform .18s ease, background .18s ease; }
        #entiuChatBtn:hover { transform:translateY(-2px); background:#27272a; }
        #entiuChatBox { position:fixed; bottom:80px; right:22px; z-index:85; width:370px; max-width:calc(100vw - 28px); background:#fff; border:1px solid rgba(17,17,19,0.12); border-radius:20px; box-shadow:0 28px 70px rgba(0,0,0,0.24); overflow:hidden; display:none; flex-direction:column; font-family:'Inter',sans-serif; }
        #entiuChatBox.open { display:flex; }
        .ec-msg { max-width:90%; padding:10px 13px; border-radius:14px; font-size:12px; line-height:1.52; white-space:pre-line; }
        .ec-bot { background:#f4f4f5; color:#18181b; align-self:flex-start; border-bottom-left-radius:4px; }
        .ec-usr { background:#111113; color:#fff; align-self:flex-end; border-bottom-right-radius:4px; }
        .ec-chip { border:1px solid #e4e4e7; background:#fff; color:#27272a; border-radius:999px; padding:5px 10px; font-size:11px; font-weight:600; cursor:pointer; }
        .ec-chip:hover { border-color:#111113; color:#111113; }
        .ec-act { display:inline-flex; align-items:center; gap:5px; margin-top:7px; margin-right:6px; padding:6px 11px; border-radius:999px; font-size:11px; font-weight:700; text-decoration:none; cursor:pointer; border:none; }
        .ec-act-dark { background:#111113; color:#fff; }
        .ec-act-light { background:#fff; color:#111113; border:1px solid #d4d4d8; }
      </style>

      <button id="entiuChatBtn" type="button" aria-label="${escHtml(tr("chat_btn", null, "Live Chat · Concierge"))}">
        <span style="width:8px;height:8px;border-radius:99px;background:#10b981;display:inline-block;"></span>
        <span data-t="chat_btn">${escHtml(tr("chat_btn", null, "Live Chat · Concierge"))}</span>
      </button>

      <div id="entiuChatBox" role="dialog" aria-label="${escHtml(tr("chat_title", null, "ENTIU Assistant"))}">
        <div style="background:#111113;color:#fff;padding:14px 16px;display:flex;align-items:center;justify-content:space-between;">
          <div>
            <div data-t="chat_title" style="font-size:13px;font-weight:800;">${escHtml(tr("chat_title", null, "ENTIU Assistant"))}</div>
            <div style="font-size:11px;color:#a1a1aa;display:flex;align-items:center;gap:6px;"><span style="width:6px;height:6px;border-radius:99px;background:#10b981;"></span> <span data-t="chat_subtitle">${escHtml(tr("chat_subtitle", null, "Instant answers · Global domain & design guide"))}</span></div>
          </div>
          <button id="entiuChatClose" type="button" style="background:none;border:none;color:#a1a1aa;font-size:15px;cursor:pointer;">✕</button>
        </div>

        <div id="entiuChatMessages" style="height:295px;overflow-y:auto;padding:14px;display:flex;flex-direction:column;gap:9px;background:#fafafa;">
          <div class="ec-msg ec-bot" data-t="chat_welcome">${escHtml(tr("chat_welcome", null, "Hi! Tell me your business industry or type a domain (.com, .pl, .de, .co.uk) to check availability."))}</div>
          <div style="display:flex;flex-wrap:wrap;gap:6px;">
            <button type="button" class="ec-chip" data-text="How much does it cost?">${escHtml(fmtPrice(15))} vs ${escHtml(fmtPrice(60))}</button>
            <button type="button" class="ec-chip" data-text="Show me plumbing designs" data-t="ind_PLUMB">${escHtml(tr("ind_PLUMB", null, "Plumbing & Heating"))}</button>
            <button type="button" class="ec-chip" data-text="Can you add Google Maps, my logo and quote form?" data-t="cart_feat_map">${escHtml(tr("cart_feat_map", null, "Google Map"))}</button>
            <button type="button" class="ec-chip" data-text="How do I pay with Stripe or Apple Pay?">Stripe / Apple Pay</button>
          </div>
        </div>

        <form id="entiuChatForm" style="border-top:1px solid #e4e4e7;padding:10px;background:#fff;display:flex;flex-direction:column;gap:6px;">
          <input id="entiuChatEmail" type="email" data-t-placeholder="chat_email_ph" placeholder="${escHtml(tr("chat_email_ph", null, "Optional email (for follow-up)..."))}" style="width:100%;border:1px solid #e4e4e7;border-radius:10px;padding:7px 10px;font-size:11px;outline:none;" />
          <div style="display:flex;gap:6px;">
            <input id="entiuChatInput" type="text" data-t-placeholder="chat_input_ph" placeholder="${escHtml(tr("chat_input_ph", null, "Ask anything or type your industry / domain..."))}" required style="flex:1;border:1px solid #e4e4e7;border-radius:10px;padding:8px 10px;font-size:12px;outline:none;" />
            <button type="submit" data-t="chat_send" style="background:#111113;color:#fff;border:none;border-radius:10px;padding:0 14px;font-size:12px;font-weight:700;cursor:pointer;">${escHtml(tr("chat_send", null, "Send"))}</button>
          </div>
        </form>
      </div>
    `;
    document.body.appendChild(root);
    const applyTranslations = () => {
      if (window.EntiuLang && window.EntiuLang.isReady && window.EntiuLang.isReady()) {
        window.EntiuLang.applyDom(root);
      }
      const priceChip = root.querySelector(".ec-chip");
      if (priceChip) priceChip.textContent = `${fmtPrice(15)} vs ${fmtPrice(60)}`;
    };
    applyTranslations();
    window.addEventListener("entiu:lang", applyTranslations);
    window.addEventListener("entiu:prefs", applyTranslations);

    const btn = document.getElementById("entiuChatBtn");
    const box = document.getElementById("entiuChatBox");
    const closeBtn = document.getElementById("entiuChatClose");
    const msgs = document.getElementById("entiuChatMessages");
    const form = document.getElementById("entiuChatForm");

    function addBubble(htmlContent, who) {
      const d = document.createElement("div");
      d.className = "ec-msg " + (who === "usr" ? "ec-usr" : "ec-bot");
      if (who === "usr") d.textContent = htmlContent;
      else d.innerHTML = htmlContent;
      msgs.appendChild(d);
      msgs.scrollTop = msgs.scrollHeight;
      return d;
    }

    function forwardToOwner(text, email) {
      if (window.location.hostname === "127.0.0.1" || window.location.hostname === "localhost") return;
      const apiBase = (window.EntiuGlobal && window.EntiuGlobal.API_BASE) || "https://entiu-global-api.agentaiuk90.workers.dev";
      fetch(apiBase + "/api/tickets", {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json", "Accept": "application/json" },
        body: JSON.stringify({
          email: email || "visitor@entiu.store",
          category: "chat_concierge",
          subject: `ENTIU.STORE CHAT — ${email || "Visitor"}`,
          description: `${text}\n\nPage: ${window.location.href}`
        })
      }).catch(() => {});
    }

    async function handleUserMessage(rawText) {
      const text = rawText.trim();
      if (!text) return;
      const email = (document.getElementById("entiuChatEmail")?.value || "").trim();
      addBubble(text, "usr");

      const typing = addBubble("<em>...</em>", "bot");
      await new Promise(r => setTimeout(r, 240));
      typing.remove();

      const lower = text.toLowerCase();
      const pl = isPolish(text);
      const pref = rootPrefix();
      const zipPrice = fmtPrice(15);
      const turnkeyPrice = fmtPrice(60);

      // 1. Live domain availability check right inside chat
      const foundDomain = extractDomain(text);
      if (foundDomain) {
        const checking = addBubble(`RDAP · <strong>${escHtml(foundDomain)}</strong>...`, "bot");
        const res = await checkRdapLive(foundDomain);
        checking.remove();
        if (res.ok && res.available) {
          addBubble(
            `✅ <strong>${escHtml(res.domain)}</strong><br/>` +
            `<button class="ec-act ec-act-dark" onclick="if(window.claimDomain){claimDomain('${escHtml(res.domain)}')}else if(window.EntiuCart){EntiuCart.open()}else{window.open('${STRIPE_TURNKEY}','_blank')}">${escHtml(res.domain)} (${escHtml(turnkeyPrice)}) →</button>`,
            "bot"
          );
        } else if (res.ok) {
          addBubble(`❌ <strong>${escHtml(res.domain)}</strong>`, "bot");
        } else {
          addBubble(`${escHtml(foundDomain)} — support@entiu.store`, "bot");
        }
        return;
      }

      // 2. Trade / Industry match -> recommend up to 3 live layouts
      const trade = findTradeMatch(text);
      if (trade) {
        const samples = getSampleLayoutsForTrade(trade.id);
        if (samples.length) {
          const cardsHtml = samples.map(l => {
            const rawHref = l.productUrl ? (pref + l.productUrl) : (pref + "products/" + encodeURIComponent(l.code) + ".html");
            const href = (window.EntiuGlobal && typeof window.EntiuGlobal.localizeInternalHref === "function")
              ? window.EntiuGlobal.localizeInternalHref(rawHref)
              : rawHref;
            const addCall = l.isV4 ? `'${escHtml(l.code)}'` : Number(l.index);
            return `<div style="margin-top:6px;padding:7px 9px;background:#fff;border:1px solid #e4e4e7;border-radius:10px;display:flex;justify-content:space-between;align-items:center;gap:6px;">` +
              `<div style="min-width:0;"><strong style="font-size:11px;">${escHtml(l.code)}</strong> · <span style="font-size:10px;color:#52525b;">${escHtml(l.arch.name)} (${escHtml(l.palette.name)})</span></div>` +
              `<div style="display:flex;gap:4px;shrink:0;">` +
              `<a href="${escHtml(href)}" style="font-size:10px;font-weight:700;color:#111;text-decoration:underline;">${escHtml(tr("btn_details", null, "Details"))}</a>` +
              `<button type="button" onclick="if(window.EntiuCart){EntiuCart.addItem(${addCall},'turnkey',false)}" style="background:#111;color:#fff;border:none;border-radius:6px;padding:3px 6px;font-size:10px;font-weight:700;cursor:pointer;">+</button>` +
              `</div></div>`;
          }).join("");
          const mktHref = (window.EntiuGlobal && typeof window.EntiuGlobal.localizeInternalHref === "function")
            ? window.EntiuGlobal.localizeInternalHref(pref + "marketplace.html")
            : (pref + "marketplace.html");
          addBubble(
            `<strong>60 × ${escHtml(trade.label)}</strong>:${cardsHtml}` +
            `<a class="ec-act ec-act-dark" href="${escHtml(mktHref)}">${escHtml(tr("nav_marketplace", null, "Template Catalogue"))} →</a>`,
            "bot"
          );
          return;
        }
      }

      // 3. Pricing / Stripe / Payment questions
      if (/price|cost|how much|£15|£60|15|60|pay|stripe|apple pay|card|revolut|koszt|cena|płatnoś/.test(lower)) {
        addBubble(
          (pl
            ? `2 przejrzyste pakiety bez abonamentu miesięcznego:<br/>• <strong>${escHtml(zipPrice)} jednorazowo</strong> — paczka ZIP z kodem strony.<br/>• <strong>${escHtml(turnkeyPrice)}/rok na gotowo</strong> — domena + hosting + SSL + logo + Mapa Google (start w 24h).<br/>Płatność przez <strong>Stripe</strong>:`
            : `Two transparent options — <strong>0/month retainers</strong>:<br/>• <strong>${escHtml(zipPrice)} one-time</strong> — Instant Layout Source ZIP.<br/>• <strong>${escHtml(turnkeyPrice)}/year all-in</strong> — Turnkey launch with domain, hosting, HTTPS SSL, logo &amp; Google Map in 24h.<br/>Pay via <strong>Stripe</strong>:`) +
          `<br/><a class="ec-act ec-act-light" href="${STRIPE_ZIP}" target="_blank">ZIP ${escHtml(zipPrice)} →</a>` +
          `<a class="ec-act ec-act-dark" href="${STRIPE_TURNKEY}" target="_blank">Turnkey ${escHtml(turnkeyPrice)} →</a>`,
          "bot"
        );
        return;
      }

      // 4. Customisation, Logo, Google Maps, Form, Brief
      if (/logo|map|custom|change|edit|phone|hours|specialis|whatsapp|form|brief|zmien|mapa/.test(lower)) {
        addBubble(
          `${escHtml(tr("cart_brief_heading", null, "What Should Go On Your Website?"))}<br/><button type="button" class="ec-act ec-act-dark" onclick="if(window.EntiuCart){EntiuCart.open()}">${escHtml(tr("cart_view_btn", null, "View Cart"))} →</button>`,
          "bot"
        );
        return;
      }

      // 5. Speed / Turnaround / Hosting / SSL / Ownership
      if (/fast|long|time|when|24|hour|host|ssl|https|own|netlify|github|kiedy|czas/.test(lower)) {
        addBubble(
          `• <strong>${escHtml(zipPrice)} ZIP:</strong> ${escHtml(tr("p_zip_desc", null, "Instant HTML5 ZIP package."))}<br/>• <strong>${escHtml(turnkeyPrice)}/yr Turnkey:</strong> ${escHtml(tr("trust_24h", null, "24-Hour Turnkey Setup"))}`,
          "bot"
        );
        return;
      }

      // 6. Greetings
      if (/^(hi|hello|hey|good morning|good afternoon|yo|cześć|czesc|hej|witam|dzień dobry)\b/.test(lower)) {
        addBubble(escHtml(tr("chat_welcome", null, "Hi! Tell me your business industry or type a domain (.com, .pl, .de, .co.uk) to check availability.")), "bot");
        return;
      }

      // 7. General / Custom enquiry -> forward to owner
      forwardToOwner(text, email);
      addBubble(
        `${escHtml(tr("portal_tkt_sent", { id: "CHAT" }, "Submitted."))}<br/><button type="button" class="ec-act ec-act-dark" onclick="if(window.EntiuCart){EntiuCart.open()}">${escHtml(tr("cart_view_btn", null, "View Cart"))} →</button>`,
        "bot"
      );
    }

    btn.addEventListener("click", () => box.classList.toggle("open"));
    closeBtn.addEventListener("click", () => box.classList.remove("open"));

    root.querySelectorAll(".ec-chip").forEach(chip => {
      chip.addEventListener("click", () => handleUserMessage(chip.dataset.text || chip.textContent));
    });

    form.addEventListener("submit", (e) => {
      e.preventDefault();
      const input = document.getElementById("entiuChatInput");
      const val = input.value;
      input.value = "";
      handleUserMessage(val);
    });
  }

  document.addEventListener("DOMContentLoaded", injectChat);
})();
