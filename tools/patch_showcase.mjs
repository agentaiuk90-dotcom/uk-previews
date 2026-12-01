// Deterministic storefront homepage migration (one-time, idempotency not implied).
export function patchShowcase(s){
function R(a,b){if(!s.includes(a))throw Error("missing "+a.slice(0,100));s=s.replace(a,b);}
R('const locParam = window.EntiuLang && window.EntiuLang.getLocale ? ("?lang=" + window.EntiuLang.getLocale()) : "";','const locale = window.EntiuGlobalMatrix?.getPrefs?.().locale || window.EntiuLang?.getLocale?.() || "en-gb";\n      const locParam = "?lang=" + encodeURIComponent(locale);\n      const tplParam = "?tpl_lang=" + encodeURIComponent(locale);');
R('const targetSrc = \x60templates/v4/\x24{active.id}/\x24{v4State.page}\x60;','const targetSrc = \x60/templates/v4/\x24{active.id}/\x24{v4State.page}\x24{tplParam}\x60;');
R('if (demoLink) demoLink.setAttribute("href", \x60templates/v4/\x24{active.id}/index.html\x60);','if (demoLink) demoLink.setAttribute("href", \x60/templates/v4/\x24{active.id}/index.html\x24{tplParam}\x60);');
R('\x24{c.style}</div>','<span data-tpl-str="\x24{escHtml(c.style)}">\x24{escHtml(c.style)}</span></div>');
R('if (metaEl) metaEl.textContent = \x60\x24{active.brand} · \x24{active.style}\x60;','if (metaEl) {metaEl.textContent = active.brand + " · "; const style=document.createElement("span");style.dataset.tplStr=active.style;style.textContent=active.style;metaEl.append(style);}');
R('tabsEl.innerHTML = pages.map(p => \x60','tabsEl.innerHTML = pages.map((p,i) => \x60');
R('">\x24{p}</button>','" aria-label="\x24{escHtml(i===0?tr("nav_home",null,"Home"):tr("mkt_pages_badge",{count:i+1},String(i+1)))}">\x24{i===0?escHtml(tr("nav_home",null,"Home")):new Intl.NumberFormat(locale).format(i+1)}</button>');
R('window.addEventListener("entiu:lang", renderV4Showcase);','window.addEventListener("entiu:lang", renderV4Showcase);');
R('if (prodLink) prodLink.setAttribute("href", (active.productUrl || \x60products/\x24{active.id}.html\x60) + locParam);','if (prodLink) prodLink.setAttribute("href", (active.productUrl || \x60products/\x24{active.id}.html\x60) + locParam);\n      window.EntiuTplI18n?.apply(locale);');
R('window.EntiuCart.addItem(v4State.tid, plan, plan === "turnkey");','window.EntiuCart.addItem(v4State.tid, plan, plan === "turnkey", {templateLocale:window.EntiuGlobalMatrix?.getPrefs?.().locale || window.EntiuLang?.getLocale?.() || "en-gb"});');
s=s.replace(/(js\/global-matrix\.js)\?v=[^"]+/g,"$1?v=4.3-preview1");
s=s.replace(/(<script src="js\/global-matrix\.js[^"]*"><\/script>)/,'$1\n  <script src="/js/template-i18n.js?v=4.3-preview1"></script>');
return s;
}
